import pandas as pd

from src.config import ARCHIVOS_LIMPIOS, ID_CARPETA_LIMPIOS, REPORTES_DIR
from src.drive_io import conectar_drive, leer_csv_desde_drive


def main():
    print("Conectando con Google Drive y descargando los 4 archivos limpios...")
    service = conectar_drive()
    dfs = {
        clave: leer_csv_desde_drive(service, ID_CARPETA_LIMPIOS, nombre)
        for clave, nombre in ARCHIVOS_LIMPIOS.items()
    }

    tr = dfs["train"]
    nv = dfs["nuevos"]
    rs = dfs["restaurantes"]
    cl = dfs["clima"]

    lineas = [
        "=" * 75,
        "DIAGNÓSTICO PROFUNDO DE CIERRE DE LIMPIEZA - CASO 8 (RAPIENTREGA)",
        "=" * 75,
    ]

    # -------------------------------------------------------------------------
    # 1. NULOS Y DUPLICADOS EN TODAS LAS COLUMNAS
    # -------------------------------------------------------------------------
    lineas.append("\n1. AUDITORÍA COMPLETA DE NULOS Y DUPLICADOS (ARCHIVOS LIMPIOS)")
    claves_unicas = {
        "train": "id_pedido",
        "nuevos": "id_pedido",
        "restaurantes": "restaurante_id",
        "clima": "fecha_hora",
    }
    for nombre, df in dfs.items():
        col_id = claves_unicas[nombre]
        dup = int(df.duplicated(subset=[col_id]).sum())
        nulos = df.isna().sum()
        nulos_dict = nulos[nulos > 0].to_dict()
        lineas.append(
            f"   - {nombre.upper():<12}: {df.shape[0]} filas x {df.shape[1]} cols | "
            f"Duplicados ({col_id})={dup} | Nulos={nulos_dict if nulos_dict else 'Ninguno (0)'}"
        )

    # -------------------------------------------------------------------------
    # 2. VALORES IMPOSIBLES Y COHERENCIA LÓGICA
    # -------------------------------------------------------------------------
    lineas.append("\n2. VALIDACIÓN DE RANGOS Y VALORES IMPOSIBLES")

    def resumen_rango(df, col, minimo_valido=None, maximo_valido=None):
        s = df[col].dropna()
        fuera_min = int((s < minimo_valido).sum()) if minimo_valido is not None else 0
        fuera_max = int((s > maximo_valido).sum()) if maximo_valido is not None else 0
        return (
            f"min={s.min():.2f}, mediana={s.median():.2f}, max={s.max():.2f} "
            f"| fuera_rango=({fuera_min} bajos, {fuera_max} altos)"
        )

    lineas.append("   [TRAIN]")
    lineas.append(f"     - tiempo_entrega_min     : {resumen_rango(tr, 'tiempo_entrega_min', 0.01, 180.0)}")
    lineas.append(f"     - distancia_km           : {resumen_rango(tr, 'distancia_km', 0.01, 50.0)}")
    lineas.append(f"     - num_items              : {resumen_rango(tr, 'num_items', 1, 50)}")
    lineas.append(f"     - monto_pedido           : {resumen_rango(tr, 'monto_pedido', 0.01, 500.0)}")
    lineas.append(f"     - calificacion_repartidor: {resumen_rango(tr, 'calificacion_repartidor', 1.0, 5.0)}")

    lineas.append("   [NUEVOS]")
    lineas.append(f"     - distancia_km           : {resumen_rango(nv, 'distancia_km', 0.01, 50.0)}")
    lineas.append(f"     - num_items              : {resumen_rango(nv, 'num_items', 1, 50)}")
    lineas.append(f"     - monto_pedido           : {resumen_rango(nv, 'monto_pedido', 0.01, 500.0)}")
    lineas.append(f"     - calificacion_repartidor: {resumen_rango(nv, 'calificacion_repartidor', 1.0, 5.0)}")

    lineas.append("   [RESTAURANTES]")
    lineas.append(f"     - tiempo_prep_promedio   : {resumen_rango(rs, 'tiempo_prep_promedio_min', 1.0, 120.0)}")
    lineas.append(f"     - calificacion_restaur.  : {resumen_rango(rs, 'calificacion_restaurante', 1.0, 5.0)}")

    lineas.append("   [CLIMA]")
    lineas.append(f"     - lluvia_mm              : {resumen_rango(cl, 'lluvia_mm', 0.0, 200.0)}")
    lineas.append(f"     - temperatura_c          : {resumen_rango(cl, 'temperatura_c', 15.0, 42.0)}")
    despejado_con_lluvia = int(((cl["condicion"] == "Despejado") & (cl["lluvia_mm"] > 0)).sum())
    lluvia_sin_mm = int((cl["condicion"].isin(["Lluvia", "Lluvia fuerte"]) & (cl["lluvia_mm"] <= 0)).sum())
    lineas.append(
        f"     - Coherencia clima       : Despejado con lluvia>0 = {despejado_con_lluvia} | "
        f"Lluvia con mm<=0 = {lluvia_sin_mm}"
    )

    # -------------------------------------------------------------------------
    # 3. CATEGORÍAS DE TEXTO (SIN VARIACIONES NI ERRORES TIPOGRÁFICOS)
    # -------------------------------------------------------------------------
    lineas.append("\n3. CATEGORÍAS ÚNICAS (CONTROL DE CONSISTENCIA)")
    lineas.append(f"   - train.vehiculo      : {tr['vehiculo'].value_counts().to_dict()}")
    lineas.append(f"   - nuevos.vehiculo     : {nv['vehiculo'].value_counts().to_dict()}")
    lineas.append(f"   - train.tipo_comida   : {sorted(tr['tipo_comida'].unique().tolist())}")
    lineas.append(f"   - nuevos.tipo_comida  : {sorted(nv['tipo_comida'].unique().tolist())}")
    lineas.append(f"   - clima.condicion     : {cl['condicion'].value_counts().to_dict()}")

    # -------------------------------------------------------------------------
    # 4. CATÁLOGO EXACTO DE LAS 40 ZONAS Y CRUCE DEL PUENTE
    # -------------------------------------------------------------------------
    lineas.append("\n4. INSPECCIÓN DE LAS 40 ZONAS (GUAYAQUIL vs SAMBORONDÓN / DAULE)")
    zonas_tr = set(tr["zona_entrega"].dropna().unique())
    zonas_nv = set(nv["zona_entrega"].dropna().unique())
    zonas_rs = set(rs["zona_restaurante"].dropna().unique())
    todas_zonas = sorted(zonas_tr | zonas_nv | zonas_rs)

    lineas.append(
        f"   - Conteo de zonas únicas -> train={len(zonas_tr)} | nuevos={len(zonas_nv)} | "
        f"restaurantes={len(zonas_rs)} | unión total={len(todas_zonas)}"
    )
    lineas.append(f"   - Zonas en nuevos que no están en train: {sorted(zonas_nv - zonas_tr)}")
    lineas.append(f"   - Lista completa de las {len(todas_zonas)} zonas:")
    for i, z in enumerate(todas_zonas, 1):
        lineas.append(f"       {i:02d}. {z}")

    # Detección preliminar de zonas fuera de Guayaquil (Samborondón / Daule)
    patrones_fuera_gye = ("samborond", "puntilla", "daule", "aurora", "joya", "villa club", "satelite", "satélite")
    zonas_fuera_gye = {z for z in todas_zonas if any(p in z.lower() for p in patrones_fuera_gye)}
    lineas.append(f"\n   - Zonas detectadas en Samborondón/Daule ({len(zonas_fuera_gye)}): {sorted(zonas_fuera_gye)}")

    mapa_zona_rest = rs.set_index("restaurante_id")["zona_restaurante"]
    for nombre, df in [("train", tr), ("nuevos", nv)]:
        z_origen = df["restaurante_id"].map(mapa_zona_rest)
        z_destino = df["zona_entrega"]
        origen_fuera = z_origen.isin(zonas_fuera_gye)
        destino_fuera = z_destino.isin(zonas_fuera_gye)
        cruza_puente = origen_fuera ^ destino_fuera  # XOR: uno en Guayaquil y otro en Samborondón/Daule
        lineas.append(
            f"   - [{nombre.upper()}] Pedidos que cruzan el puente (ida o vuelta): "
            f"{int(cruza_puente.sum())} ({100 * cruza_puente.mean():.2f}%)"
        )

    # -------------------------------------------------------------------------
    # 5. COBERTURA TEMPORAL, DRIFT Y ENTIDADES NUEVAS (TRAIN vs NUEVOS)
    # -------------------------------------------------------------------------
    lineas.append("\n5. COBERTURA TEMPORAL, DRIFT Y ENTIDADES NUEVAS (TRAIN vs NUEVOS)")
    lineas.append(f"   - Rango fechas TRAIN : {tr['fecha_hora_pedido'].min()}  -->  {tr['fecha_hora_pedido'].max()}")
    lineas.append(f"   - Rango fechas NUEVOS: {nv['fecha_hora_pedido'].min()}  -->  {nv['fecha_hora_pedido'].max()}")
    lineas.append(f"   - Rango fechas CLIMA : {cl['fecha_hora'].min()}  -->  {cl['fecha_hora'].max()}")

    # Drift en variables clave
    for col in ["distancia_km", "num_items", "monto_pedido"]:
        lineas.append(
            f"   - Drift {col:<13}: "
            f"TRAIN (media={tr[col].mean():.2f}, med={tr[col].median():.2f}) vs "
            f"NUEVOS (media={nv[col].mean():.2f}, med={nv[col].median():.2f})"
        )

    # Entidades nuevas (alta cardinalidad: restaurantes y repartidores)
    rest_nuevos = set(nv["restaurante_id"]) - set(tr["restaurante_id"])
    rep_nuevos = set(nv["repartidor_id"]) - set(tr["repartidor_id"])
    lineas.append(
        f"   - Alta cardinalidad -> Restaurantes en train={tr['restaurante_id'].nunique()}, "
        f"en nuevos={nv['restaurante_id'].nunique()}, nunca vistos en train={len(rest_nuevos)}"
    )
    lineas.append(
        f"   - Alta cardinalidad -> Repartidores en train={tr['repartidor_id'].nunique()}, "
        f"en nuevos={nv['repartidor_id'].nunique()}, nunca vistos en train={len(rep_nuevos)}"
    )
    lineas.append("=" * 75)

    reporte = "\n".join(lineas)
    REPORTES_DIR.mkdir(parents=True, exist_ok=True)
    ruta_salida = REPORTES_DIR / "diagnostico_profundo.txt"
    ruta_salida.write_text(reporte, encoding="utf-8")

    print("\n" + reporte)
    print(f"\nReporte guardado en: {ruta_salida}")


if __name__ == "__main__":
    main()