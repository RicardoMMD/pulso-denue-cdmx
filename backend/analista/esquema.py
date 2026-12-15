"""Esquema de `semantic` para el prompt del Analista, generado desde la base (solo lectura) y versionado.

Lee tablas, columnas, tipos y comentarios (dbt los escribe desde `_semantic.yml` con persist_docs) y la edición
vigente, y escribe `analista/esquema_semantic.md`. Se versiona para que el prompt sea idéntico entre corridas (la
caché de prompt es un prefijo exacto) y para que un cambio en semantic se vea en el diff.

Uso: `uv run --group analista python -m analista.esquema` (con túnel y .env).
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

RAIZ_REPO = Path(__file__).resolve().parents[2]
SEMANTIC_YML = RAIZ_REPO / "dbt" / "models" / "semantic" / "_semantic.yml"
SALIDA = Path(__file__).resolve().parent / "esquema_semantic.md"


def reglas_de_uso() -> str:
    """El encabezado de _semantic.yml: reglas para quien consulta."""
    lineas = []
    for linea in SEMANTIC_YML.read_text(encoding="utf-8").splitlines():
        if linea.startswith("models:"):
            break
        if linea.startswith("#"):
            lineas.append(linea.lstrip("# ").rstrip())
    return "\n".join(l for l in lineas if l)


def tablas_documentadas() -> list[str]:
    return [m["name"] for m in yaml.safe_load(SEMANTIC_YML.read_text(encoding="utf-8"))["models"]]


def conectar():
    import psycopg
    conn = psycopg.connect(
        host=os.environ["PGHOST"], port=os.environ["PGPORT"], dbname=os.environ["PGDATABASE"],
        user=os.environ["PULSO_ANALISTA_USER"], password=os.environ["PULSO_ANALISTA_PASSWORD"])
    conn.read_only = True
    return conn


def generar(conn) -> str:
    vigente = conn.execute(
        "select edicion, fecha_corte, version_scian from semantic.edicion where es_vigente").fetchone()
    ediciones = [r[0] for r in conn.execute("select edicion from semantic.edicion order by edicion")]
    partes = [
        "# Esquema de semantic",
        "",
        f"Edición vigente: {vigente[0]} (fecha de corte {vigente[1].isoformat()}, {vigente[2]}). "
        f"Ediciones disponibles: {', '.join(ediciones)}.",
        "",
        "## Reglas de uso",
        reglas_de_uso(),
    ]
    for tabla in tablas_documentadas():
        desc = conn.execute(
            "select obj_description(c.oid, 'pg_class') from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'semantic' and c.relname = %s", (tabla,)).fetchone()
        cols = conn.execute(
            "select a.attname, format_type(a.atttypid, a.atttypmod), col_description(a.attrelid, a.attnum) "
            "from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'semantic' and c.relname = %s and a.attnum > 0 and not a.attisdropped "
            "order by a.attnum", (tabla,)).fetchall()
        if not cols:
            continue
        partes += ["", f"## semantic.{tabla}", " ".join((desc[0] or "").split()) if desc else ""]
        for nombre, tipo, comentario in cols:
            partes.append(f"- {nombre} ({tipo})" + (f": {' '.join(comentario.split())}" if comentario else ""))
    return "\n".join(partes).rstrip() + "\n"


def main() -> int:
    with conectar() as conn:
        SALIDA.write_text(generar(conn), encoding="utf-8")
    print(f"escrito {SALIDA} ({len(SALIDA.read_text(encoding='utf-8'))} caracteres)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
