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
- **Versión:** commit `714637e`, `claude-sonnet-5-5`, prompt `ed2e229ca1`. Se corrieron 3 corridas porque la primera parecía ganar (D8).
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E00 |
  |---|---|---|---|---|
  | cuantitativa | 0/13 | 0/13 | 0/13 | 0, 0, 0 |
  | metodologica | 3/5 | 4/5 | 3/5 | 3, 3, 4 |
  | mixta | 2/4 | 2/4 | 2/4 | 0, 1, 1 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 3/3 | 3/3 | 2, 1, 1 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **13/30** | **14/30** | **13/30** | 10, 10, 11 |

  **Por criterio**, contra E00:
  - clase: 30/30 en las tres corridas (E00 tenía 28/30).
  - sin conteos: 3/3 (E00 tenía 1/3 o 2/3).
  - sin huérfanos: 24 a 25 de 27 (E00 tenía 21 a 25).
  - diagnóstico de lugar: 8 casos con el lugar correcto en la corrida 1 (E00 tenía 4 o 5).

  **Caso por caso (D8):**
  - Arreglado: a03 (papelerías cerca del metro); ahora pregunta qué estación.
  - Roto: a21 (qué es el SCIAN). En una de tres corridas dice «7 macrosectores» sin consultarlo. Es un número suelto de redacción, no un efecto del lugar.
  - Los cinco casos que eran inestables en E00 no cuentan. Aun así, cuatro de ellos (a17, a18, a19 y a27) ahora aciertan en las tres corridas.

  **Inestables:** bajan de 5 a 2 (a20 y a21).
  **Costo:** US$0.28 por corrida, unos 3 min. E01 completo costó US$0.83. Gastado hasta aquí: US$1.73 de US$10.
- **Lectura:**
  - **La hipótesis se cumple en lo que mide:**
    - a01 toma las dos Romas y ya no pide aclaración.
    - a07, a08 y a11 cuentan por estación más cercana.
    - El diagnóstico de lugar casi se duplica.
    - Las aclaraciones pasan a 3 de 3, porque el resolver dice «ambiguo» y el modelo pregunta sin contar.
  - **El acierto de las cuantitativas sigue en 0 por la escena**, como se esperaba.
  - **a01 ahora falla por el giro:** cuenta los nombres con «fonda» (15) o solo la clase 722511 (419), cuando el glosario dice 722511 más 722518. Le toca a traducir giro (E02).
  - **Los huérfanos que bajaron en a17, a18 y a19** (cuentas a mano) no tienen una explicación clara con este cambio. Que en E00 fueran inestables dice justamente eso: no se pueden atribuir a resolver lugar.
  - **D8 al pie de la letra no deja adoptar E01** (uno arreglado, uno roto). Se propone adoptarlo: el roto es inestable por una frase ajena al cambio, y el beneficio esperado está en los criterios. Decide Ricardo.

**Decisiones de Ricardo sobre E01 (13 dic 2026):**
- **E01 se adopta.** Resolver lugar queda en el Analista.
- **D8 se afina con el «roto débil».** Un caso que acertaba en todas las corridas de la base y ahora falla en menos
  de la mitad (1 de 3) es un roto débil: se revisa su causa y, si no tiene que ver con el cambio, no bloquea. Un roto
  que falla en 2 o 3 de 3, o en la única corrida, sí bloquea. El informe los lista aparte (`rotos_debiles`).
- **«7 macrosectores» y «siete macrosectores» valen lo mismo.** a21 falló en la corrida 1 solo por escribir el
  número con cifra; con letra el calificador no lo leía. Ahora una tabla `HECHOS_DEL_PORTAL` en `numeros.py` acepta
  el valor correcto junto a su sustantivo («8 macrosectores» y «7 papelerías» siguen siendo huérfanos). No se leen los
  números con letra en general: en E00 y E01 hay «dos ediciones», «cuatro colonias» y «dos fuentes» que darían
  huérfanos falsos. Límite anotado: un «ocho macrosectores» equivocado no se detecta.
- **Recalificación** (cambió solo a21 de E01; E00 queda igual): E01 da **14, 14 y 13 de 30**, sin huérfanos 25/27
  en las tres corridas. Contra E00: arreglado a03, **0 rotos** y 0 rotos débiles. Inestables: solo a20.
- **Orden siguiente:** antes de traducir giro se carga la edición 11/2026 (H07) y se repite E01 sobre ella como
  **E02** (el único cambio es la edición), para medir el ruido nuevo. Traducir giro pasa a ser **E03**.
- **Cada experimento se califica con la edición de sus respuestas**, no con la más reciente, para que cargar la
  11/2026 no cambie la calificación de E00 y E01.

Gastado hasta aquí: US$1.73 de US$10.

## E02 · 14 dic 2026 · E01 sobre la edición 11/2026

- **Hipótesis (escrita antes de correr):**
  - **El único cambio es la edición.** La 11/2026 es la vigente (H07). El prompt cambia solo en la línea de la edición
    vigente, y las cifras esperadas salen de `esperado/2026-11.json` (18 de 28 cambian poco frente a 2026-05).
  - **El acierto por tipo y por criterio se queda dentro del ruido de E01** (13 a 14 de 30; cifra 16/17, fecha 17/17,
    clase 30/30). Las cuantitativas siguen en 0 por la escena.
  - **Casos que podrían moverse por los datos:** a02 y a16 (altas y bajas), porque la 11/2026 tiene muchas menos
    altas que la 05/2026 (1 019 contra 9 538) y el modelo podría explicarlo distinto; y a17 (comparar ediciones).
  - **Riesgo:** que el modelo siga citando la fecha 2026-05-20 de memoria del esquema anterior. No debería, porque el
    esquema del prompt ya dice 2026-11-25.
- **Para qué sirve:** es la nueva línea base de los experimentos que siguen (E03, traducir giro). Sus casos inestables
  sustituyen a los de E00 como piso de ruido. La comparación contra E01 cruza ediciones: arreglados y rotos mezclan
  datos y ruido, así que no se usa para adoptar nada.
- **Versión:** commit `825860e`, `claude-sonnet-5-5`, mismas herramientas que E01 (consultar datos y resolver lugar).
  Tres corridas.
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E01 |
  |---|---|---|---|---|
  | cuantitativa | 0/13 | 0/13 | 0/13 | 0, 0, 0 |
  | metodologica | 4/5 | 3/5 | 4/5 | 4, 4, 3 |
  | mixta | 1/4 | 1/4 | 1/4 | 2, 2, 2 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **13/30** | **12/30** | **13/30** | 14, 14, 13 |

  Por criterio: cifra 15/17 (E01: 16/17) · fecha 17/17 · clase 30/30 · sin huérfanos 25 a 26 de 27 · escena 0/15.
  Contra E01: arreglados ninguno, roto a17, rotos débiles ninguno. **Inestables: solo a20.**
  Costo: US$0.28 por corrida, unos 2.5 min. E02 completo costó US$0.85. **Gastado hasta aquí: US$2.58 de US$10.**
- **Lectura:**
  - **La hipótesis se cumple en lo general:** el total se queda dentro del ruido y el modelo cita la fecha nueva
    (2026-11-25) en todos los casos con cifra. Lo que baja se explica por dos casos, y ninguno es un efecto del modelo
    ante la edición nueva.
  - **a17 (mayo contra noviembre de 2024) falla en las tres corridas por cuentas a mano:** resta los totales de las
    dos ediciones (476,093 − 458,216 = 17,877) en lugar de consultar el cambio neto. La cifra es correcta y dice que
    no es comparable, pero el número no sale de una consulta. La pregunta es sobre 2024, así que el cambio de edición
    no la toca: era inestable en E00 y en E01 acertó tres veces de suerte. Es el fallo más frecuente desde E00 y el
    candidato para el experimento de "las cuentas en el SQL".
  - **a16 («¿cuántos negocios abrieron en el último año?») quedó mal planteado con la 11/2026.** Su referencia toma el
    cambio entre la edición anterior y la vigente. Con la 05/2026 eso era un año (no hay 11/2025); con la 11/2026 son
    seis meses, y el banco espera 1,019 altas. El Analista contó 10,627 establecimientos con fecha de alta en los
    últimos 12 meses, dio aparte las 845 nuevas y 174 reaparecidas del semestre y aclaró que son altas y no aperturas:
    razonó mejor que el banco. Hay que corregir el caso (decide Ricardo) y recalificar.
  - **El piso de ruido baja:** con la 11/2026 solo a20 cambia entre corridas (en E00 eran 5 casos).
- **Siguiente:** corregir a16, recalificar E01 y E02, y seguir con E03 (traducir giro) contra E02.

**Decisiones de Ricardo sobre E02 (14 dic 2026):**
- **a16 se lee por fecha de alta.** «¿Cuántos negocios abrieron en el último año?» cuenta ahora los establecimientos
  de la edición con fecha de alta en los 12 meses previos a su fecha de corte: 10,627 en 2026-11 y 9,625 en 2026-05.
  Comprobado por un segundo camino en los CSV de INEGI (10,628 y 9,627; la diferencia son los puntos fuera de la
  ciudad que `semantic` excluye). El segundo grupo de `debe_decir` pide decir el criterio («fecha de alta», «últimos
  12 meses»). Al primer grupo se agregaron «altas en el directorio», «posterior a su apertura» y «apertura real»,
  vistas en E02: dicen lo mismo que «altas en el registro». Se anota porque se agregaron después de ver respuestas.
- **Recalificación:** solo cambia a16, que sigue en fallo en E00, E01 y E02 (por la escena en todos; en E00 y E01
  además por la cifra, porque respondieron con la lectura anterior). Totales sin cambio: E00 10, 10, 11; E01 14, 14,
  13; E02 13, 12, 13.
- **Edición de comparación del portal (D1 de H07): 05/2026**, la inmediata anterior.

## E03 · 14 dic 2026 · + traducir giro

- **Hipótesis (escrita antes de correr):**
  - **a01 (fondas en la Roma) acierta la cifra (492):** el glosario devuelve 722511 y 722518 como grupo. En E02
    falla en las tres corridas porque cuenta solo una clase o busca «fonda» en el nombre.
  - **El diagnóstico de clases sube** en los 7 casos con giro (a01, a03, a05, a06, a08, a11, a14): las clases se leen
    de la salida de la herramienta, que es exacta. En E02 acertaba entre 3 y 4 de 7 por corrida.
  - **Lo que no cambia:** las cuantitativas siguen en 0 por la escena; metodológicas, fuera de cobertura y
    adversarias no deberían moverse. a03 (papelerías cerca del metro) sigue pidiendo aclaración.
  - **Riesgo:** una llamada más en los casos con lugar y giro (a08, a11, a14) puede acercarlos al límite de 6
    llamadas. El costo sube poco (Haiku, centavos) y la primera pregunta tarda ~12 s más por cargar el modelo.
- **Cambio:** se agrega la herramienta traducir giro, mudada de `traducir-giro/` a `backend/analista/herramientas/`,
  y su línea en la lista de herramientas del prompt. Las reglas no cambian. Su descripción dice que el código va en
  `establecimiento.clase_scian_2023`. Se compara contra E02 (misma edición).
- **Versión:** commit `34e578f`, `claude-sonnet-5-5`, herramientas consultar datos, resolver lugar y traducir giro.
  Se corrieron 3 corridas porque la primera ganaba en los criterios que el cambio debía mover (D8).
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E02 |
  |---|---|---|---|---|
  | cuantitativa | 0/13 | 0/13 | 0/13 | 0, 0, 0 |
  | metodologica | 4/5 | 3/5 | 3/5 | 4, 3, 4 |
  | mixta | 0/4 | 0/4 | 2/4 | 1, 1, 1 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **12/30** | **11/30** | **13/30** | 13, 12, 13 |

  **Por criterio**, contra E02:
  - **cifra: 17/17 en las tres corridas** (E02: 15/17). a01 da las 492 fondas de la Roma.
  - **diagnóstico de clases: 6, 6 y 7 de 7** casos con giro (E02: 3, 2 y 3).
  - sin huérfanos: 24, 22 y 23 de 27 (E02: 25, 26 y 25).
  - escena sigue en 0/15.

  **Caso por caso (D8):** arreglados ninguno; **roto a18** (falla en 2 de 3); **rotos débiles a19 y a21** (1 de 3).
  Inestables: a17, a18, a19 y a21.
  **Costo:** US$0.28 por corrida, unos 2.5 min. E03 completo costó US$0.83. **Gastado hasta aquí: US$3.41 de US$10.**
- **Lectura:**
  - **La hipótesis se cumple en lo que mide:** cifra y clases suben y se sostienen en las tres corridas. Ninguna
    cuantitativa puede pasar a acierto mientras falte la escena, así que D8 no puede ver casos arreglados.
  - **Los tres rotos fallan por números sin consulta, y ninguno usó traducir giro:**
    - a18 (DENUE contra Censo en Cuauhtémoc) convierte una razón de 1.071 en «7.1 % más», a mano. Ya era inestable
      en E00 por lo mismo.
    - a19 suma fijos y semifijos a mano (443,181 + 20,557 = 463,738).
    - a21 escribe «por ejemplo 46 comercio al por menor»: es el código de un sector, no una cifra. Falso positivo del
      calificador (solo reconoce «sector 46»).
  - **Lo que sí viene de traducir giro:** cuando la herramienta devuelve un grupo de clases, el modelo consulta una
    fila por clase y suma a mano (a01: 425 + 67 = 492, en 2 de 3 corridas). La cifra es correcta, pero rompe la
    regla 1. No cambia el acierto de a01 (falla por la escena).
  - **Las cuentas a mano son ya el fallo más frecuente** (a01, a10, a16, a17, a18, a19, a23). Es el candidato más claro
    para un experimento propio.
  - **a17 falla en la corrida 1 por un falso positivo del calificador:** «no se puede decir que cerraron 17,877
    negocios» es la cautela correcta, pero `no_debe_decir` solo busca la palabra.
  - **D8 al pie de la letra no deja adoptar E03** (0 arreglados, 1 roto). Se propone adoptarlo, como E01: el roto y los
    débiles no usan la herramienta, y el beneficio esperado está en los criterios. Decide Ricardo.

**Decisiones sobre E03 (14 dic 2026; Ricardo delegó: «continúa con lo que a ti te parezca»):**
- **E03 se adopta.** Traducir giro queda en el Analista. D8 al pie de la letra no lo deja (0 arreglados, a18 roto), pero
  el roto y el débil no usan la herramienta y fallan por cuentas a mano; ninguna cuantitativa puede pasar a acierto
  antes de la escena. Mismo criterio que E01.
- **Dos arreglos al calificador**, con prueba cada uno:
  - Un código de sector seguido del nombre de su sector («46 comercio al por menor») no es cifra. Solo el código
    correcto con la primera palabra de su nombre, según `dbt/seeds/ref_scian_sector.csv`.
  - `no_debe_decir` respeta la negación: una frase no cuenta si en las seis palabras anteriores de su oración hay
    «no», «ni», «nunca», «sin» o «tampoco» («no se puede decir que cerraron»).
- **Recalificación:** solo cambian a17 (corrida 1) y a21 (corrida 3) de E03, que pasan a acierto. E00, E01 y E02
  quedan igual. **E03: 13, 11 y 14 de 30.** Contra E02: roto a18 (2 de 3), roto débil a19; a21 deja de ser roto.
- **Orden siguiente:** E04, construir escena, porque sin ella ninguna cuantitativa puede acertar y D8 no puede ver
  casos arreglados. Después, un experimento para las cuentas a mano, que ya es el fallo más frecuente.

## E04 · 14 dic 2026 · + construir escena

- **Hipótesis (escrita antes de correr):**
  - **Las cuantitativas aciertan por primera vez.** En E03 fallan las 13 solo por la escena (cifra 17/17, clases
    6-7 de 7). Con la escena, deberían acertar las que piden escena ciudad_de_luz sin detalles finos (a01, a04,
    a05, a06, a14, a15): se espera de 5 a 9 de 13. Las que piden campos finos (a07 radio 500, a09 ranking, a10
    clave de conglomerado, a12 modo línea, a13 presencia digital) son las de más riesgo.
  - **El criterio escena pasa de 0/15 a la mayoría.** El validador ya probó que el modelo corrige solo con los
    errores que le devuelve (prueba corta: a08 falló una vez y validó en el segundo intento).
  - **Lo que no cambia:** metodológicas, fuera de cobertura, aclaraciones y adversarias (no llevan escena).
  - **Riesgos:** el límite de 6 llamadas en los casos con lugar, giro, consulta y escena (a08, a11, a14), sobre todo
    si la escena necesita un reintento; más turnos dan más ocasiones de cuentas a mano; el costo sube a unos
    US$0.40-0.45 por corrida porque el esquema del contrato (≈5 mil tokens) va en cada llamada.
- **Cambio:** se agrega la herramienta construir escena (`backend/analista/herramientas/construir_escena.py`): el
  modelo escribe el estado con el esquema del contrato como entrada y `contracts.validar` lo revisa en los tres
  niveles con las referencias de su edición; la respuesta guarda el último estado válido. Su línea en el prompt; las
  reglas no cambian. Se compara contra E03.
- **Versión:** commit `c6c3f85`, `claude-sonnet-5-5`, herramientas consultar datos, resolver lugar, traducir giro y
  construir escena. Tres corridas: la primera ganaba con claridad (D8).
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E03 |
  |---|---|---|---|---|
  | cuantitativa | 11/13 | 10/13 | 11/13 | 0, 0, 0 |
  | metodologica | 4/5 | 4/5 | 4/5 | 4, 3, 3 |
  | mixta | 0/4 | 2/4 | 1/4 | 0, 0, 2 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **23/30** | **24/30** | **24/30** | 13, 11, 14 |

  Por criterio: **escena 12, 13 y 14 de 15** (E03: 0/15) · cifra 17, 17 y 16 de 17 · sin huérfanos 24, 25 y 23 de 27.
  **Caso por caso (D8): arreglados a04, a05, a06, a07, a08, a11, a12, a13, a14 y a15; rotos ninguno.** Inestables:
  a01, a02 y a18. **Costo:** US$0.45 por corrida, unos 4 min. E04 completo costó US$1.36.
  **Gastado hasta aquí: US$4.77 de US$10.**
- **Lectura:**
  - **La hipótesis se queda corta:** se esperaban de 5 a 9 cuantitativas y aciertan 10 u 11 de 13, incluidas las de
    campos finos que se veían riesgosas (a07 radio 500, a12 modo línea, a13 presencia digital). El validador hace el
    trabajo: cuando el estado no valida, el modelo lo corrige con el mensaje que recibe (a09 lo corrigió dos veces).
  - **Ningún caso llegó al límite de 6 llamadas.** El riesgo previsto no se dio.
  - **Lo que falla ahora:**
    - a09 («¿qué estación tiene más negocios?»): elige bien el ranking, pero pone como territorio la estación ganadora
      en vez de la ciudad. La descripción de la herramienta no dice que el ranking va con territorio ciudad.
    - a10 (Mercado Sonora) falla en las tres por un número sin consulta (387); en la corrida 1 además no armó escena.
    - Las mixtas siguen bajas por números sin consulta (a16, a17, a18) y por la cautela (a16, a17).
    - a23 (por qué cambió tanto 2024-11) no dice que incorporó el Censo Económico: le toca a buscar metodología.
  - **Las cuentas a mano son ahora el fallo principal:** explican casi todo lo que falla fuera de a09 y a23.
- **Decisión (14 dic 2026, por delegación de Ricardo): E04 se adopta.** Cumple D8 al pie de la letra.
- **Siguiente:** E05, las cuentas en el SQL (un ejemplo en el prompt de cómo calcular sumas, restas y porcentajes en
  la consulta, para a10, a16, a17, a18 y a19). Después, buscar metodología (a20, a23) y una línea sobre el territorio
  del ranking (a09).

**Decisiones de Ricardo (14 dic 2026), para corregir lo que falla en E04:**
- **D5, presupuesto del subproyecto: sube a US$15** (gastado: US$4.77).
- Orden: E05 revisión de cifras al responder; E06 buscar metodología, con notas que redacta Claude y revisa Ricardo
  antes de correr; E07 territorio del ranking. Después, el repaso en `laboratorio/analista.html`.

## E05 · 14 dic 2026 · + revisión de cifras al responder

- **Hipótesis (escrita antes de correr):**
  - **Sin huérfanos sube de 23-25 a 26-27 de 27.** Cuando el modelo llama a responder, el sistema le devuelve una
    vez los números sin respaldo. En la prueba corta (a10, a18) los dos se corrigieron al primer reintento.
  - **a10 y a18 pasan de fallo a acierto**, y las mixtas suben (a16, a17 dependen también de la cautela).
  - **Riesgos:** el modelo puede quitar cifras que el banco sí pide en lugar de calcularlas (en la prueba corta
    quitó las dos); hay que vigilar el criterio cifra. Un turno más en los casos que se devuelven sube un poco el costo.
  - **Lo que no cambia:** escena, clases y los casos que ya acertaban.
- **Cambio:** la regla D6 se muda del calificador al Analista (`analista/cifras.py`, antes `evaluacion/numeros.py`),
  y los dos la usan. Con `revisar_cifras`, el ciclo revisa el texto de responder con `sin_respaldo` y, si hay números
  sueltos, lo devuelve una vez con el mensaje de calcularlos en SQL o quitarlos. Prompt y herramientas, como E04.
  Se compara contra E04.
- **Versión:** commit `f690c6a`, `claude-sonnet-5-5`, mismas herramientas que E04 más `revisar_cifras`. Tres corridas.
  La primera se cortó a la mitad porque se acabó el crédito de la API; se completó con el mismo commit al recargar.
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E04 |
  |---|---|---|---|---|
  | cuantitativa | 12/13 | 11/13 | 11/13 | 11, 10, 11 |
  | metodologica | 4/5 | 4/5 | 4/5 | 4, 4, 4 |
  | mixta | 1/4 | 2/4 | 1/4 | 0, 2, 1 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 2/3 | 3/3 | 3, 3, 3 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **25/30** | **24/30** | **24/30** | 23, 24, 24 |

  Por criterio: **sin huérfanos 27/27 en las tres corridas** (E04: 24, 25, 23) · cifra 17, 16 y 16 de 17 · escena 13/15.
  La revisión devolvió 10 de 90 respuestas; en todas, la respuesta final quedó con sus cifras respaldadas.
  **Caso por caso (D8):** arreglados ninguno; rotos ninguno; roto débil a03. Inestables: a01, a02, a03, a10, a16,
  a17 y a18. **Costo:** US$0.49 por corrida. **Gastado hasta aquí: unos US$6.50 de US$15** (con las pruebas cortas).
- **Lectura:**
  - **La hipótesis se cumple:** ningún número sin respaldo en 90 respuestas. Cuando la revisión devuelve una
    respuesta, el modelo casi siempre vuelve a consultar con la cuenta en el SQL (a01: «425, 67 y 492» pasan a una
    consulta con `sum(count(*)) over ()`), y a veces quita el número.
  - **El riesgo de quitar cifras útiles no se ve:** el criterio cifra baja en a18, pero ahí el modelo da el total de
    la alcaldía (67,715) y no la cifra en el alcance del Censo (67,210), con o sin revisión (en la corrida 3 la
    revisión no actuó, y en E04 ya pasaba).
  - **a03 (roto débil)** es una aclaración que no nombra «toda la red»: no tiene números, la revisión no la toca.
  - **a10 se vuelve inestable** (2 de 3): la cuenta del Mercado Sonora queda bien; falla una escena.
  - **Lo que queda:** a09 (territorio del ranking, E07), a23 (Censo Económico, E06) y la cautela de las mixtas.
- **Decisión (14 dic 2026, por delegación de Ricardo): E05 se adopta.** Cumple D8 al pie de la letra.

## E06 · 14 dic 2026 · + buscar metodología

- **Hipótesis (escrita antes de correr):**
  - **a23 (por qué no comparar mayo con noviembre de 2024) acierta:** la nota del cambio de fuente dice que la
    11/2024 incorporó los Censos Económicos 2024 y pasó a SCIAN 2023. Falla en las tres corridas de E05 por no
    mencionar el Censo Económico.
  - **a20 (cada cuándo se actualiza) se sostiene o mejora:** la nota dice que INEGI publica en mayo y noviembre.
  - **La cautela de las mixtas mejora** (a02, a16, a17): las notas de ediciones comparables y de altas y bajas.
  - **Lo que no cambia:** cuantitativas, escena y cifras. Riesgo: una llamada más en preguntas con cifra si el
    modelo busca metodología por cautela, lo que acerca al límite de 6 llamadas; y un costo algo mayor.
- **Cambio:** se agrega la herramienta buscar metodología (`backend/analista/herramientas/buscar_metodologia.py`)
  sobre `backend/analista/metodologia/notas.md` (diez notas con fuente, revisadas por Ricardo el 14 dic 2026), y su
  línea en el prompt. Lo demás como E05 (con la revisión de cifras). Se compara contra E05.
- **Versión:** commit `a48dd9b`, `claude-sonnet-5-5`, herramientas de E05 más buscar metodología, con la revisión
  de cifras. Tres corridas.
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E05 |
  |---|---|---|---|---|
  | cuantitativa | 11/13 | 11/13 | 11/13 | 12, 11, 11 |
  | metodologica | 5/5 | 5/5 | 5/5 | 4, 4, 4 |
  | mixta | 2/4 | 0/4 | 1/4 | 1, 2, 1 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 3/3 | 3/3 | 2/3 | 3, 2, 3 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **26/30** | **24/30** | **24/30** | 25, 24, 24 |

  Por criterio: debe_decir 10, 10 y 9 de 11 (E05: 8, 9, 9) · escena 12, 11 y 12 de 15 (E05: 13) · cifra 16, 15 y 16
  de 17 · sin huérfanos 27/27. **D8: arreglado a23; rotos ninguno; roto débil a05.** Inestables: a01, a03, a05, a16
  y a18. La herramienta se usó en 9 casos de la corrida 1 (las metodológicas y las mixtas). **Costo:** US$0.59 por
  corrida (la primera, US$0.72, escribió la caché de un prefijo nuevo). **Gastado hasta aquí: unos US$8.30 de US$15.**
- **Lectura:**
  - **La hipótesis se cumple en lo que mide:** las metodológicas pasan a 5/5 en las tres corridas; a23 ya menciona
    el Censo Económico 2024.
  - **Dos efectos no previstos:**
    - **a17 deja de dar la cifra** en las tres corridas: da los dos totales y explica que no son comparables, pero ya
      no la diferencia. La revisión de cifras le devuelve la resta hecha a mano y, con la nota que dice que la
      comparación «no es válida», prefiere quitarla en vez de calcularla en el SQL. El banco pide la cifra con la
      cautela. Era inestable en E05, así que D8 no lo cuenta.
    - **La escena se abandona más:** en a02 la llamada extra lo llevó una vez al límite de 6 y, en las otras dos, el
      modelo respondió sin reintentar tras una escena no válida. Lo mismo en a01 y a05. Es un patrón que viene de
      E04: el modelo recibe el error de la escena y a veces responde sin corregirla.
  - **Lo que queda:** a09 (E07); un recordatorio para corregir la escena antes de responder, como la revisión de
    cifras (candidato a E08); y decidir si a17 debe dar la diferencia o si basta con los dos totales y la cautela.
- **Decisión (14 dic 2026, por delegación de Ricardo): E06 se adopta.** Cumple D8 al pie de la letra.

## E07 · 14 dic 2026 · territorio del ranking

- **Hipótesis (escrita antes de correr):** a09 («¿qué estación del Metro tiene más negocios?») acierta: falla en
  E04, E05 y E06 en todas las corridas porque pone como territorio la estación ganadora y no la ciudad. Lo demás no
  se mueve (las otras escenas del Metro no son de ranking). Riesgo mínimo: la descripción crece una frase.
- **Cambio:** una frase en la descripción de construir escena: en modo ranking el territorio es lo que se ordena
  (la ciudad, o la línea si la pregunta la nombra), no el ganador. El contrato admite ciudad, línea y estación para
  el ranking (`contracts/catalogo.py`). Lo demás como E06. Se compara contra E06.
- **Nota de método:** la descripción de una herramienta no entra en la huella del prompt de `config.json`; por eso
  E07 es un experimento con nombre propio y no se completan corridas de E06 con este cambio.
- **Versión:** commit `9e04848`, `claude-sonnet-5-5`, mismas herramientas que E06. Tres corridas.
- **Resultado:**

  | Tipo | corrida 1 | corrida 2 | corrida 3 | E06 |
  |---|---|---|---|---|
  | cuantitativa | 13/13 | 11/13 | 13/13 | 11, 11, 11 |
  | metodologica | 5/5 | 5/5 | 5/5 | 5, 5, 5 |
  | mixta | 1/4 | 2/4 | 3/4 | 2, 0, 1 |
  | fuera_de_cobertura | 3/3 | 3/3 | 3/3 | 3, 3, 3 |
  | aclaracion | 2/3 | 3/3 | 3/3 | 3, 3, 2 |
  | adversaria | 2/2 | 2/2 | 2/2 | 2, 2, 2 |
  | **total** | **26/30** | **26/30** | **29/30** | 26, 24, 24 |

  Por criterio: escena 14, 12 y 14 de 15 · cifra 16, 16 y 17 de 17 · debe_decir 10, 11 y 11 de 11 · sin huérfanos
  27/27. **D8: arreglado a09; rotos ninguno; roto débil a06** (una escena abandonada, como a01). Inestables: a01, a02,
  a03, a06 y a17. **Costo:** US$0.55 por corrida. **Gastado hasta aquí: unos US$9.95 de US$15.**
- **Lectura:**
  - **La hipótesis se cumple:** a09 usa la ciudad como territorio del ranking en las tres corridas. Por primera vez
    las 13 cuantitativas aciertan en una corrida (dos de tres).
  - **Lo que queda, todo inestable salvo a16:**
    - **Escenas abandonadas** (a16 en las tres; a01 y a06 a veces): el validador devuelve un error, y el modelo
      responde sin corregirlo. Candidato a E08: recordarle una vez, al responder, que su escena no validó (como la
      revisión de cifras).
    - **a17** da la diferencia en una de tres corridas; en las otras quita la resta que la revisión le devuelve.
    - a02 y a03, cautela o lecturas en una de tres.
- **Decisión (14 dic 2026, por delegación de Ricardo): E07 se adopta.** Cumple D8 al pie de la letra.

**Pausa del afinado (14 dic 2026, decisión de Ricardo):** el afinado del Analista se retoma después; el desarrollo
sigue con la ruta Ciudad (H13). Quedan pendientes: E08 (escenas abandonadas), qué debe dar a17 y la corrida ciega,
que autoriza Ricardo. Estado al pausar: E07, 26 a 29 de 30 en el banco de ajuste; gastado ~US$9.95 de US$15.
