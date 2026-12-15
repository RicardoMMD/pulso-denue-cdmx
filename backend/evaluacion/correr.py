"""Corre el Analista sobre un banco y graba las respuestas (H11 + H19a, pasos 5 a 7). Llama a la API: cuesta dinero.

Graba `respuestas/<experimento>/<corrida>/<caso>.json` y `respuestas/<experimento>/config.json`, y al final escribe
el informe. Si una corrida se corta, al volver a correr se salta lo ya grabado.

El banco ciego se corre **una vez** por versión del Analista: sus respuestas van a `respuestas/ciego-<experimento>/` y
el comando se niega si ya existen.

Uso: `uv run --group analista python -m evaluacion.correr E00 [--corridas 3] [--casos a01,a04] [--contra E00]`
     `… --banco ciego` (una vez)
Necesita el túnel, el .env y credenciales de la API de Anthropic.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import anthropic

from analista.ciclo import Config, commit, responder
from contracts.referencias import cargar  # noqa: F401  (valida que el entorno del backend esté completo)

from .informe import DIRECTORIO_RESPUESTAS, cargar_banco, informe, markdown

_local = threading.local()


def _conexion():
    from analista.esquema import conectar
    if getattr(_local, "conn", None) is None or _local.conn.closed:
        _local.conn = conectar()
        _local.conn.autocommit = True
    return _local.conn


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("experimento")
    p.add_argument("--banco", default="ajuste", choices=("ajuste", "ciego"))
    p.add_argument("--corridas", type=int, default=1)
    p.add_argument("--casos", help="ids separados por coma (para una prueba corta)")
    p.add_argument("--contra", help="experimento base para la comparación caso por caso")
    p.add_argument("--modelo", default=Config.modelo)
    p.add_argument("--esfuerzo", default=Config.esfuerzo)
    p.add_argument("--paralelo", type=int, default=4)
    p.add_argument("--revisar-cifras", action="store_true",
                   help="revisa que cada número de la respuesta salga de una consulta antes de entregarla (E05)")
    p.add_argument("--herramientas", default=",".join(Config.herramientas),
                   help="herramientas además de responder, en orden de entrada (consultar_datos,resolver_lugar,traducir_giro,construir_escena,buscar_metodologia)")
    args = p.parse_args(argv)

    nombre = args.experimento if args.banco == "ajuste" else f"ciego-{args.experimento}"
    base = DIRECTORIO_RESPUESTAS / nombre
    if args.banco == "ciego" and base.exists():
        print(f"El ciego de {args.experimento} ya se corrió ({base}). Se corre una vez por versión.", file=sys.stderr)
        return 1
    config = Config(experimento=args.experimento, modelo=args.modelo, esfuerzo=args.esfuerzo,
                    herramientas=tuple(args.herramientas.split(",")), revisar_cifras=args.revisar_cifras)
    casos = cargar_banco(args.banco)
    if args.casos:
        ids = set(args.casos.split(","))
        casos = [c for c in casos if c.id in ids]
    base.mkdir(parents=True, exist_ok=True)
    guardada = base / "config.json"
    actual = {**config.a_dict(), "commit": commit(), "banco": args.banco}
    if guardada.exists():
        previa = json.loads(guardada.read_text(encoding="utf-8"))
        cambios = {k for k in ("modelo", "esfuerzo", "prompt", "max_llamadas", "max_reintentos_sql", "herramientas") if previa.get(k) != actual.get(k)}
        # campos nuevos: un experimento viejo que no los tiene usaba el valor por omisión
        cambios |= {k for k, omision in (("revisar_cifras", False), ("max_revisiones_cifras", 1))
                    if previa.get(k, omision) != actual.get(k)}
        if cambios:
            print(f"{nombre} ya existe con otra configuración ({', '.join(sorted(cambios))}); usa otro nombre.",
                  file=sys.stderr)
            return 1
    else:
        guardada.write_text(json.dumps(actual, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    client = anthropic.Anthropic()
    existentes = sorted(int(d.name) for d in base.iterdir() if d.is_dir() and d.name.isdigit())
    # Se completan las corridas a medias y se agregan las que falten hasta llegar a --corridas.
    corridas = sorted(set(existentes) | set(range(1, args.corridas + 1)))
    pendientes = [(n, c) for n in corridas for c in casos if not (base / str(n) / f"{c.id}.json").exists()]
    print(f"{nombre}: {len(pendientes)} respuestas por correr ({len(corridas)} corridas × {len(casos)} casos)")

    def una(n, caso):
        r = responder(caso.pregunta, _conexion(), client, config)
        d = base / str(n)
        d.mkdir(exist_ok=True)
        (d / f"{caso.id}.json").write_text(r.model_dump_json(indent=1), encoding="utf-8")
        return n, caso.id, r

    fallidas = 0
    with ThreadPoolExecutor(max_workers=args.paralelo) as pool:
        futuros = [pool.submit(una, n, c) for n, c in pendientes]
        for f in as_completed(futuros):
            try:
                n, cid, r = f.result()
                print(f"  {n}/{cid}  {r.clase:<19} US${r.costo.dolares or 0:.4f}  {r.costo.segundos:>5.1f} s"
                      + (f"  límite: {r.limite_alcanzado}" if r.limite_alcanzado else ""))
            except anthropic.APIStatusError as e:
                fallidas += 1
                print(f"  error de la API ({e.status_code}): {e.message}", file=sys.stderr)
            except anthropic.APIConnectionError as e:
                fallidas += 1
                print(f"  error de conexión: {e}", file=sys.stderr)
    if fallidas:
        print(f"{fallidas} respuestas fallaron; vuelve a correr el mismo comando para completarlas.", file=sys.stderr)

    if args.casos:      # una prueba corta no lleva informe del banco completo
        return 1 if fallidas else 0
    inf = informe(nombre, args.banco, args.contra)
    (base / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(markdown(inf))
    return 1 if fallidas else 0


if __name__ == "__main__":
    raise SystemExit(main())
