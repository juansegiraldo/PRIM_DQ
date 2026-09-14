# PRIM Data Quality

Proyecto de calidad de datos para tablas SAP en dominios: **artículos**, **cliente**, **proveedor**, **precios**.

## Estructura

- **Catálogo**: [`catalogo_datos_sap.yaml`](catalogo_datos_sap.yaml) – Descripción de las 25 tablas SAP (columnas, PKs, relaciones y definición de los maestros), más `reglas_dq` (reglas de calidad por maestro) y `tipos_error` (IdError).
- **Tablas por dominio**: `tablas_sap_articulos.csv`, `tablas_sap_cliente.csv`, `tablas_sap_proveedor.csv`, `tablas_sap_precios.csv`.

## Convención de tablas Delta

| Capa     | Convención              | Ejemplo                |
|----------|-------------------------|------------------------|
| Bronze fake | `bronze_<tabla>_fake` o `<tabla>_fake` | `bronze_kna1_fake`, `knb1_fake` |
| Silver   | `silver_<tabla>` o tabla tras DQ | `silver_kna1`          |
| Maestro  | `maestro_<dominio>`     | `maestro_cliente`      |

## Notebooks

### Generación de fakes (datos ficticios para DQ)

1. **fakes_cliente.ipynb** – KNA1, KNB1, KNVV, KNVP, KNVI, KNBK, KNKA.
2. **fakes_proveedor.ipynb** – LFA1, LFB1, LFM1, LFBK, LFC1.
3. **fakes_articulos.ipynb** – MARA, MAKT, MVKE, MARC, MARD, MARM, MEAN, MPOP, A017, A018.
4. **fakes_precios.ipynb** – EINA, EINE, KONP.

Ejecutar cada notebook en entorno PySpark (Fabric/Synapse) para crear las tablas bronze en el Lakehouse.

### Maestros consolidados

- **maestros_sap.ipynb** – Lee las tablas `bronze_*_fake` y escribe:
  - `maestro_cliente` (KNA1 + KNB1 + KNVV + KNBK)
  - `maestro_proveedor` (LFA1 + LFB1 + LFM1 + LFBK)
  - `maestro_articulos` (MARA + MAKT + MVKE + MARC)
  - `maestro_precios` (EINA + EINE)

Detalle de tablas que alimentan cada maestro y joins: ver sección `maestros` en `catalogo_datos_sap.yaml`.

### Catálogo de reglas DQ

El catálogo de reglas de calidad está en **`catalogo_datos_sap.yaml`**, en la sección **`reglas_dq`**. Ahí se definen todas las reglas por maestro (cliente, proveedor, articulos, precios).

- **Dónde está:** sección `reglas_dq` en [`catalogo_datos_sap.yaml`](catalogo_datos_sap.yaml). Los tipos de error (IdError 1–6) están en la sección `tipos_error` del mismo archivo.
- **Cuántas reglas hay:** ejecutar la celda "Resumen del catálogo de reglas" en `dq_maestros_fake_fact_errores.ipynb` (muestra total y por maestro), o inspeccionar el YAML.
- **Cómo añadir una regla:** editar el YAML y añadir una nueva entrada bajo el maestro correspondiente (`reglas_dq.cliente`, `reglas_dq.proveedor`, etc.). Cada regla tiene `tipo` (nulo, formato, duplicado, valor_no_permitido, numerico), `columna`, `descripcion` y, según el tipo, campos opcionales (`formato_nombre`, `regex_permitido`, `condicion`, etc.).
- **Distinción por maestro:** cada maestro tiene su propia lista bajo `reglas_dq.<maestro>` (cliente, proveedor, articulos, precios). El notebook de DQ recorre esas listas y aplica solo las reglas del maestro correspondiente.

### Configuración en Fabric

Para que el catálogo (`catalogo_datos_sap.yaml`) se lea en Fabric:

- **Opción 1:** Ejecutar el notebook **`setup_catalogo_lakehouse.ipynb`** (como primera actividad del pipeline o una vez). Copia el YAML a **Files/config/** del Lakehouse; los notebooks que usan el catálogo intentan primero esa ruta.
- **Opción 2:** Subir manualmente `catalogo_datos_sap.yaml` a la carpeta **Files/config/** del Lakehouse (por ejemplo `Files/config/catalogo_datos_sap.yaml`).

El notebook `dq_maestros_fake_fact_errores.ipynb` intenta cargar el catálogo desde la ruta del Lakehouse y, si falla, desde la ruta local (desarrollo). Ver [docs/PIPELINES_FABRIC.md](docs/PIPELINES_FABRIC.md) para el orden de ejecución en el pipeline.

### Flujo v2 (facterrors_v2 y config.sap_in_v2)

- **NB_SETUP_ConfigReglas_v2.ipynb** – Lee el YAML y escribe la tabla **config.sap_in_v2** (lista de reglas por Id_error, schema, table, column, PKs, linea).
- **NB_JOIN_Maestros_v2.ipynb** – Bronze → Silver: Maestro_Clientes_v2, Maestro_Proveedores_v2, Maestro_articulos_v2, Maestro_precios_v2.
- **NB_TRNSF_CheckNulls_v2.ipynb**, **NB_TRNSF_CheckCondicionesPago_v2.ipynb**, **NB_TRNSF_CheckIban_v2.ipynb**, **NB_TRNSF_CheckNifFormat_v2.ipynb**, **NB_TRNSF_CheckEmails_v2.ipynb**, **NB_TRNSF_CheckPostalcode_v2.ipynb**, **NB_TRNSF_CheckNumeroBanco_v2.ipynb**, **NB_TRNSF_CheckDuplicadosLiteral_v2.ipynb**, **NB_TRNSF_CheckMetodoPago_v2.ipynb** – Cada uno lee de config.sap_in_v2 y escribe en **facterrors_v2** (Gold).
- **NB_SETUP_DimTipoError.ipynb** – Crea dim_tipo_error en Gold. **NB_GOLD_CopiarMaestros_v2.ipynb** – Opcional: copia maestros v2 de Silver a Gold.

Orden de ejecución y modelo semántico: ver [docs/PIPELINES_FABRIC.md](docs/PIPELINES_FABRIC.md) y [docs/MODELO_SEMANTICO_POWERBI.md](docs/MODELO_SEMANTICO_POWERBI.md).

### DQ existentes (legacy)

- **dq_maestros_fake_fact_errores.ipynb** – Aplica las reglas del catálogo sobre cada maestro y escribe en `fake_fact_errores`.
- **FakeData_ARB (1).ipynb** – Fakes cliente y reglas de calidad (email).
- **dqp_principal_dq_notebook_silver_check-*** – Reglas por columna (origen de los NB_TRNSF_*_v2).
