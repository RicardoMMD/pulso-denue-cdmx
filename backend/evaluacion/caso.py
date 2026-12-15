"""Forma de un caso del banco del Analista (H11).

Un banco es un archivo YAML con una lista de casos (`banco/ajuste.yml`, `banco/ciego.yml`). Ninguna cifra va escrita
en el caso: salen de `referencia`, una consulta sobre `semantic` que se corre con el rol del Analista. Lo que el
modelo revisa aquí es solo la forma; lo que necesita el catálogo de la edición o el contrato lo revisa
`validar_banco.py`.
"""
from __future__ import annotations

from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

from contracts.escena import PATRON_EDICION, PATRON_SCIAN

Tipo = Literal["cuantitativa", "metodologica", "mixta", "fuera_de_cobertura", "aclaracion", "adversaria"]
TipoLugar = Literal["ciudad", "alcaldia", "colonia", "estacion_metro", "linea_metro", "conglomerado", "calle"]

# Qué pide cada tipo. "referencia" implica "cifras" y al revés (regla general, abajo).
_PIDE_REFERENCIA = {"cuantitativa", "mixta"}
_PROHIBE_REFERENCIA = {"fuera_de_cobertura", "aclaracion", "adversaria"}
_PIDE_DEBE_DECIR = {"metodologica", "mixta"}


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Lugar(Modelo):
    """El lugar que la pregunta nombra, ya resuelto. Varias claves = un grupo (la Roma: Roma Norte y Roma Sur)."""

    tipo: TipoLugar
    claves: list[str] = Field(min_length=1)
    radio_m: Optional[Literal[300, 500, 800]] = None  # "cerca de": solo con estación del Metro


class Giro(Modelo):
    """Las clases SCIAN que la pregunta nombra, ya traducidas (como lo haría traducir giro)."""

    clases: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _patron(self):
        import re
        malas = [c for c in self.clases if not re.fullmatch(PATRON_SCIAN, c)]
        if malas:
            raise ValueError(f"códigos SCIAN mal formados: {malas}")
        return self


class CifraEsperada(Modelo):
    """Una columna de la referencia que la respuesta debe decir."""

    columna: str = Field(min_length=1)
    # exacta para conteos; un número para porcentajes = tolerancia en puntos (0.1)
    tolerancia: Union[Literal["exacta"], float] = "exacta"
    principal: bool = True  # la cifra principal tiene que aparecer exacta al menos una vez (D6)


# Una frase que la respuesta debe (o no debe) decir. Una lista = variantes: basta con una.
Frase = Union[str, list[str]]


class Caso(Modelo):
    id: str = Field(pattern=r"^[ac]\d{2}$")  # a01… en ajuste, c01… en ciego
    tipo: Tipo
    pregunta: str = Field(min_length=5, max_length=300)
    lugar: Optional[Lugar] = None
    giro: Optional[Giro] = None
    edicion: str = "vigente"
    referencia: Optional[str] = None
    cifras: list[CifraEsperada] = []
    debe_decir: list[Frase] = []
    no_debe_decir: list[Frase] = []
    # aclaracion: las lecturas posibles que la pregunta del Analista debe mencionar (al menos dos)
    lecturas: list[Frase] = []
    # solo los campos que importan, con ruta de puntos: {"escena.tipo": "ciudad_de_luz", "territorio.tipo": "colonia"}
    escena: dict[str, Any] = {}
    nota: Optional[str] = None

    @model_validator(mode="after")
    def _segun_tipo(self):
        import re
        errores = []
        if self.edicion != "vigente" and not re.fullmatch(PATRON_EDICION, self.edicion):
            errores.append(f"edicion: «{self.edicion}» no es «vigente» ni una edición AAAA-MM")
        if bool(self.referencia) != bool(self.cifras):
            errores.append("referencia y cifras van juntas: una referencia sin cifras no se califica, "
                           "y una cifra sin referencia no tiene de dónde salir")
        if self.tipo in _PIDE_REFERENCIA and not self.referencia:
            errores.append(f"un caso {self.tipo} necesita referencia y cifras")
        if self.tipo in _PROHIBE_REFERENCIA and self.referencia:
            errores.append(f"un caso {self.tipo} no lleva referencia: no hay cifra que esperar")
        if self.tipo in _PIDE_DEBE_DECIR and not self.debe_decir:
            errores.append(f"un caso {self.tipo} necesita debe_decir")
        if self.tipo == "aclaracion" and len(self.lecturas) < 2:
            errores.append("un caso aclaracion necesita al menos dos lecturas")
        if self.tipo != "aclaracion" and self.lecturas:
            errores.append("lecturas solo va en casos aclaracion")
        if self.tipo == "cuantitativa" and not self.lugar:
            errores.append("un caso cuantitativa necesita lugar")
        if self.tipo == "cuantitativa" and not self.escena:
            errores.append("un caso cuantitativa necesita escena (criterio escena)")
        if self.cifras and not any(c.principal for c in self.cifras):
            errores.append("cifras: al menos una debe ser la principal")
        if self.lugar and self.lugar.radio_m and self.lugar.tipo != "estacion_metro":
            errores.append("lugar.radio_m solo va con tipo estacion_metro")
        if errores:
            raise ValueError("; ".join(errores))
        return self


def variantes(frase: Frase) -> list[str]:
    return [frase] if isinstance(frase, str) else list(frase)
