import io
import pandas as pd
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

from src.config import CREDENTIALS_PATH, TOKEN_PATH

SCOPES = ["https://www.googleapis.com/auth/drive"]


def conectar_drive():
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    f"No se encontró credentials.json en: {CREDENTIALS_PATH}"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("drive", "v3", credentials=creds)


def leer_csv_desde_drive(service, folder_id: str, nombre_archivo: str, **kwargs) -> pd.DataFrame:
    query = f"'{folder_id}' in parents and name = '{nombre_archivo}' and trashed = false"
    resultados = service.files().list(q=query, fields="files(id, name)").execute().get("files", [])
    if not resultados:
        raise FileNotFoundError(f"No se encontró '{nombre_archivo}' en la carpeta {folder_id}")

    file_id = resultados[0]["id"]
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, service.files().get_media(fileId=file_id))
    done = False
    while not done:
        _, done = downloader.next_chunk()

    buffer.seek(0)
    return pd.read_csv(buffer, **kwargs)


def guardar_csv_en_drive(service, df: pd.DataFrame, folder_id: str, nombre_archivo: str):
    csv_bytes = df.to_csv(index=False, encoding="utf-8").encode("utf-8")
    media = MediaIoBaseUpload(io.BytesIO(csv_bytes), mimetype="text/csv", resumable=True)

    query = f"'{folder_id}' in parents and name = '{nombre_archivo}' and trashed = false"
    existentes = service.files().list(q=query, fields="files(id)").execute().get("files", [])

    if existentes:
        service.files().update(fileId=existentes[0]["id"], media_body=media).execute()
        print(f"[Drive] Actualizado: {nombre_archivo} ({len(df)} filas, {df.shape[1]} columnas)")
    else:
        metadata = {"name": nombre_archivo, "parents": [folder_id]}
        service.files().create(body=metadata, media_body=media, fields="id").execute()
        print(f"[Drive] Creado: {nombre_archivo} ({len(df)} filas, {df.shape[1]} columnas)")