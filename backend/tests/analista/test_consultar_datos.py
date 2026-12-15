"""Revisión del SQL de *consultar datos* (sin base): qué pasa y qué se rechaza antes de llegar a PostgreSQL."""
import pytest

from analista.herramientas.consultar_datos import para_el_modelo, revisar
from analista.prompt import EDICION_VIGENTE, FECHA_CORTE, SISTEMA, huella
from analista.respuesta import Consulta


@pytest.mark.parametrize("sql", [
    "select count(*) from semantic.establecimiento where edicion = '2026-05'",
    "with r as (select * from semantic.establecimiento where edicion = '2026-05') select count(*) from r",
    "select round(100.0 * count(*) filter (where tiene_web) / count(*), 1) from semantic.establecimiento",
    "select a.nombre from semantic.lugar a join semantic.territorio t on t.cve_territorio = a.clave",
])
def test_pasa(sql):
    assert revisar(sql) is None


@pytest.mark.parametrize("sql, motivo", [
    ("delete from semantic.establecimiento", "solo se permiten consultas SELECT"),
    ("select 1; drop table semantic.edicion", "una sola consulta"),
    ("select * from core.fact_establecimiento", "no es de semantic"),
    ("select * from pg_catalog.pg_roles", "no es de semantic"),
    ("select * from establecimiento", "no es de semantic"),
    ("select * from semantic.inventada", "no existe en el esquema"),
    ("select pg_sleep(10) from semantic.edicion", "pg_sleep"),
    ("select * from semantic.edicion where edicion = :e", "no uses parámetros"),
    ("select * from semantic.edicion where", "no se pudo analizar"),
])
def test_rechaza(sql, motivo):
    assert motivo in (revisar(sql) or ""), revisar(sql)


def test_para_el_modelo():
    assert para_el_modelo(Consulta(sql="x", error="malo")) == "Error: malo"
    assert '"filas": [[1]]' in para_el_modelo(Consulta(sql="x", columnas=["n"], filas=[[1]]))
    assert "truncado" in para_el_modelo(Consulta(sql="x", columnas=["n"], filas=[[1]], truncada=True))


def test_prompt_estable():
    assert EDICION_VIGENTE == "2026-11" and FECHA_CORTE == "2026-11-25"   # sale de esquema_semantic.md
    assert "semantic.establecimiento" in SISTEMA and len(huella()) == 10
