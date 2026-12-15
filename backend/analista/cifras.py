"""Cifras con respaldo (D6): lectura de números en un texto y la regla de que cada uno salga de una consulta, una
herramienta, la pregunta o la documentación. Sin modelo: reglas explícitas que se pueden auditar.

La usan el Analista, que revisa su respuesta antes de entregarla (E05), y el calificador del banco: así los dos
aplican exactamente la misma regla. Se mudó de `evaluacion/numeros.py` el 14 dic 2026.

Cada número leído trae su valor y su *precisión*: la unidad de la última cifra que el texto muestra. «2,987» tiene
precisión 1 (está completo); «3 mil», «casi 3 000» y «3,000» tienen precisión 1000; «2.99 mil», 10; «51.9 %», 0.1.
Un número pasa la regla de cifras sin consulta si algún valor de consulta, redondeado a esa precisión, da el número.

Formatos de México: la coma separa miles y el punto marca decimales. También se aceptan el espacio y el espacio fino
como separador de miles.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")

# Constantes de método que el Analista puede decir sin consultarlas. Cada una tiene su razón; agregar una es una
# decisión del banco, no un arreglo para que pase un caso.
CONSTANTES = {
    300, 500, 800,                                    # radios del portal (m)
    0, 5, 6, 10, 11, 30, 31, 50, 51, 100, 101, 250, 251,  # límites de los estratos de personal ocupado del DENUE
    2018, 2023,                                       # versiones del SCIAN (también caen como años)
}

# Cantidades del portal que el Analista puede decir con número o con letra («7 macrosectores» o «siete
# macrosectores»): solo el valor correcto y junto a su sustantivo, así que «8 macrosectores» o «7 papelerías» siguen
# siendo cifras. Los números con letra no se leen en general («dos ediciones», «cuatro colonias» darían huérfanos
# falsos); el límite es que un «ocho macrosectores» equivocado no se detecta. Agregar una es una decisión del banco.
HECHOS_DEL_PORTAL = {
    "macrosectores": 7,     # la lista de cve_macrosector del esquema (decidido por Ricardo, 13 dic 2026)
}

# Un código de sector seguido del nombre de su sector («46 comercio al por menor») es un código, no una cifra
# (a21 de E03, 14 dic 2026). Solo el código correcto con la primera palabra de su nombre, según la seed del sector.
_SEED_SECTOR = Path(__file__).resolve().parents[2] / "dbt" / "seeds" / "ref_scian_sector.csv"
with _SEED_SECTOR.open(encoding="utf-8") as _f:
    SECTORES = {fila["cve_sector"]: fila["nombre_sector"].split()[0].strip(",").lower() for fila in csv.DictReader(_f)}

_SEP = r"(?:,| | | )"
_NUMERO = re.compile(
    r"(?<![\w.,])"
    rf"(?P<entero>\d{{1,3}}(?:{_SEP}\d{{3}})+|\d+)"
    r"(?:\.(?P<decimales>\d+))?"
    r"(?!\d)"
    r"(?P<pct>\s*(?:%|por ciento))?"
    r"(?P<mult>\s+(?:mil(?:es)?|millones|millón|millon)\b)?",
    re.IGNORECASE,
)

# Lo que parece número pero no es una cifra: fechas, ediciones, líneas del Metro, códigos SCIAN y años.
_NO_CIFRA = [
    re.compile(r"\b\d{1,2}\s+de\s+(?:" + "|".join(MESES) + r")\b", re.IGNORECASE),
    re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b"),
    re.compile(r"\b\d{1,2}/\d{4}\b|\b\d{1,2}/\d{1,2}/\d{4}\b"),
    re.compile(r"\bl[ií]neas?\s+\d{1,2}(?:\s*(?:,|y)\s*\d{1,2})*\b", re.IGNORECASE),
    re.compile(r"\bL\d{1,2}\b"),
    re.compile(r"\b(?:SCIAN|clases?|subsector|rama|sector)\s+\d{2,6}\b", re.IGNORECASE),
    re.compile(r"\b\d{6}\b"),                                     # una clase SCIAN suelta
    re.compile(r"(?m)^\s*(?:[-*]\s*)?\d{1,2}[.)](?=\s)"),            # numeración de una lista: "1. ", "2) "
    re.compile(r"(?<=[A-Za-zÁÉÍÓÚáéíóúñÑ]-)\d+"),                  # pegado a una palabra: COVID-19, L-12
    re.compile(r"\b\d+\s+d[ií]gitos\b", re.IGNORECASE),            # la longitud de un código: 2 dígitos
    re.compile(r"\b(?:sector|subsector|rama|subrama|clase)\s*\(\d\)", re.IGNORECASE),  # subsector (3)
] + [re.compile(rf"(?<![\d.,]){valor}\s+{sustantivo}\b", re.IGNORECASE)          # 7 macrosectores
     for sustantivo, valor in HECHOS_DEL_PORTAL.items()
] + [re.compile(rf"(?<![\d.,]){codigo}\s*(?:[:·(–-]\s*)?{re.escape(palabra)}", re.IGNORECASE)  # 46 comercio
     for codigo, palabra in SECTORES.items()]


@dataclass(frozen=True)
class Numero:
    texto: str
    valor: float
    precision: float
    porcentaje: bool
    inicio: int


def normal(texto: str) -> str:
    """Minúsculas, sin acentos y con espacios simples: para buscar frases."""
    sin = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return " ".join(sin.lower().split())


def _es_anio(entero: str, decimales: str | None, pct: bool, mult: bool) -> bool:
    return not decimales and not pct and not mult and entero.isdigit() and 1990 <= int(entero) <= 2035


def leer(texto: str) -> list[Numero]:
    """Todos los números del texto que pueden ser cifras (sin fechas, ediciones, líneas, códigos ni años)."""
    tapado = [False] * len(texto)
    for patron in _NO_CIFRA:
        for m in patron.finditer(texto):
            for i in range(m.start(), m.end()):
                tapado[i] = True
    numeros = []
    for m in _NUMERO.finditer(texto):
        if tapado[m.start("entero")]:
            continue
        entero, decimales = m.group("entero"), m.group("decimales")
        pct, mult = bool(m.group("pct")), (m.group("mult") or "").strip().lower()
        if _es_anio(entero, decimales, pct, bool(mult)):
            continue
        digitos = re.sub(r"\D", "", entero)
        valor = float(digitos + ("." + decimales if decimales else ""))
        if decimales:
            precision = 10.0 ** -len(decimales)
        else:
            ceros = len(digitos) - len(digitos.rstrip("0")) if digitos.strip("0") else 0
            precision = 10.0 ** ceros
        factor = 1_000_000 if mult.startswith("mill") else 1_000 if mult.startswith("mil") else 1
        numeros.append(Numero(m.group(0), valor * factor, precision * factor, pct, m.start()))
    return numeros


def coincide(numero: Numero, valor: float) -> bool:
    """El número es `valor` redondeado a la precisión que muestra el texto. El signo no cuenta: «17,877 menos»
    dice -17877 con palabras."""
    return abs(numero.valor - abs(valor)) <= numero.precision / 2 + 1e-9


def exacto(numero: Numero, valor: float, tolerancia: float = 0.0) -> bool:
    """Para la cifra principal: el valor exacto (o dentro de la tolerancia del caso), no un redondeo."""
    return abs(numero.valor - abs(valor)) <= tolerancia + 1e-9


def valores_de(datos) -> list[float]:
    """Todos los números dentro de filas de consulta o salidas de herramientas (recursivo)."""
    salida: list[float] = []
    if isinstance(datos, bool) or datos is None:
        return salida
    if isinstance(datos, (int, float)):
        salida.append(float(datos))
        if -1 <= datos <= 1:            # una proporción de 0 a 1 puede decirse como porcentaje
            salida.append(float(datos) * 100)
    elif isinstance(datos, str):
        if re.fullmatch(r"-?\d+(?:\.\d+)?", datos.strip()):
            salida += valores_de(float(datos))
        else:   # un número dentro de un texto devuelto: "Mercado Merced Sonora Anexo 108"
            salida += [float(m) for m in re.findall(r"\d+(?:\.\d+)?", datos)]
    elif isinstance(datos, dict):
        for v in datos.values():
            salida += valores_de(v)
    elif isinstance(datos, (list, tuple)):
        for v in datos:
            salida += valores_de(v)
    return salida


# --- Respaldo de las cifras de una respuesta -------------------------------------------------------------------

# Números de la documentación de semantic que recibe el Analista en el prompt ("excluye 18 puntos con coordenadas
# fuera de la ciudad"). Son hechos documentados y auditables, no cifras inventadas (D6, aclarado el 1 dic 2026).
# Solo de 10 en adelante y exactos: la documentación trae muchos números chicos (estratos 1 a 7) que, permitidos,
# dejarían pasar casi cualquier cifra chica inventada.
def _de_la_documentacion() -> set[float]:
    from analista.prompt import ESQUEMA
    return {n.valor for n in leer(ESQUEMA) if n.valor >= 10}


_DE_LA_DOCUMENTACION = _de_la_documentacion()


def permitidos(pregunta: str, consultas, herramientas) -> list[float]:
    """Los valores de los que un número del texto puede salir: consultas, herramientas, la pregunta, la documentación
    del esquema y constantes de método. `consultas` y `herramientas` son las de la Respuesta (Consulta y Llamada)."""
    valores = []
    for c in consultas:
        valores += valores_de(c.filas)
    for h in herramientas:
        if h.herramienta != "responder":
            valores += valores_de(h.salida)
    valores += [n.valor for n in leer(pregunta)]
    valores += [float(k) for k in CONSTANTES]
    return valores


def huerfanos(numeros: list[Numero], valores: list[float]) -> list[str]:
    return [n.texto for n in numeros
            if not any(coincide(n, v) for v in valores) and n.valor not in _DE_LA_DOCUMENTACION]


def sin_respaldo(texto: str, pregunta: str, consultas, herramientas) -> list[str]:
    """Los números del texto que no salen de ninguna consulta, herramienta, de la pregunta ni de la documentación."""
    return huerfanos(leer(texto), permitidos(pregunta, consultas, herramientas))
