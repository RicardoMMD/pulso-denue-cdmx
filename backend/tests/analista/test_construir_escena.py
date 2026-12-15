"""construir_escena (E04): valida el estado que propone el modelo, sin base ni API."""
import copy

from analista.herramientas import construir_escena as ce
from analista.respuesta import Llamada

ESTADO = {
    "contrato": 1, "edicion": "2026-11",
    "territorio": {"tipo": "colonia", "clave": "015-024"},
    "escena": {"tipo": "ciudad_de_luz"},
    "seleccion": {"scian": ["722511", "722518"]},
    "narrativa": {"titulo": "Fondas en {territorio}", "texto": "Hay {principal} fondas.",
                  "nota_cautela": "El DENUE registra establecimientos fijos y semifijos.",
                  "principal": {"medida": "establecimientos"}},
}


def test_estado_valido():
    assert ce.ejecutar(None, copy.deepcopy(ESTADO)) == {"valido": True}


def test_cifra_escrita_en_la_narrativa():
    e = copy.deepcopy(ESTADO)
    e["narrativa"]["texto"] = "Hay 492 fondas."
    r = ce.ejecutar(None, e)
    assert r["valido"] is False and any("narrativa" in x["ruta"] for x in r["errores"])


def test_clave_que_no_existe():
    e = copy.deepcopy(ESTADO)
    e["territorio"]["clave"] = "999-999"
    r = ce.ejecutar(None, e)
    assert r["valido"] is False and any("territorio" in x["ruta"] for x in r["errores"])


def test_edicion_sin_referencias():
    r = ce.ejecutar(None, {**copy.deepcopy(ESTADO), "edicion": "2019-05"})
    assert r["valido"] is False and r["errores"][0]["codigo"] == "edicion_no_disponible"


def test_la_respuesta_lleva_el_ultimo_estado_valido():
    malo, bueno = {"edicion": "x"}, copy.deepcopy(ESTADO)
    llamadas = [Llamada(herramienta="construir_escena", entrada=bueno, salida={"valido": True}),
                Llamada(herramienta="construir_escena", entrada=malo, salida={"valido": False, "errores": []}),
                Llamada(herramienta="responder", entrada={"clase": "respondio", "texto": "x"})]
    assert ce.ultimo_estado_valido(llamadas) == bueno
    assert ce.ultimo_estado_valido(llamadas[1:]) is None


def test_la_definicion_usa_el_esquema_del_contrato():
    s = ce.DEFINICION["input_schema"]
    assert s["required"] == ["contrato", "edicion", "territorio", "escena", "narrativa"] and "$defs" in s
