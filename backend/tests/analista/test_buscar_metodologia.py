"""buscar_metodologia (E06): búsqueda por palabras en las notas, sin modelo ni red."""
from analista.herramientas import buscar_metodologia as bm


def primer_tema(consulta):
    r = bm.ejecutar(None, {"consulta": consulta})
    return r["notas"][0]["tema"] if r["notas"] else None


def test_las_notas_se_leen_con_tema_texto_y_fuente():
    notas = bm.leer_notas()
    assert len(notas) >= 8
    assert all(n["tema"] and n["texto"] and n["fuente"] for n in notas)
    assert all("Fuente:" not in n["texto"] for n in notas)


def entre_las_primeras(consulta, tema):
    return tema in [n["tema"] for n in bm.ejecutar(None, {"consulta": consulta})["notas"]]


def test_encuentra_la_nota_que_corresponde():
    # el modelo recibe las tres primeras: basta con que la nota esté entre ellas
    assert entre_las_primeras("cada cuándo se actualiza el DENUE", "Cada cuándo se publica y qué ediciones tiene el portal")
    assert primer_tema("comparar noviembre 2024 con mayo 2024") == "Por qué no se compara noviembre de 2024 con mayo de 2024"
    assert primer_tema("la fecha de alta es la apertura") == "Fecha de alta, altas y bajas"
    assert entre_las_primeras("vendedores ambulantes", "Tamaño de los negocios, fijos y semifijos, comercio informal")
    assert primer_tema("cuenta lo mismo el DENUE que el Censo") == "El DENUE y los Censos Económicos"


def test_tema_ajeno_no_devuelve_nada():
    r = bm.ejecutar(None, {"consulta": "receta de pozole"})
    assert r["estado"] == "sin_resultado" and r["notas"] == []


def test_devuelve_a_lo_mas_tres_notas_con_fuente():
    r = bm.ejecutar(None, {"consulta": "DENUE censo SCIAN ediciones"})
    assert r["estado"] == "resuelto" and 1 <= len(r["notas"]) <= 3 and all(n["fuente"] for n in r["notas"])
