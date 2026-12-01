"""Herramienta *consultar datos*: un SELECT sobre `semantic`, revisado con sqlglot y ejecutado con el rol del Analista.

Dos barreras independientes: sqlglot rechaza antes de ejecutar lo que no sea un solo SELECT sobre tablas documentadas
de semantic, y el rol `pulso_analista` (solo lectura, 8 s por consulta) rechaza lo que se le escape a sqlglot.
"""
from __future__ import annotations

import datetime as dt
import decimal
import time
from functools import lru_cache
from pathlib import Path

import sqlglot
import yaml
from sqlglot import exp

from analista.respuesta import Consulta

SEMANTIC_YML = Path(__file__).resolve().parents[3] / "dbt" / "models" / "semantic" / "_semantic.yml"
MAX_FILAS = 200

_ESCRITURA = tuple(getattr(exp, n) for n in (
    "Insert", "Update", "Delete", "Merge", "Create", "Drop", "Alter", "TruncateTable", "Command", "Grant", "Copy")
    if hasattr(exp, n))
# Funciones que no tienen nada que hacer en una consulta del Analista (el rol también las bloquea o las limita).
_FUNCIONES_PROHIBIDAS = {"pg_sleep", "pg_read_file", "pg_read_binary_file", "pg_ls_dir", "dblink", "lo_import",
                         "lo_export", "set_config", "pg_terminate_backend", "pg_cancel_backend"}

DEFINICION = {
    "name": "consultar_datos",
    "description": (
        "Ejecuta una consulta SQL de solo lectura (PostgreSQL) sobre el esquema semantic y devuelve columnas y filas "
        "(hasta 200). Una sola sentencia SELECT (se permiten WITH); solo tablas semantic.<tabla> del esquema. "
        "Las cuentas (sumas, restas, porcentajes, cocientes) se hacen aquí, en el SQL. Tiempo máximo: 8 s."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {"type": "string", "description": "La consulta SELECT."},
        },
        "required": ["sql"],
        "additionalProperties": False,
    },
    "strict": True,
}


@lru_cache(maxsize=1)
def tablas_semantic() -> frozenset[str]:
    return frozenset(m["name"] for m in yaml.safe_load(SEMANTIC_YML.read_text(encoding="utf-8"))["models"])


def revisar(sql: str) -> str | None:
    """None si la consulta se puede ejecutar; si no, el motivo en español (vuelve al modelo como error)."""
    try:
        sentencias = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.ParseError as e:
        return f"no se pudo analizar el SQL: {str(e).splitlines()[0]}"
    if len(sentencias) != 1:
        return f"debe ser una sola consulta y hay {len(sentencias)}"
    arbol = sentencias[0]
    if not isinstance(arbol, exp.Query):
        return f"solo se permiten consultas SELECT (esto es {type(arbol).__name__})"
    if arbol.find(*_ESCRITURA):
        return "la consulta intenta escribir o cambiar la base"
    if arbol.find(exp.Placeholder):
        return "no uses parámetros (:x, %s); escribe los valores en el SQL"
    ctes = {c.alias_or_name for c in arbol.find_all(exp.CTE)}
    for t in arbol.find_all(exp.Table):
        if not t.db and t.name in ctes:
            continue
        if t.db != "semantic":
            return f"la tabla {t.sql()} no es de semantic; escribe semantic.<tabla>"
        if t.name not in tablas_semantic():
            return f"semantic.{t.name} no existe en el esquema"
    for f in arbol.find_all(exp.Anonymous, exp.Func):
        nombre = (f.name if isinstance(f, exp.Anonymous) else f.sql_name()).lower()
        if nombre in _FUNCIONES_PROHIBIDAS:
            return f"la función {nombre} no está permitida"
    return None


def a_json(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, (bytes, memoryview)):
        return "<binario>"
    return v


def ejecutar(conn, sql: str) -> Consulta:
    """Revisa y ejecuta. Nunca lanza: el error queda en la Consulta para devolvérselo al modelo."""
    inicio = time.monotonic()
    motivo = revisar(sql)
    if motivo:
        return Consulta(sql=sql, error=motivo)
    try:
        cur = conn.execute(sql)
        columnas = [c.name for c in cur.description] if cur.description else []
        filas = cur.fetchmany(MAX_FILAS + 1) if cur.description else []
    except Exception as e:  # psycopg: error de SQL, tiempo agotado o permiso negado
        return Consulta(sql=sql, error=" ".join(str(e).split())[:500], ms=int((time.monotonic() - inicio) * 1000))
    truncada = len(filas) > MAX_FILAS
    return Consulta(sql=sql, columnas=columnas, filas=[[a_json(v) for v in f] for f in filas[:MAX_FILAS]],
                    truncada=truncada, ms=int((time.monotonic() - inicio) * 1000))


def para_el_modelo(c: Consulta) -> str:
    """Lo que ve el modelo como resultado de la herramienta."""
    import json
    if c.error:
        return f"Error: {c.error}"
    salida = {"columnas": c.columnas, "filas": c.filas}
    if c.truncada:
        salida["aviso"] = f"resultado truncado a {MAX_FILAS} filas"
    return json.dumps(salida, ensure_ascii=False)
