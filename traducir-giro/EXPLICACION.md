# Traducir giro: explicación completa del subproyecto

Escrito el 1 dic 2026, con el subproyecto ya cerrado (H10, 22 nov 2026). El `README.md` es el planteamiento con los resultados al final y `SIGUIENTE_SESION.md` es la nota de arranque. Este documento cuenta la historia de principio a fin: qué problema resuelve, cómo se trabajó, qué salió y, sobre todo, qué se aprendió y por qué.

---

## 1. En una frase

Una herramienta que convierte la forma en que la gente nombra un negocio ("tiendita", "fonda", "donde arreglan celulares") en las clases oficiales del SCIAN con que INEGI clasifica los 460 mil establecimientos del DENUE de la Ciudad de México, sin inventar nunca un código.

---

## 2. El problema

### Por qué hace falta

El Analista de Pulso (Claude) responde preguntas con cifras de la base. Casi todas las preguntas sobre negocios pasan por un giro: "¿cuántas tienditas hay en Iztapalapa?", "¿dónde hay más fondas?". Pero la base no conoce "tiendita" ni "fonda". Conoce **948 clases SCIAN 2023**, con nombres como:

- 461110 · *Comercio al por menor en tiendas de abarrotes, ultramarinos y misceláneas*
- 722519 · *Otros restaurantes con servicio limitado*
- 811211 · *Reparación y mantenimiento de equipo electrónico de uso doméstico*

Entre lo que la persona dice y lo que la base entiende hay un hueco. Si el Analista lo llena adivinando el código, se equivoca sin avisar y la cifra que publica es falsa. Por eso la herramienta existe y la descripción que se le da al Analista dice "nunca adivines códigos SCIAN".

### Por qué es difícil

- **Jerga local.** "Changarro", "talachería", "tlapalería", "maquinitas", "ropa de paca". Ninguna aparece en los nombres oficiales.
- **Descripciones libres.** "Donde componen bicicletas" no comparte ni una palabra con "Reparación de bicicletas".
- **Errores de dedo.** "Farmasia", "feretería", "talller mecanico".
- **Un giro común abarca varias clases.** "Restaurante" o "autopartes" son varias clases a la vez.
- **Textos que no son giro.** "La Roma", "barato", "cerca del metro". La herramienta debe decir que no es un giro, no forzar una clase.
- **Nombres oficiales largos y parecidos.** Cientos empiezan con "Comercio al por menor de…" o "Fabricación de…", y se confunden fácilmente.

### Qué debe devolver

Uno de cinco estados, igual en espíritu que resolver lugar (prototipo 3):

| Estado | Significado | Ejemplo |
|---|---|---|
| `resuelto` | Una clase | "farmacia" |
| `grupo` | Varias clases que juntas forman el giro | "autopartes" |
| `ambiguo` | Hay lecturas distintas; el Analista debe preguntar | "papelería": ¿venta o fabricación? |
| `sin_resultado` | Sí es un giro, pero ninguna clase corresponde con confianza | |
| `no_es_giro` | El texto no nombra una actividad económica | "la Roma", "barato" |

Cada respuesta trae además las clases (código, nombre y establecimientos vigentes), la **capa** que resolvió, la **confianza** (alta, media o baja) y una **nota** para la persona.

---

## 3. Objetivo y criterios de logro

La pregunta original era más estrecha que la herramienta final:

> ¿Un modelo de embeddings **local** encuentra la clase SCIAN correcta cuando alguien nombra un giro como se habla en la calle?

Para que la respuesta no dependiera de impresiones, se fijaron cinco criterios **antes** de medir. Se confirmaron antes de correr el banco ciego y no se movieron después de ver el resultado:

| # | Criterio | Umbral | Por qué |
|---|---|---|---|
| C1 | Acierto entre los primeros 5 | ≥ 85 % de los giros | La capa entrega candidatos y otra elige: basta con que la clase correcta esté entre pocos |
| C2 | Ningún tipo de caso se queda atrás | ≥ 70 % en cada tipo | Un promedio alto puede esconder que la jerga falla siempre |
| C3 | Rechazo de lo que no es giro | ≥ 80 % rechazado, perdiendo ≤ 5 % de giros reales | Rechazar es fácil si se rechaza todo; por eso se limita la pérdida |
| C4 | Costo en el VPS | < 2 GB de memoria y < 200 ms por consulta, sin tarjeta gráfica | El VPS no tiene tarjeta gráfica y la memoria es compartida |
| C5 | Se puede repetir | Un comando reproduce la tabla, con versiones fijas | Sin esto, ningún número se puede revisar después |

La regla para elegir también se escribió antes: entre los modelos que cumplan, gana el de mayor acierto entre los primeros 5. Si la diferencia es menor a 3 puntos, gana el más chico.

---

## 4. Conceptos que hacen falta

**Embedding (vector).** Un modelo convierte un texto en una lista de números (aquí, 768) de modo que textos con significado parecido queden cerca. "Donde arreglan celulares" y "Reparación de teléfonos celulares" quedan cerca aunque no compartan palabras.

**Parecido de coseno.** Mide qué tan cerca están dos vectores: 1 es idéntico, 0 es sin relación. Como los vectores se guardan normalizados, el coseno es una multiplicación simple (`vectores @ consulta` en `buscar.py`).

**Búsqueda por significado.** Se hace en dos tiempos:

1. **Una vez:** cada una de las 948 clases se convierte en vector y se guarda en `vectores/`.
2. **En cada consulta:** el texto de la persona se convierte en vector con el mismo modelo y se devuelven las clases más cercanas.

**Instrucciones de consulta y documento.** Varios modelos piden anteponer un texto distinto a la pregunta y al documento (por ejemplo, `query: ` y `passage: ` en e5). Usarlos mal baja el acierto sin avisar. Cada modelo se usó como lo recomienda su autor, y `descargar.py` compara lo anotado en `comun.py` contra la configuración que trae el modelo.

**Banco de ajuste y banco ciego.** El banco de ajuste se puede mirar y usar para afinar. El banco ciego no se mira hasta el final y se corre **una sola vez**. Es la única forma de saber si lo afinado sirve con casos nuevos o solo se aprendió de memoria los casos de prueba.

---

## 5. Método, etapa por etapa

### 5.1 Catálogo (`exportar_catalogo.py`)

Se exportó una vez, en solo lectura y con el rol del Analista, el catálogo de `semantic.actividad`: **948 clases SCIAN 2023, edición 2026-05**, con su jerarquía (subrama, rama, subsector, sector y macrosector) y sus establecimientos vigentes. Quedó en `datos/clases.json`, versionado, para no volver a necesitar túnel ni base.

Al mismo tiempo se calcularon las **palabras frecuentes de los nombres comerciales** de cada clase, leyendo los nombres de `semantic.establecimiento`. Una palabra cuenta para una clase solo si:

- aparece en al menos 3 establecimientos de la clase y en al menos 2 % de ellos, y
- es al menos **3 veces más común en esa clase que en toda la ciudad**.

El tercer filtro es el importante: deja fuera palabras que están en todas partes ("MEXICO", "GRUPO", "SERVICIOS") y conserva las que distinguen ("ESTETICA", "TAQUERIA", "TLAPALERIA"). 725 de las 948 clases quedaron con palabras. Las consultas se hicieron por sector para no rebasar el límite de 8 s del rol.

### 5.2 Bancos de prueba, antes que el código

Cada caso trae el término, su tipo y el **conjunto** de clases aceptables (un giro puede valer por varias):

```json
{"termino": "tiendita", "tipo": "calle", "clases": ["461110"]}
{"termino": "la Roma", "tipo": "no_es_giro", "clases": []}
```

Cuatro tipos, presentes en todos los bancos: palabra de la calle, descripción libre, error de dedo y no es giro. `validar_bancos.py` revisa la forma y que cada código exista; lo corre `make check` del repo principal.

### 5.3 Comparación de tres modelos locales

| Nombre | Modelo | Disco | Licencia |
|---|---|---|---|
| `qwen3` | Qwen/Qwen3-Embedding-0.6B | 1.2 GB | Apache 2.0 |
| `gemma` | google/embeddinggemma-300m | 1.2 GB | Gemma, con condiciones de uso |
| `e5-small` | intfloat/multilingual-e5-small | 0.5 GB | MIT |

BGE-M3 salió antes de empezar por peso (2.3 GB, con la misma memoria que Qwen3).

Para que la comparación fuera justa:

- Los tres vieron **el mismo texto por clase** y los mismos bancos.
- Cada modelo se fijó a una **revisión exacta** de Hugging Face, y cargar un modelo nunca descarga nada (`HF_HUB_OFFLINE`). Solo `descargar.py` usa la red, y solo con `--si`.
- Todo se midió **sin tarjeta gráfica**, como en el VPS, y en **fp32**. Qwen3 viene en bf16 y así es unas 3 veces más lento en procesador; fp32 para todos hace comparable el tiempo.
- Cada modelo se midió **en su propio proceso**, para que la memoria reportada fuera solo la suya, y con una consulta de calentamiento antes de cronometrar.
- Cada corrida guarda una huella de los textos de las clases, para saber con qué texto exacto se generaron los vectores.

### 5.4 Texto simple contra texto con palabras

Se probaron dos formas de describir cada clase, **solo en el banco de ajuste** (194 casos: 153 giros y 41 que no lo son):

- **simple:** nombre de la clase y su jerarquía.
- **palabras:** lo mismo, más "Nombres comunes: …" con hasta 8 palabras frecuentes.

| Modelo | Primeros 5, simple | Primeros 5, palabras | Cambio | ms | Memoria pico |
|---|---|---|---|---|---|
| qwen3 | 61 % | 82 % | +21 | 183 | 4.02 GB |
| gemma | 77 % | 92 % | +15 | 107 | 1.20 GB |
| e5-small | 60 % | 87 % | +27 | 8 | 0.93 GB |

Qwen3 quedó fuera antes del ciego: no superó a Gemma en acierto y no cumple C4. Se decidió no gastar en él el único intento del banco ciego (`EXCLUIDOS_CIEGO` en `evaluar.py`).

### 5.5 El umbral de rechazo

Para rechazar lo que no es giro se probó lo más simple: si la clase más cercana tiene un parecido menor a cierto umbral, se rechaza. El umbral se fijó en el banco de ajuste como el más alto que pierde como máximo 5 % de los giros reales (`fijar_umbral`), y el banco ciego lo lee sin recalcularlo.

En el ajuste ya se veía mal: con texto `palabras`, Gemma rechazaba 76 % de lo que no es giro, e5-small 32 % y Qwen3 41 %. Ninguno llegó al 80 %.

### 5.6 Primer banco ciego: no cumple

Corrido una vez el 15 nov 2026, con 68 casos (53 giros y 15 que no lo son):

| Modelo | Primeros 5 (C1: 85 %) | Calle (C2: 70 %) | Rechazo (C3: 80 %) | Giros perdidos (C3: ≤ 5 %) | C4 |
|---|---|---|---|---|---|
| gemma | 79 % | 68 % | 47 % | 19 % | cumple: 110 ms, 1.19 GB |
| e5-small | 70 % | 56 % | 53 % | 11 % | cumple: 8 ms, 0.92 GB |

Ningún modelo cumplió. Los fallos típicos de Gemma: «changarro» → *Fabricación de telas anchas*, «rosticería» → *Fabricación de calzado*, «lonchería» → *Preparación de embutidos*.

Ese banco tenía además un sesgo que se descubrió al revisarlo: 27 de sus 68 términos repetían los del ajuste. Se reemplazaron con una lista de prohibidos, pero algunos reemplazos eran palabras raras en la Ciudad de México ("tahona", "latonería"), y dos los escribió quien afinaba, viendo solo el tipo del caso.

**Decisión:** EmbeddingGemma con texto `palabras`, pero no como respuesta: como **generador de candidatos**. Con 10 candidatos, la clase correcta estaba entre ellos en 87 % de los giros del ciego. Faltaba algo que eligiera bien entre esos 10 y que supiera decir "esto no es un giro".

### 5.7 La herramienta de cuatro capas (`traducir_giro.py`)

El README había previsto este camino si los embeddings no alcanzaban: reabrir el diseño. Se construyó una herramienta por capas, **de la más confiable y barata a la más flexible y cara**:

```
texto de la persona
   │  normalizar: mayúsculas, sin acentos (la ñ se conserva), sin signos
   ▼
1. GLOSARIO ── exacto (también sin artículo y en singular) ──────────► resuelto / grupo / no_es_giro
   │           parecido de escritura (≥ 0.84), solo una palabra
   │             · si los candidatos de Gemma lo respaldan ──────────► se acepta (confianza media)
   │             · si no, pasa a Haiku como "posible corrección"
   ▼
2. LUGAR ── ¿es alcaldía, colonia, estación o un alias de lugar? ───► no_es_giro (le toca a resolver_lugar)
   ▼
3. EMBEDDINGS ── 10 clases más cercanas con Gemma. No decide.
   ▼
4. HAIKU ── elige entre los 10, o dice ninguno, o no es giro ───────► cualquiera de los 5 estados
            un código fuera de la lista se descarta
```

**Capa 1, glosario** (`glosario.json`, hoy 130 entradas). Escrito a mano: término, variantes y clases. Una entrada sin clases marca lo que parece giro y no lo es: "mercado" y "tianguis" son lugares con puestos de muchos giros. El parecido de escritura (`difflib`, umbral 0.84) solo se intenta con una palabra de al menos 5 letras, y solo se acepta si hay un parecido claro: si dos entradas distintas quedan igual de cerca, no se adivina.

**Capa 2, lugar.** Lee el catálogo de lugares de `backend/contracts/referencias/2026-05.json` (ciudad, alcaldías, colonias y estaciones del metro) y los alias del prototipo 3. Reconoce también pistas como "colonia", "metro" o "alcaldía". No necesita base.

**Capa 3, embeddings.** 10 candidatos de Gemma sobre los vectores guardados en archivo. El modelo se carga solo la primera vez que hace falta, no al arrancar.

**Capa 4, Haiku** (`claude-haiku-5-5`). Recibe el texto y los 10 candidatos con su nombre, sus establecimientos y sus nombres comunes. Responde con salida estructurada (un modelo Pydantic: estado, clases y nota). Las reglas del prompt:

- Elegir solo entre los códigos de la lista.
- Pensar en el negocio de barrio: casi siempre comercio al por menor o servicio; fabricación o mayoreo solo si el texto lo pide.
- Arreglar, componer, reparar o dar mantenimiento llevan a reparación, nunca a fabricación (se agregó después del ciego; ver 5.9).
- Los "nombres comunes" son buena evidencia.

**Salvaguardas** que no dependen de que el modelo obedezca:

- Si Haiku devuelve un código que no estaba entre los candidatos, se descarta. Si se queda sin clases, el estado pasa a `sin_resultado`.
- Si dice `resuelto` con varias clases, se corrige a `grupo`.
- Si se niega a responder, sale `sin_resultado`.

**Caché** (`cache_haiku.json`). Cada respuesta se guarda con una llave que combina modelo, **versión del prompt**, texto y candidatos. Repetir la evaluación no vuelve a llamar a la API ni gasta. Cambiar el prompt obliga a subir `VERSION_PROMPT`, lo que invalida la caché a propósito. El prompt de sistema va además con caché de prompt de la API.

**Definición de herramienta** (`herramienta.py`). Es lo que verá el Analista en H19: cuándo usarla ("SIEMPRE antes de consultar datos por giro"), qué hacer con cada estado y que con confianza media o baja confirme con la persona. Quita los candidatos de la respuesta para no llenar el contexto.

### 5.8 Segundo banco ciego: cumple

Para evitar el sesgo del primero, el segundo banco (90 casos: 66 giros y 24 que no lo son) lo escribió **un agente aislado**, con la lista de términos prohibidos desde el inicio y sin ver glosario, bancos ni resultados. Se corrió una vez el 15 nov 2026 (commit `67101f4`), con los mismos umbrales:

| Medida | Resultado | Criterio | Cumple |
|---|---|---|---|
| Acierto en giros | 91 % | C1: ≥ 85 % | sí |
| Por tipo | calle 83 % de 29, descripción 96 % de 25, error de dedo 100 % de 12 | C2: ≥ 70 % en cada uno | sí |
| Rechazo de lo que no es giro | 100 % de 24, perdiendo 3 % de giros | C3 | sí |
| Respuestas limpias | 73 % | se reporta, no decide | |

En la herramienta, "acierto" significa devolver al menos una clase aceptable, y "limpia" que todas las devueltas lo sean.

Por capa: el glosario resolvió 12 casos (11 bien), lugar 6 (6 bien) y Haiku 72 (67 bien).

Los 6 fallos:

| Término | Qué pasó | Capa |
|---|---|---|
| pastelería | Salió *papelería*: el parecido de escritura confundió dos palabras reales distintas | glosario |
| talachería | `sin_resultado` | modelo |
| maquinitas | `sin_resultado` | modelo |
| ropa de paca | Ropa en general, no ropa usada | modelo |
| materias primas | Comercio al por mayor de materias primas, no la clase aceptada | modelo |
| donde componen bicicletas | *Fabricación* de bicicletas en vez de reparación | modelo |

Latencia: unos 1.5 s por consulta cuando interviene Haiku (mediana; p95 2.5 s) y unos 1 ms cuando resuelve el glosario o el detector de lugares.

### 5.9 Correcciones después de medir

Con el ciego ya gastado, sus casos pasaron al banco de ajuste y se corrigió:

- **Glosario:** se agregaron las 29 palabras de la calle del segundo ciego. En 5 de los 6 fallos, la clase correcta **ni siquiera estaba entre los 10 candidatos de Gemma**: ningún prompt lo habría arreglado.
- **Parecido de escritura:** ya no se acepta directo. Si los candidatos de Gemma no incluyen ninguna clase de la entrada parecida, esa entrada pasa a Haiku marcada como "posible corrección de escritura de «papelería»: elígela solo si el texto parece un error de tecleo". Así "feretería" sigue siendo ferretería, pero "pastelería" ya no es papelería.
- **Prompt, versión 2:** la regla de reparación contra fabricación.

En el banco de ajuste (352 casos, que ya incluyen los dos ciegos): 99 % de acierto, 96 % de rechazo y 1 % de giros perdidos. Los seis fallos ahora aciertan. Tres casos que antes acertaban ahora fallan («cerca del metro» y «a dos cuadras del metro» salen `ambiguo` con transporte, y «donde me hacen un tatuaje» sale `sin_resultado`). **Ese 99 % no se compara con el 91 %**: es un número de ajuste, sobre casos que se usaron para corregir. La versión corregida no se ha medido en ciego.

### 5.10 Cierre de H10 (22 nov 2026)

- **Dónde vive:** aquí, como implementación de referencia, hasta H19. Entonces el código de la herramienta entra al backend junto con resolver lugar, con `sentence-transformers` y PyTorch en un grupo de dependencias aparte para que `make ci` no los instale. La comparación de modelos se queda aquí como registro. No se movió a `prototipos/04-traducir-giro/` porque habría sido mudarla dos veces sin ganar nada.
- **Vectores (D3): en archivo, no en pgvector.** Son 948 vectores (2.9 MB) y compararlos todos en memoria tarda menos de 1 ms. Lo caro es convertir la pregunta en vector, y para eso el backend necesita el modelo de todos modos. Guardar los vectores junto al modelo evita que se desfasen de su revisión. pgvector se reconsidera si alguna herramienta necesita buscar por significado entre los 460 mil establecimientos o en notas de metodología.
- **Nada se escribió en la base.**

---

## 6. Aprendizajes

### Sobre embeddings y modelos

**1. Los embeddings recuperan; no deciden.** Son buenos para reducir 948 opciones a 10 (87 % de los giros con la clase correcta entre esos 10), pero no para elegir la buena ni para decir "esto no es un giro". El papel correcto de la búsqueda por significado fue el de filtro, con algo más inteligente después.

**2. El texto del documento pesa más que el modelo.** Agregar las palabras frecuentes de los nombres comerciales subió el acierto de 15 a 27 puntos según el modelo. Cambiar de modelo movió mucho menos. La lección general: antes de buscar un modelo mejor, mejorar lo que se le da a comparar. Y el dato que mejor describe un giro no estaba en el catálogo oficial, sino en cómo los propios negocios se nombran.

**3. Más grande no fue mejor.** Qwen3 (0.6 mil millones de parámetros) acertó menos que Gemma (300 millones), con casi el doble de tiempo (183 contra 107 ms) y más del triple de memoria (4.0 contra 1.2 GB). Los resultados publicados en tablas generales no anticipan cómo se porta un modelo con español de la Ciudad de México y nombres del SCIAN. Por eso se eligió midiendo y no por reseñas.

**4. Un umbral de parecido no sirve para rechazar.** El coseno no es una probabilidad. Cada modelo tiene su propia escala: el umbral fijado fue 0.82 en e5-small y 0.29 en Gemma, así que "0.5" no significa lo mismo en ninguno. Además, "la Roma" quedó más parecida a alguna clase que muchos giros reales, y el umbral rechazaba casos donde la clase correcta estaba en primer lugar. Rechazar exige entender el texto: la capa de lugar y Haiku lo llevaron de 47 % a 100 %.

**5. La jerga se resuelve con glosario.** "Changarro", "talachería" o "maquinitas" no tienen relación de significado con su nombre oficial que un modelo pueda descubrir. Si la clase correcta no llega a los candidatos, ningún modelo posterior la puede elegir. Un glosario escrito a mano es barato, exacto, instantáneo y fácil de revisar.

**6. Parecido de escritura no es parecido de significado.** "Pastelería" y "papelería" se escriben casi igual. El arreglo fue cruzar dos señales distintas: se acepta la corrección solo si los embeddings (significado) la respaldan, y si no, decide un modelo que entiende el texto.

### Sobre el diseño de la herramienta

**7. Capas de la más barata a la más cara.** El glosario resuelve en 1 ms sin costo; Haiku tarda 1.5 s y cuesta por llamada. En el banco de ajuste, el glosario y el detector de lugares resolvieron más de la mitad de los casos. En uso real la proporción será mayor que en el ciego, que se escribió evitando a propósito los términos del glosario.

**8. Al modelo de lenguaje se le acota la salida.** Haiku nunca escribe un código libre: elige de una lista, con salida estructurada, y el código revisa la respuesta. Así se gana su flexibilidad (entiende "donde componen bicicletas") sin su riesgo principal (inventar un código que parezca válido).

**9. Decir "no sé" es una respuesta.** Los estados `sin_resultado`, `ambiguo` y `no_es_giro`, con la confianza y la nota, permiten que el Analista pregunte en vez de publicar una cifra equivocada. Una herramienta que siempre contesta algo es más peligrosa que una que a veces dice que no puede.

**10. pgvector no hacía falta.** La intuición era "vectores, entonces base de vectores". Con 948 vectores, una multiplicación en memoria tarda menos de 1 ms. La base agregaría un paso de pipeline, un modelo dbt, pruebas y un `make build` sin evitar lo caro, que es cargar el modelo. La herramienta se elige por el tamaño del problema, no por la etiqueta.

### Sobre cómo medir

**11. Los bancos se escriben antes que el código.** Si primero se construye y luego se escriben las pruebas, sin querer se escriben pruebas que pasan. Lo mismo con los umbrales: fijarlos antes de ver el resultado es lo que hace que el resultado signifique algo.

**12. El banco ciego se gasta al mirarlo.** Por eso `evaluar.py` y `evaluar_herramienta.py` exigen `--confirmo-ciego` y se niegan a correr de nuevo si ya hay resultados. Después de correrlo, sus casos pasan al ajuste (`bancos/usados/`) y se necesita uno nuevo. Una regla así es mejor en el código que en la memoria de quien trabaja.

**13. El ajuste siempre es optimista.** Gemma bajó de 92 % en ajuste a 79 % en el primer ciego. En palabras de la calle, de 95 % a 68 %. Lo afinado sobre casos conocidos no se traslada entero a casos nuevos. Por la misma razón, el 99 % de la versión corregida no dice cuánto acertará en uso real.

**14. Quien escribe el banco no debe ser quien afina.** El primer ciego repitió 27 de 68 términos del ajuste y tuvo reemplazos escritos por quien afinaba. El segundo lo escribió un agente sin acceso a nada del trabajo. Es la versión barata de pedir a otra persona que escriba el examen.

**15. Con pocos casos, un número no es una certeza.** El 91 % sale de 60 aciertos en 66 giros; el margen sobre C1 son unos 4 casos. Un cálculo hecho para este documento (intervalo de Wilson al 95 %, no está en los resultados) da aproximadamente entre 82 % y 96 % (81.6 % a 95.8 %). El extremo bajo queda por debajo del 85 %. El resultado cumple el criterio tal como se definió, pero no prueba que la herramienta esté por encima del 85 % con seguridad. Un banco ciego más grande lo acotaría.

**16. Una sola corrida no distingue cambio de azar.** Haiku no da siempre la misma respuesta. Cuando tres casos empezaron a fallar con el prompt nuevo, no hubo forma de saber si fue el prompt o la variación del modelo. La caché hace repetible la evaluación, pero no mide esa variación.

**17. Medir más de una cosa.** "Acierto" (al menos una clase buena) cumplió con 91 %; "limpio" (todas las devueltas buenas) fue 73 %. La herramienta tiende a ser generosa con los grupos. Para un conteo eso importa: incluir una clase de más infla la cifra. Se reportó aunque no decidiera.

### Sobre la reproducibilidad

**18. Todo fijo, nada implícito.** Revisión exacta de cada modelo, dependencias con versión (`uv.lock`), PyTorch sin tarjeta gráfica, carga sin red, huella del texto de las clases en cada archivo de vectores, versión del prompt en la llave de la caché y respuestas del modelo guardadas. Con eso, cualquier tabla de `resultados/` se puede reproducir y explicar.

**19. Los detalles de medición cambian la conclusión.** Sin fp32 explícito, Qwen3 habría parecido 3 veces más lento por cómo se cargó, no por el modelo. Sin un proceso por modelo, la memoria de uno se habría sumado a la del otro. Sin calentamiento, la primera consulta habría subido el tiempo.

---

## 7. Límites conocidos y pendientes

- **La versión corregida no se ha medido en ciego.** Se propone un banco ciego nuevo en H11.
- **«Cerca del metro»** sale `ambiguo` con transporte, y **«Bosque de Chapultepec»** no lo reconoce el detector de lugares (no tiene parques).
- **El costo por llamada a Haiku** no se registró. La latencia de la herramienta entera (1.5 s con Haiku) no se midió contra C4, que se definió para el modelo de embeddings.
- **Licencia de Gemma:** tiene condiciones de uso y se lee antes de publicar (H25).
- **Memoria en el VPS:** 1.2 GB por proceso que cargue Gemma. Conviene un solo proceso con el modelo, cargado solo cuando el glosario no resuelve (H19).
- **Edición 11/2026 (H07):** el texto de cada clase usa palabras de los nombres comerciales de la edición. Hay que regenerar `datos/clases.json` y los vectores.
- **Ver los puntos en la ciudad** (H13): el laboratorio muestra clases y conteos, todavía no enciende los establecimientos de una clase.

---

## 8. Dónde ver y cómo correr

- **Repaso visual:** `laboratorio/giros.html` (`cd laboratorio && npm run dev`). Para cada caso de los bancos muestra qué devolvió cada capa y si acertó.
- **Resultados:** `resultados/ajuste-simple.md`, `ajuste-palabras.md` y `ciego-1-palabras.md` (comparación de modelos); `herramienta-ciego-2.md` y `herramienta-ajuste.md` (herramienta completa). Los JSON con el detalle de cada caso están en `resultados/ajuste/`, `ciego-1/` y `herramienta/`.
- **Probar un término:** `uv run python traducir_giro.py "donde arreglan celulares"` (necesita `ANTHROPIC_API_KEY` en el `.env` si la respuesta no está en caché).
- **Comandos y estructura completa:** `README.md`.

| Archivo | Qué hace |
|---|---|
| `comun.py` | Rutas, registro de modelos con revisión e instrucciones, normalización y texto por clase |
| `exportar_catalogo.py` | Catálogo y palabras frecuentes desde `semantic` (una vez, solo lectura) |
| `descargar.py` | Único script con red; baja un modelo solo con `--si` |
| `vectorizar.py` / `buscar.py` | Clases → vectores; término → clases más cercanas |
| `evaluar.py` | Comparación de modelos y criterios C1–C4 |
| `traducir_giro.py` | La herramienta de cuatro capas |
| `herramienta.py` | Definición para el ciclo de herramientas del Analista |
| `evaluar_herramienta.py` | Mide la herramienta completa contra un banco |
| `glosario.json` | Giros de la calle y sus clases, a mano |
| `bancos/` | Banco de ajuste y, en `usados/`, los dos ciegos ya corridos |
