"""Cifras esperadas del banco del Analista (H11): corre cada `referencia` y guarda su resultado por edición.

Se conecta con el rol del Analista (`pulso_analista`: solo lectura, 8 s por consulta), así que una referencia que
el Analista no podría correr tampoco entra al banco. Escribe `esperado/<edicion>.json`; con `--comprobar` no
escribe nada y falla si el resultado de hoy difiere del guardado (lo corre `make verify`).

Uso: `uv run --group base python -m evaluacion.exportar_esperado [--comprobar] [--mostrar] EDICION`
Necesita el túnel y las variables del .env (PGHOST, PGPORT, PGDATABASE, PULSO_ANALISTA_USER/PASSWORD).
"""
from __future__ import annotations

import argparse
import datetime as dt
import decimal
import json
import os
import re
import sys
from pathlib import Path

import yaml

from .caso import Caso
from .validar_banco import DIRECTORIO_BANCO, DIRECTORIO_ESPERADO
MAX_FILAS = 200  # el mismo tope de un listado del Analista


def a_psycopg(sql: str) -> str:
    """`:edicion` -> `%(edicion)s`, sin tocar los `::tipo` ni los `%` de un LIKE."""
    sql = sql.replace("%", "%%")
    return re.sub(r"(?<![:\w]):edicion\b", "%(edicion)s", sql)


def a_json(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    return v


def conectar():
    import psycopg
    conn = psycopg.connect(
        host=os.environ["PGHOST"], port=os.environ["PGPORT"], dbname=os.environ["PGDATABASE"],
        user=os.environ["PULSO_ANALISTA_USER"], password=os.environ["PULSO_ANALISTA_PASSWORD"])
    conn.read_only = True
    conn.autocommit = True
    return conn


def casos_del_banco(rutas: list[Path] | None = None) -> list[Caso]:
    casos = []
    for ruta in rutas or sorted(DIRECTORIO_BANCO.glob("*.yml")):
        casos += [Caso.model_validate(d) for d in yaml.safe_load(ruta.read_text(encoding="utf-8"))]
    return casos


def correr(conn, caso: Caso, edicion: str) -> dict:
    ed = edicion if caso.edicion == "vigente" else caso.edicion
    cur = conn.execute(a_psycopg(caso.referencia), {"edicion": ed})
    columnas = [c.name for c in cur.description]
    filas = cur.fetchmany(MAX_FILAS + 1)
    if len(filas) > MAX_FILAS:
        raise SystemExit(f"{caso.id}: la referencia devuelve más de {MAX_FILAS} filas")
    return {"edicion": ed, "columnas": columnas, "filas": [[a_json(v) for v in f] for f in filas]}


def exportar(conn, edicion: str, casos: list[Caso]) -> dict:
    fila = conn.execute("select fecha_corte from semantic.edicion where edicion = %s", (edicion,)).fetchone()
    if fila is None:
        raise SystemExit(f"La edición {edicion} no existe en semantic.edicion.")
    return {
        "edicion": edicion,
        "fecha_corte": a_json(fila[0]),
        "casos": {c.id: correr(conn, c, edicion) for c in casos if c.referencia},
    }


def serializar(esperado: dict) -> str:
    """Un caso por línea, para que el diff de una edición nueva se lea caso por caso."""
    def j(v):
        return json.dumps(v, ensure_ascii=False)
    casos = ",\n".join(f"  {j(k)}: {j(v)}" for k, v in esperado["casos"].items())
    return (f'{{\n "edicion": {j(esperado["edicion"])},\n "fecha_corte": {j(esperado["fecha_corte"])},\n'
            f' "casos": {{\n{casos}\n }}\n}}\n')


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("edicion")
    p.add_argument("--comprobar", action="store_true", help="no escribe; falla si difiere del guardado")
    p.add_argument("--mostrar", action="store_true", help="imprime el resultado de cada caso para revisarlo")
    args = p.parse_args(argv)
    ruta = DIRECTORIO_ESPERADO / f"{args.edicion}.json"

    with conectar() as conn:
        nuevo = exportar(conn, args.edicion, casos_del_banco())

    if args.mostrar:
        for cid, r in nuevo["casos"].items():
            print(f"{cid}  {r['columnas']}")
            for f in r["filas"][:10]:
                print(f"      {f}")
            if len(r["filas"]) > 10:
                print(f"      … {len(r['filas'])} filas")

    if args.comprobar:
        if not ruta.exists():
            print(f"esperado: falta {ruta.name}; genéralo con `make esperado EDICION={args.edicion}`", file=sys.stderr)
            return 1
        guardado = json.loads(ruta.read_text(encoding="utf-8"))
        distintos = sorted(set(guardado["casos"]) ^ set(nuevo["casos"]) |
                           {k for k in guardado["casos"].keys() & nuevo["casos"].keys()
                            if guardado["casos"][k] != nuevo["casos"][k]})
        if distintos or guardado["fecha_corte"] != nuevo["fecha_corte"]:
            print(f"esperado: {ruta.name} no coincide con la base en {distintos or ['fecha_corte']}; "
                  f"revisa la diferencia y regenera con `make esperado EDICION={args.edicion}`", file=sys.stderr)
            return 1
        print(f"esperado: OK ({len(nuevo['casos'])} referencias coinciden con {ruta.name})")
        return 0

    DIRECTORIO_ESPERADO.mkdir(exist_ok=True)
    ruta.write_text(serializar(nuevo), encoding="utf-8")
    print(f"escrito {ruta} ({len(nuevo['casos'])} referencias)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
