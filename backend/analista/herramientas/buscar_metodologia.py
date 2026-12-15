"""buscar_metodologia: notas sobre cómo se hace el DENUE y cómo leer sus cifras (E06).

Busca en `analista/metodologia/notas.md` por palabras, con un puntaje tipo BM25: determinista, sin modelo ni red.
Son pocas notas; cuando exista la página de metodología (H22), esta herramienta pasa a leer de ahí.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from analista.herramientas.traducir_giro import normalizar

RUTA_NOTAS = Path(__file__).resolve().parents[1] / "metodologia" / "notas.md"
MAX_NOTAS = 3
K1, B = 1.5, 0.75

VACIAS = set(normalizar(
    "a al algo algun alguna ante antes aqui asi cada como con contra cual cuales cuando de del desde donde dos el "
    "ella ellos en entre era es esa ese eso esta este esto estos fue ha hay la las le les lo los mas me mi muy no "
    "nos o otra otro para pero poco por porque que quien se sea segun ser si sin sobre son su sus tambien tan te "
    "tiene tienen todo todos tu un una uno unos y ya yo puede pueden hace hacen esta estan sirve dice cuanto cuantos "
    "cuanta cuantas").split())


LARGO_RAIZ = 6   # «actualiza» y «actualización» → «ACTUAL»; «ambulante» y «ambulantes» → «AMBULA»


def palabras(texto: str) -> list[str]:
    """Palabras normalizadas, sin vacías y cortadas a sus primeras letras: une plurales y derivadas sin un
    lematizador (en un texto chico, el corte casi no junta palabras que no tienen que ver)."""
    return [p[:LARGO_RAIZ] for p in re.findall(r"[A-ZÑ0-9]+", normalizar(texto))
            if p not in VACIAS and len(p) >= 3]


def leer_notas(ruta: Path = RUTA_NOTAS) -> list[dict]:
    """Cada `## Tema` es una nota; su última línea `Fuente:` va aparte."""
    notas = []
    for bloque in ruta.read_text(encoding="utf-8").split("\n## ")[1:]:
        tema, _, cuerpo = bloque.partition("\n")
        cuerpo, _, fuente = cuerpo.partition("\nFuente:")
        notas.append({"tema": tema.strip(), "texto": " ".join(cuerpo.split()), "fuente": " ".join(fuente.split())})
    return notas


class Buscador:
    def __init__(self, notas: list[dict]):
        self.notas = notas
        # el tema cuenta doble: dice de qué trata la nota
        self.docs = [Counter(palabras(n["tema"]) * 2 + palabras(n["texto"])) for n in notas]
        self.largo_medio = sum(sum(d.values()) for d in self.docs) / max(len(self.docs), 1)
        n = len(self.docs)
        self.idf = {p: math.log(1 + (n - df + 0.5) / (df + 0.5))
                    for p, df in Counter(p for d in self.docs for p in d).items()}

    def puntaje(self, consulta: list[str], doc: Counter) -> float:
        largo = sum(doc.values())
        total = 0.0
        for p in set(consulta):
            f = doc.get(p, 0)
            if f:
                total += self.idf[p] * f * (K1 + 1) / (f + K1 * (1 - B + B * largo / self.largo_medio))
        return total

    def buscar(self, consulta: str, k: int = MAX_NOTAS) -> list[tuple[float, dict]]:
        q = palabras(consulta)
        puntajes = sorted(((self.puntaje(q, d), i) for i, d in enumerate(self.docs)), key=lambda x: (-x[0], x[1]))
        return [(round(s, 3), self.notas[i]) for s, i in puntajes[:k] if s > 0]


DEFINICION = {
    "name": "buscar_metodologia",
    "description": (
        "Busca en las notas de metodología del portal: qué es el DENUE y qué no cubre, cada cuándo se publica, qué "
        "ediciones hay y cuáles se pueden comparar, qué cambió en cada edición, qué significan la fecha de alta, las "
        "altas y las bajas, cómo se relaciona con los Censos Económicos, las versiones del SCIAN, el tamaño de los "
        "negocios, los conglomerados y la calidad de la ubicación. Úsala para preguntas sobre la fuente o el método, "
        "y para la cautela de una cifra; las cifras siguen saliendo de consultar_datos. Devuelve hasta tres notas "
        "con su fuente, o sin_resultado si ninguna trata el tema: entonces no rellenes con suposiciones."),
    "input_schema": {
        "type": "object",
        "properties": {"consulta": {"type": "string",
                                    "description": "El tema a buscar, en pocas palabras (por ejemplo, «cada cuándo "
                                                   "se actualiza el DENUE»)."}},
        "required": ["consulta"],
        "additionalProperties": False,
    },
    "strict": True,
}

_BUSCADOR: Buscador | None = None


def ejecutar(conn, args: dict) -> dict:
    """`conn` no se usa: las notas están en archivo."""
    global _BUSCADOR
    if _BUSCADOR is None:
        _BUSCADOR = Buscador(leer_notas())
    hallados = _BUSCADOR.buscar(args["consulta"])
    if not hallados:
        return {"consulta": args["consulta"], "estado": "sin_resultado", "notas": []}
    return {"consulta": args["consulta"], "estado": "resuelto",
            "notas": [{**n, "puntaje": s} for s, n in hallados]}
