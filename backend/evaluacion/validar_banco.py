"""Validación del banco del Analista (H11), sin base de datos.

Revisa, caso por caso:
  - la forma (modelo `Caso`), ids únicos con el prefijo de su banco (a… ajuste, c… ciego) y preguntas sin repetir;
  - la referencia: una sola consulta de lectura, solo sobre tablas documentadas de `semantic`, con el parámetro
    `:edicion` y ningún otro, y que devuelve las columnas que piden las cifras;
  - que el lugar y las clases existan en el catálogo de referencias de la edición;
  - que los campos de `escena` existan en el contrato y admitan ese valor, y que el territorio coincida con el lugar.

Que la referencia corra y devuelva lo esperado lo revisa `make verify` contra `esperado/<edicion>.json` (paso 2).

Uso: `uv run python -m evaluacion.validar_banco [--edicion AAAA-MM] [archivo ...]`
(sin archivos: todos los de `evaluacion/banco/`; sin edición: la más reciente con catálogo de referencias).
Termina con código 1 si algún caso no es válido.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import sqlglot
import yaml
from pydantic import ValidationError
from sqlglot import exp

from contracts.escena import EstadoParcial
from contracts.referencias import DIRECTORIO as DIR_REFERENCIAS
from contracts.referencias import Referencias, cargar

from .caso import Caso

RAIZ_REPO = Path(__file__).resolve().parents[2]
DIRECTORIO_BANCO = Path(__file__).resolve().parent / "banco"
DIRECTORIO_ESPERADO = Path(__file__).resolve().parent / "esperado"
SEMANTIC_YML = RAIZ_REPO / "dbt" / "models" / "semantic" / "_semantic.yml"
PREFIJOS = {"ajuste": "a", "ciego": "c"}
PARAMETROS = {"edicion"}

# Nada de esto cabe en una referencia: el banco solo lee.
_ESCRITURA = tuple(getattr(exp, n) for n in (
    "Insert", "Update", "Delete", "Merge", "Create", "Drop", "Alter", "TruncateTable", "Command", "Grant", "Copy")
    if hasattr(exp, n))


@dataclass(frozen=True)
class ErrorCaso:
    archivo: str
    caso: str | None
    mensaje: str

    def __str__(self) -> str:
        return f"{self.archivo}: {self.caso or 'banco'}: {self.mensaje}"


def tablas_semantic(ruta: Path = SEMANTIC_YML) -> frozenset[str]:
    """Las tablas documentadas en _semantic.yml: la superficie del Analista."""
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return frozenset(m["name"] for m in datos.get("models", []))


def errores_referencia(sql: str, columnas: list[str], tablas: frozenset[str]) -> list[str]:
    try:
        sentencias = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.ParseError as exc:
        return [f"referencia: no se pudo analizar el SQL ({str(exc).splitlines()[0]})"]
    if len(sentencias) != 1:
        return [f"referencia: debe ser una sola consulta y hay {len(sentencias)}"]
    arbol = sentencias[0]
    errores = []
    if not isinstance(arbol, exp.Query):
        errores.append(f"referencia: debe ser un SELECT y es {type(arbol).__name__}")
    if escritura := sorted({type(n).__name__ for n in arbol.find_all(*_ESCRITURA)}):
        errores.append(f"referencia: no puede escribir ni cambiar la base ({', '.join(escritura)})")
    ctes = {c.alias_or_name for c in arbol.find_all(exp.CTE)}
    for t in arbol.find_all(exp.Table):
        if not t.db and t.name in ctes:
            continue
        if t.db != "semantic":
            errores.append(f"referencia: la tabla «{t.sql()}» no es de semantic (escribe semantic.<tabla>)")
        elif t.name not in tablas:
            errores.append(f"referencia: semantic.{t.name} no está documentada en _semantic.yml")
    parametros = {p.name for p in arbol.find_all(exp.Placeholder)}
    if "edicion" not in parametros:
        errores.append("referencia: debe filtrar por edición con :edicion (mezclar ediciones duplica establecimientos)")
    if otros := sorted(parametros - PARAMETROS):
        errores.append(f"referencia: parámetros no admitidos {otros}; solo :edicion")
    if isinstance(arbol, exp.Query):
        salida = set(arbol.named_selects)
        for col in columnas:
            if col not in salida:
                errores.append(f"cifras: la referencia no devuelve la columna «{col}» (devuelve {sorted(salida)})")
    return errores


def a_anidado(planos: dict) -> dict:
    """{"escena.tipo": "x", "territorio.tipo": "y"} -> {"escena": {"tipo": "x"}, "territorio": {"tipo": "y"}}"""
    anidado: dict = {}
    for ruta, valor in planos.items():
        nodo = anidado
        partes = ruta.split(".")
        for p in partes[:-1]:
            nodo = nodo.setdefault(p, {})
            if not isinstance(nodo, dict):
                raise ValueError(f"escena: «{ruta}» choca con otro campo")
        nodo[partes[-1]] = valor
    return anidado


def errores_escena(caso: Caso, ref: Referencias) -> list[str]:
    if not caso.escena:
        return []
    try:
        parcial = EstadoParcial.model_validate(a_anidado(caso.escena))
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            return [f"escena: {'.'.join(str(s) for s in e['loc'])}: {e['msg']}" for e in exc.errors()]
        return [str(exc)]
    errores = []
    terr = parcial.territorio
    if terr and terr.tipo and terr.clave and not ref.existe(terr.tipo, terr.clave):
        errores.append(f"escena: territorio {terr.tipo} «{terr.clave}» no existe en {ref.edicion}")
    if terr and terr.tipo and caso.lugar and terr.tipo != caso.lugar.tipo:
        errores.append(f"escena: territorio.tipo «{terr.tipo}» no coincide con lugar.tipo «{caso.lugar.tipo}»")
    for c in (parcial.seleccion.scian or []) if parcial.seleccion else []:
        if not ref.scian_valido(c):
            errores.append(f"escena: seleccion.scian «{c}» no existe en {ref.version_scian}")
    return errores


def errores_catalogo(caso: Caso, ref: Referencias) -> list[str]:
    errores = []
    if caso.lugar:
        for clave in caso.lugar.claves:
            if not ref.existe(caso.lugar.tipo, clave):
                errores.append(f"lugar: {caso.lugar.tipo} «{clave}» no existe en {ref.edicion}")
    if caso.giro:
        for c in caso.giro.clases:
            if not ref.scian_valido(c):
                errores.append(f"giro: la clase «{c}» no existe en {ref.version_scian}")
    return errores


def edicion_mas_reciente() -> str:
    return sorted(p.stem for p in DIR_REFERENCIAS.glob("*.json"))[-1]


def validar_banco(datos, ref_vigente: Referencias, archivo: str, tablas: frozenset[str],
                  referencias_de=cargar) -> tuple[list[Caso], list[ErrorCaso]]:
    if not isinstance(datos, list) or not datos:
        return [], [ErrorCaso(archivo, None, "el banco debe ser una lista de casos no vacía")]
    prefijo = PREFIJOS.get(Path(archivo).stem)
    casos, errores, vistos = [], [], set()
    for i, d in enumerate(datos, start=1):
        cid = d.get("id") if isinstance(d, dict) else None
        etiqueta = cid or f"caso {i}"
        try:
            caso = Caso.model_validate(d)
        except ValidationError as exc:
            for e in exc.errors():
                donde = ".".join(str(s) for s in e["loc"])
                errores.append(ErrorCaso(archivo, etiqueta, f"{donde + ': ' if donde else ''}{e['msg']}"))
            continue
        propios: list[str] = []
        if caso.id in vistos:
            propios.append("id repetido")
        vistos.add(caso.id)
        if prefijo and not caso.id.startswith(prefijo):
            propios.append(f"en {Path(archivo).name} los ids empiezan con «{prefijo}»")
        # Solo se exporta el catálogo de la edición vigente (semantic.lugar describe la vigente). Un caso de una
        # edición pasada se revisa con el catálogo de esa edición si existe y, si no, con el vigente: las claves de
        # lugar cambian poco, y que la referencia corra en esa edición lo comprueba `esperado`.
        ref = ref_vigente
        if caso.edicion != "vigente":
            try:
                ref = referencias_de(caso.edicion)
            except FileNotFoundError:
                pass
        if caso.referencia:
            propios += errores_referencia(caso.referencia, [c.columna for c in caso.cifras], tablas)
        propios += errores_catalogo(caso, ref)
        propios += errores_escena(caso, ref)
        errores += [ErrorCaso(archivo, caso.id, m) for m in propios]
        casos.append(caso)
    return casos, errores


def errores_esperado(casos: list[Caso], edicion: str, directorio: Path = DIRECTORIO_ESPERADO) -> list[ErrorCaso]:
    """Sin base: cada caso con referencia tiene su cifra guardada, y no sobran cifras de casos que ya no existen."""
    import json
    ruta = directorio / f"{edicion}.json"
    con_referencia = {c.id for c in casos if c.referencia}
    if not con_referencia:
        return []
    if not ruta.exists():
        return [ErrorCaso(ruta.name, None, f"falta; genéralo con `make esperado EDICION={edicion}`")]
    guardados = set(json.loads(ruta.read_text(encoding="utf-8"))["casos"])
    return ([ErrorCaso(ruta.name, cid, "falta su cifra esperada; corre `make esperado`")
             for cid in sorted(con_referencia - guardados)] +
            [ErrorCaso(ruta.name, cid, "sobra: el caso ya no existe o no tiene referencia")
             for cid in sorted(guardados - con_referencia)])


def _normal(texto: str) -> str:
    return " ".join(texto.lower().split())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--edicion", default=None, help="edición vigente (por omisión, la más reciente con referencias)")
    p.add_argument("archivos", nargs="*", type=Path)
    args = p.parse_args(argv)
    edicion = args.edicion or edicion_mas_reciente()
    ref = cargar(edicion)
    tablas = tablas_semantic()
    rutas = args.archivos or sorted(DIRECTORIO_BANCO.glob("*.yml"))
    if not rutas:
        print("validar-banco: no hay bancos que validar")
        return 0

    errores: list[ErrorCaso] = []
    preguntas: dict[str, str] = {}
    todos: list[Caso] = []
    for ruta in rutas:
        try:
            datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errores.append(ErrorCaso(ruta.name, None, f"no se pudo leer el YAML: {exc}"))
            continue
        casos, propios = validar_banco(datos, ref, ruta.name, tablas)
        errores += propios
        todos += casos
        for c in casos:  # una pregunta repetida entre ajuste y ciego filtra el ciego
            clave = _normal(c.pregunta)
            if clave in preguntas:
                errores.append(ErrorCaso(ruta.name, c.id, f"la pregunta repite la de {preguntas[clave]}"))
            preguntas[clave] = f"{ruta.name}:{c.id}"

    if not args.archivos:  # el banco completo: sus cifras esperadas tienen que estar al día
        errores += errores_esperado(todos, edicion)
    for e in errores:
        print(e, file=sys.stderr)
    if errores:
        print(f"validar-banco: {len(errores)} errores en {len(rutas)} bancos", file=sys.stderr)
        return 1
    print(f"validar-banco: OK ({len(todos)} casos en {len(rutas)} bancos, edición vigente {edicion})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
