# Plan: Abstracción reglas DQ v2 con config.sap_in_v2

## Decisión: tabla `config.sap_in_v2`

- **Todas las reglas v2** leen la configuración (schema, table, column, PKs, linea, id_error) desde la tabla **config.sap_in_v2** en Fabric (lakehouse bronze, schema `config`).
- Un **script/notebook de setup** transforma las reglas definidas en el YAML y escribe el resultado en **config.sap_in_v2**, de modo que migrar = subir YAML + ejecutar el setup.

---

## 1. Esquema de config.sap_in_v2

Columnas (misma idea que config.sap_in):

| Columna   | Tipo   | Descripción                                      |
|----------|--------|--------------------------------------------------|
| Id_error | int    | Código del tipo de regla (1 nulo, 2 formato, …)  |
| schema   | string | Esquema de la tabla (p. ej. dbo)                 |
| table    | string | Nombre de la tabla en Silver/Gold                 |
| column   | string | Columna a validar (o JSON array si varias)        |
| PKs      | string | JSON array de claves primarias, p. ej. ["KUNNR"]  |
| linea    | string | Descripción o línea de negocio (opcional)         |

Opcional para más adelante: `lakehouse_origen` para apuntar a otro lakehouse.

---

## 2. Script que transforma YAML → config.sap_in_v2

- **Notebook:** `NB_SETUP_ConfigReglas_v2.ipynb`
- **Fuente:** `catalogo_datos_sap.yaml` (desde Lakehouse Files o ruta local como fallback).
- **Lógica:**
  1. Cargar YAML (ruta Lakehouse Files primero, luego local).
  2. **Opción A – Lista explícita:** Si existe la sección `reglas_dq_v2` en el YAML (lista de objetos con id_error, schema, table, column, PKs, linea), convertir cada objeto a una fila.
  3. **Opción B – Desde reglas_dq + maestros:** Transformar la sección actual `reglas_dq` y `maestros` en filas de config:
     - Maestro (cliente/proveedor/articulos/precios) → tabla Silver v2 (Maestro_Clientes_v2, Maestro_Proveedores_v2, Maestro_articulos_v2, Maestro_precios_v2).
     - tipo → Id_error (nulo=1, formato=2, duplicado=4, valor_no_permitido=5, numerico=6).
     - columna SAP → columna Silver v2 según mapeo (pais, codigo_postal, email, condiciones_pago, iban, nif_cif, formas_pago, etc.).
     - PKs según maestro v2: numero_cliente, numero_proveedor, numero_material, id_maestro_precio (o numero_registro_informacion).
  4. Unir todas las filas (reglas_dq_v2 si existe + filas generadas desde reglas_dq).
  5. Crear schema `config` si no existe; escribir DataFrame en **config.sap_in_v2** (mode overwrite para idempotencia).

- **Salida:** Tabla `config.sap_in_v2` en el lakehouse asociado al notebook (bronze), lista para que los notebooks NB_TRNSF_*_v2 la lean.

---

## 3. Uso en el resto del plan

- **NB_TRNSF_*_v2:** Todos leen de **config.sap_in_v2** (no de config.sap_in). Por ejemplo: `df = spark.table("config.sap_in_v2")` o leer desde el lakehouse bronze donde se creó la tabla.
- **Orden en Fabric:** (1) Subir YAML a Lakehouse Files, (2) Ejecutar NB_SETUP_ConfigReglas_v2, (3) Ejecutar maestros v2 y luego los NB_TRNSF_*_v2.
- **Cliente “no programático”:** Puede añadir filas a mano en config.sap_in_v2 (o vía carga desde Excel) sin tocar código; o editar el YAML y volver a ejecutar el setup.

---

## 4. Resumen de artefactos

| Artefacto | Descripción |
|-----------|-------------|
| config.sap_in_v2 | Tabla en Fabric (schema `config`) con una fila por regla. Se crea en el lakehouse asociado al notebook. |
| [NB_SETUP_ConfigReglas_v2.ipynb](../NB_SETUP_ConfigReglas_v2.ipynb) | Script: lee YAML (reglas_dq + maestros → filas; opcional reglas_dq_v2 explícitas), escribe config.sap_in_v2 (overwrite). |
| catalogo_datos_sap.yaml | reglas_dq + maestros se transforman automáticamente; opcional sección reglas_dq_v2 (lista con id_error, schema, table, column, PKs, linea). |
| NB_TRNSF_*_v2 | Actualizar para leer config.sap_in_v2 en lugar de config.sap_in. |
