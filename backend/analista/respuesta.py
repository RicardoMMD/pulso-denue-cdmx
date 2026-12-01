"""La respuesta del Analista (H19a). BORRADOR para acordar con Ricardo (paso 4 del plan de H11 + H19a).

Es lo que el calificador lee y lo que H19b guardará tal cual como panel, así que lleva todo lo necesario para
auditar una respuesta sin volver a llamar al modelo ni a la base: qué dijo, qué consultó, qué devolvió cada
consulta y cuánto costó.
"""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Clase = Literal["respondio", "aclaracion", "fuera_de_cobertura", "rechazo"]


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Consulta(Modelo):
    """Una consulta que el Analista ejecutó con *consultar datos*. De aquí salen las cifras permitidas."""

    sql: str                                   # tal como se ejecutó (después de validarla con sqlglot)
    parametros: dict[str, Any] = {}
    columnas: list[str] = []
    filas: list[list[Any]] = []                # hasta 200; las cifras del texto deben salir de aquí
    truncada: bool = False                     # True si había más de 200 filas
    error: Optional[str] = None                # el error de PostgreSQL o del validador, si falló
    ms: int = 0


class Llamada(Modelo):
    """Una llamada a cualquier herramienta, en orden. Las consultas también aparecen aquí (con su índice)."""

    herramienta: Literal["consultar_datos", "resolver_lugar", "traducir_giro", "construir_escena",
                         "buscar_metodologia", "responder"]
    entrada: dict[str, Any]
    salida: Any = None
    error: Optional[str] = None
    consulta: Optional[int] = None             # índice en Respuesta.consultas, si fue consultar_datos


class UsoModelo(Modelo):
    modelo: str                                # id exacto del modelo, p. ej. claude-sonnet-5-5
    llamadas: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    tokens_cache_lectura: int = 0
    tokens_cache_escritura: int = 0


class Uso(Modelo):
    por_modelo: list[UsoModelo] = []           # más de uno si, por ejemplo, Haiku clasifica antes
    dolares: Optional[float] = None            # calculado con la tabla de precios vigente al correr
    segundos: float = 0.0


class Respuesta(Modelo):
    clase: Clase                               # la declara el modelo con la herramienta final `responder` (D7)
    texto: str = Field(min_length=1)
    estado: Optional[dict] = None              # estado de escena; ya validado con contracts.validar
    consultas: list[Consulta] = []
    herramientas: list[Llamada] = []
    edicion: str                               # la edición contra la que se respondió
    fecha_corte: str
    costo: Uso
    version: str                               # commit del Analista + nombre del experimento (p. ej. "E03@5640bce")
    limite_alcanzado: Optional[Literal["llamadas", "reintentos_sql", "tokens"]] = None
