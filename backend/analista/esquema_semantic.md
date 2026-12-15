# Esquema de semantic

Edición vigente: 2026-11 (fecha de corte 2026-11-25, SCIAN 2023). Ediciones disponibles: 2024-05, 2024-11, 2025-05, 2026-05, 2026-11.

## Reglas de uso
Capa semantic: única superficie del Analista (rol pulso_analista, solo lectura, 8 s por consulta) y fuente de las
cifras de historias, fichas y prueba de paridad. Reglas para quien consulta:
- Filtrar siempre por edicion (o usar edicion_vigente). Mezclar ediciones duplica establecimientos.
- Citar la fecha_corte de la edición en cada cifra.
- Las ediciones desde 2024-11 usan SCIAN 2023 y la 2024-05 usa SCIAN 2018: para comparar clases entre
ediciones usar clase_scian_2023; a nivel de sector o macrosector se compara directo.
- 2024-11 no es comparable con 2024-05 (comparable_con_anterior = false).
Las descripciones se escriben como COMMENT en PostgreSQL (persist_docs).

## semantic.edicion
Ediciones del DENUE cargadas. Una fila por edición. Consultar primero para saber cuál es la vigente y su fecha de corte.
- edicion (text): Edición del DENUE, AAAA-MM (por ejemplo 2026-05). Llave para filtrar las demás tablas.
- fecha_corte (date): Fecha de publicación de la edición según INEGI. Citarla en toda respuesta.
- version_scian (text): Clasificador de actividades de la edición ('SCIAN 2018' o 'SCIAN 2023'), deducido de los códigos.
- es_vigente (boolean): Verdadero en la edición más reciente. Usarla cuando la pregunta no menciona fecha.
- comparable_con_anterior (boolean): Falso si la edición cambió de fuente respecto de la anterior (2024-11, con 29 % de ids nuevos y paso a SCIAN 2023); nulo en la primera.
- proporcion_ids_nuevos (numeric): Proporción de ids de la edición que no estaban en la anterior.
- establecimientos (bigint): Establecimientos de la edición dentro de CDMX (excluye 18 puntos con coordenadas fuera de la ciudad en las cuatro ediciones).

## semantic.establecimiento
Un establecimiento del DENUE por edición, con actividad, territorio, calle, conglomerado y contacto en una sola fila. Filtrar por edicion. Para contar, count(*). Listados al usuario: máximo 200 filas. Solo claves naturales (id_denue, claves INEGI, cve_col, clave_conglomerado, osm_id_calle).
- edicion (text): Edición del DENUE (AAAA-MM). Filtrar siempre.
- fecha_corte (date): Fecha de corte de la edición.
- edicion_vigente (boolean): Verdadero si la fila es de la edición más reciente.
- id_denue (bigint): Identificador del establecimiento en el DENUE. Estable entre ediciones salvo reasignaciones de INEGI.
- nombre (text): Nombre comercial (mayúsculas). Cuando no tiene, INEGI pone la actividad seguida de SIN NOMBRE. Buscar con similarity() o ILIKE.
- razon_social (text): Razón social, si la declara.
- tipo_unidad (text): 'Fijo' o 'Semifijo' (puesto que se instala y retira).
- estrato (text): Personal ocupado en rango, tal como lo publica INEGI ('0 a 5 personas' ... '251 y más personas').
- estrato_orden (integer): Orden del estrato, 1 (0 a 5) a 7 (251 y más). Micronegocio = 1 o 2 (0 a 10 personas).
- fecha_alta (date): Mes de alta en el DENUE según INEGI (día 1 del mes).
- edicion_alta (text): Primera edición cargada en que aparece este establecimiento (la serie empieza en 2024-05).
- es_nuevo_en_edicion (boolean): Verdadero si el establecimiento aparece por primera vez en esta edición. Falso en toda la primera edición.
- version_scian (text): Versión SCIAN de clase_scian (la de la edición).
- clase_scian (text): Clase SCIAN de 6 dígitos.
- nombre_clase (text): Nombre de la clase SCIAN, según el DENUE.
- clase_scian_2023 (text): Clase equivalente en SCIAN 2023, para comparar ediciones a nivel de clase. Nula si una clase 2018 se reparte entre varias 2023.
- cve_rama (text): Rama SCIAN (4 dígitos).
- nombre_rama (text): Nombre de la rama (catálogo SCIAN 2023 de los Censos Económicos).
- cve_subsector (text): Subsector SCIAN (3 dígitos).
- nombre_subsector (text): Nombre del subsector.
- cve_sector (text): Sector SCIAN de 2 dígitos, con manufacturas (31-33) y transportes (48-49) agrupados como en el Censo.
- nombre_sector (text): Nombre del sector.
- cve_macrosector (text): Macrosector del portal: comercio, alimentos_hospedaje, servicios_personales, salud_educacion_gobierno, servicios_profesionales, industria_construccion, transporte_campo.
- nombre_macrosector (text): Nombre del macrosector.
- cve_municipio (text): Clave de la alcaldía (3 dígitos, 002 a 017) que declara el DENUE. Es la alcaldía oficial del establecimiento.
- alcaldia (text): Nombre de la alcaldía.
- cve_col (text): Clave de la colonia del catálogo de datos abiertos CDMX. Nula si el punto no cae en ninguna colonia (zonas rurales del sur).
- colonia (text): Colonia del catálogo CDMX asignada por ubicación; 'sin colonia (<alcaldía>)' cuando no hay.
- metodo_colonia (text): Cómo se asignó la colonia: poligono (el punto cae dentro), cercania (a menos de 50 m), nombre (nombre parecido en la misma alcaldía, a menos de 2 km) o ninguna.
- alcaldia_colonia (text): Coherencia entre la alcaldía de la colonia y la del DENUE: coincide, frontera (a 100 m o menos del límite) o discrepante. Nula sin colonia.
- cve_ageb (text): Clave geoestadística de la AGEB (13 caracteres).
- cve_manzana (text): Clave geoestadística de la manzana (16 caracteres).
- codigo_postal (text): Código postal declarado.
- colonia_denue (text): Asentamiento que escribe el DENUE (texto libre; puede no coincidir con el catálogo de colonias).
- tipo_vialidad (text): Tipo de vialidad declarada (CALLE, AVENIDA...).
- vialidad (text): Nombre de la vialidad declarada en el DENUE.
- numero_exterior (text): Número exterior declarado.
- tipo_centro_comercial (text): Tipo de conjunto que declara el DENUE (MERCADO PUBLICO, CENTRO Y PLAZA COMERCIAL...).
- centro_comercial (text): Nombre del conjunto que declara el DENUE.
- osm_id_calle (bigint): Id del way de OpenStreetMap del tramo de calle asignado.
- calle (text): Nombre de la calle en OpenStreetMap.
- calle_norm (text): Nombre de la calle normalizado (mayúsculas, sin acentos ni tipo de vía). Agrupar por esta columna.
- metodo_tramo (text): Cómo se asignó la calle: nombre, nombre_similar, cercania (la más próxima aunque se llame distinto) o ninguno.
- clave_conglomerado (text): Clave del conglomerado principal (mercado, plaza, central, tianguis...). Nula si no pertenece a ninguno. Ver semantic.conglomerado.
- conglomerado (text): Nombre del conglomerado principal.
- tipo_conglomerado (text): Tipo del conglomerado principal (mercado público, centro o plaza comercial, central de abasto...).
- estacion_metro (text): Estación del Metro más cercana a 800 m o menos en línea recta; nula si no hay ninguna.
- distancia_metro_m (numeric): Distancia en metros a estacion_metro.
- tiene_web (boolean): Declara sitio web.
- tiene_correo (boolean): Declara correo electrónico.
- tiene_telefono (boolean): Declara teléfono.
- tiene_presencia_digital (boolean): Declara sitio web o correo. Mide lo declarado al DENUE, no la presencia real (el DENUE no trae redes sociales).
- telefono (text): Teléfono declarado.
- correo (text): Correo declarado.
- sitio_web (text): Sitio web declarado.
- longitud (numeric(11,8)): Longitud (grados, WGS84).
- latitud (numeric(10,8)): Latitud (grados, WGS84).
- distancia_zocalo_m (numeric): Distancia en línea recta al Zócalo (19.4326, -99.1332), en metros.
- geom (geography(Point,4326)): Punto como geography(point, 4326). Para "cerca de", usar ST_DWithin(geom, ST_MakePoint(lon, lat)::geography, metros).
- texto_danado (boolean): Verdadero si algún texto conserva letras dañadas de origen que no se pudieron reparar (12 filas en total).

## semantic.territorio
Catálogo de territorios para resolver lugares. Una fila por ciudad, alcaldía o colonia del catálogo CDMX.
- nivel (text): 'ciudad', 'alcaldia' o 'colonia'.
- cve_territorio (text): 09 para la ciudad, cve_municipio para alcaldías, cve_col para colonias.
- nombre (text): Nombre oficial.
- nombre_norm (text): Nombre en mayúsculas y sin acentos. Buscar con similarity(nombre_norm, upper(unaccent('...'))).
- cve_municipio (text): Alcaldía a la que pertenece (nula para la ciudad).
- alcaldia (text): Nombre de la alcaldía.
- clasificacion (text): Clasificación de la colonia en el catálogo CDMX (colonia, pueblo, barrio...).
- area_km2 (numeric): Superficie en km². Alcaldías y ciudad, límite oficial del Marco Geoestadístico 2020; colonias, polígono del catálogo CDMX.
- poblacion_2020 (integer): Población del Censo 2020. Ciudad y alcaldías, total oficial; colonias, suma de sus manzanas y localidades rurales.
- densidad_hab_km2 (numeric): poblacion_2020 / area_km2.
- latitud_centro (double precision): Latitud de un punto interior representativo.
- longitud_centro (double precision): Longitud de un punto interior representativo.
- geom (geography): Polígono como geography.

## semantic.actividad
Catálogo de clases SCIAN presentes en el DENUE, por versión, con su jerarquía y macrosector. Para traducir giros a clases.
- version_scian (text): 'SCIAN 2018' (edición 2024-05) o 'SCIAN 2023' (desde 2024-11).
- clase_scian (text): Clase SCIAN de 6 dígitos.
- nombre_clase (text): Nombre de la clase.
- nombre_clase_norm (text): Nombre en mayúsculas y sin acentos, para buscar con similarity().
- clase_scian_2023 (text): Clase equivalente en SCIAN 2023 (nula si se reparte en varias).
- cve_subrama (text)
- nombre_subrama (text)
- cve_rama (text)
- nombre_rama (text)
- cve_subsector (text)
- nombre_subsector (text)
- nombre_subsector_corto (text): Nombre corto y editorial del subsector, en minúsculas, para insertarlo a media frase ("consultorios médicos", "abarrotes y alimentos"). Sale del seed ref_subsector_corto.
- cve_sector (text)
- nombre_sector (text)
- cve_macrosector (text)
- nombre_macrosector (text)
- establecimientos_vigente (bigint): Establecimientos de la clase en la edición vigente.

## semantic.perfil_sector
Perfil sectorial por territorio (ADN de cada alcaldía, Colonias gemelas). Una fila por edición × territorio (alcaldía o colonia) × sector. cociente_localizacion > 1 indica especialización respecto de la ciudad.
- edicion (text)
- nivel (text): 'alcaldia' o 'colonia'.
- cve_territorio (text): cve_municipio o cve_col.
- territorio (text)
- cve_municipio (text)
- alcaldia (text)
- cve_sector (text)
- nombre_sector (text)
- cve_macrosector (text)
- establecimientos (bigint): Establecimientos del sector en el territorio.
- establecimientos_territorio (numeric): Total de establecimientos del territorio.
- participacion (numeric): establecimientos / establecimientos_territorio.
- participacion_ciudad (numeric): Participación del sector en toda la ciudad.
- cociente_localizacion (numeric): participacion / participacion_ciudad.

## semantic.conteo_clase
Establecimientos por clase SCIAN en la ciudad y en cada alcaldía (Rarezas, rankings de giros). Rareza = establecimientos <= 3.
- edicion (text)
- nivel (text): 'ciudad' o 'alcaldia'.
- cve_territorio (text): 09 para la ciudad o cve_municipio.
- territorio (text)
- version_scian (text)
- clase_scian (text)
- nombre_clase (text)
- cve_sector (text)
- cve_macrosector (text)
- establecimientos (bigint): Establecimientos de la clase en el territorio.

## semantic.calle
Calles y su giro dominante (Las calles hablan). Una fila por edición × alcaldía × calle (nombre normalizado de OSM). La calle se asigna por nombre o cercanía; por_cercania dice cuántos se asignaron solo por proximidad.
- edicion (text)
- cve_municipio (text)
- alcaldia (text)
- calle_norm (text): Nombre normalizado de la calle.
- calle (text): Nombre de la calle en OpenStreetMap.
- establecimientos (bigint): Establecimientos asignados a la calle en esa alcaldía.
- vias_osm (bigint): Número de ways de OSM con establecimientos (una calle larga tiene varios).
- por_cercania (bigint): Establecimientos asignados solo por cercanía (su vialidad declarada no coincidía).
- cve_giro_dominante (text)
- giro_dominante (text): Subsector SCIAN más frecuente en la calle.
- participacion_giro_dominante (numeric): Peso del giro dominante entre los establecimientos de la calle.

## semantic.conglomerado
Mercados, plazas, centrales, tianguis y demás conglomerados (Ciudades dentro de la ciudad). Una fila por edición × conglomerado, con los establecimientos cuyo conglomerado principal es este.
- edicion (text)
- clave_conglomerado (text): Clave estable del conglomerado (origen:identificador). Une con establecimiento.clave_conglomerado.
- nombre (text): Nombre del conglomerado.
- nombre_norm (text): Nombre en mayúsculas sin acentos, para buscar.
- tipo (text): Tipo (mercado público, centro o plaza comercial, central de abasto, tianguis, mercado sobre ruedas...).
- categoria (text): comercio, industria o servicios y equipamiento.
- origen (text): Fuente: campo del DENUE, padrón de mercados CDMX, OpenStreetMap, tianguis o mercados sobre ruedas.
- cve_municipio (text)
- alcaldia (text)
- establecimientos (bigint): Establecimientos del DENUE con este conglomerado como principal.
- macrosector_dominante (text): Macrosector más frecuente entre sus establecimientos.
- participacion_macrosector_dominante (numeric)
- num_locales (bigint): Locales u oferentes que declara la fuente (no es un conteo del DENUE).
- superficie_m2 (numeric): Superficie de la geometría usada para asignar (polígono o círculo), en m².
- latitud_centro (double precision)
- longitud_centro (double precision)

## semantic.dinamica
Altas, bajas y permanencias entre una edición y la anterior, por alcaldía y macrosector. Si comparable_con_anterior es falso (2024-11), el cambio mezcla crecimiento real con cambio de fuente: no presentarlo como aperturas o cierres.
- edicion (text)
- comparable_con_anterior (boolean)
- cve_municipio (text)
- alcaldia (text)
- cve_macrosector (text)
- nombre_macrosector (text)
- permanecen (bigint): Estaban en la edición anterior y siguen.
- nuevos (bigint): Aparecen por primera vez.
- reaparecen (bigint): Faltaron en alguna edición y volvieron con el mismo id.
- bajas (bigint): Estaban en la edición anterior y ya no aparecen (con su alcaldía y macrosector de la edición anterior).
- cambio_neto (bigint): nuevos + reaparecen - bajas.

## semantic.resumen_territorio
Ficha de la ciudad y de cada alcaldía por edición (fichas por alcaldía, La ciudad que brilla en línea).
- edicion (text)
- nivel (text): 'ciudad' o 'alcaldia'.
- cve_territorio (text): 09 para la ciudad o cve_municipio.
- territorio (text)
- establecimientos (bigint)
- poblacion_2020 (integer): Población del Censo 2020 (no hay una más reciente por alcaldía).
- establecimientos_por_mil_hab (numeric): Establecimientos por cada mil habitantes de 2020. Alto en alcaldías centrales por la población flotante que trabaja ahí.
- participacion_ciudad (numeric)
- micronegocios (bigint): Establecimientos de 0 a 10 personas ocupadas.
- pct_micronegocios (numeric)
- grandes_101_o_mas (bigint): Establecimientos de 101 o más personas.
- con_web (bigint)
- con_correo (bigint)
- con_telefono (bigint)
- con_presencia_digital (bigint)
- pct_presencia_digital (numeric): Proporción que declara web o correo.
- en_conglomerado (bigint)
- pct_en_conglomerado (numeric): Proporción con conglomerado principal.
- semifijos (bigint)
- clases_distintas (bigint)
- nuevos (numeric): Nuevos y reaparecidos respecto de la edición anterior (ver dinamica).
- bajas (numeric): Bajas respecto de la edición anterior.
- comparable_con_anterior (boolean)

## semantic.censo_sector
Censos Económicos 2024 (año de referencia 2023) por ciudad o alcaldía y sector, con unidades, personal y montos en millones de pesos. Cifra nula = confidencial. El Censo no cubre gobierno (93) ni comercio ambulante.
- nivel (text)
- cve_territorio (text)
- territorio (text)
- cve_sector (text)
- nombre_sector (text)
- unidades_economicas (numeric): Unidades económicas censadas.
- personal_ocupado (numeric): Personal ocupado total.
- remuneraciones_mdp (numeric): Total de remuneraciones, millones de pesos.
- produccion_bruta_mdp (numeric): Producción bruta total, millones de pesos.
- valor_agregado_mdp (numeric): Valor agregado censal bruto, millones de pesos.
- ingresos_mdp (numeric): Total de ingresos, millones de pesos.
- gastos_mdp (numeric): Total de gastos por consumo de bienes y servicios, millones de pesos.
- activos_fijos_mdp (numeric): Acervo total de activos fijos, millones de pesos.

## semantic.cobertura_censo
DENUE contra Censo Económico 2024 por edición × alcaldía × sector. razon cerca de 1 = coinciden; el DENUE suele registrar algo más.
- edicion (text)
- cve_municipio (text)
- alcaldia (text)
- cve_sector (text)
- nombre_sector (text)
- establecimientos_denue (bigint)
- unidades_censo (numeric)
- razon (numeric): establecimientos_denue / unidades_censo; nula si el Censo no cubre el sector.
- diferencia (numeric)
- en_alcance_censo (boolean): Falso para sectores que el Censo no cubre (93, gobierno).

## semantic.metro_estacion
Vida comercial alrededor de cada estación del Metro (Corredores del Metro, ranking). Una fila por edición × estación × radio (300, 500 u 800 m en línea recta). Cada establecimiento cuenta solo en su estación más cercana. Filtrar por radio_m (500 por omisión). Para rankings, filtrar en_cdmx: las estaciones del Estado de México tienen cifras truncadas y lugar nulo.
- edicion (text)
- estacion (text): Nombre de la estación.
- estacion_norm (text): Nombre normalizado (mayúsculas, sin acentos). Une con metro_recorrido.
- lineas (text): Líneas que pasan por la estación.
- num_lineas (bigint)
- en_cdmx (boolean): Verdadero si la estación está dentro de una alcaldía. Falso para las del Estado de México: el DENUE cargado es solo de CDMX, así que alrededor de ellas solo se cuentan los negocios del lado de la Ciudad.
- alcaldia (text): Alcaldía donde está la estación; nula fuera de la Ciudad.
- radio_m (integer): Radio en metros (300, 500 u 800).
- establecimientos (bigint): Establecimientos cuya estación más cercana es esta, dentro del radio.
- micronegocios (bigint): Establecimientos de 0 a 10 personas ocupadas (estratos 1 y 2) entre los de la estación.
- giro_dominante (text): Subsector SCIAN más frecuente alrededor de la estación (nombre oficial).
- giro_dominante_corto (text): Nombre corto y editorial del giro dominante, para textos (seed ref_subsector_corto).
- participacion_giro_dominante (numeric): Parte del giro dominante en los establecimientos de la estación (0 a 1).
- lugar (bigint): Posición en el ranking de estaciones de la Ciudad por establecimientos (misma edición y radio). Nula para las estaciones fuera de la Ciudad.

## semantic.metro_linea
Vida comercial a lo largo de cada línea del Metro (Corredores del Metro, modo línea). Una fila por edición × línea × radio. Unión de radios: cada establecimiento cuenta una vez por línea; cerca de una correspondencia cuenta en ambas líneas, así que las líneas no se suman entre sí.
- edicion (text)
- linea (text)
- cve_linea (text)
- radio_m (integer)
- establecimientos (bigint): Establecimientos dentro del radio de alguna estación de la línea.
- estaciones_con_negocios (bigint)
- estaciones (bigint): Estaciones de la línea.
- estaciones_en_cdmx (bigint): Estaciones de la línea dentro de la Ciudad. Para promedios por estación, usar esta y no estaciones.

## semantic.metro_recorrido
Estaciones de cada línea en orden de recorrido, con su ubicación. Fuente OpenStreetMap (ODbL).
- linea (text)
- cve_linea (text)
- orden (integer): Posición de la estación en la línea (1 = una terminal).
- estacion (text)
- estacion_norm (text)
- lineas_en_estacion (text): Todas las líneas de la estación (más de una = correspondencia).
- en_cdmx (boolean): Falso para las estaciones del Estado de México; siguen en el recorrido, con cifras truncadas.
- latitud (double precision)
- longitud (double precision)

## semantic.colonia_gemela
Las 5 colonias con el perfil sectorial más parecido a cada colonia (Colonias gemelas). Similitud coseno entre participaciones por sector; solo colonias con 30 o más establecimientos.
- edicion (text)
- cve_col (text)
- colonia (text)
- alcaldia (text)
- lugar (bigint): 1 = la gemela más parecida.
- cve_col_gemela (text)
- colonia_gemela (text)
- alcaldia_gemela (text)
- similitud (numeric): Similitud coseno de los perfiles (1 = idénticos).
- sectores_que_explican (text): Los tres sectores que más aportan a la similitud. Usarlo para explicar por qué se parecen.

## semantic.palabra_nombre
Palabras de los nombres comerciales por territorio (Cómo se llaman las cosas). Una fila por edición × territorio × palabra. Excluye nombres genéricos (… SIN NOMBRE), palabras vacías y siglas societarias. Frecuencia mínima 5 en ciudad y alcaldías, 3 en colonias.
- edicion (text)
- nivel (text)
- cve_territorio (text)
- territorio (text)
- palabra (text): Palabra en mayúsculas y sin acentos.
- negocios (bigint): Negocios cuyo nombre contiene la palabra.
- es_diminutivo (boolean): Termina en -ITO, -ITA, -ITOS o -ITAS.
- lugar (integer): Posición por frecuencia en el territorio.

## semantic.lugar
Catálogo único para resolver lugares con la herramienta "Resolver lugar" del Analista. Una fila por lugar nombrable: ciudad, alcaldías, colonias, estaciones del Metro, conglomerados (mercados, plazas, centrales, tianguis) y calles (una fila por alcaldía donde la calle tiene al menos 5 establecimientos). Buscar con similarity(nombre_norm, <texto normalizado>) y filtrar por tipo. Para "cerca de", usar ST_DWithin sobre geom.
- tipo (text): 'ciudad', 'alcaldia', 'colonia', 'estacion_metro', 'conglomerado' o 'calle'.
- clave (text): Clave del lugar dentro de su tipo: cve_territorio, estacion_norm, clave_conglomerado o cve_municipio:calle_norm.
- nombre (text): Nombre oficial o más común.
- nombre_norm (text): Nombre en mayúsculas, sin acentos ni puntuación, para buscar.
- cve_municipio (text): Alcaldía a la que pertenece (nula para ciudad y estaciones).
- alcaldia (text): Nombre de la alcaldía.
- detalle (text): Clasificación de la colonia, líneas de la estación o tipo de conglomerado.
- peso (numeric): Para desempatar candidatos. Población (territorios), número de líneas (estaciones), locales (conglomerados) o establecimientos (calles).
- latitud (double precision): Latitud de un punto representativo (WGS84).
- longitud (double precision): Longitud de un punto representativo (WGS84).
- geom (geography): Punto representativo como geography(point, 4326).
