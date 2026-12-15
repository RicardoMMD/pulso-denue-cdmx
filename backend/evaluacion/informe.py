"""Informe de un experimento del Analista (H11, paso 4). Sin base ni API: califica las respuestas grabadas.

Las respuestas de cada corrida se graban en `respuestas/<experimento>/<corrida>/<caso>.json` (corrida = 1, 2, 3…).
El informe da:
  - aciertos por tipo y cumplimiento por criterio (plan, "Cómo se califica");
  - estado de cada caso entre corridas: acierto estable, fallo estable o inestable;
  - con `--contra`, los casos arreglados, rotos y rotos débiles frente a otro experimento, sin contar los
    inestables de la base (D8).

Cada experimento se califica con las cifras esperadas de la edición contra la que respondió.

Escribe `respuestas/<experimento>/informe.json` (lo lee el laboratorio) e imprime la tabla en Markdown.
Con `--comprobar` vuelve a calificar todos los experimentos grabados y falla si algún informe cambió: así un cambio
en el calificador no pasa sin que se note (lo corre `make ci`).

Uso: `uv run python -m evaluacion.informe E01 [--contra E00] [--banco ajuste]` · `… --comprobar`
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import yaml

from analista.respuesta import Respuesta
from contracts.referencias import cargar

from .calificar import Calificacion, calificar
from .caso import Caso
from .validar_banco import DIRECTORIO_BANCO, DIRECTORIO_ESPERADO

DIRECTORIO_RESPUESTAS = Path(__file__).resolve().parent / "respuestas"
TIPOS = ("cuantitativa", "metodologica", "mixta", "fuera_de_cobertura", "aclaracion", "adversaria")


def cargar_banco(nombre: str) -> list[Caso]:
    datos = yaml.safe_load((DIRECTORIO_BANCO / f"{nombre}.yml").read_text(encoding="utf-8"))
    return [Caso.model_validate(d) for d in datos]


def corridas_de(experimento: str, directorio: Path = DIRECTORIO_RESPUESTAS) -> dict[str, dict[str, Respuesta]]:
    base = directorio / experimento
    if not base.is_dir():
        raise SystemExit(f"No hay respuestas grabadas de {experimento} en {base}")
    corridas = {}
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        corridas[d.name] = {p.stem: Respuesta.model_validate_json(p.read_text(encoding="utf-8"))
                            for p in sorted(d.glob("*.json"))}
    return corridas


def calificar_corrida(casos: list[Caso], respuestas: dict[str, Respuesta], esperado: dict, ref) -> list[Calificacion]:
    salida = []
    for caso in casos:
        r = respuestas.get(caso.id)
        if r is None:
            salida.append(Calificacion(caso.id, caso.tipo, {"respondio": False}, {"respondio": "sin respuesta"}))
            continue
        salida.append(calificar(caso, r, esperado["casos"].get(caso.id), ref, esperado.get("fecha_corte")))
    return salida


def estados(por_corrida: dict[str, list[Calificacion]]) -> dict[str, str]:
    """acierto | fallo | inestable, por caso, entre las corridas de un experimento."""
    resultados: dict[str, set[bool]] = defaultdict(set)
    for cals in por_corrida.values():
        for c in cals:
            resultados[c.caso].add(c.acierto)
    return {k: ("inestable" if len(v) > 1 else "acierto" if True in v else "fallo") for k, v in resultados.items()}


def fallas(por_corrida: dict[str, list[Calificacion]]) -> dict[str, int]:
    """En cuántas corridas falló cada caso."""
    salida: dict[str, int] = defaultdict(int)
    for cals in por_corrida.values():
        for c in cals:
            salida[c.caso] += not c.acierto
    return dict(salida)


def comparar(base: dict[str, str], nuevo: dict[str, str], fallas_nuevo: dict[str, int] | None = None,
             corridas_nuevo: int = 1) -> dict[str, list[str]]:
    """Arreglados y rotos frente a la base, sin contar los casos que ya eran inestables en la base (D8).

    Un caso que acertaba en todas las corridas de la base y ahora falla en menos de la mitad de las corridas (con 3 o
    más) es un *roto débil*: se revisa su causa y, si no tiene que ver con el cambio, no bloquea (D8, afinada el
    13 dic 2026). Si falla en la mitad o más, o con una sola corrida, es un roto y bloquea."""
    comunes = sorted(base.keys() & nuevo.keys())
    fallas_nuevo = fallas_nuevo or {}

    def debil(k: str) -> bool:
        return corridas_nuevo >= 3 and 0 < fallas_nuevo.get(k, corridas_nuevo) < corridas_nuevo / 2

    perdidos = [k for k in comunes if base[k] == "acierto" and nuevo[k] != "acierto"]
    return {
        "arreglados": [k for k in comunes if base[k] == "fallo" and nuevo[k] == "acierto"],
        "rotos": [k for k in perdidos if not debil(k)],
        "rotos_debiles": [k for k in perdidos if debil(k)],
        "inestables_en_base": [k for k in comunes if base[k] == "inestable"],
    }


def resumen(cals: list[Calificacion]) -> dict:
    por_tipo = {t: {"casos": 0, "aciertos": 0} for t in TIPOS}
    por_criterio: dict[str, dict[str, int]] = defaultdict(lambda: {"aplica": 0, "cumple": 0})
    for c in cals:
        por_tipo[c.tipo]["casos"] += 1
        por_tipo[c.tipo]["aciertos"] += c.acierto
        for k, v in c.criterios.items():
            if v is not None:
                por_criterio[k]["aplica"] += 1
                por_criterio[k]["cumple"] += bool(v)
    total = len(cals)
    return {"casos": total, "aciertos": sum(c.acierto for c in cals),
            "por_tipo": {k: v for k, v in por_tipo.items() if v["casos"]}, "por_criterio": dict(por_criterio)}


def costo(corridas: dict[str, dict[str, Respuesta]]) -> dict:
    dolares, tokens_e, tokens_s, segundos = 0.0, 0, 0, 0.0
    for respuestas in corridas.values():
        for r in respuestas.values():
            dolares += r.costo.dolares or 0.0
            segundos += r.costo.segundos
            for u in r.costo.por_modelo:
                tokens_e += u.tokens_entrada + u.tokens_cache_lectura + u.tokens_cache_escritura
                tokens_s += u.tokens_salida
    n = max(len(corridas), 1)
    return {"dolares_por_corrida": round(dolares / n, 4), "tokens_entrada_por_corrida": tokens_e // n,
            "tokens_salida_por_corrida": tokens_s // n, "segundos_por_corrida": round(segundos / n, 1)}


def edicion_de(experimento: str, corridas: dict[str, dict[str, Respuesta]]) -> str:
    """La edición contra la que respondió el experimento: se califica con sus cifras esperadas, no con las de la
    edición más reciente (si no, cargar una edición nueva cambiaría la calificación de los experimentos viejos)."""
    ediciones = {r.edicion for resp in corridas.values() for r in resp.values()}
    if len(ediciones) != 1:
        raise SystemExit(f"{experimento}: las respuestas deben ser de una sola edición; hay {sorted(ediciones)}")
    return ediciones.pop()


def informe(experimento: str, banco: str = "ajuste", contra: str | None = None,
            directorio: Path = DIRECTORIO_RESPUESTAS) -> dict:
    corridas = corridas_de(experimento, directorio)
    edicion = edicion_de(experimento, corridas)
    esperado = json.loads((DIRECTORIO_ESPERADO / f"{edicion}.json").read_text(encoding="utf-8"))
    ref = cargar(edicion)
    casos = cargar_banco(banco)
    cals = {nombre: calificar_corrida(casos, resp, esperado, ref) for nombre, resp in corridas.items()}
    salida = {
        "experimento": experimento, "banco": banco, "edicion": edicion,
        "corridas": {n: resumen(c) for n, c in cals.items()},
        "estados": estados(cals),
        "casos": {n: [c.a_dict() for c in cs] for n, cs in cals.items()},
        "costo": costo(corridas),
    }
    if contra:
        base = informe(contra, banco, None, directorio)
        salida["contra"] = contra
        salida["comparacion"] = comparar(base["estados"], salida["estados"], fallas(cals), len(cals))
    return salida


def markdown(inf: dict) -> str:
    lineas = [f"## {inf['experimento']} · banco {inf['banco']} · edición {inf['edicion']}", ""]
    corridas = list(inf["corridas"])
    lineas += ["| Tipo | " + " | ".join(f"corrida {c}" for c in corridas) + " |",
               "|---|" + "---|" * len(corridas)]
    for t in TIPOS:
        celdas = []
        for c in corridas:
            pt = inf["corridas"][c]["por_tipo"].get(t)
            celdas.append(f"{pt['aciertos']}/{pt['casos']}" if pt else "—")
        if any(x != "—" for x in celdas):
            lineas.append(f"| {t} | " + " | ".join(celdas) + " |")
    lineas.append("| **total** | " + " | ".join(
        f"**{inf['corridas'][c]['aciertos']}/{inf['corridas'][c]['casos']}**" for c in corridas) + " |")
    lineas += ["", "| Criterio | " + " | ".join(f"corrida {c}" for c in corridas) + " |",
               "|---|" + "---|" * len(corridas)]
    criterios = sorted({k for c in corridas for k in inf["corridas"][c]["por_criterio"]})
    for k in criterios:
        celdas = []
        for c in corridas:
            pc = inf["corridas"][c]["por_criterio"].get(k)
            celdas.append(f"{pc['cumple']}/{pc['aplica']}" if pc else "—")
        lineas.append(f"| {k} | " + " | ".join(celdas) + " |")
    est = inf["estados"]
    inestables = sorted(k for k, v in est.items() if v == "inestable")
    lineas += ["", f"Casos inestables entre corridas: {', '.join(inestables) or 'ninguno'}"]
    if "comparacion" in inf:
        comp = inf["comparacion"]
        lineas += [f"Contra {inf['contra']}: arreglados {', '.join(comp['arreglados']) or 'ninguno'} · "
                   f"rotos {', '.join(comp['rotos']) or 'ninguno'} · "
                   f"rotos débiles {', '.join(comp.get('rotos_debiles', [])) or 'ninguno'} · "
                   f"no cuentan (inestables en la base) {', '.join(comp['inestables_en_base']) or 'ninguno'}"]
    cst = inf["costo"]
    lineas += [f"Costo por corrida: US${cst['dolares_por_corrida']} · {cst['tokens_entrada_por_corrida']:,} tokens de "
               f"entrada · {cst['tokens_salida_por_corrida']:,} de salida · {cst['segundos_por_corrida']} s"]
    return "\n".join(lineas)


def _serializar(inf: dict) -> str:
    return json.dumps(inf, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def comprobar(directorio: Path = DIRECTORIO_RESPUESTAS) -> int:
    experimentos = sorted(p.name for p in directorio.iterdir() if p.is_dir()) if directorio.is_dir() else []
    cambiados = []
    for exp_ in experimentos:
        ruta = directorio / exp_ / "informe.json"
        if not ruta.exists():
            cambiados.append(f"{exp_} (sin informe.json)")
            continue
        guardado = json.loads(ruta.read_text(encoding="utf-8"))
        nuevo = informe(exp_, guardado["banco"], guardado.get("contra"), directorio)
        if _serializar(nuevo) != _serializar(guardado):
            cambiados.append(exp_)
    if cambiados:
        print(f"informe: la recalificación cambió en {', '.join(cambiados)}; si el cambio del calificador es "
              f"intencional, regenera con `uv run python -m evaluacion.informe <exp>`", file=sys.stderr)
        return 1
    print(f"informe: OK ({len(experimentos)} experimentos grabados se recalifican igual)")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("experimento", nargs="?")
    p.add_argument("--contra", help="experimento contra el que se compara caso por caso")
    p.add_argument("--banco", default="ajuste", choices=("ajuste", "ciego"))
    p.add_argument("--comprobar", action="store_true")
    args = p.parse_args(argv)
    if args.comprobar:
        return comprobar()
    if not args.experimento:
        p.error("falta el experimento")
    inf = informe(args.experimento, args.banco, args.contra)
    (DIRECTORIO_RESPUESTAS / args.experimento / "informe.json").write_text(_serializar(inf), encoding="utf-8")
    print(markdown(inf))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
