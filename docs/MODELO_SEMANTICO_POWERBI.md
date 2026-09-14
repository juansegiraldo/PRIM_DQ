# Modelo semántico en Fabric para Power BI

Pasos para crear un **modelo semántico** en Microsoft Fabric que use las tablas del Lakehouse (maestros y tabla de hechos de errores) con relaciones ya definidas, de modo que en Power BI solo tengas que conectarte al dataset sin recrear relaciones.

Hay dos flujos posibles: **legacy** (fake_fact_errores + maestros sin sufijo) y **v2** (facterrors_v2 + maestros _v2 + dim_tipo_error en Gold).

---

## Flujo v2 (recomendado): facterrors_v2 en Gold

### Tablas a incluir en el modelo (Gold)

- **facterrors_v2** (hecho): Table, Column, IDCampos, PKRow, **IdMaestro**, IdError, TSRead, IdPipelineExecution, Linea. Producida por los notebooks NB_TRNSF_*_v2.
- **dim_tipo_error** (dimensión): IdError, DescripcionError. Crear con `NB_SETUP_DimTipoError.ipynb` en Gold.
- **Maestro_Clientes_v2**: clave id_maestro_cliente (o numero_cliente). En Silver o copiada a Gold con `NB_GOLD_CopiarMaestros_v2.ipynb`.
- **Maestro_Proveedores_v2**: clave id_maestro_proveedor (o numero_proveedor).
- **Maestro_articulos_v2**: clave id_maestro_articulo (o numero_material).
- **Maestro_precios_v2**: clave id_maestro_precio (o numero_registro_informacion).

### Relaciones (v2)

1. **facterrors_v2[IdError] → dim_tipo_error[IdError]** – Cardinalidad \*:1, filtro desde fact.
2. **facterrors_v2[IdMaestro] → Maestro_Clientes_v2[id_maestro_cliente]** – Para filas donde Table = Maestro_Clientes_v2 (relación inactiva si hay varias).
3. **facterrors_v2[IdMaestro] → Maestro_Proveedores_v2[id_maestro_proveedor]** – Análogo.
4. **facterrors_v2[IdMaestro] → Maestro_articulos_v2[id_maestro_articulo]** – Análogo.
5. **facterrors_v2[IdMaestro] → Maestro_precios_v2[id_maestro_precio]** – Análogo.

En Power BI: marcar como activa la relación con dim_tipo_error; usar USERELATIONSHIP o relaciones inactivas para filtrar por maestro según el informe.

---

## Flujo legacy: fake_fact_errores

### Tablas a incluir en el modelo

- **fake_fact_errores** (hecho): Maestro, Table, Column, PKRow, TSRead, IdError, DescripcionError, IdPipelineExecution.
- **dim_tipo_error** (dimensión): IdError, DescripcionError. Crear desde el catálogo con el notebook `setup_dim_tipo_error.ipynb` o manualmente.
- **maestro_cliente**: clave KUNNR.
- **maestro_proveedor**: clave LIFNR.
- **maestro_articulos**: clave MATNR.
- **maestro_precios**: clave INFNR.

## Relaciones a configurar

1. **fake_fact_errores[IdError] → dim_tipo_error[IdError]**  
   - Cardinalidad: muchos a uno (\*:1).  
   - Dirección del filtro: única (desde fake_fact_errores hacia dim_tipo_error).  
   - Activa: sí.

2. **fake_fact_errores → maestro_cliente**  
   - Columnas: **fake_fact_errores[PKRow]** → **maestro_cliente[KUNNR]**.  
   - Cardinalidad: muchos a uno.  
   - Usar solo para filas donde `Maestro = "cliente"`. En informes, filtrar por Maestro o usar como relación inactiva si hay varias relaciones desde la fact.

3. **fake_fact_errores → maestro_proveedor**  
   - **fake_fact_errores[PKRow]** → **maestro_proveedor[LIFNR]**.

4. **fake_fact_errores → maestro_articulos**  
   - **fake_fact_errores[PKRow]** → **maestro_articulos[MATNR]**.

5. **fake_fact_errores → maestro_precios**  
   - **fake_fact_errores[PKRow]** → **maestro_precios[INFNR]**.

En Power BI, si se definen varias relaciones entre la misma fact y distintas dimensiones por la misma columna (PKRow), marcar como **activa** solo la que vaya a usarse por defecto y usar **USERELATIONSHIP** en medidas cuando se quiera filtrar por otro maestro. Alternativamente, usar una sola relación activa (p. ej. con dim_tipo_error) y el resto inactivas, activándolas en medidas según el contexto.

## Pasos en Fabric (crear el modelo semántico)

1. En el mismo workspace, crear un **Semantic model** (o “Dataset”) nuevo.
2. Origen de datos: **Lakehouse**; seleccionar el mismo Lakehouse que usan los notebooks.
3. Modo: **Direct Lake** si está disponible (recomendado para mejor rendimiento).
4. Añadir las tablas: `fake_fact_errores`, `dim_tipo_error`, `maestro_cliente`, `maestro_proveedor`, `maestro_articulos`, `maestro_precios`.
5. Abrir la **vista de modelo** y crear las relaciones anteriores (arrastrar columnas o usar “Administrar relaciones”), con la cardinalidad y dirección indicadas.
6. Guardar el modelo semántico.

## Consumo desde Power BI

- En Power BI Desktop o en el servicio: **Obtener datos** (o **Conectar a datos**) → **Power BI semantic models** (o “Datasets”) → elegir el modelo semántico publicado en Fabric.
- Las relaciones ya estarán definidas; no es necesario recrearlas en el informe.

## Dimensión dim_tipo_error

- **Flujo v2:** Ejecutar **`NB_SETUP_DimTipoError.ipynb`**, que escribe `dim_tipo_error` en el Lakehouse **Gold** (IdError, DescripcionError). El catálogo debe estar en Lakehouse Files o local.
- **Flujo legacy:** Ejecutar **`setup_dim_tipo_error.ipynb`** (en Old o la versión que escribe en el lakehouse por defecto). Ejecutar después de que el catálogo esté disponible (por ejemplo tras `setup_catalogo_lakehouse.ipynb`).
