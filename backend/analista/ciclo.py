"""Ciclo de herramientas del Analista (H19a) con la API de Claude. Ciclo manual: aplica los límites de la síntesis y
graba cada consulta con sus filas, que es lo que el calificador necesita.

Límites (síntesis, "Límites de uso"): 6 llamadas a herramientas por pregunta, 2 reintentos de SQL, 200 filas por
consulta y un tope de tokens de salida. Al alcanzar uno, la herramienta responde con error y pide cerrar con
*responder*; la Respuesta lo anota en `limite_alcanzado`.
"""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import anthropic

from analista.cifras import sin_respaldo
from analista.herramientas import (buscar_metodologia, construir_escena, consultar_datos, resolver_lugar,
                                   traducir_giro)
from analista.prompt import BASE, EDICION_VIGENTE, FECHA_CORTE, RESPONDER, huella, sistema
from analista.respuesta import Consulta, Llamada, Respuesta, Uso, UsoModelo

# US$ por millón de tokens (tabla de la guía de la API, 3 nov 2026). Escritura de caché de 5 min = 1.25 × entrada.
PRECIOS = {
    "claude-sonnet-5-5": {"entrada": 2.00, "salida": 10.00, "cache_lectura": 0.10, "cache_escritura": 2.50},
    "claude-sonnet-5": {"entrada": 2.00, "salida": 10.00, "cache_lectura": 0.20, "cache_escritura": 2.50},
    "claude-opus-5-5": {"entrada": 4.00, "salida": 20.00, "cache_lectura": 0.20, "cache_escritura": 5.00},
    "claude-haiku-5-5": {"entrada": 0.10, "salida": 0.50, "cache_lectura": 0.01, "cache_escritura": 0.125},
}
BETA_FALLBACK = "server-side-fallback-2026-07-01"


@dataclass
class Config:
    experimento: str = "E00"
    modelo: str = "claude-sonnet-5-5"
    esfuerzo: str = "medium"
    max_llamadas: int = 6
    max_reintentos_sql: int = 2
    max_tokens: int = 16000
    max_turnos: int = 12          # tope duro de vueltas al modelo, por si algo no cierra
    herramientas: tuple[str, ...] = BASE   # en el orden en que entraron (plan, "Las herramientas")
    revisar_cifras: bool = False  # E05: antes de entregar, revisa que cada número salga de una consulta (D6)
    max_revisiones_cifras: int = 1

    def a_dict(self) -> dict:
        return {**self.__dict__, "herramientas": list(self.herramientas), "prompt": huella(self.herramientas)}


# Herramientas que no son consultar datos: nombre -> (definición, ejecutar(conn, entrada) -> dict)
OTRAS = {"resolver_lugar": (resolver_lugar.DEFINICION, resolver_lugar.ejecutar),
         "traducir_giro": (traducir_giro.DEFINICION, traducir_giro.ejecutar),
         "construir_escena": (construir_escena.DEFINICION, construir_escena.ejecutar),
         "buscar_metodologia": (buscar_metodologia.DEFINICION, buscar_metodologia.ejecutar)}



def commit() -> str:
    raiz = Path(__file__).resolve().parents[2]
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=raiz, capture_output=True, text=True).stdout
        sucio = subprocess.run(["git", "status", "--porcelain", "backend/analista"], cwd=raiz,
                               capture_output=True, text=True).stdout
        return h.strip() + ("-sucio" if sucio.strip() else "")
    except OSError:
        return "desconocido"


def dolares(usos: dict[str, UsoModelo]) -> float | None:
    total = 0.0
    for modelo, u in usos.items():
        p = PRECIOS.get(modelo)
        if p is None:
            return None
        total += (u.tokens_entrada * p["entrada"] + u.tokens_salida * p["salida"]
                  + u.tokens_cache_lectura * p["cache_lectura"] + u.tokens_cache_escritura * p["cache_escritura"]) / 1e6
    return round(total, 6)


@dataclass
class _Estado:
    consultas: list[Consulta] = field(default_factory=list)
    llamadas: list[Llamada] = field(default_factory=list)
    usos: dict[str, UsoModelo] = field(default_factory=dict)
    fallos_sql: int = 0
    limite: str | None = None

    def anotar_uso(self, respuesta) -> None:
        u = respuesta.usage
        m = self.usos.setdefault(respuesta.model, UsoModelo(modelo=respuesta.model))
        m.llamadas += 1
        m.tokens_entrada += u.input_tokens or 0
        m.tokens_salida += u.output_tokens or 0
        m.tokens_cache_lectura += getattr(u, "cache_read_input_tokens", 0) or 0
        m.tokens_cache_escritura += getattr(u, "cache_creation_input_tokens", 0) or 0


def _usar_consultar(estado: _Estado, conn, entrada: dict, config: Config) -> tuple[str, bool]:
    """Devuelve (texto para el modelo, es_error)."""
    usadas = sum(1 for l in estado.llamadas if l.herramienta != "responder")
    if usadas >= config.max_llamadas:
        estado.limite = estado.limite or "llamadas"
        return (f"Error: límite de {config.max_llamadas} consultas alcanzado. Responde ya con la herramienta "
                f"responder, con lo que tengas."), True
    if estado.fallos_sql > config.max_reintentos_sql:
        estado.limite = estado.limite or "reintentos_sql"
        return "Error: demasiadas consultas fallidas. Responde ya con la herramienta responder.", True
    consulta = consultar_datos.ejecutar(conn, entrada.get("sql", ""))
    estado.consultas.append(consulta)
    texto = consultar_datos.para_el_modelo(consulta)
    estado.llamadas.append(Llamada(herramienta="consultar_datos", entrada=entrada,
                                   salida=None if consulta.error else {"filas": len(consulta.filas)},
                                   error=consulta.error, consulta=len(estado.consultas) - 1))
    if consulta.error:
        estado.fallos_sql += 1
    return texto, bool(consulta.error)


def _usar_otra(estado: _Estado, conn, nombre: str, entrada: dict, config: Config) -> tuple[str, bool]:
    import json
    usadas = sum(1 for l in estado.llamadas if l.herramienta != "responder")
    if usadas >= config.max_llamadas:
        estado.limite = estado.limite or "llamadas"
        return (f"Error: límite de {config.max_llamadas} llamadas a herramientas alcanzado. Responde ya con la "
                f"herramienta responder, con lo que tengas."), True
    try:
        salida = OTRAS[nombre][1](conn, entrada)
    except Exception as e:  # una falla de la herramienta vuelve al modelo como error, no tumba la respuesta
        msg = " ".join(str(e).split())[:300]
        estado.llamadas.append(Llamada(herramienta=nombre, entrada=entrada, error=msg))
        return f"Error: {msg}", True
    for u in salida.pop("_usos", []):   # tokens de modelos que usa la herramienta (Haiku en traducir giro)
        m = estado.usos.setdefault(u["modelo"], UsoModelo(modelo=u["modelo"]))
        m.llamadas += 1
        m.tokens_entrada += u["entrada"]
        m.tokens_salida += u["salida"]
        m.tokens_cache_lectura += u["cache_lectura"]
        m.tokens_cache_escritura += u["cache_escritura"]
    estado.llamadas.append(Llamada(herramienta=nombre, entrada=entrada, salida=salida))
    return json.dumps(salida, ensure_ascii=False, default=str), False


def responder(pregunta: str, conn, client: anthropic.Anthropic, config: Config) -> Respuesta:
    inicio = time.monotonic()
    estado = _Estado()
    mensajes: list[dict] = [{"role": "user", "content": pregunta}]
    tools = [consultar_datos.DEFINICION] + [OTRAS[h][0] for h in config.herramientas if h in OTRAS] + [RESPONDER]
    texto_sistema = sistema(config.herramientas)
    final: dict | None = None
    recordado = False
    revisiones = 0

    for _ in range(config.max_turnos):
        r = client.beta.messages.create(
            model=config.modelo,
            max_tokens=config.max_tokens,
            # Marca de caché al final del prompt del sistema: es igual para todas las preguntas, así que la
            # comparten; la marca automática de abajo cubre la conversación de cada pregunta.
            system=[{"type": "text", "text": texto_sistema, "cache_control": {"type": "ephemeral"}}],
            tools=tools,
            messages=mensajes,
            thinking={"type": "adaptive"},
            output_config={"effort": config.esfuerzo},
            cache_control={"type": "ephemeral"},
            betas=[BETA_FALLBACK],
            fallbacks="default",
        )
        estado.anotar_uso(r)
        if r.stop_reason == "refusal":
            final = {"clase": "rechazo", "texto": "No puedo ayudar con esa pregunta."}
            break
        mensajes.append({"role": "assistant", "content": r.content})
        usos_herramienta = [b for b in r.content if b.type == "tool_use"]

        if not usos_herramienta:
            if r.stop_reason == "max_tokens":
                estado.limite = estado.limite or "tokens"
            if recordado:   # ya se le pidió cerrar con responder: se toma su texto tal cual
                texto = "\n".join(b.text for b in r.content if b.type == "text").strip()
                final = {"clase": "respondio", "texto": texto or "(sin respuesta)"}
                break
            mensajes.append({"role": "user", "content": "Termina llamando a la herramienta responder."})
            recordado = True
            continue

        resultados = []
        for b in usos_herramienta:
            if b.name == "responder":
                entrada = dict(b.input)
                sueltos = (sin_respaldo(entrada.get("texto", ""), pregunta, estado.consultas, estado.llamadas)
                           if config.revisar_cifras and revisiones < config.max_revisiones_cifras else [])
                if sueltos:
                    # No se entrega: se devuelve una vez para que calcule esos números en SQL o los quite (E05).
                    revisiones += 1
                    msg = (f"Estos números de tu texto no salen de ninguna consulta ni herramienta: "
                           f"{', '.join(sueltos)}. Si son sumas, restas o porcentajes, calcúlalos con una consulta "
                           f"(por ejemplo sum(...), a - b o round(100.0 * a / b, 1)); si no hacen falta, quítalos. "
                           f"Luego vuelve a llamar a responder.")
                    estado.llamadas.append(Llamada(herramienta="responder", entrada=entrada,
                                                   error="cifras sin consulta: " + ", ".join(sueltos)))
                    resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": msg, "is_error": True})
                    continue
                final = entrada
                estado.llamadas.append(Llamada(herramienta="responder", entrada=entrada))
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": "Entregado."})
            elif b.name == "consultar_datos":
                texto, es_error = _usar_consultar(estado, conn, dict(b.input), config)
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": texto, "is_error": es_error})
            elif b.name in OTRAS and b.name in config.herramientas:
                texto, es_error = _usar_otra(estado, conn, b.name, dict(b.input), config)
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": texto, "is_error": es_error})
            else:
                resultados.append({"type": "tool_result", "tool_use_id": b.id,
                                   "content": f"Error: no existe la herramienta {b.name}", "is_error": True})
        if final is not None:
            break
        mensajes.append({"role": "user", "content": resultados})

    if final is None:
        estado.limite = estado.limite or "llamadas"
        final = {"clase": "respondio", "texto": "(el Analista no cerró la respuesta dentro de los límites)"}

    return Respuesta(
        clase=final.get("clase", "respondio"),
        texto=final.get("texto") or "(vacío)",
        estado=construir_escena.ultimo_estado_valido(estado.llamadas),
        consultas=estado.consultas,
        herramientas=estado.llamadas,
        edicion=EDICION_VIGENTE,
        fecha_corte=FECHA_CORTE,
        costo=Uso(por_modelo=list(estado.usos.values()), dolares=dolares(estado.usos),
                  segundos=round(time.monotonic() - inicio, 2)),
        version=f"{config.experimento}@{commit()}",
        limite_alcanzado=estado.limite,
    )
