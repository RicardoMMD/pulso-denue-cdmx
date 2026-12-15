# Notas de metodología del DENUE para el Analista

Fuente de la herramienta buscar_metodologia (E06). Cada nota empieza con `## ` y termina con su línea `Fuente:`.
Son la semilla de la página de metodología (H22): cuando exista, esta herramienta pasa a leer de ahí. Redactadas por
Claude y revisadas por Ricardo (14 dic 2026). Los números que aparecen aquí son de la documentación o de `semantic`;
el Analista puede citarlos porque salen de esta herramienta.

## Qué es el DENUE y qué no es

El Directorio Estadístico Nacional de Unidades Económicas (DENUE) de INEGI es un directorio de establecimientos con
ubicación, no un censo. La unidad es el establecimiento, no la empresa: una matriz y sus sucursales son registros
distintos. Cada edición tiene una fecha de corte, que se cita siempre junto con la fuente (INEGI, DENUE). Trae, entre
otros datos, nombre comercial y razón social, actividad económica (clase SCIAN), personal ocupado en rangos,
dirección, coordenadas y claves geográficas.

Fuente: síntesis del proyecto, «Conocimiento base del DENUE».

## Cada cuándo se publica y qué ediciones tiene el portal

INEGI publica una edición actualizada del DENUE dos veces al año, en mayo y en noviembre: su calendario de difusión lo marca como semestral. La
próxima edición está anunciada para el 20 de mayo de 2027. Los metadatos de los archivos dicen «periodicidad anual»,
pero las publicaciones son semestrales. El portal tiene cinco ediciones de la Ciudad de México: 2024-05, 2024-11,
2025-05, 2026-05 y 2026-11 (la vigente). En la descarga masiva de INEGI no aparece una edición de noviembre de 2025,
así que entre 2025-05 y 2026-05 hay un año completo.

Fuente: calendario de difusión de INEGI 2027 y comunicado de prensa 115/26 (DENUE 11/2026); `data/raw/MANIFEST.md`;
`semantic.edicion`.

## Por qué no se compara noviembre de 2024 con mayo de 2024

La edición de noviembre de 2024 incorporó los Censos Económicos 2024: «como cada cinco años, con la realización de
los Censos Económicos, el DENUE se actualiza completamente» (comunicado 682/24). Además pasó de SCIAN 2018 a SCIAN
2023. El 29 % de sus ids no estaban en la edición anterior. Por eso la diferencia de totales entre 2024-05 y 2024-11
mezcla cambio de fuente con cambios reales: no son cierres ni aperturas, y esa comparación no es válida
(`comparable_con_anterior` es falso en 2024-11). Desde 2024-11 las ediciones sí son comparables entre sí.

Fuente: comunicados de prensa 682/24 (DENUE 11/2024) y 61/25 (DENUE 05/2025); `semantic.edicion`.

## Qué trae de nuevo cada edición

Cada cinco años, con los Censos Económicos, el DENUE se actualiza por completo (la última vez, en 2024-11). Entre
censos, cada edición actualiza sobre todo a los establecimientos más grandes: la de noviembre de 2026 «actualiza
principalmente la información de los establecimientos más grandes del país». Por eso una edición puede traer muy pocas
altas y bajas sin que eso quiera decir que la ciudad cambió poco.

Fuente: comunicados de prensa 682/24 y 115/26; síntesis del proyecto, «Resultado de la carga 11/2026».

## Fecha de alta, altas y bajas

La fecha de alta es el mes en que el establecimiento se incorporó al DENUE, no el día que abrió: un negocio viejo que
INEGI registra por primera vez tiene fecha de alta reciente. Entre dos ediciones, un establecimiento es alta si su id
no estaba en la anterior (nuevo) o si vuelve tras faltar (reaparece), y es baja si estaba y ya no está. Una baja puede
ser un cierre o un registro que dejó de aparecer, y el DENUE tiene rezago en las bajas. Por eso las altas y bajas
miden cambios en el registro, no aperturas ni cierres exactos.

Fuente: síntesis del proyecto, «Conocimiento base del DENUE»; `semantic.establecimiento` y `semantic.dinamica`.

## El DENUE y los Censos Económicos

Los Censos Económicos 2024 (año de referencia 2023) cuentan unidades económicas con personal, ingresos y otros montos;
el DENUE es el directorio de ubicación que INEGI actualiza con ellos. Sus conteos se parecen pero no son iguales: el
DENUE suele registrar algo más. El Censo no cubre gobierno (sector 93) ni comercio ambulante. Para comparar, se usan
solo los sectores que cubre el Censo.

Fuente: `semantic.censo_sector` y `semantic.cobertura_censo`.

## Versiones del SCIAN y cómo comparar giros

El DENUE clasifica cada establecimiento con el Sistema de Clasificación Industrial de América del Norte (SCIAN), en
niveles de sector, subsector, rama, subrama y clase. La edición 2024-05 usa SCIAN 2018 y desde 2024-11 se usa SCIAN
2023. Para comparar ediciones por clase se usa la clase equivalente en SCIAN 2023 (`clase_scian_2023`); por sector o
macrosector se compara directo. En la edición 2026-11, INEGI corrigió el nombre de algunas clases que traían la
redacción del SCIAN 2018; los códigos no cambiaron. El portal agrupa los sectores en siete macrosectores.

Fuente: `semantic.actividad` y `semantic.edicion`; síntesis del proyecto, «Resultado de la carga 11/2026».

## Tamaño de los negocios, fijos y semifijos, comercio informal

El personal ocupado viene en rangos, no en conteos exactos: de «0 a 5 personas» a «251 y más personas». Un
micronegocio tiene de 0 a 10 personas. El DENUE incluye establecimientos fijos y semifijos (instalaciones que no se
mueven aunque sean frágiles), pero no el comercio ambulante que se desplaza ni la actividad informal sin ubicación
fija, así que cubre solo en parte el comercio en vía pública.

Fuente: `semantic.establecimiento`; diccionario de datos del DENUE (INEGI); síntesis del proyecto.

## Mercados, plazas y otros conglomerados

Un conglomerado es un lugar con muchos negocios juntos: mercados públicos, plazas y centros comerciales, centrales de
abasto, tianguis. El portal los arma con el campo de conglomerado del DENUE y con otras fuentes (padrones de mercados,
tianguis y OpenStreetMap). Los locales que declara un padrón no son un conteo del DENUE: un mercado puede declarar
más locales de los que el DENUE registra, porque hay locales vacíos, sin registrar o con varios puestos de un mismo
negocio.

Fuente: `semantic.conglomerado`; síntesis del proyecto, «Resultado del prototipo 1».

## Ubicación, colonias y calidad de los datos

Las coordenadas tienen calidad variable y algunas son centroides. El campo de colonia que trae INEGI es texto
inconsistente, así que el portal asigna la colonia por ubicación. Hay duplicados e identificadores que pueden cambiar
entre ediciones; el portal los reconcilia por id, por nombre y por cercanía.

Fuente: síntesis del proyecto, «Conocimiento base del DENUE» y «Modelo de datos».
