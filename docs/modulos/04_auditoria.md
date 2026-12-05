# Módulo: auditoria.py

## 📋 Propósito
Genera **reportes completos de trazabilidad y validación** para documentar:
- Transformaciones aplicadas paso a paso
- Validaciones de integridad referencial
- Análisis del impacto de la corrección de zonas horarias
- Estadísticas antes vs después de limpieza

---

## 📦 Dependencias

\\\python
import pandas as pd
from src.config import UMBRAL_TIEMPO_MAX_MIN, UMBRAL_TIEMPO_MIN_MIN
from src.limpieza import convertir_fecha_a_ecuador
\\\

---

## 🔧 Funciones Públicas

### \generar_auditoria()\

\\\python
def generar_auditoria(dfs_raw: dict, dfs_limpios: dict) -> tuple[pd.DataFrame, str]
\\\

**Descripción:** Genera auditoría completa comparando datos crudos vs limpios

**Parámetros:**
- \dfs_raw\: Diccionario con DataFrames originales
  \\\python
  {"train": df_tr_raw, "nuevos": df_nv_raw, "restaurantes": df_rs_raw, "clima": df_cl_raw"}
  \\\
- \dfs_limpios\: Diccionario con DataFrames procesados
  \\\python
  {"train": df_tr_clean, "nuevos": df_nv_clean, "restaurantes": df_rs_clean, "clima": df_cl_clean"}
  \\\

**Retorna:**
- \pd.DataFrame\: Tabla de trazabilidad con columnas:
  - \paso\: Número de transformación
  - \	abla\: Nombre del dataset
  - \ilas_antes\: Conteo antes de transformar
  - \ilas_despues\: Conteo después de transformar
  - \diferencia_filas\: filas_despues - filas_antes
  - \cols_antes\: Número de columnas antes
  - \cols_despues\: Número de columnas después
  - \detalle\: Descripción textual del paso

- \str\: Resumen textual de auditoría con:
  - Validaciones de integridad referencial
  - Análisis de zona horaria y cruce con clima
  - Estadísticos del objetivo (tiempo_entrega_min)
  - Conteo de nulos en distancia_km

**Validaciones Realizadas:**

#### 1. Integridad Referencial con Restaurantes
\\\python
# Pedidos que referencian restaurante_id inexistente en catálogo
sin_pareja_rest = ~df["restaurante_id"].isin(df_rest["restaurante_id"])
\\\
**Resultado Esperado:** 0 pedidos sin pareja (100% de integridad)

#### 2. Consistencia de tipo_comida
\\\python
# Verificar que tipo_comida en pedidos coincide con catálogo
tipo_catalogo = df["restaurante_id"].map(df_rest.set_index("restaurante_id")["tipo_comida"])
mismatch = (df["tipo_comida"] != tipo_catalogo).sum()
\\\
**Resultado Esperado:** 0 discrepancias

#### 3. Auditoría de Zona Horaria
Análisis detallado del impacto de **NO** convertir UTC → Ecuador:

**Métricas Calculadas:**
- Conteo de registros en UTC (Z) vs Local (-05:00)
- Cambios de día calendario por conversión
- Pedidos que no cruzan con clima (antes vs después)
- Condiciones climáticas asignadas incorrectamente
- Lluvia (mm) y temperatura (°C) equivocadas

**Ejemplo de Resultado:**
\\\
[TRAIN] Total=6250 | UTC ('Z')=2652 (42.43%) | Local ('-05:00')=3598 | Otros=0
  - Cambiaban de día calendario al convertir UTC → Ecuador: 326
  - Sin cruce en clima: antes=0 -> después=0
  - Condición climática equivocada sin corregir TZ: 2652 (42.43% del total | 100.0% de los UTC)
  - Lluvia (mm) equivocada: 2652 | Temperatura (°C) equivocada: 2652
\\\

#### 4. Estadísticos del Objetivo
Comparación antes/después de filtrar pedidos reprogramados:

\\\
3. TIEMPO DE ENTREGA EN TRAIN (antes vs después de filtrar reprogramados > 180 min)
   - Filas: 6250 -> 5869 (eliminadas: 381 = 6.10%)
   - Media (min)   : 44.26 -> 38.42
   - Std (min)     : 51.84 -> 19.73
   - Mediana (50%) : 32.80 -> 32.70
   - Percentil 95% : 95.42 -> 76.90
   - Percentil 99% : 162.68 -> 113.80
   - Máximo (min)  : 1230.50 -> 177.20
\\\

#### 5. Nulos en distancia_km
\\\
4. DISTANCIA_KM FALTANTE (se conserva NaN para imputación dentro de CV en KNIME)
   - TRAIN limpio  : 137 nulos (2.33%)
   - NUEVOS limpio : 23 nulos (1.52%)
\\\

**Ejemplo de Uso:**
\\\python
from src.auditoria import generar_auditoria

df_trazabilidad, resumen_texto = generar_auditoria(dfs_raw, dfs_limpios)

# Guardar reportes
df_trazabilidad.to_csv("reportes/trazabilidad.csv", index=False)
Path("reportes/resumen_auditoria.txt").write_text(resumen_texto, encoding="utf-8")
\\\

---

## 🔒 Funciones Privadas

### 1. \_auditar_zona_horaria_y_clima()\

\\\python
def _auditar_zona_horaria_y_clima(
    df_raw: pd.DataFrame,
    df_clima_limpio: pd.DataFrame,
    nombre: str,
) -> dict
\\\

**Descripción:** Simula qué ocurriría si NO se corrigiera la zona horaria

**Proceso:**
1. **Sin Corregir:** Toma literalmente YYYY-MM-DD HH:00 del texto crudo
2. **Corregido:** Convierte UTC → Ecuador y luego extrae hora
3. **Compara:** Cuántos pedidos UTC tendrían datos de clima incorrectos

**Métricas Retornadas:**
\\\python
{
    "tabla": "train",
    "total": 6250,
    "en_utc_Z": 2652,
    "pct_utc_Z": 42.43,
    "en_local_05": 3598,
    "otros_formatos": 0,
    "cambio_dia_calendario": 326,
    "clima_sin_cruce_antes": 0,
    "clima_sin_cruce_despues": 0,
    "condicion_clima_equivocada": 2652,
    "pct_condicion_equivocada_total": 42.43,
    "pct_condicion_equivocada_en_utc": 100.0,
    "lluvia_equivocada": 2652,
    "temp_equivocada": 2652,
}
\\\

**Interpretación:**
- **condicion_clima_equivocada=2652:** Todos los pedidos UTC tendrían clima incorrecto
- **cambio_dia_calendario=326:** Pedidos nocturnos UTC se cruzan con clima del día anterior

---

### 2. \_verificar_coincidencia_tipo_comida()\

\\\python
def _verificar_coincidencia_tipo_comida(df_limpio: pd.DataFrame, df_rest_limpio: pd.DataFrame) -> int
\\\

**Descripción:** Cuenta pedidos donde tipo_comida no coincide con el catálogo de restaurantes

**Uso:** Detectar inconsistencias en la tabla de pedidos

**Resultado Esperado:** 0 discrepancias (todos los tipo_comida son consistentes)

---

## 📊 Tabla de Trazabilidad

### Estructura de la Tabla

| paso | tabla | filas_antes | filas_despues | diferencia_filas | cols_antes | cols_despues | detalle |
|------|-------|-------------|---------------|------------------|------------|--------------|---------|
| 1. Carga original | train | 6250 | 6250 | 0 | 12 | 12 | Duplicados por id_pedido: 0. Nulos en distancia_km: 137 |
| 2. Zona horaria + llave clima | train | 6250 | 6250 | 0 | 12 | 13 | Unificación de -05:00 y Z a hora local Ecuador (UTC-5) y creación de fecha_hora_clima. |
| 3. Eliminar fuga de información | train | 6250 | 6250 | 0 | 13 | 12 | Se elimina hora_entrega_real (no disponible al realizar el pedido). |
| 4. Filtrar tiempos atípicos | train | 6250 | 5869 | -381 | 12 | 12 | Eliminados 335 pedidos reprogramados (> 180 min) y 46 <= 0 min. Nulos restantes en distancia_km: 137. |

### Ejemplo de Uso
\\\python
# Visualizar trazabilidad por tabla
for tabla in ["train", "nuevos", "restaurantes", "clima"]:
    subset = df_trazabilidad[df_trazabilidad["tabla"] == tabla]
    print(f"\\n{tabla.upper()}:")
    print(subset[["paso", "filas_antes", "filas_despues", "diferencia_filas"]])
\\\

---

## 🎯 Interpretación de Resultados

### Caso: Integridad Referencial 100%
\\\
1. INTEGRACIÓN CON CATÁLOGO DE RESTAURANTES (antes vs después)
   - TRAIN sin pareja  : 0 (0.00%) -> 0
   - NUEVOS sin pareja : 0 (0.00%) -> 0
\\\
**Significado:** Todos los \estaurante_id\ en pedidos existen en el catálogo

---

### Caso: Impacto Crítico de Zona Horaria
\\\
[TRAIN] Total=6250 | UTC ('Z')=2652 (42.43%)
  - Condición climática equivocada sin corregir TZ: 2652 (42.43% del total | 100.0% de los UTC)
\\\
**Significado:**
- El 42% de pedidos llega en formato UTC
- Sin conversión: 100% de esos pedidos tendría clima incorrecto
- **Solución implementada:** Conversión automática → 0% con clima incorrecto

---

### Caso: Filtrado de Outliers
\\\
3. TIEMPO DE ENTREGA EN TRAIN (antes vs después de filtrar reprogramados > 180 min)
   - Filas: 6250 -> 5869 (eliminadas: 381 = 6.10%)
   - Máximo (min)  : 1230.50 -> 177.20
\\\
**Significado:**
- 381 pedidos eran outliers extremos (hasta 1230 min = 20.5 horas)
- Tras filtrado: Máximo realista de 177 min
- Distribución más homogénea para entrenamiento

---

## 🔍 Notas Técnicas

### 1. Simulación de Error
La auditoría **NO modifica los datos**, solo simula el impacto de no aplicar limpieza:
- Calcula dos versiones de llaves (con y sin corrección)
- Compara asignaciones de clima resultantes
- Reporta diferencias sin alterar datos finales

### 2. Eficiencia
Se usa vectorización de pandas para todas las operaciones:
- ✅ \pd.Series.map()\ para lookups masivos
- ✅ \pd.Series.isin()\ para validaciones de conjunto
- ❌ Evita loops explícitos (\or\ sobre filas)

### 3. Encoding de Reportes
Todos los reportes se guardan con \encoding="utf-8"\:
- Soporta caracteres especiales (tildes, ñ)
- Compatible con Excel (usar UTF-8 BOM si necesario)

---

**Siguiente:** [Flujos de Procesamiento](../flujos/README.md)
