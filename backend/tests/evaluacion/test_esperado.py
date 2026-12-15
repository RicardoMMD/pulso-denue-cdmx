"""Cifras esperadas (H11, paso 2), sin base: traducción del parámetro, serialización y cobertura del banco."""
import decimal
import json

from evaluacion.caso import Caso
from evaluacion.exportar_esperado import a_json, a_psycopg, serializar
from evaluacion.validar_banco import errores_esperado


def test_a_psycopg_solo_toca_el_parametro():
    sql = "select x::numeric / 2 as r from t where edicion = :edicion and nombre like '%TACO%'"
    assert a_psycopg(sql) == ("select x::numeric / 2 as r from t where edicion = %(edicion)s "
                              "and nombre like '%%TACO%%'")
    assert a_psycopg("where e = :edicion_vieja") == "where e = :edicion_vieja"


def test_a_json():
    assert a_json(decimal.Decimal("12")) == 12 and isinstance(a_json(decimal.Decimal("12")), int)
    assert a_json(decimal.Decimal("51.9")) == 51.9


def test_serializar_es_json_y_un_caso_por_linea():
    datos = {"edicion": "2026-05", "fecha_corte": "2026-05-20",
             "casos": {"a01": {"edicion": "2026-05", "columnas": ["n"], "filas": [[1]]},
                       "a02": {"edicion": "2026-05", "columnas": ["m"], "filas": [[2]]}}}
    texto = serializar(datos)
    assert json.loads(texto) == datos
    assert sum('"a0' in linea for linea in texto.splitlines()) == 2


def _caso(cid, con_referencia=True):
    d = {"id": cid, "tipo": "metodologica", "pregunta": "¿Qué es el DENUE?", "debe_decir": ["directorio"]}
    if con_referencia:
        d |= {"referencia": "select 1 as n from semantic.edicion where edicion = :edicion",
              "cifras": [{"columna": "n"}]}
    return Caso.model_validate(d)


def test_errores_esperado(tmp_path):
    (tmp_path / "2026-05.json").write_text(json.dumps({"casos": {"a01": {}, "a09": {}}}), encoding="utf-8")
    msgs = {(e.caso, e.mensaje.split(";")[0]) for e in
            errores_esperado([_caso("a01"), _caso("a02"), _caso("a03", False)], "2026-05", tmp_path)}
    assert msgs == {("a02", "falta su cifra esperada"), ("a09", "sobra: el caso ya no existe o no tiene referencia")}
    assert errores_esperado([_caso("a01")], "2031-05", tmp_path)[0].mensaje.startswith("falta")
    assert errores_esperado([_caso("a03", False)], "2031-05", tmp_path) == []
