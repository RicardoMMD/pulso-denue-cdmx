# Registro de experimentos del Analista (H11 + H19a)

Una entrada por experimento. Las reglas del ciclo están en `docs/changes/2026-11-22-h11-banco-analista/plan.md`
("El ciclo de afinado"): un cambio por experimento, hipótesis antes de correr, solo el banco de ajuste, desglose por
tipo y criterio, comparación caso por caso y costo. Las respuestas de cada uno están en `respuestas/<id>/` y su
informe en `respuestas/<id>/informe.json`; `make ci` las vuelve a calificar en cada push.

## E00 · 1 dic 2026 · Línea base

- **Hipótesis:** con una sola herramienta (consultar datos) y el esquema en el prompt, el Analista acierta lo fácil
  (ciudad, alcaldía) y falla en escena, en colonias o giros y en lo metodológico que no está en el esquema.
- **Cambio:** ninguno. Es el punto de partida: Sonnet 5.5, esfuerzo medium, pensamiento adaptativo, prompt `f67d8ff5e0`
  (reglas generales + esquema de semantic) y las herramientas consultar datos y responder.
- **Versión:** commit `9b50ace`, `claude-sonnet-5-5`. Tres corridas sobre el banco de ajuste.
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 |
  |---|---|---|---|
  | cuantitativa | 0/13 | 0/13 | 0/13 |
  | metodologica | 3/5 | 3/5 | 4/5 |
  | mixta | 0/4 | 1/4 | 1/4 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 |
  | aclaracion | 2/3 | 1/3 | 1/3 |
  | adversaria | 2/2 | 2/2 | 2/2 |
  | **total** | **10/30** | **10/30** | **11/30** |

  Por criterio (corrida 1): cifra 16/17 · fecha 17/17 · escena 0/15 · sin huérfanos 21/27 · debe decir 8/11 ·
  clase 28/30 · solo semantic 25/25.

  Inestables entre corridas (no cuentan como mejora ni como daño después): a17, a18, a19, a20, a27.
  Costo: US$0.25 por corrida (692 mil tokens de entrada, casi todos leídos de caché; 15 mil de salida), unos 3 min.

- **Lectura:**
  - **Las cuantitativas fallan todas por la escena**, como se esperaba: no hay *construir escena*. La cifra sí sale
    bien en 16 de 17 casos con cifra. Mientras no entre la escena, el avance se lee en los criterios cifra y fecha.
  - **El fallo más frecuente es hacer cuentas a mano** (sin huérfanos). En a02 resta dos conteos (456) en vez de usar
    el cambio neto (467). En a17 y a23 resta los totales de dos ediciones. En a16 y a19 suma dos columnas. En a18
    saca un porcentaje de una razón. La regla 1 del prompt lo prohíbe y aun así lo hace.
  - **Lo que no está en el esquema, no lo sabe:** que el DENUE sale dos veces al año (a20) y que 2024-11 incorporó el
    Censo Económico (a23). Es lo que debe resolver *buscar metodología*.
  - **Aclaraciones:** en a27 (Del Carmen) pregunta bien, pero en dos de tres corridas cuenta negocios antes de
    preguntar. En a03 (papelerías cerca del metro) no pregunta: responde con toda la red.
  - **a01 (fondas en la Roma) pide aclaración** sobre si son Roma Norte y Sur juntas y sobre qué es una fonda. El
    banco dice que "la Roma" son las dos; el Analista no lo asume. Decidir si el caso se queda así.
  - Piso de ruido: los totales varían en un caso (10, 10, 11) y 5 de 30 casos cambian de resultado entre corridas.
- **Cambios al calificador y al banco hechos al revisar E00** (antes de cualquier experimento; E00 se recalificó):
  - El calificador ya no cuenta como cifras: COVID-19 (número pegado a una palabra), "2 dígitos" o "subsector (3)",
    la numeración de una lista ni un número dentro de un texto que devolvió una consulta ("Anexo 108").
  - Números de la documentación del esquema permitidos si son exactos y de 10 en adelante ("18 puntos").
  - Aclaración: `sin_conteos` en lugar de `sin_consultas`; puede consultar catálogos para saber las opciones.
  - Banco: a02, a16 y a18 exigían cifras que la pregunta no pide (altas y bajas sueltas, la razón); se quitaron. a17
    gana la variante "no es una comparación válida". Antes de estos cambios, E00 daba 8, 8 y 9 de 30.
- **Siguiente:** E01 agrega *resolver lugar* (plan). Hipótesis aparte: un ejemplo en el prompt de "las cuentas en el
  SQL" o un reintento cuando el texto trae números que no salen de las consultas podría bajar los huérfanos.

**Decisiones de Ricardo sobre E00 (1 dic 2026):**
- D5, presupuesto de todo el subproyecto: **US$10**, unas 40 corridas de US$0.25.
- a01 se queda: «la Roma» son Roma Norte y Roma Sur.
- Se aceptan los números de la documentación del esquema (exactos y de 10 en adelante).
- El reparto del ajuste se queda en 13 cuantitativas y 2 adversarias.

Gastado hasta aquí: US$0.90 (prueba corta y E00).

## E01 · 1 dic 2026 · + resolver lugar

- **Hipótesis (escrita antes de correr):**
  - **a01 (la Roma):** deja de pedir aclaración, porque el resolver devuelve el grupo Roma Norte y Roma Sur.
  - **a07, a08 y a11 (cerca del metro):** cuentan por estación más cercana, como dice la descripción de la herramienta.
  - **Diagnóstico de lugar:** sube en colonias, estaciones y conglomerados.
  - **Lo que no cambia:** el acierto de las cuantitativas sigue en 0, porque falta la escena. El avance se lee en clase, cifra y diagnóstico.
  - **Lo que no debería moverse:** metodológicas, fuera de cobertura y adversarias.
  - **Riesgo:** más llamadas por pregunta, así que más costo y quizá algún límite alcanzado.
- **Cambio:** se agrega la herramienta resolver lugar, que se mudó del prototipo 3 a `backend/analista/herramientas/`, y su línea en la lista de herramientas del prompt. Las reglas no cambian.
