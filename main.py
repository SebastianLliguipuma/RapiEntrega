import pandas as pd
from src.config import ID_CARPETA_CRUDOS, ARCHIVOS_CRUDOS
from src.drive_io import conectar_drive, leer_csv_desde_drive


def auditar_tabla(nombre: str, df: pd.DataFrame):
    print(f"\n{'='*60}")
    print(f"TABLA: {nombre.upper()} -> {df.shape[0]} filas x {df.shape[1]} columnas")
    print(f"Columnas: {list(df.columns)}")
    print(f"Duplicados exactos: {df.duplicated().sum()}")
    if "id_pedido" in df.columns:
        print(f"Duplicados por id_pedido: {df['id_pedido'].duplicated().sum()}")

    nulos = df.isna().sum()
    nulos = nulos[nulos > 0]
    print("Nulos por columna:", nulos.to_dict() if not nulos.empty else "Ninguno")


def main():
    service = conectar_drive()

    dfs = {
        clave: leer_csv_desde_drive(service, ID_CARPETA_CRUDOS, archivo)
        for clave, archivo in ARCHIVOS_CRUDOS.items()
    }

    for nombre, df in dfs.items():
        auditar_tabla(nombre, df)

    df_train = dfs["train"]
    df_nuevos = dfs["nuevos"]
    df_clima = dfs["clima"]
    df_rest = dfs["restaurantes"]

    print(f"\n{'='*60}\nDIAGNÓSTICO ESPECÍFICO CASO 8")

    # 1. Formatos de fecha_hora_pedido (UTC vs Ecuador)
    print("\n--- Muestra de fecha_hora_pedido (train) ---")
    print(df_train["fecha_hora_pedido"].dropna().head(10).tolist())
    print("Terminaciones únicas (últimos 6 caracteres) en train:",
          df_train["fecha_hora_pedido"].dropna().astype(str).str[-6:].value_counts().head(10).to_dict())
    print("Terminaciones únicas (últimos 6 caracteres) en nuevos:",
          df_nuevos["fecha_hora_pedido"].dropna().astype(str).str[-6:].value_counts().head(10).to_dict())
    print("Muestra de fecha_hora (clima):", df_clima["fecha_hora"].dropna().head(5).tolist())

    # 2. Llaves de restaurante antes de limpiar
    rest_catalogo = set(df_rest["restaurante_id"].dropna().astype(str))
    sin_pareja_train = (~df_train["restaurante_id"].astype(str).isin(rest_catalogo)).sum()
    sin_pareja_nuevos = (~df_nuevos["restaurante_id"].astype(str).isin(rest_catalogo)).sum()
    print("\n--- Llaves restaurante_id ---")
    print("Ejemplos en train:", df_train["restaurante_id"].dropna().head(5).tolist())
    print("Ejemplos en catálogo:", df_rest["restaurante_id"].dropna().head(5).tolist())
    print(f"Sin pareja ANTES de corregir -> train: {sin_pareja_train} | nuevos: {sin_pareja_nuevos}")

    # 3. Distribución de variables numéricas clave
    print("\n--- Percentiles tiempo_entrega_min y distancia_km (train) ---")
    cols_num = [c for c in ["tiempo_entrega_min", "distancia_km", "num_items", "monto_pedido", "calificacion_repartidor"] if c in df_train.columns]
    print(df_train[cols_num].describe(percentiles=[0.01, 0.05, 0.5, 0.95, 0.99]).round(2))

    # 4. Categorías para revisar inconsistencias de texto
    print("\n--- Valores únicos de categóricas ---")
    for col in ["vehiculo", "tipo_comida"]:
        if col in df_train.columns:
            print(f"train.{col}:", df_train[col].value_counts(dropna=False).to_dict())
    if "condicion" in df_clima.columns:
        print("clima.condicion:", df_clima["condicion"].value_counts(dropna=False).to_dict())

    print("\n--- Detalle del salto en tiempo_entrega_min (> 70 min) ---")
    altos = df_train[df_train["tiempo_entrega_min"] > 70]["tiempo_entrega_min"].sort_values()
    print(f"Cantidad > 70 min: {len(altos)}")
    print("Percentiles 95% a 100%:",
          df_train["tiempo_entrega_min"].quantile([0.95, 0.96, 0.97, 0.98, 0.985, 0.99, 1.0]).round(2).to_dict())
    print("Primeros 25 valores > 90 min:", altos[altos > 90].head(25).tolist())

if __name__ == "__main__":
    main()