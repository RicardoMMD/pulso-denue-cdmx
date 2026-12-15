"""traducir_giro en el backend (E03): las capas que no necesitan el modelo de embeddings ni la API."""
from analista.herramientas import traducir_giro as tg


def traductor():
    return tg.TraductorGiro(usar_modelo=False)


def test_glosario_resuelve_un_grupo():
    r = traductor().traducir("fonda")
    assert r["estado"] == "grupo" and r["capa"] == "glosario"
    assert {c["clase"] for c in r["clases"]} == {"722511", "722518"}
    assert all(c["establecimientos"] > 0 for c in r["clases"])


def test_los_apodos_de_lugar_no_son_giro():
    # Regresión: al mudarse el glosario de lugares (E01), la capa de lugar los perdió sin avisar.
    t = traductor()
    for texto in ("la Roma", "Polanco", "colonia Roma"):
        r = t.traducir(texto)
        assert r["estado"] == "no_es_giro" and r["capa"] == "lugar", (texto, r)


def test_los_lugares_salen_de_la_referencia_mas_reciente():
    assert tg.referencias_recientes().stem == max(p.stem for p in tg.DIR_REFERENCIAS.glob("*.json"))


def test_texto_vacio():
    assert traductor().traducir("  ")["estado"] == "no_es_giro"


def test_ejecutar_como_herramienta():
    r = tg.ejecutar(None, {"consulta": "tiendita"})
    assert "candidatos" not in r and r["_usos"] == []       # resuelve el glosario: no llama a Haiku
    assert r["estado"] in ("resuelto", "grupo") and r["clases"]
    assert tg.DEFINICION["name"] == "traducir_giro" and tg.DEFINICION["input_schema"]["required"] == ["consulta"]
