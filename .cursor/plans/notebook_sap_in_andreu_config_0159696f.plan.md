---
name: Notebook sap_in_andreu config
overview: "Crear un notebook que mantenga la tabla `config.sap_in_andreu` en bronze: crearla (misma estructura que sap_in) si no existe, o hacer append del nuevo registro. El usuario define los valores del nuevo registro en variables en el propio notebook."
todos: []
isProject: false
---

# Notebook: crear sap_in_andreu en bronze/config

## Contexto

- **Referencia de estructura:** La tabla `sap_in` existe en el lakehouse bajo `config`, con columnas: `Id_error`, `schema`, `table`, `PKs`, `column`, `linea`. Esa estructura se usa para definir las reglas.
- **Destino:** Tabla `config.sap_in_andreu` en bronze, mismo esquema que `sap_in`. No se clona: se **crea vacía** (misma estructura) si no existe, o se hace **append** del nuevo registro si ya existe.
- **Interacción:** El notebook debe "preguntarle" al usuario qué poner en el nuevo registro: una celda con **variables que el usuario rellena** (Id_error, schema, table, PKs, column, linea) antes de ejecutar la celda que escribe en la tabla.

## Enfoque técnico

- Crear esquema si hace falta: `spark.sql("CREATE SCHEMA IF NOT EXISTS config")`.
- Comprobar si existe `config.sap_in_andreu` (p. ej. `spark.catalog.tableExists("config.sap_in_andreu")`).
- **Si no existe:** crear la tabla con el mismo esquema que `sap_in`. Leer `spark.table("config.sap_in").limit(0)` para obtener el schema, crear un DataFrame con ese schema y la fila que definió el usuario, y hacer `write.format("delta").mode("overwrite").saveAsTable("config.sap_in_andreu")`.
- **Si existe:** construir un DataFrame de una sola fila (los valores que el usuario puso en las variables) y hacer `write.format("delta").mode("append").saveAsTable("config.sap_in_andreu")`.
- Los tipos de `PKs` y `column` deben coincidir con los de `sap_in` (p. ej. string con formato JSON para listas).

## Estructura del notebook propuesto

1. **Celda 1 (Markdown)**
  Título y descripción: notebook para añadir una regla a `config.sap_in_andreu`; crea la tabla (misma estructura que `sap_in`) si no existe, o hace append si ya existe. El usuario debe rellenar la celda siguiente con los datos del nuevo registro.
2. **Celda 2 (Markdown)**
  Sección: **"Datos del nuevo registro — rellena aquí"**. Explicar cada campo: Id_error, schema, table, PKs (ej. `'["KUNNR"]'`), column, linea.
3. **Celda 3 (Código) — preguntar al usuario**

“Cómo añadir una regla nueva a sap_in_andreu”**.  
   Variables que el usuario debe editar: NUEVO_ID_ERROR, NUEVO_SCHEMA, NUEVO_TABLE, NUEVO_PKS (string JSON), NUEVO_COLUMN, NUEVO_LINEA. Sin escritura; solo definir variables.
4. **Celda 4 (Código)**  
    (Celda 4) “crear una regla nueva”:
  Lógica principal: crear esquema config si no existe; obtener schema de config.sap_in; construir DataFrame de una fila; si no existe config.sap_in_andreu → mode(overwrite), si existe → mode(append); mostrar resultado.
5. **Celda 5 (opcional, Markdown)**
  Nota: para añadir otra regla, editar la celda de variables (celda 3), cambiar los valores y volver a ejecutar la celda 4.

## Archivo a crear

- **Nuevo notebook:** [setup_sap_in_andreu.ipynb](setup_sap_in_andreu.ipynb) en la raíz del repo (mismo nivel que [setup_catalogo_lakehouse.ipynb](setup_catalogo_lakehouse.ipynb) y [setup_dim_tipo_error.ipynb](setup_dim_tipo_error.ipynb)).

## Detalles a tener en cuenta

- **Nombre de tabla en Spark:** En la imagen, `sap_in` aparece bajo el esquema `config`. En Fabric a veces las tablas del lakehouse se referencian como `config.sap_in`; si en tu entorno solo ves `sap_in` (sin prefijo), en la primera ejecución probar `spark.table("sap_in")` y, si falla, usar `spark.table("config.sap_in")`.
- **Tipos de columnas:** `PKs` y a veces `column` parecen arrays o strings con formato JSON; al hacer el clone con `df.write` se conservan los tipos. Al añadir una regla nueva, usar el mismo tipo (p. ej. string con formato `["KUNNR"]`) para mantener consistencia.
- **Id_error:** Al documentar “crear una regla nueva”, dejar claro que debe usarse un `Id_error` no usado aún (o alineado con `error_dim` si lo usan).

## Resumen del flujo

```mermaid
flowchart LR
  U[Usuario rellena variables] --> D[DataFrame 1 fila]
  D --> C{Existe config.sap_in_andreu?}
  C -->|No| N[Crear tabla overwrite]
  C -->|Sí| A[Append]
  N --> T[config.sap_in_andreu]
  A --> T
```



No se modifican otros notebooks ni el catálogo YAML; todo queda en el nuevo notebook.