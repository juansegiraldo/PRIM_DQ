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

## Notas

- Si el catálogo ya está en `Files/config/` del Lakehouse (subida manual o ejecución previa del setup), puedes omitir la actividad 1 en ejecuciones posteriores o dejarla para mantener el catálogo actualizado.
- Asegúrate de que el Lakehouse seleccionado en cada actividad Notebook sea el mismo en todo el pipeline para que las tablas escritas por un notebook estén disponibles en los siguientes.
- Para exportar/importar el pipeline (por ejemplo como JSON o mediante APIs de Fabric), consulta la documentación de Fabric sobre gestión de items del workspace.
