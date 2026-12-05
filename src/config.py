from pathlib import Path
from datetime import timedelta, timezone

# Rutas locales del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = BASE_DIR / "credenciales" / "credencial.json"
TOKEN_PATH = BASE_DIR / "credenciales" / "token.json"
REPORTES_DIR = BASE_DIR / "reportes"

SCOPES = ["https://www.googleapis.com/auth/drive"]

# IDs de las carpetas en Google Drive (cópialos de la URL después de /folders/)
ID_CARPETA_CRUDOS = "15vops9sKUOxSa5MYDMxEeDsp0gIHQ9tl"
ID_CARPETA_LIMPIOS = "1W7FPHletqia-5Scf1qlCmmjc1Og-BeR0"

# Nombres exactos de los 4 archivos originales en 01_crudos
ARCHIVOS_CRUDOS = {
    "train": "caso08_delivery_entrenamiento.csv",
    "nuevos": "caso08_delivery_pedidos_nuevos.csv",
    "clima": "caso08_delivery_clima_por_hora.csv",
    "restaurantes": "caso08_delivery_restaurantes.csv",
}

ARCHIVOS_LIMPIOS = {
    "train": "caso08_delivery_entrenamiento_limpio.csv",
    "nuevos": "caso08_delivery_pedidos_nuevos_limpio.csv",
    "clima": "caso08_delivery_clima_por_hora_limpio.csv",
    "restaurantes": "caso08_delivery_restaurantes_limpio.csv",
}

# Reglas de limpieza Caso 8
TZ_ECUADOR = timezone(timedelta(hours=-5))  # UTC-5 fijo (sin dependencia de tzdata en Windows)
UMBRAL_TIEMPO_MIN_MIN = 0.0
UMBRAL_TIEMPO_MAX_MIN = 180.0  # Salto real observado: entregas normales <= 113.8 min; reprogramados >= 326.4 min