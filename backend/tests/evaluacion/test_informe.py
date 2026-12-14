"""Informe (H11, paso 4): estados entre corridas, comparación caso por caso (D8) y recalificación."""
import json

import pytest

from analista.respuesta import Consulta, Respuesta, Uso, UsoModelo
from evaluacion.calificar import Calificacion
from evaluacion.informe import comparar, comprobar, estados, informe, markdown, _serializar


def cal(caso, ok):
    return Calificacion(caso, "cuantitativa", {"cifra": ok})


def test_estados_entre_corridas():
    por_corrida = {"1": [cal("a01", True), cal("a02", False), cal("a03", True)],
                   "2": [cal("a01", True), cal("a02", False), cal("a03", False)]}
    assert estados(por_corrida) == {"a01": "acierto", "a02": "fallo", "a03": "inestable"}


def test_comparar_no_cuenta_los_inestables_de_la_base():
    base = {"a01": "acierto", "a02": "fallo", "a03": "inestable", "a04": "fallo"}
    nuevo = {"a01": "inestable", "a02": "acierto", "a03": "acierto", "a04": "fallo"}
    assert comparar(base, nuevo) == {"arreglados": ["a02"], "rotos": ["a01"], "rotos_debiles": [],
                                     "inestables_en_base": ["a03"]}


def test_roto_debil_segun_cuantas_corridas_falla():
    # D8 afinada (13 dic 2026): acierto estable en la base que falla en menos de la mitad de 3 o más corridas
    base = {"a01": "acierto", "a02": "acierto", "a03": "acierto"}
    nuevo = {"a01": "inestable", "a02": "inestable", "a03": "fallo"}
    comp = comparar(base, nuevo, {"a01": 1, "a02": 2, "a03": 3}, corridas_nuevo=3)
    assert comp["rotos_debiles"] == ["a01"] and comp["rotos"] == ["a02", "a03"]
    # con una sola corrida no hay forma de saberlo: fallar es roto
    assert comparar({"a01": "acierto"}, {"a01": "fallo"}, {"a01": 1}, corridas_nuevo=1)["rotos"] == ["a01"]


def _grabar(directorio, experimento, corrida, caso, texto, filas, edicion="2026-05"):
    r = Respuesta(clase="respondio", texto=texto, consultas=[Consulta(sql="select 1", columnas=["n"], filas=filas)],
                  edicion=edicion, fecha_corte="2026-05-20", version=experimento,
                  costo=Uso(por_modelo=[UsoModelo(modelo="claude-sonnet-5-5", tokens_entrada=1000, tokens_salida=100)],
                            dolares=0.01, segundos=2.0))
    d = directorio / experimento / corrida
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{caso}.json").write_text(r.model_dump_json(), encoding="utf-8")


def test_informe_de_punta_a_punta(tmp_path):
    # a04 del banco de ajuste: cuántos negocios hay en la ciudad (462,729 en 2026-05). Sin escena: falla escena.
    bien = "Hay 462,729 negocios en la ciudad (mayo de 2026)."
    _grabar(tmp_path, "E00", "1", "a04", bien, [[462729]])
    _grabar(tmp_path, "E00", "2", "a04", "Hay 460,000 negocios (mayo de 2026).", [[462729]])
    _grabar(tmp_path, "E01", "1", "a04", bien, [[462729]])
    inf = informe("E01", contra="E00", directorio=tmp_path)
    a04 = next(c for c in inf["casos"]["1"] if c["caso"] == "a04")
    assert a04["criterios"]["cifra"] and a04["criterios"]["fecha"] and a04["criterios"]["escena"] is False
    assert inf["estados"]["a04"] == "fallo"                          # sin escena falla en ambas
    assert inf["corridas"]["1"]["casos"] == 30                       # los que no tienen respuesta cuentan como fallo
    assert inf["corridas"]["1"]["por_criterio"]["cifra"] == {"aplica": 1, "cumple": 1}
    assert inf["costo"]["dolares_por_corrida"] == 0.01
    texto = markdown(inf)
    assert "| cuantitativa |" in texto and "Contra E00" in texto

    # recalificar: igual -> OK; un informe viejo distinto -> falla
    for exp_ in ("E00", "E01"):
        (tmp_path / exp_ / "informe.json").write_text(_serializar(informe(exp_, directorio=tmp_path)))
    (tmp_path / "E01" / "informe.json").write_text(_serializar(inf))
    assert comprobar(tmp_path) == 0
    viejo = json.loads((tmp_path / "E00" / "informe.json").read_text())
    viejo["corridas"]["1"]["aciertos"] = 99
    (tmp_path / "E00" / "informe.json").write_text(_serializar(viejo))
    assert comprobar(tmp_path) == 1


def test_comprobar_sin_experimentos(tmp_path):
    assert comprobar(tmp_path / "no-existe") == 0


def test_cada_experimento_se_califica_con_su_edicion(tmp_path):
    _grabar(tmp_path, "E00", "1", "a04", "Hay 462,729 negocios en la ciudad (mayo de 2026).", [[462729]])
    assert informe("E00", directorio=tmp_path)["edicion"] == "2026-05"
    _grabar(tmp_path, "E09", "1", "a04", "x", [[1]])
    _grabar(tmp_path, "E09", "2", "a04", "x", [[1]], edicion="2026-11")
    with pytest.raises(SystemExit, match="una sola edición"):
        informe("E09", directorio=tmp_path)
