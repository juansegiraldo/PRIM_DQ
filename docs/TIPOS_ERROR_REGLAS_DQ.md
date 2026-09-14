# Catálogo de tipos de error y reglas DQ (Id_error)

Referencia única de los códigos de error usados en `config.sap_in_v2`, `facterrors_v2` y los notebooks `NB_TRNSF_*_v2`.

## Fuente canónica

El catálogo base está definido en [catalogo_datos_sap.yaml](../catalogo_datos_sap.yaml) sección `tipos_error`. Este documento extiende esa referencia con el mapeo a notebooks y reglas.

---

## Tipos de error (Id_error)

| Id_error | Descripción | Tipo YAML | Notebook asociado |
|----------|-------------|-----------|-------------------|
| 1 | Nulo | `nulo` | NB_TRNSF_CheckNulls_v2 |
| 2 | Formato inválido | `formato` | NB_TRNSF_CheckEmails_v2 |
| 3 | Bloqueado/borrado | `bloqueado` | (pendiente) |
| 4 | Duplicado | `duplicado` | NB_TRNSF_CheckDuplicadosLiteral_v2 (usa 12) |
| 5 | Valor no permitido | `valor_no_permitido` | (vía reglas_dq) |
| 6 | Numérico inválido | `numerico` | NB_TRNSF_CheckCondicionesPago_v2 |
| 7 | Formato número banco | (extendido) | NB_TRNSF_CheckNumeroBanco_v2 |
| 8 | Formato IBAN | (extendido) | NB_TRNSF_CheckIban_v2 |
| 9 | Formato NIF/CIF | (extendido) | NB_TRNSF_CheckNifFormat_v2 |
| 10 | Formato código postal | (extendido) | NB_TRNSF_CheckPostalcode_v2 |
| 12 | Duplicado literal | (extendido) | NB_TRNSF_CheckDuplicadosLiteral_v2 |
| 13 | Método pago | (extendido) | NB_TRNSF_CheckMetodoPago_v2 |
| 14 | Coherencia fechas vigencia | (extendido) | NB_TRNSF_CheckRangoFechas_v2 |
| 15 | Valor no encontrado en catálogo | (extendido) | NB_TRNSF_CheckValorEnCatalogo_v2 |

---

## Mapeo tipo → Id_error (NB_SETUP_ConfigReglas_v2)

```python
TIPO_A_ID_ERROR = {
    "nulo": 1,
    "formato": 2,
    "bloqueado": 3,
    "duplicado": 4,
    "valor_no_permitido": 5,
    "numerico": 6,
}
```

Los Id_error 7-15 son extensiones específicas de reglas que no están en el mapeo genérico y deben definirse explícitamente en `reglas_dq_v2` del YAML.

---

## Reglas avanzadas (cross-column / por contexto)

Reglas que usan el contexto semántico (varias columnas o catálogos):

- **Id 8 (IBAN):** Coherencia país: IBAN (2 primeros caracteres) vs BANKS o vs columna `pais` en maestros Silver. Ver [NB_TRNSF_CheckIban_v2](../NB_TRNSF_CheckIban_v2.ipynb).
- **Id 10 (Código postal):** Formato válido según país (PSTLZ + LAND1). Ver [NB_TRNSF_CheckPostalcode_v2](../NB_TRNSF_CheckPostalcode_v2.ipynb).
- **Id 9 (NIF/CIF):** Formato según país (STCD1 + LAND1). Ver [NB_TRNSF_CheckNifFormat_v2](../NB_TRNSF_CheckNifFormat_v2.ipynb).
- **Id 14 (Rango fechas):** Coherencia IDATF <= IDATT. Ver [NB_TRNSF_CheckRangoFechas_v2](../NB_TRNSF_CheckRangoFechas_v2.ipynb).
- **Id 15 (Valor en catálogo):** LAND1, WAERS, MEINS, PSTAT en listas de referencia (YAML). Ver [NB_TRNSF_CheckValorEnCatalogo_v2](../NB_TRNSF_CheckValorEnCatalogo_v2.ipynb).

---

## Añadir una nueva regla

1. Decidir si reutiliza un Id_error existente (ej. 2 para formato) o definir uno nuevo (ej. 14).
2. Si es nuevo: añadir la entrada en `reglas_dq_v2` del YAML con `id_error` explícito.
3. Crear o reutilizar un notebook `NB_TRNSF_CheckXXX_v2` que use ese `ID_ERROR`.
4. Ejecutar NB_SETUP_ConfigReglas_v2 para actualizar `config.sap_in_v2`.

---

## Referencias

- [catalogo_datos_sap.yaml](../catalogo_datos_sap.yaml) – tipos_error, reglas_dq, reglas_dq_v2
- [NB_SETUP_ConfigReglas_v2.ipynb](../NB_SETUP_ConfigReglas_v2.ipynb) – YAML → config.sap_in_v2
- [dq_reglas_v2_common.py](../dq_reglas_v2_common.py) – funciones compartidas
