"""construir_escena: el Analista propone el estado de escena que acompaña su respuesta y el backend lo valida (E04).

El modelo escribe el estado completo con el esquema del contrato (`contracts/escena.v1.json`, H09) como entrada de la
herramienta. Se valida con `contracts.validar` en los tres niveles (estructura, referencias y coherencia), con las
referencias de la edición del estado. Si no valida, los errores vuelven al modelo para que lo corrija. El ciclo
guarda en la respuesta el último estado válido. Sin base ni red: las referencias están en archivo.
"""
from __future__ import annotations

import json
from pathlib import Path

from contracts.referencias import DIRECTORIO as DIR_REFERENCIAS, cargar
from contracts.validar import Contexto, validar

ESQUEMA = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "escena.v1.json").read_text(encoding="utf-8"))
_ENTRADA = {k: v for k, v in ESQUEMA.items() if k not in ("$schema", "title")}

DEFINICION = {
    "name": "construir_escena",
    "description": (
        "Propone el estado de escena del portal que acompaña tu respuesta: qué territorio se ve, qué escena, qué "
        "giros se resaltan y la narrativa del panel. Llámala una vez antes de responder cuando des cifras de un "
        "territorio; no hace falta en aclaraciones, rechazos, preguntas fuera de cobertura ni explicaciones sin "
        "cifras. Devuelve `valido` y, si no lo es, `errores` con la ruta y el motivo: corrígelos y vuelve a llamarla.\n"
        "Cómo llenarlo:\n"
        "- contrato: 1. edicion: la edición de tus cifras (AAAA-MM).\n"
        "- territorio.tipo y territorio.clave, con las claves de semantic que te dio resolver_lugar: ciudad = \"09\"; "
        "alcaldia = cve_municipio de tres dígitos (\"007\"); colonia = cve_col (\"015-024\"); estacion_metro = "
        "estacion_norm en mayúsculas y sin acentos (\"PINO SUAREZ\"); linea_metro = número de línea (\"1\", \"12\", "
        "\"A\"); conglomerado = clave_conglomerado.\n"
        "- escena.tipo: ciudad_de_luz para conteos de un territorio (la de siempre); corredores_metro para "
        "estaciones o líneas del Metro (modo linea o ranking; radio_m 300, 500 u 800 si la pregunta da una "
        "distancia); ciudades_dentro para mercados, plazas y otros conglomerados. En modo ranking el territorio "
        "es lo que se ordena, no el ganador: para «¿qué estación tiene más…?» es la ciudad (o la línea, si la "
        "pregunta la nombra).\n"
        "- seleccion.scian: las clases que te dio traducir_giro, si la pregunta es de un giro. "
        "seleccion.presencia_digital: true si la pregunta es de negocios con sitio web o correo.\n"
        "- narrativa: titulo, texto y nota_cautela, sin dígitos. Las cifras no se escriben: van en huecos como "
        "{principal} o {territorio}, que el portal llena desde la base. principal.medida dice qué cifra es "
        "(por ejemplo, establecimientos); cada escena admite unas medidas y, si eliges una que no, el error dice "
        "cuáles sí."),
    "input_schema": _ENTRADA,
}


def ejecutar(conn, estado: dict) -> dict:
    """Valida el estado. `conn` no se usa: las referencias están en archivo."""
    edicion = estado.get("edicion")
    disponibles = sorted(p.stem for p in DIR_REFERENCIAS.glob("*.json"))
    if edicion not in disponibles:
        return {"valido": False, "errores": [{"ruta": "/edicion", "codigo": "edicion_no_disponible",
                                              "mensaje": f"edición {edicion!r}: hay referencias de {disponibles}"}]}
    errores = validar(estado, cargar(edicion), Contexto(origen="analista"))
    if errores:
        return {"valido": False, "errores": [{"ruta": e.ruta or "/", "codigo": e.codigo, "mensaje": e.mensaje}
                                             for e in errores[:8]]}
    return {"valido": True}


def ultimo_estado_valido(llamadas) -> dict | None:
    """El estado de la última llamada a construir_escena que validó; es el que va en la respuesta."""
    for l in reversed(llamadas):
        if l.herramienta == "construir_escena" and isinstance(l.salida, dict) and l.salida.get("valido"):
            return l.entrada
    return None
