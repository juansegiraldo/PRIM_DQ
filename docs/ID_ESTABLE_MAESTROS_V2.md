# IDs estables en maestros v2 – Especificación para desarrollo

**Objetivo:** Que los IDs de los maestros (`id_maestro_cliente`, `id_maestro_proveedor`, `id_maestro_articulo`, `id_maestro_precio`) sean **estables** entre ejecuciones. Así, los errores guardados en `facterrors_v2` con `IdMaestro` seguirán apuntando al mismo registro aunque se vuelva a ejecutar el notebook de maestros.

---

## 1. Problema actual

En `NB_JOIN_Maestros_v2.ipynb` los IDs se generan con:

```python
F.row_number().over(w).cast("string")
```

- `row_number()` asigna 1, 2, 3… según el **orden** de las filas.
- En Spark ese orden puede cambiar entre ejecuciones (paralelismo, datos nuevos/borrados).
- El mismo cliente/proveedor/artículo puede recibir **otro número** cada vez que se recrean los maestros.
- Consecuencia: un error pasado con `IdMaestro = "5"` ya no corresponde al mismo registro.

---

## 2. Solución (alineada con SAP)

Usar un **ID determinístico** derivado de la **clave de negocio** que identifica cada fila, según las tablas estándar SAP:

| Maestro   | Clave natural (tablas SAP)     | Columnas a usar en el ID   |
|-----------|--------------------------------|----------------------------|
| Cliente   | KNA1: KUNNR; KNB1: KUNNR+BUKRS | KUNNR, BUKRS               |
| Proveedor | LFA1: LIFNR; LFB1: LIFNR+BUKRS | LIFNR, BUKRS               |
| Artículos | MARA: MATNR; MARC: MATNR+WERKS | MATNR, WERKS               |
| Precios   | EINA: INFNR; EINE: INFNR+EKORG | INFNR, EKORG               |

Mismo registro de negocio → mismo ID en todas las ejecuciones. No hace falta secuencia ni estado; el ID se calcula solo con los datos de la fila.

---

## 3. Cambios en `NB_JOIN_Maestros_v2.ipynb`

Sustituir en cada maestro la generación de ID: **quitar** `Window` + `row_number()` y **añadir** una columna calculada con `concat_ws` (prefijo + claves). Usar `F.coalesce(..., F.lit(""))` para que los NULL no rompan la concatenación.

---

### 3.1 Maestro Cliente (celda 3)

**Quitar:**

```python
w = Window.orderBy(F.coalesce(df_cliente["KUNNR"], F.lit("")), F.coalesce(df_cliente["BUKRS"], F.lit("")))
maestro_clientes = df_cliente.withColumn(
    "id_maestro_cliente",
    F.row_number().over(w).cast("string"),
).select(
```

**Poner:**

```python
maestro_clientes = df_cliente.withColumn(
    "id_maestro_cliente",
    F.concat_ws(
        "_",
        F.lit("CLI"),
        F.coalesce(F.col("KUNNR").cast("string"), F.lit("")),
        F.coalesce(F.col("BUKRS").cast("string"), F.lit("")),
    ),
).select(
```

El resto del `.select(...)` se deja igual.

---

### 3.2 Maestro Proveedor (celda 5)

**Quitar:**

```python
w = Window.orderBy(F.coalesce(df_proveedor["LIFNR"], F.lit("")), F.coalesce(df_proveedor["BUKRS"], F.lit("")))
maestro_proveedores = df_proveedor.withColumn(
    "id_maestro_proveedor",
    F.row_number().over(w).cast("string"),
).select(
```

**Poner:**

```python
maestro_proveedores = df_proveedor.withColumn(
    "id_maestro_proveedor",
    F.concat_ws(
        "_",
        F.lit("PRV"),
        F.coalesce(F.col("LIFNR").cast("string"), F.lit("")),
        F.coalesce(F.col("BUKRS").cast("string"), F.lit("")),
    ),
).select(
```

---

### 3.3 Maestro Artículos (celda 7)

**Quitar:**

```python
w = Window.orderBy(F.coalesce(df_articulos["MATNR"], F.lit("")), F.coalesce(df_articulos["WERKS"], F.lit("")))
maestro_articulos = df_articulos.withColumn(
    "id_maestro_articulo",
    F.row_number().over(w).cast("string"),
).select(
```

**Poner:**

```python
maestro_articulos = df_articulos.withColumn(
    "id_maestro_articulo",
    F.concat_ws(
        "_",
        F.lit("ART"),
        F.coalesce(F.col("MATNR").cast("string"), F.lit("")),
        F.coalesce(F.col("WERKS").cast("string"), F.lit("")),
    ),
).select(
```

---

### 3.4 Maestro Precios (celda 9)

**Quitar:**

```python
w = Window.orderBy(F.coalesce(df_precios["INFNR"], F.lit("")), F.coalesce(df_precios["EKORG"], F.lit("")))
maestro_precios = df_precios.withColumn(
    "id_maestro_precio",
    F.row_number().over(w).cast("string"),
).select(
```

**Poner:**

```python
maestro_precios = df_precios.withColumn(
    "id_maestro_precio",
    F.concat_ws(
        "_",
        F.lit("PRE"),
        F.coalesce(F.col("INFNR").cast("string"), F.lit("")),
        F.coalesce(F.col("EKORG").cast("string"), F.lit("")),
    ),
).select(
```

---

## 4. Formato del ID resultante

- **Cliente:**   `CLI_0000100001_1000` (ejemplo: KUNNR=0000100001, BUKRS=1000)
- **Proveedor:** `PRV_0000100002_1000`
- **Artículos:** `ART_MAT001__` (WERKS vacío → dos guiones; se puede normalizar después si se desea)
- **Precios:**   `PRE_5300000001_1000`

Los prefijos `CLI`, `PRV`, `ART`, `PRE` evitan colisiones entre maestros si en el futuro se cruzan tablas por `IdMaestro`.

---

## 5. Duplicados en el ID

Si por los joins (varios KNVV, KNBK, etc.) una misma combinación **KUNNR_BUKRS** (o análoga) aparece en varias filas, el ID será **el mismo** para todas. Opciones:

1. **Dejar así** si a nivel negocio se considera una sola entidad y los errores se asocian por ese ID.
2. **Incluir más columnas en el ID** hasta que la combinación sea única (por ejemplo para cliente: KUNNR, BUKRS, VKORG, VTWEG). Revisar qué columnas del join definen unicidad en vuestro caso.

Si ya hay duplicados con `row_number()`, el cambio a ID determinístico no los crea; solo hace que el mismo registro tenga siempre el mismo ID.

---

## 6. Compatibilidad con facterrors_v2

- Los notebooks NB_TRNSF_*_v2 ya escriben `IdMaestro` leyendo la columna `id_maestro_*` del maestro. No hace falta cambiar esos notebooks: seguirán leyendo el nuevo ID (string con formato `CLI_...`, `PRV_...`, etc.).
- Los errores **antiguos** tienen `IdMaestro` numérico (1, 2, 3…). Tras el cambio, esos IDs antiguos **no** coincidirán con los nuevos. Solo los errores generados **después** de desplegar este cambio tendrán el nuevo formato y enlazarán bien. Si se necesita historial, se puede mantener una tabla de maestros con el esquema antiguo para consultas históricas o hacer un mapeo puntual.

---

## 7. Referencias

- SAP: KNA1/KNB1 (KUNNR, BUKRS), LFA1/LFB1 (LIFNR, BUKRS), MARA/MARC (MATNR, WERKS), EINA/EINE (INFNR, EKORG) como claves de las tablas estándar.
- Práctica ETL/DW: claves sustitutas determinísticas a partir de la clave natural (hash o concatenación) para que el ID sea estable en rebuilds; `row_number()` no es determinístico entre ejecuciones en Spark.

---

## 8. Resumen de tareas

| # | Tarea |
|---|--------|
| 1 | En `NB_JOIN_Maestros_v2.ipynb`, reemplazar en las 4 celdas de maestros (Cliente, Proveedor, Artículos, Precios) la generación de ID: quitar `Window` + `row_number()`, usar `concat_ws` con prefijo y columnas de clave como arriba. |
| 2 | Ejecutar el notebook y comprobar que las tablas `Maestro_*_v2` tienen la nueva columna `id_maestro_*` con formato tipo `CLI_...`, `PRV_...`, etc. |
| 3 | Ejecutar al menos un notebook de reglas DQ (por ejemplo `NB_TRNSF_CheckNulls_v2`) y comprobar que `facterrors_v2` recibe `IdMaestro` con el nuevo formato y que el join con el maestro por ese ID funciona. |
| 4 | (Opcional) Si hay filas duplicadas por la misma clave (KUNNR_BUKRS, etc.), valorar añadir más columnas al `concat_ws` o documentar que varias filas comparten el mismo ID. |

Si necesitas una variante con **hash** (por ejemplo SHA2) en lugar de concatenación legible, se puede añadir en una siguiente iteración; la lógica (clave de negocio → ID estable) es la misma.
