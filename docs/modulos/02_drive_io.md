# Módulo: drive_io.py

## 📋 Propósito
Gestiona la **interacción con Google Drive API**, proporcionando funciones para:
- Autenticación OAuth 2.0
- Búsqueda de archivos en carpetas específicas
- Lectura de archivos CSV como DataFrames de pandas
- Subida/actualización de DataFrames como CSV

---

## 📦 Dependencias

\\\python
import io
import pandas as pd
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

from src.config import CREDENTIALS_PATH, SCOPES, TOKEN_PATH
\\\

**Librerías externas:**
- \pandas\: Manipulación de datos
- \google-api-python-client\: Cliente de Google Drive API
- \google-auth\: Gestión de autenticación
- \google-auth-oauthlib\: Flujo OAuth 2.0

---

## 🔓 Funciones Públicas

### 1. \conectar_drive()\

\\\python
def conectar_drive()
\\\

**Descripción:** Establece conexión autenticada con Google Drive API usando OAuth 2.0

**Retorna:** Objeto \service\ de Google Drive API (googleapiclient.discovery.Resource)

**Flujo de Autenticación:**
1. Busca \	oken.json\ existente
   - Si existe y es válido → Reutiliza
   - Si expiró pero tiene refresh_token → Renueva automáticamente
2. Si no hay token válido:
   - Lee credenciales desde \credencial.json\
   - Abre navegador para login de Google
   - Guarda token generado en \	oken.json\

**Ejemplo de Uso:**
\\\python
from src.drive_io import conectar_drive

service = conectar_drive()
# Primera ejecución: Abre navegador para autorizar
# Siguientes ejecuciones: Usa token guardado
\\\

**Notas:**
- El token se renueva automáticamente al expirar (no requiere re-login)
- Solo el primer uso requiere interacción del usuario
- Genera \	oken.json\ con permisos de lectura/escritura en Drive

---

### 2. \leer_csv_desde_drive()\

\\\python
def leer_csv_desde_drive(service, folder_id: str, nombre_archivo: str) -> pd.DataFrame
\\\

**Descripción:** Descarga un archivo CSV desde Google Drive y lo carga como DataFrame

**Parámetros:**
- \service\: Objeto de conexión (resultado de \conectar_drive()\)
- \older_id\: ID de la carpeta en Drive donde buscar
- \
ombre_archivo\: Nombre exacto del archivo (ej: "caso08_delivery_entrenamiento.csv")

**Retorna:** DataFrame de pandas con el contenido del CSV

**Excepciones:**
- \FileNotFoundError\: Si el archivo no existe en la carpeta especificada

**Ejemplo de Uso:**
\\\python
from src.config import ID_CARPETA_CRUDOS
from src.drive_io import conectar_drive, leer_csv_desde_drive

service = conectar_drive()
df = leer_csv_desde_drive(service, ID_CARPETA_CRUDOS, "caso08_delivery_entrenamiento.csv")
print(df.shape)  # (6250, 12)
\\\

**Proceso Interno:**
1. Busca el archivo en la carpeta (usando \_buscar_archivo_en_carpeta\)
2. Descarga el contenido en memoria (BytesIO)
3. Parsea como CSV con pandas

---

### 3. \subir_csv_a_drive()\

\\\python
def subir_csv_a_drive(service, folder_id: str, nombre_archivo: str, df: pd.DataFrame) -> str
\\\

**Descripción:** Sube un DataFrame como CSV a Google Drive (crea o actualiza)

**Parámetros:**
- \service\: Objeto de conexión
- \older_id\: ID de la carpeta destino
- \
ombre_archivo\: Nombre con el que guardar el archivo
- \df\: DataFrame a exportar

**Retorna:** String con mensaje de estado:
- \"Creado: nombre.csv (id=xxxxx)"\ si era un archivo nuevo
- \"Actualizado: nombre.csv (id=xxxxx)"\ si ya existía

**Comportamiento Idempotente:**
- Si el archivo **no existe** → Lo crea
- Si el archivo **ya existe** → Lo actualiza (misma versión, mismo ID)

**Ejemplo de Uso:**
\\\python
from src.config import ID_CARPETA_LIMPIOS
from src.drive_io import conectar_drive, subir_csv_a_drive

service = conectar_drive()
df_limpio = pd.DataFrame({"col": [1, 2, 3]})
resultado = subir_csv_a_drive(service, ID_CARPETA_LIMPIOS, "prueba.csv", df_limpio)
print(resultado)  
# Primera vez: "Creado: prueba.csv (id=1a2b3c4d5e)"
# Segunda vez: "Actualizado: prueba.csv (id=1a2b3c4d5e)"
\\\

**Notas:**
- El DataFrame se exporta con \df.to_csv(index=False)\ (sin índice de pandas)
- Encoding UTF-8 para compatibilidad con caracteres especiales
- No genera duplicados al ejecutar múltiples veces

---

## 🔒 Funciones Privadas

### \_buscar_archivo_en_carpeta()\

\\\python
def _buscar_archivo_en_carpeta(service, folder_id: str, nombre_archivo: str)
\\\

**Descripción:** Busca un archivo por nombre exacto dentro de una carpeta

**Retorna:**
- \str\: ID del archivo si lo encuentra
- \None\: Si no existe

**Query de Búsqueda:**
\\\python
query = f"'{folder_id}' in parents and name = '{nombre_archivo}' and trashed = false"
\\\
**Criterios:**
- Debe estar en la carpeta especificada (\in parents\)
- Nombre exacto (case-sensitive)
- No debe estar en papelera (\	rashed = false\)

**Uso Interno:**
- Llamado por \leer_csv_desde_drive\ para validar existencia antes de descargar
- Llamado por \subir_csv_a_drive\ para decidir entre crear o actualizar

---

## 🎯 Casos de Uso Completos

### Descargar Múltiples Archivos
\\\python
from src.config import ARCHIVOS_CRUDOS, ID_CARPETA_CRUDOS
from src.drive_io import conectar_drive, leer_csv_desde_drive

service = conectar_drive()
dfs = {
    clave: leer_csv_desde_drive(service, ID_CARPETA_CRUDOS, nombre)
    for clave, nombre in ARCHIVOS_CRUDOS.items()
}
# dfs = {"train": df_train, "nuevos": df_nuevos, ...}
\\\

### Subir Múltiples Archivos Limpios
\\\python
from src.config import ARCHIVOS_LIMPIOS, ID_CARPETA_LIMPIOS
from src.drive_io import conectar_drive, subir_csv_a_drive

service = conectar_drive()
dfs_limpios = {"train": df_train_limpio, "nuevos": df_nuevos_limpio}

for clave, nombre_salida in ARCHIVOS_LIMPIOS.items():
    estado = subir_csv_a_drive(service, ID_CARPETA_LIMPIOS, nombre_salida, dfs_limpios[clave])
    print(estado)
\\\

---

## 🔍 Notas Técnicas

### 1. Gestión de Memoria
Los archivos se descargan en **memoria** (BytesIO), no en disco:
- ✅ Más rápido (sin I/O de disco)
- ✅ No genera archivos temporales
- ⚠️ No recomendado para archivos >500MB

### 2. Autenticación Persistente
El flujo OAuth guarda el token con refresh_token:
- Primera autenticación: Válida por 1 hora
- Renovación automática: Sin límite de tiempo
- Solo requiere re-login si se elimina \	oken.json\

### 3. Rate Limits de Google Drive
La API tiene límites:
- 1000 solicitudes / 100 segundos / usuario
- Para este proyecto (4 archivos): **Sin impacto**
- Para procesamiento masivo: Implementar backoff exponencial

### 4. Búsqueda Case-Sensitive
Los nombres de archivo distinguen mayúsculas/minúsculas:
- ✅ "caso08_delivery_entrenamiento.csv"
- ❌ "Caso08_Delivery_Entrenamiento.csv"

---

## 🚨 Manejo de Errores

### Error: credencial.json no encontrado
\\\
FileNotFoundError: [Errno 2] No such file or directory: '.../credencial.json'
\\\
**Solución:** Descargar credenciales OAuth desde Google Cloud Console

### Error: Archivo no encontrado en Drive
\\\
FileNotFoundError: No se encontró 'archivo.csv' en la carpeta 15vops...
\\\
**Soluciones:**
- Verificar nombre exacto (case-sensitive)
- Confirmar que el archivo está en la carpeta correcta
- Validar ID de carpeta en \config.py\

### Error: Insufficient permissions
\\\
HttpError 403: Insufficient Permission
\\\
**Solución:** Regenerar token con scopes correctos:
\\\python
# Eliminar token inválido
TOKEN_PATH.unlink()
# Volver a ejecutar → Pedirá re-autenticación
\\\

---

**Siguiente:** [Lógica de Limpieza (limpieza.py)](03_limpieza.md)
