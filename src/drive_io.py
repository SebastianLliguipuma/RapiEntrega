import io
import pandas as pd
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

from src.config import CREDENTIALS_PATH, SCOPES, TOKEN_PATH


def conectar_drive():
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("drive", "v3", credentials=creds)


def _buscar_archivo_en_carpeta(service, folder_id: str, nombre_archivo: str):
    query = f"'{folder_id}' in parents and name = '{nombre_archivo}' and trashed = false"
    resultados = service.files().list(q=query, fields="files(id, name)").execute().get("files", [])
    return resultados[0]["id"] if resultados else None


def leer_csv_desde_drive(service, folder_id: str, nombre_archivo: str) -> pd.DataFrame:
    file_id = _buscar_archivo_en_carpeta(service, folder_id, nombre_archivo)
    if not file_id:
        raise FileNotFoundError(f"No se encontró '{nombre_archivo}' en la carpeta {folder_id}")

    request = service.files().get_media(fileId=file_id)
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()

    buffer.seek(0)
    return pd.read_csv(buffer)


def subir_csv_a_drive(service, folder_id: str, nombre_archivo: str, df: pd.DataFrame) -> str:
    """Sube un DataFrame como CSV a Google Drive. Si ya existe con ese nombre, lo actualiza."""
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    media = MediaIoBaseUpload(io.BytesIO(csv_bytes), mimetype="text/csv", resumable=False)

    file_id_existente = _buscar_archivo_en_carpeta(service, folder_id, nombre_archivo)
    if file_id_existente:
        actualizado = service.files().update(
            fileId=file_id_existente,
            media_body=media,
            fields="id, name",
        ).execute()
        return f"Actualizado: {actualizado['name']} (id={actualizado['id']})"

    metadata = {"name": nombre_archivo, "parents": [folder_id]}
    creado = service.files().create(
        body=metadata,
        media_body=media,
        fields="id, name",
    ).execute()
    return f"Creado: {creado['name']} (id={creado['id']})"