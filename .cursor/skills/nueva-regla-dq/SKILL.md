---
name: nueva-regla-dq
description: Crea notebooks NB_TRNSF_Check*_v2 para reglas de calidad de datos PRIM. Usar cuando el usuario pida crear una nueva regla DQ, replicar la lógica de CheckNulls/CheckIban, o generar un notebook de validación de datos para Fabric/Synapse.
---

# Crear nueva regla DQ (NB_TRNSF_Check*_v2)

Genera un notebook de regla de calidad siguiendo el patrón de [NB_TRNSF_CheckNulls_v2](../../NB_TRNSF_CheckNulls_v2.ipynb) y [NB_TRNSF_CheckIban_v2](../../NB_TRNSF_CheckIban_v2.ipynb).

## Inputs requeridos

| Input | Tipo | Descripción |
|-------|------|-------------|
| `nombre_regla` | str | Nombre CamelCase, ej. `CheckRangoFechas`, `CheckEmailDominio` |
| `ID_ERROR` | int | Código según [docs/TIPOS_ERROR_REGLAS_DQ.md](../../docs/TIPOS_ERROR_REGLAS_DQ.md) (1-6 canónicos, 7+ extendidos) |
| `condicion_error` | str/código | Expresión PySpark que filtra filas con error. Ej: `col(columna_str).isNull()` o condición compuesta |

## Inputs opcionales

| Input | Tipo | Descripción |
|-------|------|-------------|
| `columnas_adicionales` | list[str] | Columnas extra necesarias (ej. IBAN usa BANKS, BANKL, BANKN, BKONT) |
| `descripcion` | str | Texto para el markdown del notebook |

## Estructura del notebook a generar

1. **Celda Markdown**: Título `# Regla de calidad: {nombre_regla} (v2)` y descripción
2. **Celda Parámetros**: `pipeline_runid`, `target_table = "dbo/facterrors_v2"`, `ID_ERROR`, `USE_CONFIG_TABLE`, `CAMPOS_OBJETIVO_FALLBACK`
3. **Celda Imports**: PySpark (DataFrame, col, lit, current_timestamp, concat_ws), typing.List, y funciones extra según la regla
4. **Celda Auxiliares**: `df_load`, `pk_concatenation`, `TABLA_MAESTRO_A_ID`, `FactError_ing`, `config_rules` (copiadas o referenciando dq_reglas_v2_common.py)
5. **Celda dq_check_XXX**: Función `dq_check_{nombre_snake}(nombre_tabla, columna, workspace, schema, lakehouse, primary_keys, linea)` que:
   - Normaliza `columna` a string
   - Carga con `df_load`
   - Valida PKs
   - Aplica `pk_concatenation`
   - **NÚCLEO**: `errores = df_indexed.filter(<condicion_error>)`
   - Resuelve `id_maestro_col` según `TABLA_MAESTRO_A_ID`
   - Devuelve `FactError_ing(...)`
6. **Celda Bucle**: `campos_objetivo = config_rules(ID_ERROR) if USE_CONFIG_TABLE else CAMPOS_OBJETIVO_FALLBACK`; for → `lista_dfs`
7. **Celda Escritura**: append solo si `count() > 0` en cada df

## Plantilla núcleo de la regla

La única parte que cambia entre reglas es la condición de filtrado:

```python
# Regla simple (ej. nulos)
errores = df_indexed.filter(col(columna_str).isNull())

# Regla con regex (ej. email)
errores = df_indexed.filter(
    col(columna_str).isNotNull() & (col(columna_str) != "") & 
    ~col(columna_str).rlike(r"^[\w\.\+\-]+@[\w\-]+\.[a-z]{2,}$")
)
```

## Reglas cross-column y por contexto

Para reglas que dependen de **varias columnas** (ej. formato según país: `[codigo_postal, pais]`, `[nif_cif, pais]`, coherencia fechas `[fecha_validez_inicio, fecha_validez_fin]`):

1. En **config_rules**: mantener `column` como lista cuando tenga 2 elementos (no hacer `column_value[0]`), para que el notebook reciba `["col1", "col2"]`.
2. En **reglas_dq_v2** del YAML: usar `column: ["col1", "col2"]` y registrar con el `id_error` correspondiente.
3. En la función de check: si `columna` es lista, cargar tabla asegurando que existan ambas columnas; aplicar lógica que use las dos (regex por país, fechas inicio <= fin, etc.).

Ejemplos de referencia:

- [NB_TRNSF_CheckPostalcode_v2](../../NB_TRNSF_CheckPostalcode_v2.ipynb) – formato código postal por país
- [NB_TRNSF_CheckNifFormat_v2](../../NB_TRNSF_CheckNifFormat_v2.ipynb) – formato NIF/CIF según país
- [NB_TRNSF_CheckRangoFechas_v2](../../NB_TRNSF_CheckRangoFechas_v2.ipynb) – coherencia fecha inicio <= fecha fin
- [NB_TRNSF_CheckValorEnCatalogo_v2](../../NB_TRNSF_CheckValorEnCatalogo_v2.ipynb) – valor en listas de `catalogos_referencia` (YAML)

## Referencias

- [NB_TRNSF_CheckNulls_v2](../../NB_TRNSF_CheckNulls_v2.ipynb) – regla más simple
- [NB_TRNSF_CheckIban_v2](../../NB_TRNSF_CheckIban_v2.ipynb) – regla compleja con columnas adicionales
- [docs/TIPOS_ERROR_REGLAS_DQ.md](../../docs/TIPOS_ERROR_REGLAS_DQ.md) – catálogo Id_error
- [dq_reglas_v2_common.py](../../dq_reglas_v2_common.py) – funciones compartidas
- [catalogo_datos_sap.yaml](../../catalogo_datos_sap.yaml) – añadir regla en `reglas_dq_v2` si es nuevo Id_error

## Después de crear el notebook

1. Añadir fila en `config.sap_in_v2` vía [NB_SETUP_ConfigReglas_v2](../../NB_SETUP_ConfigReglas_v2.ipynb) o editar `reglas_dq_v2` en el YAML
2. Nombrar el archivo: `NB_TRNSF_Check{NombreRegla}_v2.ipynb` (ej. `NB_TRNSF_CheckRangoFechas_v2.ipynb`)
