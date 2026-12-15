"""La regla de cifras con respaldo (D6), que el Analista aplica antes de responder (E05)."""
from analista.cifras import sin_respaldo
from analista.respuesta import Consulta, Llamada


def consultas(*filas):
    return [Consulta(sql="select 1", columnas=["n"] * len(filas[0]), filas=list(filas))]


def test_suma_a_mano_no_tiene_respaldo():
    # a10 de E04: dos registros del Mercado Sonora (351 y 36) sumados en el texto
    c = consultas([351, 548], [36, None])
    assert sin_respaldo("Son 351 más 36: en total, 387.", "¿Cuántos negocios hay en el Mercado Sonora?", c, []) == ["387"]


def test_porcentaje_calculado_a_mano():
    # a18 de E04: una razón de 1.063 dicha como «6.3 % más»
    c = consultas([67210, 63215, 1.063])
    assert sin_respaldo("El DENUE tiene 6.3 % más (razón 1.063).", "x", c, []) == ["6.3 %"]


def test_lo_que_sale_de_consultas_herramientas_y_pregunta_pasa():
    c = consultas([425], [67])
    h = [Llamada(herramienta="traducir_giro", entrada={"consulta": "fonda"},
                 salida={"clases": [{"clase": "722511", "establecimientos": 9876}]})]
    texto = "Hay 425 y 67; en la ciudad, 9,876. Dentro de 500 metros del metro, como preguntaste a 500 m."
    assert sin_respaldo(texto, "¿Cuántas hay a 500 m?", c, h) == []


def test_lo_que_escribe_responder_no_cuenta_como_respaldo():
    h = [Llamada(herramienta="responder", entrada={"texto": "Hay 999."}, salida={"n": 999})]
    assert sin_respaldo("Hay 999.", "x", [], h) == ["999"]
