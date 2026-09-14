# Pipelines en Microsoft Fabric

Guía para crear un **Data pipeline** en Fabric que ejecute los notebooks del proyecto PRIM Data Quality en el orden correcto.

## Requisitos

- Workspace de Fabric con un **Lakehouse** (por defecto).
- Todos los notebooks del pipeline deben usar **el mismo Lakehouse** (asociado al notebook en la configuración de cada actividad).
- Los notebooks deben estar en el mismo workspace (o accesibles desde él).

## Orden de ejecución recomendado

1. **Setup catálogo (opcional pero recomendado)**  
   - Notebook: `setup_catalogo_lakehouse.ipynb`  
   - Copia `catalogo_datos_sap.yaml` a `Files/config/` del Lakehouse para que el notebook de DQ pueda leerlo.

2. **Datos base (tablas bronze y maestros)**  
   - Notebook: `setup_todas_tablas_y_maestros.ipynb`  
   - Crea todas las tablas bronze fake y los cuatro maestros (`maestro_cliente`, `maestro_proveedor`, `maestro_articulos`, `maestro_precios`).  
   - Alternativa: ejecutar en secuencia `fakes_cliente.ipynb`, `fakes_proveedor.ipynb`, `fakes_articulos.ipynb`, `fakes_precios.ipynb` y luego `maestros_sap.ipynb`.

3. **DQ (reglas de calidad)**  
   - Notebook: `dq_maestros_fake_fact_errores.ipynb`  
   - Lee el catálogo desde el Lakehouse (o local) y escribe los errores en la tabla `fake_fact_errores`.

4. **Dimensión tipo error (opcional, para modelo semántico)**  
   - Notebook: `setup_dim_tipo_error.ipynb`  
   - Crea la tabla `dim_tipo_error` (IdError, DescripcionError) a partir del catálogo. Útil si vas a crear el modelo semántico para Power BI (ver [MODELO_SEMANTICO_POWERBI.md](MODELO_SEMANTICO_POWERBI.md)).

## Pasos en Fabric (UI)

1. En el workspace, crear un **Data pipeline** (Data Factory > Data pipeline).
2. Asignar un nombre, por ejemplo **PRIM DQ – Full**.
3. Añadir actividades **Notebook**:
   - Arrastrar **Notebook** desde el panel de actividades.
   - En **Settings**: elegir el Lakehouse y el notebook correspondiente (p. ej. `setup_catalogo_lakehouse`).
   - Repetir para cada notebook en el orden indicado arriba.
4. Encadenar las actividades con **On success**: conectar la salida correcta (verde) de cada actividad con la siguiente.
5. Configurar la autenticación de cada actividad Notebook según la identidad que deba ejecutar el pipeline (por ejemplo, el usuario que modifica el pipeline o una cuenta de servicio).
6. Guardar y ejecutar el pipeline (manual o con programación).

## Flujo v2: facterrors_v2 y config.sap_in_v2

Orden recomendado para el flujo que escribe en **facterrors_v2** (Gold) y usa la tabla de configuración **config.sap_in_v2**:

1. **Setup catálogo**  
   - `setup_catalogo_lakehouse.ipynb` – Sube el YAML a `Files/config/` del Lakehouse.

2. **Configuración de reglas v2**  
   - `NB_SETUP_ConfigReglas_v2.ipynb` – Lee el YAML (reglas_dq + maestros y/o reglas_dq_v2) y escribe la tabla **config.sap_in_v2** en el lakehouse (bronze). Los notebooks de reglas leen de esta tabla.

3. **Maestros Silver v2**  
   - `NB_JOIN_Maestros_v2.ipynb` – Construye Maestro_Clientes_v2, Maestro_Proveedores_v2, Maestro_articulos_v2, Maestro_precios_v2 en **Silver** (LH_STORE_Silver).

4. **Dimensión tipo error en Gold**  
   - `NB_SETUP_DimTipoError.ipynb` – Crea **dim_tipo_error** en el Lakehouse **Gold** (LH_STORE_Gold) para el modelo semántico.

5. **Reglas DQ v2** (orden indistinto; todas hacen append a facterrors_v2)  
   - `NB_TRNSF_CheckNulls_v2.ipynb`  
   - `NB_TRNSF_CheckCondicionesPago_v2.ipynb`  
   - `NB_TRNSF_CheckIban_v2.ipynb`  
   - `NB_TRNSF_CheckNifFormat_v2.ipynb`  
   - `NB_TRNSF_CheckEmails_v2.ipynb`  
   - `NB_TRNSF_CheckPostalcode_v2.ipynb`  
   - `NB_TRNSF_CheckNumeroBanco_v2.ipynb`  
   - `NB_TRNSF_CheckDuplicadosLiteral_v2.ipynb`  
   - `NB_TRNSF_CheckMetodoPago_v2.ipynb`  

6. **Opcional: copiar maestros a Gold**  
   - `NB_GOLD_CopiarMaestros_v2.ipynb` – Copia los cuatro maestros v2 de Silver a Gold. Útil si el modelo semántico apunta solo al Lakehouse Gold.

Requisitos: Lakehouse **bronze** (para config.sap_in_v2), **Silver** (maestros v2 y tablas origen de las reglas), **Gold** (facterrors_v2, dim_tipo_error). Ajusta los nombres de lakehouse (LH_STORE_Silver, LH_STORE_Gold, lakehouse_bronze) en los notebooks según tu workspace.

## Notas

- Si el catálogo ya está en `Files/config/` del Lakehouse (subida manual o ejecución previa del setup), puedes omitir la actividad 1 en ejecuciones posteriores o dejarla para mantener el catálogo actualizado.
- Asegúrate de que el Lakehouse seleccionado en cada actividad Notebook sea el mismo en todo el pipeline para que las tablas escritas por un notebook estén disponibles en los siguientes.
- Para exportar/importar el pipeline (por ejemplo como JSON o mediante APIs de Fabric), consulta la documentación de Fabric sobre gestión de items del workspace.
