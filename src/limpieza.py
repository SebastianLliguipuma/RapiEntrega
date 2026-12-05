import pandas as pd

from src.config import TZ_ECUADOR, UMBRAL_TIEMPO_MAX_MIN, UMBRAL_TIEMPO_MIN_MIN


def normalizar_restaurante_id(serie: pd.Series) -> pd.Series:
    """Convierte códigos tipo 'R1', 'R69' o 'R069' al formato uniforme de 3 dígitos 'R001'..'R150'."""
    numeros = serie.astype(str).str.strip().str.extract(r"(\d+)", expand=False).astype(int)
    return "R" + numeros.astype(str).str.zfill(3)


def convertir_fecha_a_ecuador(serie: pd.Series) -> pd.Series:
    """Parsea timestamps ISO 8601 mixtos (-05:00 y Z) y los unifica a hora local de Ecuador (UTC-5)."""
    dt_utc = pd.to_datetime(serie.astype(str).str.strip(), utc=True, format="ISO8601")
    return dt_utc.dt.tz_convert(TZ_ECUADOR)


def _limpiar_espacios_texto(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


def limpiar_pedidos(df_raw: pd.DataFrame, es_entrenamiento: bool) -> pd.DataFrame:
    df = df_raw.copy()
    df = _limpiar_espacios_texto(df)

    # 1. Normalizar llave de restaurante
    df["restaurante_id"] = normalizar_restaurante_id(df["restaurante_id"])

    # 2. Unificar zona horaria a Ecuador (UTC-5) y crear llave exacta para cruzar con clima en KNIME
    dt_local = convertir_fecha_a_ecuador(df["fecha_hora_pedido"])
    df["fecha_hora_pedido"] = dt_local.dt.strftime("%Y-%m-%d %H:%M:%S")
    df["fecha_hora_clima"] = dt_local.dt.floor("h").dt.strftime("%Y-%m-%d %H:%M")

    # 3. Reglas exclusivas de entrenamiento (en pedidos nuevos nunca se eliminan filas)
    if es_entrenamiento:
        # Eliminar fuga de información: hora_entrega_real no existe al momento de hacer el pedido
        if "hora_entrega_real" in df.columns:
            df = df.drop(columns=["hora_entrega_real"])

        # Filtrar pedidos reprogramados (salto observado entre 113.8 min y 326.4 min)
        mascara_valida = (
            df["tiempo_entrega_min"].notna()
            & (df["tiempo_entrega_min"] > UMBRAL_TIEMPO_MIN_MIN)
            & (df["tiempo_entrega_min"] <= UMBRAL_TIEMPO_MAX_MIN)
        )
        df = df.loc[mascara_valida].copy()

    # Nota: distancia_km conserva sus NaN (137 en train, 23 en nuevos) para imputar dentro de CV en KNIME
    return df.reset_index(drop=True)


def limpiar_restaurantes(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    df = _limpiar_espacios_texto(df)

    # Estandarizar llave (R1 -> R001) y evitar ambigüedad con calificacion_repartidor
    df["restaurante_id"] = normalizar_restaurante_id(df["restaurante_id"])
    if "calificacion" in df.columns:
        df = df.rename(columns={"calificacion": "calificacion_restaurante"})

    return df.drop_duplicates(subset=["restaurante_id"]).reset_index(drop=True)


def limpiar_clima(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    df = _limpiar_espacios_texto(df)

    # Garantizar formato exacto YYYY-MM-DD HH:00 idéntico a fecha_hora_clima
    dt_clima = pd.to_datetime(df["fecha_hora"])
    df["fecha_hora"] = dt_clima.dt.floor("h").dt.strftime("%Y-%m-%d %H:%M")

    return df.drop_duplicates(subset=["fecha_hora"]).reset_index(drop=True)