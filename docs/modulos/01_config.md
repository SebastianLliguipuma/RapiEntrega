# Módulo: config.py

## 📋 Propósito
Almacena la **configuración central** del sistema RapiEntrega, incluyendo:
- Rutas del proyecto
- IDs de carpetas en Google Drive
- Nombres de archivos de entrada/salida
- Umbrales de limpieza
- Configuración de zona horaria

---

## 📦 Dependencias

```python
from pathlib import Path
from datetime import timedelta, timezone
```

**Librerías externas:** Ninguna (solo librerías estándar de Python)

---

## 🔧 Constantes Definidas

### Rutas Locales del Proyecto

```python
BASE_DIR = Path(__file__).resolve().parent.parent
```
**Descripción:** Directorio raíz del proyecto (carpeta RapiEntrega)  
**Uso:** Referencia para construir rutas relativas

---

```python
CREDENTIALS_PATH = BASE_DIR / "credenciales" / "credencial.json"
TOKEN_PATH = BASE_DIR / "credenciales" / "token.json"
```
**Descripción:** Archivos de autenticación OAuth 2.0 para Google Drive  
**Formato:**
- `credencial.json`: Credenciales del cliente OAuth (descargado de Google Cloud Console)
- `token.json`: Token de acceso generado automáticamente tras el primer login

---

```python
REPORTES_DIR = BASE_DIR / "reportes"
```
**Descripción:** Carpeta donde se guardan los reportes de auditoría y diagnóstico  
**Creación:** Se crea automáticamente si no existe (`mkdir(parents=True, exist_ok=True)`)

---

### Configuración de Google Drive

```python
SCOPES = ["https://www.googleapis.com/auth/drive"]
```
**Descripción:** Permisos solicitados a la API de Google Drive  
**Alcance:** Acceso completo a Drive (lectura y escritura)

---

```python
ID_CARPETA_CRUDOS = "15vops9sKUOxSa5MYDMxEeDsp0gIHQ9tl"
ID_CARPETA_LIMPIOS = "1W7FPHletqia-5Scf1qlCmmjc1Og-BeR0"
```
**Descripción:** IDs únicos de las carpetas en Google Drive  
**Obtención:** Copiar desde la URL de Drive:
```
https://drive.google.com/drive/folders/[ID_AQUÍ]
```
**Uso:** 
- `ID_CARPETA_CRUDOS`: Ubicación de archivos originales sin procesar
- `ID_CARPETA_LIMPIOS`: Destino de archivos procesados

---

### Mapeo de Archivos

```python
ARCHIVOS_CRUDOS = {
    "train": "caso08_delivery_entrenamiento.csv",
    "nuevos": "caso08_delivery_pedidos_nuevos.csv",
    "clima": "caso08_delivery_clima_por_hora.csv",
    "restaurantes": "caso08_delivery_restaurantes.csv",
}
```
**Descripción:** Diccionario que mapea **alias** → **nombre real** de archivos crudos  
**Alias:** Claves cortas usadas en el código para referenciar datasets  
**Uso:** Iterar sobre archivos sin hardcodear nombres completos

---

```python
ARCHIVOS_LIMPIOS = {
    "train": "caso08_delivery_entrenamiento_limpio.csv",
    "nuevos": "caso08_delivery_pedidos_nuevos_limpio.csv",
    "clima": "caso08_delivery_clima_por_hora_limpio.csv",
    "restaurantes": "caso08_delivery_restaurantes_limpio.csv",
}
```
**Descripción:** Nombres de los archivos procesados (añade sufijo `_limpio`)  
**Uso:** Subir resultados a Drive con nombres estandarizados

---

### Reglas de Limpieza

```python
TZ_ECUADOR = timezone(timedelta(hours=-5))
```
**Descripción:** Zona horaria de Ecuador (UTC-5 fijo, sin horario de verano)  
**Uso:** Convertir timestamps UTC (Z) a hora local para cruzar con tabla de clima  
**Nota:** Se usa `timezone` de datetime para evitar dependencia de `pytz` en Windows

---

```python
UMBRAL_TIEMPO_MIN_MIN = 0.0
UMBRAL_TIEMPO_MAX_MIN = 180.0
```
**Descripción:** Rango válido para `tiempo_entrega_min` en dataset de entrenamiento  
**Razón:**
- **MIN:** Pedidos con tiempo ≤ 0 son errores de registro
- **MAX:** Pedidos > 180 min son **reprogramados** (salto observado: 113.8 → 326.4 min)

**Impacto:** 
- En `train`: Elimina ~6% de registros reprogramados
- En `nuevos`: No aplica (no tiene variable objetivo)

---

## 🎯 Uso del Módulo

### Importación Recomendada
```python
from src.config import (
    ARCHIVOS_CRUDOS,
    ARCHIVOS_LIMPIOS,
    ID_CARPETA_CRUDOS,
    ID_CARPETA_LIMPIOS,
    REPORTES_DIR,
    TZ_ECUADOR,
    UMBRAL_TIEMPO_MIN_MIN,
    UMBRAL_TIEMPO_MAX_MIN,
)
```

### Ejemplo: Iterar sobre Archivos
```python
for clave, nombre in ARCHIVOS_CRUDOS.items():
    print(f"Procesando {clave}: {nombre}")
# Output:
# Procesando train: caso08_delivery_entrenamiento.csv
# Procesando nuevos: caso08_delivery_pedidos_nuevos.csv
# ...
```

### Ejemplo: Crear Directorio de Reportes
```python
from src.config import REPORTES_DIR

REPORTES_DIR.mkdir(parents=True, exist_ok=True)
ruta_salida = REPORTES_DIR / "mi_reporte.txt"
ruta_salida.write_text("Contenido del reporte", encoding="utf-8")
```

---

## 🔍 Notas Técnicas

### 1. Portabilidad de Rutas
Se usa `pathlib.Path` en lugar de strings con barras:
✅ **Correcto:** `BASE_DIR / "reportes"`  
❌ **Evitar:** `BASE_DIR + "/reportes"` (no portable entre Windows/Linux)

### 2. Zona Horaria sin Dependencias Externas
`TZ_ECUADOR` se define con `timezone(timedelta(hours=-5))` en lugar de `pytz.timezone("America/Guayaquil")` para:
- Evitar instalación de paquete adicional
- Funcionar en Windows sin base de datos IANA
- Ecuador no tiene horario de verano (offset fijo)

### 3. IDs de Carpetas Drive
Los IDs son **permanentes** mientras no se elimine la carpeta en Drive:
- ✅ Cambiar nombre de carpeta: ID no cambia
- ✅ Mover carpeta: ID no cambia
- ❌ Eliminar y recrear: Requiere actualizar `config.py`

### 4. Umbrales de Limpieza Basados en Datos
Los umbrales (180 min) provienen de **análisis exploratorio**:
```
Percentil 99% de entregas normales: 113.8 min
Mínimo de entregas reprogramadas:   326.4 min
     → Brecha clara para discriminar
```

---

## 🚀 Modificaciones Frecuentes

### Cambiar Carpetas de Drive
1. Crear nuevas carpetas en Google Drive
2. Copiar ID desde URL
3. Actualizar en `config.py`:
```python
ID_CARPETA_CRUDOS = "NUEVO_ID_AQUI"
ID_CARPETA_LIMPIOS = "NUEVO_ID_AQUI"
```

### Ajustar Umbral de Tiempo
Si se observan patrones diferentes:
```python
UMBRAL_TIEMPO_MAX_MIN = 150.0  # Valor más conservador
```

### Agregar Nuevos Archivos
Extender los diccionarios:
```python
ARCHIVOS_CRUDOS["adicional"] = "caso08_delivery_adicional.csv"
ARCHIVOS_LIMPIOS["adicional"] = "caso08_delivery_adicional_limpio.csv"
```

---

**Volver a:** [Índice de Módulos](README.md) | [README Principal](../../README.md)