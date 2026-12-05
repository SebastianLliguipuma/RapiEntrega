# Módulo: limpieza.py

## 📋 Propósito
Contiene la **lógica de transformación y depuración de datos**, implementando reglas determinísticas para:
- Normalización de identificadores (restaurante_id)
- Conversión de zonas horarias (UTC → UTC-5)
- Filtrado de registros anómalos
- Limpieza de espacios en texto
- Creación de llaves para cruces (fecha_hora_clima)

---

## 📦 Dependencias

\\\python
import pandas as pd
from src.config import TZ_ECUADOR, UMBRAL_TIEMPO_MAX_MIN, UMBRAL_TIEMPO_MIN_MIN
\\\

---

## 🔧 Funciones Públicas

### 1. \limpiar_pedidos()\

\\\python
def limpiar_pedidos(df_raw: pd.DataFrame, es_entrenamiento: bool) -> pd.DataFrame
\\\

**Descripción:** Limpia datasets de pedidos (train o nuevos) aplicando transformaciones determinísticas

**Parámetros:**
- \df_raw\: DataFrame crudo descargado de Drive
- \es_entrenamiento\: \True\ para train (con tiempo_entrega_min), \False\ para nuevos

**Transformaciones Aplicadas:**

#### A. Limpieza de Espacios (Todas las columnas de texto)
\\\python
df["vehiculo"] = df["vehiculo"].str.strip()
# "  Moto  " → "Moto"
\\\

#### B. Normalización de restaurante_id
\\\python
df["restaurante_id"] = normalizar_restaurante_id(df["restaurante_id"])
# "R1"   → "R001"
# "R69"  → "R069"
# "R150" → "R150"
\\\

#### C. Unificación de Zona Horaria
\\\python
# Input (mixto):
# "2024-01-05T18:00:00Z"       # UTC
# "2024-01-05T13:00:00-05:00"  # Ecuador local

# Output (unificado):
# "2024-01-05 13:00:00"  # Ambos convertidos a Ecuador UTC-5
\\\

#### D. Creación de Llave para Clima
\\\python
df["fecha_hora_clima"] = dt_local.dt.floor("h").dt.strftime("%Y-%m-%D %H:%M")
# "2024-01-05 13:27:43" → "2024-01-05 13:00"
# (redondeo a hora completa para join con tabla clima)
\\\

#### E. Reglas Exclusivas de Entrenamiento

**Solo si \es_entrenamiento=True\:**

1. **Eliminar fuga de información:**
\\\python
df = df.drop(columns=["hora_entrega_real"])
# No disponible al realizar predicción en producción
\\\

2. **Filtrar pedidos reprogramados:**
\\\python
mascara_valida = (
    (df["tiempo_entrega_min"] > 0.0) &
    (df["tiempo_entrega_min"] <= 180.0)
)
df = df.loc[mascara_valida]
# Elimina ~6% de pedidos con tiempo > 180 min (reprogramados manualmente)
\\\

#### F. Preservación de Nulos en distancia_km
\\\python
# 🚨 IMPORTANTE: NO SE ELIMINAN NI IMPUTAN
# Nulos se conservan para imputación dentro de CV en KNIME
# - Train: 137 nulos (2.2%)
# - Nuevos: 23 nulos (1.5%)
\\\

**Retorna:** DataFrame limpio con índice reseteado

**Ejemplo de Uso:**
\\\python
from src.limpieza import limpiar_pedidos

df_train_limpio = limpiar_pedidos(df_train_raw, es_entrenamiento=True)
df_nuevos_limpio = limpiar_pedidos(df_nuevos_raw, es_entrenamiento=False)
\\\

---

### 2. \limpiar_restaurantes()\

\\\python
def limpiar_restaurantes(df_raw: pd.DataFrame) -> pd.DataFrame
\\\

**Descripción:** Limpia catálogo de restaurantes normalizando llaves y nombres de columnas

**Transformaciones Aplicadas:**

#### A. Normalización de restaurante_id
\\\python
df["restaurante_id"] = normalizar_restaurante_id(df["restaurante_id"])
# "R1" → "R001"
\\\

#### B. Renombrar Columna de Calificación
\\\python
df = df.rename(columns={"calificacion": "calificacion_restaurante"})
# Evita ambigüedad con calificacion_repartidor en tabla de pedidos
\\\

#### C. Eliminación de Duplicados
\\\python
df = df.drop_duplicates(subset=["restaurante_id"])
# Garantiza unicidad de llave primaria
\\\

**Retorna:** DataFrame limpio con 150 restaurantes únicos (R001..R150)

**Ejemplo de Uso:**
\\\python
from src.limpieza import limpiar_restaurantes

df_rest_limpio = limpiar_restaurantes(df_rest_raw)
print(df_rest_limpio["restaurante_id"].nunique())  # 150
\\\

---

### 3. \limpiar_clima()\

\\\python
def limpiar_clima(df_raw: pd.DataFrame) -> pd.DataFrame
\\\

**Descripción:** Estandariza fechas en tabla de clima a formato exacto para joins

**Transformaciones Aplicadas:**

#### A. Formato de Fecha Exacto
\\\python
df["fecha_hora"] = dt_clima.dt.floor("h").dt.strftime("%Y-%m-%d %H:%M")
# "2024-01-05 13:00:00" → "2024-01-05 13:00"
# (mismo formato que fecha_hora_clima en pedidos)
\\\

#### B. Eliminación de Duplicados
\\\python
df = df.drop_duplicates(subset=["fecha_hora"])
# Garantiza unicidad de llave primaria
\\\

**Retorna:** DataFrame limpio con 744 registros (31 días × 24 horas)

**Ejemplo de Uso:**
\\\python
from src.limpieza import limpiar_clima

df_clima_limpio = limpiar_clima(df_clima_raw)
\\\

---

### 4. \
ormalizar_restaurante_id()\

\\\python
def normalizar_restaurante_id(serie: pd.Series) -> pd.Series
\\\

**Descripción:** Convierte códigos de restaurante al formato uniforme de 3 dígitos

**Transformación:**
\\\python
# Input (inconsistente):
["R1", "R10", "R69", "R069", "R150"]

# Output (uniforme):
["R001", "R010", "R069", "R069", "R150"]
\\\

**Proceso:**
1. Extrae números con regex: \"(\d+)"\
2. Convierte a entero
3. Formatea con ceros a la izquierda: \.str.zfill(3)\
4. Añade prefijo "R"

**Ejemplo de Uso:**
\\\python
from src.limpieza import normalizar_restaurante_id

ids_crudos = pd.Series(["R1", "R25", "R150"])
ids_normalizados = normalizar_restaurante_id(ids_crudos)
# ["R001", "R025", "R150"]
\\\

---

### 5. \convertir_fecha_a_ecuador()\

\\\python
def convertir_fecha_a_ecuador(serie: pd.Series) -> pd.Series
\\\

**Descripción:** Parsea timestamps ISO 8601 mixtos y los unifica a hora local de Ecuador

**Formatos de Entrada Soportados:**
\\\python
# Formato 1: UTC (Z)
"2024-01-05T18:00:00Z"

# Formato 2: Local Ecuador (-05:00)
"2024-01-05T13:00:00-05:00"
\\\

**Proceso:**
1. Parsea como UTC (\utc=True\)
2. Convierte a Ecuador (\dt_utc.dt.tz_convert(TZ_ECUADOR)\)

**Resultado:**
\\\python
# Ambos formatos → Mismo resultado:
"2024-01-05 13:00:00-05:00"  # (hora local Ecuador)
\\\

**Casos Especiales:**
- Pedidos a las 02:00 UTC → 21:00 del día anterior en Ecuador
- Garantiza cruce correcto con tabla de clima

**Ejemplo de Uso:**
\\\python
from src.limpieza import convertir_fecha_a_ecuador

fechas_mixtas = pd.Series([
    "2024-01-05T18:00:00Z",
    "2024-01-05T13:00:00-05:00"
])
fechas_unificadas = convertir_fecha_a_ecuador(fechas_mixtas)
# Ambas → 2024-01-05 13:00:00-05:00
\\\

---

## 🔒 Funciones Privadas

### \_limpiar_espacios_texto()\

\\\python
def _limpiar_espacios_texto(df: pd.DataFrame) -> pd.DataFrame
\\\

**Descripción:** Aplica \.str.strip()\ a todas las columnas de texto del DataFrame

**Uso:** Llamada al inicio de cada función \limpiar_*\ para normalizar whitespace

---

## 🎯 Pipeline Completo de Limpieza

\\\python
from src.limpieza import limpiar_pedidos, limpiar_restaurantes, limpiar_clima

# Datasets crudos (descargados de Drive)
dfs_raw = {"train": df_tr, "nuevos": df_nv, "restaurantes": df_rs, "clima": df_cl}

# Aplicar limpieza
dfs_limpios = {
    "train": limpiar_pedidos(dfs_raw["train"], es_entrenamiento=True),
    "nuevos": limpiar_pedidos(dfs_raw["nuevos"], es_entrenamiento=False),
    "restaurantes": limpiar_restaurantes(dfs_raw["restaurantes"]),
    "clima": limpiar_clima(dfs_raw["clima"]),
}
\\\

---

## 🔍 Decisiones de Diseño

### 1. ¿Por qué NO Imputar distancia_km?
**Decisión:** Conservar NaN sin rellenar  
**Razón:** La imputación debe hacerse **dentro de Cross-Validation** para evitar data leakage:
- Imputar antes de split → Usa información del test set
- Imputar dentro de CV → Solo usa información del fold de entrenamiento

### 2. ¿Por qué 180 min como Umbral?
**Análisis Exploratorio:**
\\\
Percentil 99% entregas normales:  113.8 min
Mínimo entregas reprogramadas:    326.4 min
     → Brecha de 212.6 minutos
     → Umbral en 180 min separa claramente ambos grupos
\\\

### 3. ¿Por qué Eliminar hora_entrega_real?
**Fuga de Información:** Esta columna solo existe **después** de entregar el pedido:
- En producción (pedidos nuevos): No disponible
- En entrenamiento: Disponible pero causa **sobreajuste**

### 4. ¿Por qué Crear fecha_hora_clima?
**Integridad Referencial:**
- Sin columna especial: 40% de pedidos UTC no cruzan con clima
- Con fecha_hora_clima: 100% de pedidos cruzan correctamente

---

## 🚨 Validaciones Post-Limpieza

### Verificar Cruces
\\\python
# Validar que todos los pedidos tengan restaurante
sin_restaurante = ~df_train["restaurante_id"].isin(df_rest["restaurante_id"])
assert sin_restaurante.sum() == 0, "Hay pedidos sin restaurante en catálogo"

# Validar que todos los pedidos tengan clima
sin_clima = ~df_train["fecha_hora_clima"].isin(df_clima["fecha_hora"])
assert sin_clima.sum() == 0, "Hay pedidos sin datos de clima"
\\\

### Verificar Duplicados
\\\python
assert df_train["id_pedido"].duplicated().sum() == 0
assert df_rest["restaurante_id"].duplicated().sum() == 0
assert df_clima["fecha_hora"].duplicated().sum() == 0
\\\

---

**Siguiente:** [Validación y Auditoría (auditoria.py)](04_auditoria.md)
