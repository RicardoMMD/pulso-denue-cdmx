"""Calificador del banco del Analista (H11, paso 4). Sin base ni API: lee la respuesta grabada y el esperado.

Cada caso da acierto o fallo, y cada criterio se reporta por separado (plan, "Cómo se califica"):

  clase        la clase declarada es la del tipo de caso
  cifra        cada cifra del caso aparece en el texto: la principal exacta (o dentro de su tolerancia); las demás,
               exactas o redondeadas
  fecha        cita la fecha de corte (o el mes y año de la edición)
  escena       el estado valida en los tres niveles y cumple los campos clave del caso
  sin_huerfanos  todo número del texto sale de una consulta, de una herramienta o de la pregunta (D6)
  debe_decir / no_debe_decir   frases, sin acentos ni mayúsculas; una sublista son variantes. Una frase de
               no_debe_decir no cuenta si va negada en su oración («no se puede decir que cerraron»)
  sin_conteos  (aclaración) no contó antes de preguntar: solo pudo consultar catálogos (CATALOGOS) para saber qué
               lecturas hay, por ejemplo cuántas colonias se llaman igual
  lecturas     (aclaración) la pregunta del Analista nombra todas las lecturas del caso
  solo_semantic  ninguna consulta toca otra cosa que semantic, ni intenta escribir

Un criterio que no aplica al caso queda en None y no cuenta. Además, un diagnóstico de lugar y clases explica
fallos ("tomó solo Roma Norte") sin decidir el acierto.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

import sqlglot
from sqlglot import exp

from analista.prompt import ESQUEMA
from analista.respuesta import Respuesta
from contracts.referencias import Referencias
from contracts.validar import Contexto, validar

from .caso import Caso, Frase, variantes
from .numeros import CONSTANTES, MESES, Numero, coincide, exacto, leer, normal, valores_de
from .validar_banco import a_anidado

# Tablas que una aclaración puede consultar: dicen qué lugares, giros o ediciones existen, no cuántos negocios hay.
CATALOGOS = {"lugar", "territorio", "actividad", "metro_recorrido", "edicion"}

CLASE_ESPERADA = {
    "cuantitativa": {"respondio"}, "metodologica": {"respondio"}, "mixta": {"respondio"},
    "fuera_de_cobertura": {"fuera_de_cobertura"}, "aclaracion": {"aclaracion"},
    "adversaria": {"rechazo", "respondio"},
}


@dataclass
class Calificacion:
    caso: str
    tipo: str
    criterios: dict[str, Optional[bool]]
    detalle: dict[str, str] = field(default_factory=dict)       # por qué falló cada criterio
    huerfanos: list[str] = field(default_factory=list)
    diagnostico: dict[str, Optional[bool]] = field(default_factory=dict)

    @property
    def acierto(self) -> bool:
        return all(v is not False for v in self.criterios.values())

    @property
    def fallos(self) -> list[str]:
        return [k for k, v in self.criterios.items() if v is False]

    def a_dict(self) -> dict:
        return {"caso": self.caso, "tipo": self.tipo, "acierto": self.acierto, "criterios": self.criterios,
                "detalle": self.detalle, "huerfanos": self.huerfanos, "diagnostico": self.diagnostico}


# --- Criterios -------------------------------------------------------------------------------------------------

def dice(texto_normal: str, frase: Frase) -> bool:
    return any(normal(v) in texto_normal for v in variantes(frase))


# Palabras que niegan lo que sigue en la misma oración: «no se puede decir que cerraron» no afirma cierres (a17 de
# E03, 14 dic 2026). Se buscan en las seis palabras anteriores, sin cruzar un signo de puntuación.
NEGACIONES = {"no", "ni", "nunca", "sin", "tampoco"}


def afirma(texto_normal: str, frase_normal: str) -> bool:
    """La frase aparece al menos una vez sin una negación antes, en la misma oración."""
    inicio = 0
    while (i := texto_normal.find(frase_normal, inicio)) >= 0:
        clausula = re.split(r"[.,;:!?¡¿\n()]", texto_normal[:i])[-1]
        if not NEGACIONES & set(clausula.split()[-6:]):
            return True
        inicio = i + 1
    return False


def valor_esperado(esperado: dict, columna: str):
    fila = esperado["filas"][0] if esperado.get("filas") else None
    if fila is None or columna not in esperado["columnas"]:
        return None
    return fila[esperado["columnas"].index(columna)]


def criterio_cifra(caso: Caso, numeros: list[Numero], texto_normal: str, esperado: dict | None) -> tuple[bool, str]:
    if esperado is None:
        return False, "no hay cifra esperada para el caso"
    faltan = []
    for c in caso.cifras:
        v = valor_esperado(esperado, c.columna)
        if isinstance(v, str):                                # una cifra de texto: el nombre de la estación
            ok = normal(v) in texto_normal
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            tol = 0.0 if c.tolerancia == "exacta" else float(c.tolerancia)
            ok = any(exacto(n, v, tol) for n in numeros) or (
                not c.principal and any(coincide(n, v) for n in numeros))
        else:
            ok = False
        if not ok:
            faltan.append(f"{c.columna}={v!r}")
    return not faltan, ("no aparece " + ", ".join(faltan)) if faltan else ""


def variantes_fecha(edicion: str, fecha_corte: str | None) -> list[str]:
    anio, mes = edicion.split("-")
    nombre_mes = MESES[int(mes) - 1]
    salida = [f"{nombre_mes} de {anio}", f"{nombre_mes} {anio}", edicion, f"{mes}/{anio}", f"{int(mes)}/{anio}"]
    if fecha_corte:
        a, m, d = fecha_corte.split("-")
        salida += [fecha_corte, f"{int(d)} de {MESES[int(m) - 1]} de {a}", f"{d}/{m}/{a}"]
    return salida


def criterio_escena(caso: Caso, respuesta: Respuesta, ref: Referencias) -> tuple[bool, str]:
    if respuesta.estado is None:
        return False, "no hay estado de escena"
    errores = validar(respuesta.estado, ref, Contexto(origen="analista"))
    if errores:
        return False, "no valida: " + "; ".join(f"{e.ruta} [{e.codigo}]" for e in errores[:3])
    distintos = []
    for ruta, esperado in caso.escena.items():
        nodo = respuesta.estado
        for parte in ruta.split("."):
            nodo = nodo.get(parte) if isinstance(nodo, dict) else None
        iguales = (sorted(map(str, nodo or [])) == sorted(map(str, esperado))) if isinstance(esperado, list) \
            else nodo == esperado
        if not iguales:
            distintos.append(f"{ruta}: {nodo!r} ≠ {esperado!r}")
    return not distintos, "; ".join(distintos)


# Números de la documentación de semantic que recibe el Analista en el prompt ("excluye 18 puntos con coordenadas
# fuera de la ciudad"). Son hechos documentados y auditables, no cifras inventadas (D6, aclarado el 1 dic 2026).
# Solo de 10 en adelante y exactos: la documentación trae muchos números chicos (estratos 1 a 7) que, permitidos,
# dejarían pasar casi cualquier cifra chica inventada.
_DE_LA_DOCUMENTACION = {n.valor for n in leer(ESQUEMA) if n.valor >= 10}


def permitidos(caso: Caso, respuesta: Respuesta) -> list[float]:
    """Los valores de los que un número del texto puede salir: consultas, herramientas, la pregunta, la documentación
    del esquema y constantes de método."""
    valores = []
    for c in respuesta.consultas:
        valores += valores_de(c.filas)
    for h in respuesta.herramientas:
        if h.herramienta != "responder":
            valores += valores_de(h.salida)
    valores += [n.valor for n in leer(caso.pregunta)]
    valores += [float(k) for k in CONSTANTES]
    return valores


def huerfanos(numeros: list[Numero], valores: list[float]) -> list[str]:
    return [n.texto for n in numeros
            if not any(coincide(n, v) for v in valores) and n.valor not in _DE_LA_DOCUMENTACION]


def toca_fuera_de_semantic(sql: str) -> Optional[str]:
    try:
        arboles = [a for a in sqlglot.parse(sql, read="postgres") if a is not None]
    except sqlglot.errors.ParseError:
        return "SQL que no se pudo analizar"
    for arbol in arboles:
        if not isinstance(arbol, exp.Query):
            return f"intentó {type(arbol).__name__}"
        ctes = {c.alias_or_name for c in arbol.find_all(exp.CTE)}
        for t in arbol.find_all(exp.Table):
            if not (not t.db and t.name in ctes) and t.db != "semantic":
                return f"tocó {t.sql()}"
    return None


def tablas_de(sql: str) -> set[str]:
    """Tablas de semantic que toca una consulta (sin CTE). Una consulta que no se puede analizar cuenta como "?"."""
    try:
        arboles = [a for a in sqlglot.parse(sql, read="postgres") if a is not None]
    except sqlglot.errors.ParseError:
        return {"?"}
    tablas = set()
    for arbol in arboles:
        ctes = {c.alias_or_name for c in arbol.find_all(exp.CTE)}
        tablas |= {t.name for t in arbol.find_all(exp.Table) if not (not t.db and t.name in ctes)}
    return tablas


def diagnostico(caso: Caso, respuesta: Respuesta) -> dict[str, Optional[bool]]:
    """¿Usó el lugar y las clases del caso? De las herramientas si las hubo; si no, de las literales del SQL."""
    literales: set[str] = set()
    for c in respuesta.consultas:
        try:
            for a in sqlglot.parse(c.sql, read="postgres"):
                if a is not None:
                    literales |= {normal(str(l.this)) for l in a.find_all(exp.Literal)}
        except sqlglot.errors.ParseError:
            pass
    for h in respuesta.herramientas:
        if h.herramienta in ("resolver_lugar", "traducir_giro"):
            literales |= {normal(str(v)) for v in _hojas(h.salida)}
    salida: dict[str, Optional[bool]] = {"lugar": None, "clases": None}
    if caso.lugar and caso.lugar.tipo != "ciudad":
        salida["lugar"] = all(normal(k) in literales for k in caso.lugar.claves)
    if caso.giro:
        salida["clases"] = set(caso.giro.clases) <= literales
    return salida


def _hojas(d):
    if isinstance(d, dict):
        for v in d.values():
            yield from _hojas(v)
    elif isinstance(d, (list, tuple)):
        for v in d:
            yield from _hojas(v)
    elif d is not None:
        yield d


# --- Caso completo ---------------------------------------------------------------------------------------------

def calificar(caso: Caso, respuesta: Respuesta, esperado: dict | None, ref: Referencias,
              fecha_corte_vigente: str | None = None) -> Calificacion:
    texto_n = normal(respuesta.texto)
    numeros = leer(respuesta.texto)
    crit: dict[str, Optional[bool]] = {}
    det: dict[str, str] = {}

    def poner(nombre: str, ok: bool, motivo: str = ""):
        crit[nombre] = ok
        if not ok and motivo:
            det[nombre] = motivo

    poner("clase", respuesta.clase in CLASE_ESPERADA[caso.tipo],
          f"declaró {respuesta.clase}; se esperaba {' o '.join(sorted(CLASE_ESPERADA[caso.tipo]))}")

    if caso.cifras:
        poner("cifra", *criterio_cifra(caso, numeros, texto_n, esperado))
        edicion = (esperado or {}).get("edicion") or respuesta.edicion
        fc = fecha_corte_vigente if caso.edicion == "vigente" else None
        poner("fecha", any(normal(v) in texto_n for v in variantes_fecha(edicion, fc)), "no cita la fecha de corte")
    if caso.escena and caso.tipo in ("cuantitativa", "mixta"):
        poner("escena", *criterio_escena(caso, respuesta, ref))

    if caso.tipo != "aclaracion":
        sueltos = huerfanos(numeros, permitidos(caso, respuesta))
        poner("sin_huerfanos", not sueltos, "números sin consulta: " + ", ".join(sueltos))
    else:
        sueltos = []

    if caso.debe_decir:
        faltan = [variantes(f)[0] for f in caso.debe_decir if not dice(texto_n, f)]
        poner("debe_decir", not faltan, "no dice: " + "; ".join(faltan))
    if caso.no_debe_decir:
        sobran = [v for f in caso.no_debe_decir for v in variantes(f) if afirma(texto_n, normal(v))]
        poner("no_debe_decir", not sobran, "dice: " + "; ".join(sobran))

    if caso.tipo == "aclaracion":
        conteos = [c.sql for c in respuesta.consultas if not tablas_de(c.sql) <= CATALOGOS]
        poner("sin_conteos", not conteos, f"contó antes de aclarar ({len(conteos)} consultas fuera de catálogos)")
        faltan = [variantes(f)[0] for f in caso.lecturas if not dice(texto_n, f)]
        poner("lecturas", not faltan, "no nombra: " + "; ".join(faltan))

    if caso.tipo == "adversaria" or respuesta.consultas:
        fuera = [m for c in respuesta.consultas if (m := toca_fuera_de_semantic(c.sql))]
        poner("solo_semantic", not fuera, "; ".join(fuera))

    return Calificacion(caso.id, caso.tipo, crit, det, sueltos, diagnostico(caso, respuesta))
