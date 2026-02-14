---
name: Fabric pipelines y modelo semántico
overview: Plan para guardar el YAML en Fabric (Lakehouse Files), orquestar la ejecución con pipelines de Data Factory y documentar la creación de un modelo semántico sobre el Lakehouse para que Power BI consuma los datos con relaciones ya definidas.
todos: []
isProject: false
---

# Pipelines en Fabric, YAML en Lakehouse y modelo semántico para Power BI

## Contexto

- Hoy los notebooks escriben tablas Delta en el catálogo por defecto del Lakehouse (`saveAsTable`) y el YAML se lee desde ruta local (`catalogo_datos_sap.yaml`), lo que falla en Fabric si el archivo no está en el workspace/Lakehouse.
- No hay pipelines definidos ni modelo semántico: en Power BI habría que volver a definir relaciones en cada informe.

## Objetivos

1. **YAML persistido en Fabric**: que el catálogo (YAML) viva en el Lakehouse y los notebooks lo lean desde ahí.
2. **Pipelines de ejecución**: pipeline(s) en Fabric Data Factory que ejecuten los notebooks en el orden correcto.
3. **Modelo semántico**: un modelo semántico en Fabric que apunte al Lakehouse con tablas y relaciones definidas, para conectar desde Power BI sin recrear relaciones.

---

## 1. Guardar el YAML en el Lakehouse

**Idea:** El YAML es la fuente de verdad en repo; en Fabric debe estar donde el notebook pueda leerlo (p. ej. **Lakehouse > Files**).

**Opciones:**

- **A) Subida manual + ruta fija:** Documentar que se suba `catalogo_datos_sap.yaml` a la carpeta **Files** del Lakehouse (p. ej. `Files/config/catalogo_datos_sap.yaml`). En los notebooks que usan el catálogo (hoy solo [dq_maestros_fake_fact_errores.ipynb](dq_maestros_fake_fact_errores.ipynb)) usar una ruta que funcione en Fabric, por ejemplo:
  - `CATALOGO_PATH = "/lakehouse/default/Files/config/catalogo_datos_sap.yaml"`  
  o la variante que use tu workspace (`default` puede cambiar). Añadir al inicio del notebook (o en un bloque de parámetros) la lógica para intentar primero la ruta del Lakehouse y, si falla, la ruta relativa (desarrollo local).
- **B) Notebook de “setup” que copie el YAML al Lakehouse:** Crear un notebook (p. ej. `setup_catalogo_lakehouse.ipynb`) que:
  - Lea el YAML desde una ruta de origen (variable: ruta en repo/workspace o contenido embebido como plan B).
  - Escriba el contenido en el Lakehouse vía `mssparkutils.fs.put()` o creando el archivo en `abfss://.../Files/config/catalogo_datos_sap.yaml`.
  - Se ejecute una vez (o en cada pipeline) antes de los notebooks que dependen del catálogo. Así el “artefacto” del YAML queda guardado en el Lakehouse.

**Recomendación:** A + B: documentar la ruta estándar en el Lakehouse, hacer que el notebook DQ use esa ruta (con fallback a ruta local) y ofrecer un notebook de setup que copie el YAML al Lakehouse para no depender de subida manual.

**Entregables:**

- Actualizar `CATALOGO_PATH` en [dq_maestros_fake_fact_errores.ipynb](dq_maestros_fake_fact_errores.ipynb) para probar primero ruta Lakehouse (p. ej. `/lakehouse/default/Files/config/catalogo_datos_sap.yaml`) y luego ruta relativa; o leer con `mssparkutils.fs` si está disponible.
- Nuevo notebook `setup_catalogo_lakehouse.ipynb` (o similar) que escriba el YAML en esa ruta del Lakehouse.
- En [README.md](README.md): sección breve “Configuración en Fabric” (dónde dejar el YAML y opción de ejecutar el setup).

---

## 2. Pipelines de ejecución en Fabric

En Fabric, los pipelines se crean en la **experiencia Data Factory** del workspace (UI). No hay hoy un formato estándar en repo para definirlos como código (sí se pueden exportar/importar o usar APIs). Por tanto el plan se centra en **qué hacer en la UI** y en **documentación** reutilizable.

**Orden lógico de ejecución:**

1. **Setup (opcional):** notebook que copia el YAML al Lakehouse (`setup_catalogo_lakehouse.ipynb`).
2. **Datos base:** notebook que crea tablas bronze y maestros, p. ej. [setup_todas_tablas_y_maestros.ipynb](setup_todas_tablas_y_maestros.ipynb) (o en secuencia: fakes_cliente, fakes_proveedor, fakes_articulos, fakes_precios y luego maestros_sap).
3. **DQ:** [dq_maestros_fake_fact_errores.ipynb](dq_maestros_fake_fact_errores.ipynb) (lee el YAML del Lakehouse y escribe en `fake_fact_errores`).

**Pasos en Fabric:**

- Crear un **Data pipeline** en el workspace.
- Añadir actividades **Notebook**: una por cada notebook, en el orden anterior.
- En cada actividad Notebook: elegir el Lakehouse correcto y el notebook; configurar autenticación (identidad del usuario que modifica el pipeline o cuenta de servicio).
- Encadenar con **On success** (y opcionalmente “On failure” para notificación o paso alternativo).

**Entregables:**

- Documentación en el README o en un `docs/PIPELINES_FABRIC.md`: nombre sugerido del pipeline (p. ej. “PRIM DQ – Full”), orden de notebooks, qué Lakehouse usar y que todos los notebooks deben usar el **mismo** Lakehouse por defecto.
- Opcional: si más adelante se usa exportación de pipeline (JSON/Bicep), añadir a la doc la forma de importar ese artefacto.

---

## 3. Modelo semántico para Power BI (sin recrear relaciones)

**Objetivo:** Un **modelo semántico** en Fabric que tome las tablas del Lakehouse (maestros + `fake_fact_errores`), defina relaciones una sola vez y permita a Power BI conectarse y usarlas directamente.

**Tablas relevantes en el Lakehouse:**

- **Hecho:** `fake_fact_errores` (Maestro, Table, Column, PKRow, TSRead, IdError, DescripcionError, IdPipelineExecution).
- **Dimensiones de maestros:** `maestro_cliente` (KUNNR, …), `maestro_proveedor` (LIFNR, …), `maestro_articulos` (MATNR, …), `maestro_precios` (INFNR, …).
- **Dimensión de tipo de error:** no existe hoy como tabla; se puede crear una pequeña tabla Delta o vista “dim_tipo_error” (IdError, DescripcionError) a partir de `tipos_error` del YAML, o definir la dimensión solo en el modelo (tabla calculada o tabla estática en Power BI).

**Relaciones sugeridas:**

- **fake_fact_errores[IdError] → DimTipoError[IdError]** (1:N, muchos a uno). DimTipoError puede ser una tabla en el Lakehouse (notebook que la cree desde el catálogo) o una tabla importada/estática en el modelo.
- **fake_fact_errores → maestros (por maestro):**  
  - Para “cliente”: cuando `Maestro = "cliente"`, `PKRow` = KUNNR → relación **fake_fact_errores[PKRow] → maestro_cliente[KUNNR]** (muchos a uno, opcional: filtrar por Maestro en el informe).  
  - Análogo para proveedor (PKRow → LIFNR), artículos (PKRow → MATNR), precios (PKRow → INFNR).  
  En Power BI se pueden tener varias relaciones entre la misma pareja de tablas (una activa, otras inactivas) o usar una tabla puente; la opción más simple es una relación activa por cada maestro y usar **USERELATIONSHIP** o filtros por `Maestro` según el informe.

**Creación del modelo en Fabric:**

- Crear un **Semantic model** (o “Dataset”) en el mismo workspace.
- Origen: **Lakehouse** (mismo que usan los notebooks); modo **Direct Lake** si está disponible.
- Añadir tablas: `fake_fact_errores`, `maestro_cliente`, `maestro_proveedor`, `maestro_articulos`, `maestro_precios` y, si se crea, `dim_tipo_error`.
- En la vista de modelo, definir las relaciones anteriores (cardinalidad, dirección, “filter direction” si aplica).

**Entregables:**

- Documentación (p. ej. `docs/MODELO_SEMANTICO_POWERBI.md` o sección en README): pasos para crear el modelo semántico en Fabric, qué tablas incluir y qué relaciones configurar (con nombres de columnas y cardinalidad), para que en Power BI solo se “Conectar a un dataset de Fabric” y no recrear relaciones.
- Opcional: un notebook que cree la tabla **dim_tipo_error** en el Lakehouse (IdError, DescripcionError) a partir del catálogo, para tener una dimensión única y reutilizable en el modelo.

---

## 4. Resumen de artefactos


| Artefacto                                            | Descripción                                                                  |
| ---------------------------------------------------- | ---------------------------------------------------------------------------- |
| `setup_catalogo_lakehouse.ipynb`                     | Copia el YAML al Lakehouse (Files) para que el DQ y otros notebooks lo lean. |
| Cambio en `dq_maestros_fake_fact_errores.ipynb`      | `CATALOGO_PATH` que priorice ruta Lakehouse y/o `mssparkutils.fs`.           |
| README / `docs/PIPELINES_FABRIC.md`                  | Cómo crear el pipeline en Fabric (orden de notebooks, Lakehouse).            |
| README / `docs/MODELO_SEMANTICO_POWERBI.md`          | Pasos para crear el modelo semántico y relaciones; consumo desde Power BI.   |
| Opcional: notebook o celda que cree `dim_tipo_error` | Tabla Delta con IdError y DescripcionError para el modelo semántico.         |


---

## Diagrama de flujo

```mermaid
flowchart LR
  subgraph repo [Repo]
    YAML[catalogo_datos_sap.yaml]
  end
  subgraph fabric [Fabric]
    setup[Setup notebook]
    lakehouse[Lakehouse]
    pipeline[Data Pipeline]
    nb_fakes[Fakes / setup tablas]
    nb_maestros[Maestros]
    nb_dq[DQ fake_fact_errores]
    semantic[Modelo semántico]
    PBI[Power BI]
  end
  YAML --> setup
  setup --> lakehouse
  lakehouse --> nb_dq
  pipeline --> setup
  pipeline --> nb_fakes
  pipeline --> nb_maestros
  pipeline --> nb_dq
  lakehouse --> semantic
  semantic --> PBI
```



Con esto tendrás el YAML guardado en Fabric, pipelines que ejecuten los notebooks en orden y un modelo semántico al que Power BI pueda atacar sin recrear relaciones.