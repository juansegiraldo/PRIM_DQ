# Capa de abstracción compartida para NB_TRNSF_*_v2.
# Contiene: df_load, pk_concatenation, FactError_ing, config_rules, TABLA_MAESTRO_A_ID.
#
# Uso en Fabric/Synapse:
#   1. Añadir dq_reglas_v2_common.py a Lakehouse Files y al path del notebook
#   2. import sys; sys.path.append("/lakehouse/default/Files")
#   3. from dq_reglas_v2_common import df_load, pk_concatenation, FactError_ing, config_rules, TABLA_MAESTRO_A_ID
#   4. config_rules(spark, id_error=ID_ERROR)  # df_load_fn opcional
#   5. FactError_ing(..., pipeline_runid=pipeline_runid)

import json
from typing import List, Tuple, Any, Optional

try:
    from pyspark.sql.functions import col, lit, concat_ws, current_timestamp
except ImportError:
    col = lit = concat_ws = current_timestamp = None  # Para entornos sin PySpark

# Mapeo tabla maestro Silver v2 (nombre normalizado) -> columna id en Silver (NB_JOIN_Maestros_v2)
TABLA_MAESTRO_A_ID = {
    "maestro_clientes_v2": "id_maestro_cliente",
    "maestro_proveedores_v2": "id_maestro_proveedor",
    "maestro_articulos_v2": "id_maestro_articulo",
    "maestro_precios_v2": "id_maestro_precio",
}


def df_load(spark, nombre_tabla: str, columna: str, workspace: str, schema: str, lakehouse: str):
    """
    Carga una tabla Delta desde el Lakehouse y valida la existencia de la columna objetivo.
    """
    source_path = f"abfss://{workspace}@onelake.dfs.fabric.microsoft.com/{lakehouse}.Lakehouse/Tables/{schema}/{nombre_tabla}"
    df = spark.read.format("delta").load(source_path)
    if columna not in df.columns:
        raise ValueError(f"La columna '{columna}' no existe en el DataFrame '{nombre_tabla}'")
    return df


def pk_concatenation(df, primary_keys: List[str]):
    """
    Genera un identificador de fila (PKRow) a partir de una o varias claves primarias.
    """
    if not all(isinstance(x, str) for x in primary_keys):
        raise TypeError("La lista debe contener solo strings")
    return df.withColumn("PKRow", concat_ws("_", *[col(c) for c in primary_keys]))


def FactError_ing(errores, nombre_tabla: str, columna: str, id_error: int, linea: str,
                  pipeline_runid: str, id_maestro_col: Optional[str] = None):
    """
    Construye la tabla de hechos de errores.
    Esquema: Table, Column, IDCampos, PKRow, IdMaestro, TSRead, IdError, IdPipelineExecution, Linea.
    """
    base = [
        lit(nombre_tabla).alias("Table"),
        lit(columna).alias("Column"),
        lit(nombre_tabla + "-" + columna).alias("IDCampos"),
        col("PKRow"),
    ]
    if id_maestro_col and id_maestro_col in errores.columns:
        base.append(col(id_maestro_col).alias("IdMaestro"))
    else:
        base.append(lit(None).cast("string").alias("IdMaestro"))
    base.extend([
        current_timestamp().alias("TSRead"),
        lit(id_error).alias("IdError"),
        lit(pipeline_runid).alias("IdPipelineExecution"),
        lit(linea).alias("Linea"),
    ])
    return errores.select(*base)


def config_rules(
    spark,
    id_error: int,
    df_load_fn=None,
    lakehouse_config: str = "lakehouse_bronze",
    schema_config: str = "config",
    table_config: str = "sap_in_v2",
    workspace: Optional[str] = None,
    debug: bool = False,
) -> List[Tuple[str, str, Any, List[str], Any]]:
    """
    Lee de config.sap_in_v2 las reglas con Id_error = id_error.
    Devuelve lista de (schema, table, column, primary_keys, linea).
    column y primary_keys se normalizan: si vienen como JSON list, se toma la primera columna.
    Si df_load_fn es None, usa df_load(spark, ...) del módulo.
    """
    from functools import partial
    if df_load_fn is None:
        df_load_fn = partial(df_load, spark)
    if workspace is None:
        workspace = spark.conf.get("trident.workspace.name")
    df = df_load_fn(table_config, "Id_error", workspace, schema_config, lakehouse_config)
    df = df.filter(col("Id_error") == id_error).select("schema", "table", "column", "PKs", "linea")
    resultado = []
    for row in df.collect():
        column_value = row["column"]
        if column_value and str(column_value).strip().startswith("["):
            column_value = json.loads(column_value)
        if isinstance(column_value, list):
            column_value = column_value[0] if column_value else None
        pks_value = row["PKs"]
        if pks_value and str(pks_value).strip().startswith("["):
            pks_value = json.loads(pks_value)
        resultado.append((row["schema"], row["table"], column_value, pks_value, row["linea"]))
    if debug:
        print(resultado)
    return resultado
