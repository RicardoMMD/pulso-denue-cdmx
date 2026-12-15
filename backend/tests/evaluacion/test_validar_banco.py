"""Validador del banco del Analista (H11, paso 1): un caso bueno pasa y cada regla rechaza su caso malo."""
import copy
from pathlib import Path

import pytest
import yaml

from contracts.referencias import cargar
from evaluacion.validar_banco import DIRECTORIO_BANCO, a_anidado, main, tablas_semantic, validar_banco

REF = cargar("2026-05")
TABLAS = tablas_semantic()

BUENO = {
    "id": "a01",
    "tipo": "cuantitativa",
    "pregunta": "¿Cuántas fondas hay en la Roma?",
    "lugar": {"tipo": "colonia", "claves": ["015-024", "015-025"]},
    "giro": {"clases": ["722511", "722518"]},
    "referencia": "select count(*) as fondas from semantic.establecimiento "
                  "where edicion = :edicion and cve_col in ('015-024', '015-025')",
    "cifras": [{"columna": "fondas"}],
    "escena": {"escena.tipo": "ciudad_de_luz", "territorio.tipo": "colonia"},
}


def errores(*casos, archivo="ajuste.yml"):
    _, errs = validar_banco(list(casos), REF, archivo, TABLAS)
    return [e.mensaje for e in errs]


def con(**cambios):
    caso = copy.deepcopy(BUENO)
    for k, v in cambios.items():
        if v is None:
            caso.pop(k, None)
        else:
            caso[k] = v
    return caso


def test_el_caso_bueno_pasa():
    assert errores(BUENO) == []


def test_los_bancos_del_repo_son_validos():
    assert main([]) == 0


@pytest.mark.parametrize("cambios, esperado", [
    # forma y reglas por tipo
    ({"id": "x01"}, "String should match pattern"),
    ({"tipo": "cualquiera"}, "Input should be"),
    ({"referencia": None}, "referencia y cifras van juntas"),
    ({"lugar": None}, "necesita lugar"),
    ({"escena": None}, "necesita escena"),
    ({"cifras": [{"columna": "fondas", "principal": False}]}, "al menos una debe ser la principal"),
    ({"edicion": "mayo"}, "no es «vigente» ni una edición"),
    ({"lugar": {"tipo": "colonia", "claves": ["015-024"], "radio_m": 500}}, "radio_m solo va con"),
    ({"giro": {"clases": ["72A"]}}, "códigos SCIAN mal formados"),
    ({"campo_raro": 1}, "Extra inputs are not permitted"),
    # referencia
    ({"referencia": "delete from semantic.establecimiento where edicion = :edicion"}, "debe ser un SELECT"),
    ({"referencia": "select 1 as fondas; select 2 as fondas"}, "una sola consulta"),
    ({"referencia": "select count(*) as fondas from core.fact_establecimiento where sk_edicion = :edicion"},
     "no es de semantic"),
    ({"referencia": "select count(*) as fondas from semantic.inventada where edicion = :edicion"},
     "no está documentada"),
    ({"referencia": "select count(*) as fondas from semantic.establecimiento"}, "debe filtrar por edición"),
    ({"referencia": "select count(*) as fondas from semantic.establecimiento "
                    "where edicion = :edicion and cve_col = :colonia"}, "parámetros no admitidos"),
    ({"referencia": "select count(*) as total from semantic.establecimiento where edicion = :edicion"},
     "no devuelve la columna «fondas»"),
    ({"referencia": "select count(* as fondas from"}, "no se pudo analizar"),
    # catálogo de la edición
    ({"lugar": {"tipo": "colonia", "claves": ["999-999"]}}, "no existe en 2026-05"),
    ({"giro": {"clases": ["999999"]}}, "no existe en SCIAN"),
    # escena contra el contrato
    ({"escena": {"escena.tipo": "rarezas"}}, "escena: escena.tipo"),
    ({"escena": {"escena.inventado": 1}}, "escena: escena.inventado"),
    ({"escena": {"territorio.tipo": "alcaldia"}}, "no coincide con lugar.tipo"),
    ({"escena": {"territorio.tipo": "colonia", "territorio.clave": "999-999"}}, "territorio colonia «999-999»"),
    ({"escena": {"escena.tipo": "ciudad_de_luz", "seleccion.scian": ["999999"]}}, "seleccion.scian «999999»"),
])
def test_cada_regla_rechaza_su_caso(cambios, esperado):
    msgs = errores(con(**cambios))
    assert any(esperado in m for m in msgs), msgs


def test_edicion_pasada_sin_catalogo_usa_el_vigente():
    assert errores(con(edicion="2024-11")) == []
    assert any("no existe en 2026-05" in m
               for m in errores(con(edicion="2024-11", lugar={"tipo": "colonia", "claves": ["999-999"]})))


def test_cte_no_cuenta_como_tabla_ajena():
    sql = ("with r as (select * from semantic.establecimiento where edicion = :edicion) "
           "select count(*) as fondas from r")
    assert errores(con(referencia=sql)) == []


def test_reglas_por_tipo():
    aclaracion = {"id": "a02", "tipo": "aclaracion", "pregunta": "¿Cuántas papelerías hay cerca del metro?",
                  "lecturas": ["una estación"]}
    assert any("al menos dos lecturas" in m for m in errores(aclaracion))
    fuera = {"id": "a03", "tipo": "fuera_de_cobertura", "pregunta": "¿Cuánto venden las tienditas?",
             "referencia": BUENO["referencia"], "cifras": [{"columna": "fondas"}]}
    assert any("no lleva referencia" in m for m in errores(fuera))
    mixta = con(id="a04", tipo="mixta")
    assert any("necesita debe_decir" in m for m in errores(mixta))
    meto = {"id": "a05", "tipo": "metodologica", "pregunta": "¿El DENUE cuenta a los ambulantes?",
            "lecturas": ["a", "b"], "debe_decir": ["no"]}
    assert any("lecturas solo va" in m for m in errores(meto))


def test_ids_repetidos_y_prefijo_del_banco():
    assert any("id repetido" in m for m in errores(BUENO, con(pregunta="Otra pregunta distinta")))
    assert any("empiezan con «c»" in m for m in errores(BUENO, archivo="ciego.yml"))


def test_pregunta_repetida_entre_bancos(tmp_path: Path, capsys):
    (tmp_path / "ajuste.yml").write_text(yaml.safe_dump([BUENO], allow_unicode=True), encoding="utf-8")
    ciego = con(id="c01", pregunta="  ¿cuántas FONDAS hay en la Roma? ")
    (tmp_path / "ciego.yml").write_text(yaml.safe_dump([ciego], allow_unicode=True), encoding="utf-8")
    assert main([str(tmp_path / "ajuste.yml"), str(tmp_path / "ciego.yml")]) == 1
    assert "repite la de ajuste.yml:a01" in capsys.readouterr().err


def test_banco_vacio_o_mal_formado():
    _, errs = validar_banco({"no": "lista"}, REF, "ajuste.yml", TABLAS)
    assert errs and "lista de casos" in errs[0].mensaje


def test_a_anidado():
    assert a_anidado({"escena.tipo": "x", "territorio.tipo": "y", "territorio.clave": "z"}) == {
        "escena": {"tipo": "x"}, "territorio": {"tipo": "y", "clave": "z"}}


def test_directorio_del_banco_existe():
    assert (DIRECTORIO_BANCO / "ajuste.yml").exists()
