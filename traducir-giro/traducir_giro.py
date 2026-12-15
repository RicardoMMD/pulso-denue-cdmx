"""Puente: la herramienta vive en el backend desde E03 (`backend/analista/herramientas/traducir_giro.py`).

Este subproyecto conserva sus bancos, sus evaluadores, la descarga del modelo y los vectores. El evaluador usa la
caché de Haiku de aquí (`cache_haiku.json`), para que repetir una corrida no vuelva a llamar al modelo.
Uso suelto: uv run python traducir_giro.py "donde arreglan celulares"   (necesita ANTHROPIC_API_KEY si no está en caché)
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent / "backend"))

from analista.herramientas.traducir_giro import (  # noqa: E402
    MODELO_EMB, MODELO_HAIKU, VARIANTE, VERSION_PROMPT, TraductorGiro as _TraductorGiro)

RUTA_CACHE = RAIZ / "cache_haiku.json"


def TraductorGiro(usar_modelo: bool = True):
    return _TraductorGiro(usar_modelo=usar_modelo, ruta_cache=RUTA_CACHE)


__all__ = ["MODELO_EMB", "MODELO_HAIKU", "VARIANTE", "VERSION_PROMPT", "TraductorGiro", "RUTA_CACHE"]

if __name__ == "__main__":
    traductor = TraductorGiro()
    r = traductor.traducir(" ".join(sys.argv[1:]))
    traductor.guardar_cache()
    r["candidatos"] = r["candidatos"][:5]
    print(json.dumps(r, ensure_ascii=False, indent=1))
