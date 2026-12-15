"""traducir_giro: forma común de nombrar un giro → clases SCIAN 2023. Herramienta del Analista (E03).

Capas, de la más confiable a la más flexible:
  1. Glosario (glosario_giro.json): exacto y, para errores de dedo, por parecido de escritura.
  2. Lugar: si el texto es el nombre de una alcaldía, colonia o estación, no es un giro (le toca a resolver_lugar).
  3. Embeddings (EmbeddingGemma, texto con palabras frecuentes): 10 candidatos. Esta capa no decide.
  4. Modelo (Haiku): elige entre los candidatos, o dice que ninguno o que no es un giro.

Nunca devuelve una clase que no esté en el glosario o entre los candidatos.

Se mudó de `traducir-giro/` el 14 dic 2026 (decisión de H10: entra al backend al agregarse al Analista). Allí siguen
los bancos, los evaluadores, la descarga del modelo y los vectores. El modelo (1.2 GB) y los vectores no se versionan
y se leen de `traducir-giro/modelos/` y `traducir-giro/vectores/`; dónde viven en el VPS se decide en H19b. Este
módulo no importa torch ni numpy al cargarse: solo la capa de embeddings los necesita (grupo `embeddings`).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

AQUI = Path(__file__).resolve().parent
RAIZ_REPO = AQUI.parents[2]
DIR_SUBPROYECTO = RAIZ_REPO / "traducir-giro"
RUTA_GLOSARIO = AQUI / "glosario_giro.json"
RUTA_CATALOGO = AQUI / "clases_scian.json"          # lo escribe traducir-giro/exportar_catalogo.py
RUTA_ALIAS_LUGAR = AQUI / "glosario_lugar.json"     # el de resolver_lugar
DIR_REFERENCIAS = RAIZ_REPO / "backend" / "contracts" / "referencias"
DIR_MODELOS = Path(os.environ.get("PULSO_MODELOS_GIRO", DIR_SUBPROYECTO / "modelos"))
DIR_VECTORES = Path(os.environ.get("PULSO_VECTORES_GIRO", DIR_SUBPROYECTO / "vectores"))

MODELO_EMB, VARIANTE, CANDIDATOS = "gemma", "palabras", 10
PREFIJO_CONSULTA = "task: search result | query: "   # el de EmbeddingGemma (traducir-giro/comun.py, MODELOS)
MODELO_HAIKU = "claude-haiku-5-5"
VERSION_PROMPT = "2"          # cambiarla invalida la caché de respuestas (2: regla de reparación, 15 nov 2026)
PARECIDO_GLOSARIO = 0.84      # parecido de escritura mínimo para aceptar un error de dedo (fijado en el ajuste)

ARTICULOS = ("LA ", "EL ", "LOS ", "LAS ", "UNA ", "UN ")
PISTAS_LUGAR = ("COLONIA ", "COL ", "ALCALDIA ", "DELEGACION ", "METRO ", "ESTACION ")

SISTEMA = """Eres parte de un portal sobre los negocios de la Ciudad de México (datos del DENUE de INEGI). \
Recibes un texto tal como lo escribió una persona y una lista de clases SCIAN candidatas. Tu trabajo es decidir \
qué clases corresponden al giro que la persona nombra, para después contar o mostrar esos negocios.

Cómo decidir:
- Elige solo entre los códigos de la lista. Nunca escribas un código que no esté ahí.
- Piensa en el negocio de barrio que la persona busca. Casi siempre es comercio al por menor o un servicio; \
elige fabricación o comercio al por mayor solo si el texto lo pide o si no hay otra opción razonable.
- Si el texto habla de arreglar, componer, reparar o dar mantenimiento, elige la clase de reparación o servicio; \
nunca la de fabricación.
- "Nombres comunes" son palabras frecuentes en los nombres reales de los negocios de esa clase; son buena evidencia.
- Estados:
  - resuelto: una sola clase corresponde.
  - grupo: varias clases juntas forman el giro (por ejemplo, sector privado y público, o variantes del mismo negocio).
  - ambiguo: el texto admite lecturas distintas y conviene preguntar; devuelve las clases de cada lectura.
  - sin_resultado: el texto nombra un giro, pero ninguna clase candidata corresponde.
  - no_es_giro: el texto no nombra una actividad económica (un lugar, un saludo, un adjetivo, una frase suelta, \
una pregunta sobre precio u horario). Devuelve la lista de clases vacía.
- El texto puede traer errores de dedo; interpreta la palabra que la persona quiso escribir.
- En "nota" escribe una frase corta en español para la persona, sin códigos."""


class Eleccion(BaseModel):
    estado: Literal["resuelto", "grupo", "ambiguo", "sin_resultado", "no_es_giro"]
    clases: list[str]
    nota: str


def normalizar(texto: str) -> str:
    """Mayúsculas y sin acentos (la ñ se conserva)."""
    texto = texto.upper().replace("Ñ", "\0")
    texto = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return texto.replace("\0", "Ñ")


def leer_catalogo() -> dict:
    return json.loads(RUTA_CATALOGO.read_text(encoding="utf-8"))


def referencias_recientes() -> Path:
    return sorted(DIR_REFERENCIAS.glob("*.json"))[-1]


def normalizar_termino(texto: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^A-ZÑ0-9 ]", " ", normalizar(texto))).strip()


def _sin_articulo(t: str) -> str:
    for a in ARTICULOS:
        if t.startswith(a):
            return t[len(a):]
    return t


def _formas(t: str) -> list[str]:
    """El término, sin artículo inicial y en singular simple."""
    formas = [t, _sin_articulo(t)]
    for f in list(formas):
        if len(f) > 5 and f.endswith("S"):
            formas.append(f[:-1])
    return list(dict.fromkeys(formas))


class TraductorGiro:
    def __init__(self, usar_modelo: bool = True, ruta_cache: Path | None = None):
        """`ruta_cache`: archivo de respuestas de Haiku. El evaluador de traducir-giro lo usa para que repetir una
        corrida no vuelva a llamar al modelo. El Analista no lo usa: cada llamada es nueva, como en producción, y las
        corridas de un experimento no comparten decisiones."""
        self.usar_modelo = usar_modelo
        self.catalogo = {c["clase_scian"]: c for c in leer_catalogo()["clases"]}
        glosario = json.loads(RUTA_GLOSARIO.read_text(encoding="utf-8"))
        self.glosario = {}
        for e in glosario["entradas"]:
            for nombre in [e["termino"], *e.get("variantes", [])]:
                self.glosario[normalizar_termino(nombre)] = e
        self.lugares = self._leer_lugares()
        self.ruta_cache = ruta_cache
        self.cache = json.loads(ruta_cache.read_text(encoding="utf-8")) if ruta_cache and ruta_cache.exists() else {}
        self.llamadas_modelo = 0
        self.usos: list[dict] = []     # tokens de cada llamada a Haiku, para el costo de la respuesta del Analista
        self._emb = self._cliente = None

    @staticmethod
    def _leer_lugares() -> set[str]:
        """Nombres de lugares para reconocer que un texto no es giro. Falla si falta un archivo: antes se ignoraba en
        silencio, y al mudarse el glosario de lugares (E01) la capa perdió los apodos sin que nadie lo notara."""
        lugares = set()
        ref = json.loads(referencias_recientes().read_text(encoding="utf-8"))["lugares"]
        for tipo in ("ciudad", "alcaldia", "colonia", "estacion_metro"):
            lugares.update(normalizar_termino(n) for n in ref[tipo].values())
        lugares.update(json.loads(RUTA_ALIAS_LUGAR.read_text(encoding="utf-8"))["alias"])
        return {l for l in lugares if l}

    # --- capas ---------------------------------------------------------------------------------

    def _por_glosario(self, t: str):
        for f in _formas(t):
            if f in self.glosario:
                return self.glosario[f], "alta", "exacto"
        if len(t) >= 5 and " " not in t:
            cerca = difflib.get_close_matches(t, [k for k in self.glosario if " " not in k], n=2,
                                              cutoff=PARECIDO_GLOSARIO)
            # Un solo parecido claro: si dos entradas distintas quedan igual de cerca, no se adivina.
            if cerca and (len(cerca) == 1 or self.glosario[cerca[0]] is self.glosario[cerca[1]]
                          or difflib.SequenceMatcher(None, t, cerca[0]).ratio()
                          > difflib.SequenceMatcher(None, t, cerca[1]).ratio() + 0.03):
                return self.glosario[cerca[0]], "media", f"parecido a «{self.glosario[cerca[0]]['termino']}»"
        return None

    def _es_lugar(self, t: str) -> bool:
        s = _sin_articulo(t)
        for p in PISTAS_LUGAR:
            if s.startswith(p):
                return _sin_articulo(s[len(p):]) in self.lugares or s[len(p):] in self.lugares
        return t in self.lugares or s in self.lugares

    def candidatos(self, texto: str) -> list[dict]:
        if self._emb is None:
            os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"   # nunca descarga aquí
            import numpy as np
            import torch
            from sentence_transformers import SentenceTransformer
            ruta_modelo = DIR_MODELOS / MODELO_EMB
            if not (ruta_modelo / "modules.json").exists():
                raise RuntimeError(f"Falta el modelo de embeddings en {ruta_modelo} (traducir-giro: make descargar)")
            datos = np.load(DIR_VECTORES / MODELO_EMB / f"{VARIANTE}.npz")
            codigos, vectores = datos["codigos"], datos["vectores"]
            modelo = SentenceTransformer(str(ruta_modelo), device="cpu", model_kwargs={"dtype": torch.float32})

            def buscar(q: str):
                v = modelo.encode([q], prompt=PREFIJO_CONSULTA, normalize_embeddings=True, show_progress_bar=False)[0]
                parecidos = vectores @ v
                orden = np.argsort(-parecidos)[:CANDIDATOS]
                return [(str(codigos[i]), float(parecidos[i])) for i in orden]
            self._emb = buscar
        return [{"clase": c, "parecido": round(p, 4)} for c, p in self._emb(texto)]

    def _elegir(self, texto: str, candidatos: list[dict]) -> dict:
        codigos = [c["clase"] for c in candidatos]
        llave = hashlib.sha256(json.dumps([MODELO_HAIKU, VERSION_PROMPT, texto, codigos]).encode()).hexdigest()[:24]
        if llave not in self.cache:
            import anthropic
            if self._cliente is None:
                self._cliente = anthropic.Anthropic()
            lineas = []
            for c in candidatos:
                k = self.catalogo[c["clase"]]
                comunes = ", ".join(p["palabra"].lower() for p in k.get("palabras_frecuentes", [])[:8])
                lineas.append(f"- {k['clase_scian']} · {k['nombre_clase']} · {k['establecimientos_vigente']} negocios"
                              + (f" · Nombres comunes: {comunes}" if comunes else "")
                              + (f" · Posible corrección de escritura de «{c['escritura_de']}»: elígela solo si el "
                                 "texto parece un error de tecleo de esa palabra, no otra palabra real"
                                 if c.get("escritura_de") else ""))
            r = self._cliente.messages.parse(
                model=MODELO_HAIKU, max_tokens=4000,
                system=[{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": f"Texto de la persona: «{texto}»\n\nClases candidatas:\n"
                           + "\n".join(lineas)}],
                output_config={"effort": "low"},
                output_format=Eleccion,
            )
            self.llamadas_modelo += 1
            u = r.usage
            self.usos.append({"modelo": r.model, "entrada": u.input_tokens or 0, "salida": u.output_tokens or 0,
                              "cache_lectura": getattr(u, "cache_read_input_tokens", 0) or 0,
                              "cache_escritura": getattr(u, "cache_creation_input_tokens", 0) or 0})
            if r.stop_reason == "refusal" or r.parsed_output is None:
                e = Eleccion(estado="sin_resultado", clases=[], nota="No pude interpretar ese giro.")
            else:
                e = r.parsed_output
            self.cache[llave] = {"texto": texto, **e.model_dump()}
        return self.cache[llave]

    def guardar_cache(self):
        if self.ruta_cache is None:
            return
        self.ruta_cache.write_text(json.dumps(self.cache, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8")

    # --- la herramienta ------------------------------------------------------------------------

    def _clases(self, codigos):
        return [{"clase": c, "nombre": self.catalogo[c]["nombre_clase"],
                 "establecimientos": self.catalogo[c]["establecimientos_vigente"]} for c in codigos]

    def traducir(self, texto: str) -> dict:
        t = normalizar_termino(texto)
        base = {"consulta": texto, "clases": [], "candidatos": []}
        if not t:
            return {**base, "estado": "no_es_giro", "capa": "glosario", "confianza": "alta", "nota": "No hay texto."}

        hallado = self._por_glosario(t)
        candidatos = None
        if hallado and hallado[1] == "media" and hallado[0]["clases"]:
            # Un parecido solo de escritura se acepta directo si los embeddings lo respaldan. Si no, no se descarta:
            # pasa a Haiku como candidato marcado, que distingue un error de tecleo («feretería») de otra palabra
            # real («pastelería» no es «papelería»; fallo del segundo banco ciego, 15 nov 2026).
            candidatos = self.candidatos(texto)
            codigos = {c["clase"] for c in candidatos}
            if not set(hallado[0]["clases"]) & codigos:
                candidatos += [{"clase": c, "parecido": 0.0, "origen": "glosario",
                                "escritura_de": hallado[0]["termino"]}
                               for c in hallado[0]["clases"] if c not in codigos]
                hallado = None
        if hallado:
            entrada, confianza, como = hallado
            if not entrada["clases"]:
                return {**base, "estado": "no_es_giro", "capa": "glosario", "confianza": confianza,
                        "nota": entrada["nota"]}
            return {**base, "estado": "resuelto" if len(entrada["clases"]) == 1 else "grupo",
                    "clases": self._clases(entrada["clases"]), "capa": "glosario", "confianza": confianza,
                    "nota": entrada.get("nota") or f"Giro del glosario ({como})."}

        if self._es_lugar(t):
            return {**base, "estado": "no_es_giro", "capa": "lugar", "confianza": "alta",
                    "nota": "Es un lugar, no un giro. Para lugares se usa resolver_lugar."}

        candidatos = candidatos or self.candidatos(texto)
        base["candidatos"] = [{**c, "nombre": self.catalogo[c["clase"]]["nombre_clase"]} for c in candidatos]
        if not self.usar_modelo:
            return {**base, "estado": "sin_resultado", "capa": "embeddings", "confianza": "baja",
                    "nota": "Hay candidatos, pero falta el modelo que elige."}

        e = self._elegir(texto, candidatos)
        validos = {c["clase"] for c in candidatos}
        clases = [c for c in dict.fromkeys(e["clases"]) if c in validos]  # un código fuera de la lista se descarta
        estado = e["estado"]
        if estado in ("resuelto", "grupo", "ambiguo") and not clases:
            estado = "sin_resultado"
        if estado in ("sin_resultado", "no_es_giro"):
            clases = []
        if estado == "resuelto" and len(clases) > 1:
            estado = "grupo"
        return {**base, "estado": estado, "clases": self._clases(clases), "capa": "modelo", "confianza": "media",
                "nota": e["nota"]}


# --- Como herramienta del Analista -------------------------------------------------------------------------------

DEFINICION = {
    "name": "traducir_giro",
    "description": (
        "Convierte la forma común de nombrar un giro o tipo de negocio de la Ciudad de México (\"tiendita\", \"fonda\", "
        "\"donde arreglan celulares\") en clases SCIAN 2023 del DENUE. Úsala SIEMPRE antes de consultar datos por giro: "
        "nunca adivines códigos SCIAN. Devuelve estado: resuelto (una clase), grupo (varias clases que juntas forman "
        "el giro; consúltalas todas), ambiguo (pregunta a la persona cuál lectura quiere), sin_resultado (dilo tal "
        "cual, sin inventar) o no_es_giro (el texto no nombra una actividad; si es un lugar, usa resolver_lugar). "
        "Cada clase trae código (úsalo en establecimiento.clase_scian_2023), nombre y establecimientos en toda la "
        "ciudad en la edición vigente. Lee `nota` y `confianza`: con confianza media o baja, confirma el giro con la "
        "persona."),
    "input_schema": {
        "type": "object",
        "properties": {"consulta": {"type": "string",
                                    "description": "El giro tal como lo dijo la persona, sin reformular."}},
        "required": ["consulta"],
        "additionalProperties": False,
    },
    "strict": True,
}

_TRADUCTOR: TraductorGiro | None = None


def ejecutar(conn, args: dict) -> dict:
    """Ejecuta la herramienta. Carga el modelo de embeddings una sola vez por proceso (1.2 GB) y solo si hace falta.
    `_usos` lleva los tokens de Haiku de esta llamada: el ciclo del Analista los suma al costo y los quita."""
    global _TRADUCTOR
    if _TRADUCTOR is None:
        _TRADUCTOR = TraductorGiro()
    antes = len(_TRADUCTOR.usos)
    r = _TRADUCTOR.traducir(args["consulta"])
    r.pop("candidatos", None)
    r["_usos"] = _TRADUCTOR.usos[antes:]
    return r
