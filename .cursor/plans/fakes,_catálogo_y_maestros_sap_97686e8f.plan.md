---
name: Fakes, catálogo y maestros SAP
overview: Plan para añadir datos ficticios por tabla SAP, un catálogo de datos que documente cada tabla y sus relaciones, y cuatro scripts que construyan los maestros consolidados (artículos, cliente, proveedor, precios) a partir de las tablas bronze/silver.
todos: []
isProject: false
---

# Plan: Fakes por tabla, catálogo de datos y scripts de los 4 maestros SAP

## Contexto

- **Conversación previa**: Se dividió [tablas_sap_domains.csv](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\tablas_sap_domains.csv) en cuatro dominios: [tablas_sap_articulos.csv](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\tablas_sap_articulos.csv), [tablas_sap_cliente.csv](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\tablas_sap_cliente.csv), [tablas_sap_proveedor.csv](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\tablas_sap_proveedor.csv), [tablas_sap_precios.csv](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\tablas_sap_precios.csv).
- **Scripts existentes**:
  - [FakeData_ARB (1).ipynb](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\FakeData_ARB (1).ipynb): genera fakes para **cliente** (KNA1, KNB1, KNBK) con schema PySpark (`StructType`), datos con casos “buenos” y “malos” para DQ, y escribe tablas Delta (`bronze_*_fake` / `*_fake`).
  - [dqp_principal_dq_notebook_silver_check-nulls (1).ipynb](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\dqp_principal_dq_notebook_silver_check-nulls (1).ipynb): carga desde Lakehouse, aplica regla de nulos, genera `FactErrors`; parametrizado por tabla, columna y claves primarias.

---

## 1. Catálogo de datos

**Objetivo**: Un único artefacto que describa qué hay en cada tabla SAP por dominio (descripción, columnas clave, PKs, relaciones) para entender el modelo y usarlo en fakes y maestros.

**Propuesta**:

- **Formato**: Un archivo estructurado reutilizable por código y por personas. Opciones razonables:
  - **YAML** (recomendado): un `catalogo_datos_sap.yaml` con una sección por dominio y por tabla (nombre, descripción, columnas con tipo/descripción, claves primarias, relaciones con otras tablas).
  - Alternativa: Markdown (`CATALOGO_DATOS_SAP.md`) más legible pero menos explotable por scripts.
- **Contenido por tabla** (para las 25 tablas de los 4 CSVs):
  - `dominio`: articulos | cliente | proveedor | precios
  - `nombre_tabla`: ej. MARA, KNA1
  - `descripcion_sap`: una línea (ej. “Maestro de materiales – datos generales”)
  - `columnas`: lista de columnas con nombre, tipo (string/int/decimal/date), descripción breve, nullable
  - `claves_primarias`: lista de columnas que forman la PK
  - `relaciones`: tabla + columnas de enlace hacia otras tablas del catálogo (ej. KNB1 → KNA1 por KUNNR)
- **Origen de la información**: Definir esquemas y relaciones estándar SAP para estos objetos (MARA, MAKT, KNA1, LFA1, EINA, KONP, etc.) y documentarlos en el catálogo. Los schemas del notebook existente (KNA1, KNB1, KNBK) sirven de base para cliente; el resto se completa con referencias SAP habituales.
- **Uso posterior**: El mismo YAML puede usarse para (1) generar schemas PySpark en los scripts de fakes y (2) documentar los joins en los scripts de maestros.

**Entregable**: Un único archivo `catalogo_datos_sap.yaml` (o `CATALOGO_DATOS_SAP.md` si se prefiere solo documentación) en la raíz del proyecto.

---

## 2. Fakes por tabla

**Objetivo**: Tener datos ficticios para **todas** las tablas de los cuatro dominios, siguiendo el patrón de [FakeData_ARB (1).ipynb](d:\Users\juan.giraldo\Desktop\CodingCamp\PRIMDataQuality\FakeData_ARB (1).ipynb): schema + datos con casos válidos e inválidos para probar reglas DQ, escritura en Delta.

**Alcance por dominio**:


| Dominio   | Tablas (desde CSVs)                                        | Fakes ya existentes |
| --------- | ---------------------------------------------------------- | ------------------- |
| Cliente   | KNA1, KNB1, KNVV, KNVP, KNVI, KNBK, KNKA                   | KNA1, KNB1, KNBK    |
| Proveedor | LFA1, LFB1, LFM1, LFBK, LFC1                               | Ninguno             |
| Artículos | MARA, MAKT, MVKE, MARC, MARD, MARM, MEAN, MPOP, A017, A018 | Ninguno             |
| Precios   | EINA, EINE, KONP                                           | Ninguno             |


**Enfoque recomendado**:

- **Modular y reutilizable**: No un solo notebook gigante. Opciones:
  - **Opción A**: Un notebook por dominio (`fakes_cliente.ipynb`, `fakes_proveedor.ipynb`, `fakes_articulos.ipynb`, `fakes_precios.ipynb`), cada uno con celdas por tabla (schema + datos + `write` Delta), reutilizando el patrón de KNA1/KNB1/KNBK.
  - **Opción B**: Módulos Python (ej. `schemas_sap/`, `data_fakes/`) que definan schemas y listas de datos, más un notebook o script “orquestador” que los importe y escriba las tablas. Esto facilita reutilizar el catálogo (YAML) para generar schemas si se desea.
- **Contenido por tabla**:
  - Definir `StructType` coherente con el catálogo (y con estándar SAP).
  - Incluir filas “correctas” y filas con errores típicos (nulos, formatos incorrectos, duplicados, bloqueos) para alimentar el DQ (como en el notebook actual).
  - Nombre de tabla Delta: mismo criterio que ahora, ej. `bronze_kna1_fake`, `knb1_fake`, `knbk_fake`; para nuevas tablas usar convención `bronze_<tabla>_fake` o `<tabla>_fake`.
- **Priorización**: Completar primero **cliente** (KNVV, KNVP, KNVI, KNKA) para tener un dominio entero; luego **proveedor** (LFA1 es análogo a KNA1); después **artículos** (MARA como núcleo) y **precios** (EINA, EINE, KONP con claves que referencien material y proveedor).

**Entregables**:

- Cuatro notebooks (o módulos + orquestador) que generen todas las tablas fake de cada dominio.
- Convención de nombres de tablas Delta documentada en el catálogo o en un README breve.

---

## 3. Scripts para crear los 4 maestros

**Objetivo**: Cuatro “maestros” consolidados (una tabla o vista por dominio) que unan las tablas de cada dominio con los joins SAP habituales, listos para reporting y DQ.

**Definición de cada maestro** (joins típicos SAP):

- **Maestro Cliente**: Partir de KNA1 (datos generales). Join con KNB1 (por KUNNR, BUKRS), KNVV (ventas), KNBK (bancos), etc. Resultado: una fila por cliente-sociedad o por cliente según necesidad; columnas clave de cada tabla.
- **Maestro Proveedor**: Partir de LFA1. Join con LFB1 (sociedad), LFM1 (compras), LFBK (bancos), LFC1 si aplica. Una fila por proveedor-sociedad (o por proveedor).
- **Maestro Artículos**: Partir de MARA. Join con MAKT (textos), MVKE (ventas), MARC/MARD (plant/almacén), MARM (UM), MEAN (EAN), etc. Una fila por material (o por material-plant/almacén según necesidad).
- **Maestro Precios**: Partir de EINA/EINE (registros de información) y KONP (condiciones). Joins por material, proveedor, organización de compras, etc., para tener precios y condiciones en un solo dataset.

**Implementación**:

- **Entrada**: Tablas bronze (o silver cuando existan) con el sufijo `_fake` o el nombre estándar definido (ej. `bronze_kna1_fake`, `bronze_marа_fake`). Misma convención que en el notebook de DQ (ruta Lakehouse / nombre de tabla).
- **Salida**: Cuatro tablas Delta (o vistas) en el Lakehouse Silver (o destino acordado), por ejemplo:
  - `maestro_cliente`
  - `maestro_proveedor`
  - `maestro_articulos`
  - `maestro_precios`
- **Formato de los “scripts”**: Mantener el estilo del proyecto (notebooks PySpark en Fabric/Synapse). Opciones:
  - **Opción A**: Un notebook por maestro (`maestro_cliente.ipynb`, `maestro_proveedor.ipynb`, `maestro_articulos.ipynb`, `maestro_precios.ipynb`), cada uno con parámetros de workspace/lakehouse o variables al inicio.
  - **Opción B**: Un solo notebook `maestros_sap.ipynb` con una sección por dominio (carga de tablas del dominio, joins según catálogo, write del maestro).
- **Lógica por script**:
  - Leer desde el Lakehouse las tablas del dominio (nombres tomados de los CSVs de dominios o del catálogo).
  - Aplicar joins según relaciones del catálogo (y estándar SAP).
  - Seleccionar columnas finales (evitar duplicados de clave).
  - Escribir en la tabla maestro correspondiente en modo `overwrite` (o `append` con partición si se define estrategia de historización).

**Entregables**:

- Cuatro notebooks (o un notebook con cuatro secciones) que generen `maestro_cliente`, `maestro_proveedor`, `maestro_articulos`, `maestro_precios`.
- Documentación breve en el catálogo o README: qué tablas alimentan cada maestro y qué join se usa (o referencia al catálogo).

---

## Orden sugerido de implementación

```mermaid
flowchart LR
  subgraph phase1 [Fase 1]
    A[Catálogo datos SAP]
  end
  subgraph phase2 [Fase 2]
    B[Fakes Cliente restantes]
    C[Fakes Proveedor]
    D[Fakes Artículos]
    E[Fakes Precios]
  end
  subgraph phase3 [Fase 3]
    F[Script maestro cliente]
    G[Script maestro proveedor]
    H[Script maestro artículos]
    I[Script maestro precios]
  end
  A --> B
  A --> C
  A --> D
  A --> E
  B --> F
  C --> G
  D --> H
  E --> I
```



1. **Fase 1**: Crear el catálogo (YAML o MD) con las 25 tablas: descripción, columnas, PKs, relaciones. Esto fija el “contrato” para fakes y maestros.
2. **Fase 2**: Implementar fakes por dominio (completar cliente, luego proveedor, artículos, precios), reutilizando el patrón del notebook existente y alineando schemas al catálogo.
3. **Fase 3**: Implementar los cuatro scripts de maestros que lean las tablas bronze/silver y escriban las cuatro tablas consolidadas, usando las relaciones del catálogo.

---

## Resumen de entregables


| Entregable                          | Descripción                                                                                      |
| ----------------------------------- | ------------------------------------------------------------------------------------------------ |
| `catalogo_datos_sap.yaml` (o `.md`) | Catálogo con las 25 tablas: dominio, descripción, columnas, PKs, relaciones                      |
| Notebooks o módulos de fakes        | Fakes para todas las tablas de los 4 dominios (convención `bronze_*_fake` / `*_fake`)            |
| 4 scripts/notebooks de maestros     | Generan `maestro_cliente`, `maestro_proveedor`, `maestro_articulos`, `maestro_precios` en Silver |


No se modifican los notebooks de DQ existentes; los maestros y fakes usarán las mismas convenciones de nombres de tablas y Lakehouse que ya usan esos notebooks.