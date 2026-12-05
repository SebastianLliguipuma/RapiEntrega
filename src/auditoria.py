import pandas as pd

from src.config import UMBRAL_TIEMPO_MAX_MIN, UMBRAL_TIEMPO_MIN_MIN
from src.limpieza import convertir_fecha_a_ecuador


def _auditar_zona_horaria_y_clima(
    df_raw: pd.DataFrame,
    df_clima_limpio: pd.DataFrame,
    nombre: str,
) -> dict:
    raw_str = df_raw["fecha_hora_pedido"].astype(str).str.strip()
    n_total = len(df_raw)
    n_utc = int(raw_str.str.endswith("Z").sum())
    n_local = int(raw_str.str.endswith("-05:00").sum())
    n_otros = n_total - n_utc - n_local

    # Simulación SIN corregir zona horaria (tomando literalmente YYYY-MM-DD HH:00 del texto crudo)
    clave_sin_corregir = (
        pd.to_datetime(raw_str.str.slice(0, 19).str.replace("T", " ", regex=False))
        .dt.floor("h")
        .dt.strftime("%Y-%m-%d %H:%M")
    )
    # Con zona horaria unificada a Ecuador (UTC-5)
    dt_local = convertir_fecha_a_ecuador(raw_str)
    clave_corregida = dt_local.dt.floor("h").dt.strftime("%Y-%m-%d %H:%M")

    clima_idx = df_clima_limpio.set_index("fecha_hora")
    sin_cruce_antes = int((~clave_sin_corregir.isin(clima_idx.index)).sum())
    sin_cruce_despues = int((~clave_corregida.isin(clima_idx.index)).sum())

    cond_antes = clave_sin_corregir.map(clima_idx["condicion"]).fillna("SIN_CRUCE")
    cond_despues = clave_corregida.map(clima_idx["condicion"]).fillna("SIN_CRUCE")
    cond_equivocada = int((cond_antes != cond_despues).sum())

    lluvia_antes = clave_sin_corregir.map(clima_idx["lluvia_mm"]).fillna(-1)
    lluvia_despues = clave_corregida.map(clima_idx["lluvia_mm"]).fillna(-1)
    lluvia_equivocada = int((lluvia_antes != lluvia_despues).sum())

    temp_antes = clave_sin_corregir.map(clima_idx["temperatura_c"]).fillna(-999)
    temp_despues = clave_corregida.map(clima_idx["temperatura_c"]).fillna(-999)
    temp_equivocada = int((temp_antes != temp_despues).sum())

    # Verificar cuántos cambiaban de día calendario por no convertir UTC -> UTC-5
    dia_sin_corregir = clave_sin_corregir.str.slice(0, 10)
    dia_corregido = clave_corregida.str.slice(0, 10)
    cambio_dia = int((dia_sin_corregir != dia_corregido).sum())

    return {
        "tabla": nombre,
        "total": n_total,
        "en_utc_Z": n_utc,
        "pct_utc_Z": round(100 * n_utc / n_total, 2),
        "en_local_05": n_local,
        "otros_formatos": n_otros,
        "cambio_dia_calendario": cambio_dia,
        "clima_sin_cruce_antes": sin_cruce_antes,
        "clima_sin_cruce_despues": sin_cruce_despues,
        "condicion_clima_equivocada": cond_equivocada,
        "pct_condicion_equivocada_total": round(100 * cond_equivocada / n_total, 2),
        "pct_condicion_equivocada_en_utc": round(100 * cond_equivocada / n_utc, 2) if n_utc else 0.0,
        "lluvia_equivocada": lluvia_equivocada,
        "temp_equivocada": temp_equivocada,
    }


def _verificar_coincidencia_tipo_comida(df_limpio: pd.DataFrame, df_rest_limpio: pd.DataFrame) -> int:
    mapa = df_rest_limpio.set_index("restaurante_id")["tipo_comida"]
    tipo_catalogo = df_limpio["restaurante_id"].map(mapa)
    return int((df_limpio["tipo_comida"] != tipo_catalogo).sum())


def generar_auditoria(dfs_raw: dict, dfs_limpios: dict) -> tuple[pd.DataFrame, str]:
    registros = []

    def agregar_paso(paso, tabla, f_antes, f_desp, c_antes, c_desp, detalle):
        registros.append({
            "paso": paso,
            "tabla": tabla,
            "filas_antes": f_antes,
            "filas_despues": f_desp,
            "diferencia_filas": f_desp - f_antes,
            "cols_antes": c_antes,
            "cols_despues": c_desp,
            "detalle": detalle,
        })

    # --- 1. Trazabilidad TRAIN ---
    tr_raw = dfs_raw["train"]
    tr_clean = dfs_limpios["train"]
    n_reprog = int((tr_raw["tiempo_entrega_min"] > UMBRAL_TIEMPO_MAX_MIN).sum())
    n_no_pos = int((tr_raw["tiempo_entrega_min"] <= UMBRAL_TIEMPO_MIN_MIN).sum())
    n_dup_tr = int(tr_raw.duplicated(subset=["id_pedido"]).sum())

    agregar_paso("1. Carga original", "train", len(tr_raw), len(tr_raw), tr_raw.shape[1], tr_raw.shape[1],
                 f"Duplicados por id_pedido: {n_dup_tr}. Nulos en distancia_km: {int(tr_raw['distancia_km'].isna().sum())} (se conservan para imputar en CV).")
    agregar_paso("2. Zona horaria + llave clima", "train", len(tr_raw), len(tr_raw), tr_raw.shape[1], tr_raw.shape[1] + 1,
                 "Unificación de -05:00 y Z a hora local Ecuador (UTC-5) y creación de fecha_hora_clima.")
    agregar_paso("3. Eliminar fuga de información", "train", len(tr_raw), len(tr_raw), tr_raw.shape[1] + 1, tr_raw.shape[1],
                 "Se elimina hora_entrega_real (no disponible al realizar el pedido).")
    agregar_paso("4. Filtrar tiempos atípicos", "train", len(tr_raw), len(tr_clean), tr_raw.shape[1], tr_clean.shape[1],
                 f"Eliminados {n_reprog} pedidos reprogramados (> {UMBRAL_TIEMPO_MAX_MIN:.0f} min) y {n_no_pos} <= 0 min. Nulos restantes en distancia_km: {int(tr_clean['distancia_km'].isna().sum())}.")

    # --- 2. Trazabilidad NUEVOS ---
    nv_raw = dfs_raw["nuevos"]
    nv_clean = dfs_limpios["nuevos"]
    agregar_paso("1. Carga original", "nuevos", len(nv_raw), len(nv_raw), nv_raw.shape[1], nv_raw.shape[1],
                 f"Duplicados por id_pedido: {int(nv_raw.duplicated(subset=['id_pedido']).sum())}. Nulos en distancia_km: {int(nv_raw['distancia_km'].isna().sum())} (no se elimina ninguna fila).")
    agregar_paso("2. Limpieza y llaves", "nuevos", len(nv_raw), len(nv_clean), nv_raw.shape[1], nv_clean.shape[1],
                 "Unificación a UTC-5, normalización de restaurante_id y creación de fecha_hora_clima.")

    # --- 3. Trazabilidad RESTAURANTES ---
    rs_raw = dfs_raw["restaurantes"]
    rs_clean = dfs_limpios["restaurantes"]
    agregar_paso("1. Normalización catálogo", "restaurantes", len(rs_raw), len(rs_clean), rs_raw.shape[1], rs_clean.shape[1],
                 "restaurante_id estandarizado de R1..R150 a R001..R150; calificacion renombrada a calificacion_restaurante.")

    # --- 4. Trazabilidad CLIMA ---
    cl_raw = dfs_raw["clima"]
    cl_clean = dfs_limpios["clima"]
    agregar_paso("1. Estandarización clima", "clima", len(cl_raw), len(cl_clean), cl_raw.shape[1], cl_clean.shape[1],
                 "fecha_hora formateada a YYYY-MM-DD HH:00 (0 duplicados, 0 nulos).")

    df_trazabilidad = pd.DataFrame(registros)

    # --- 5. Auditoría detallada de cruces (antes vs después) ---
    sin_pareja_rest_tr_antes = int((~tr_raw["restaurante_id"].isin(rs_raw["restaurante_id"])).sum())
    sin_pareja_rest_tr_desp = int((~tr_clean["restaurante_id"].isin(rs_clean["restaurante_id"])).sum())
    sin_pareja_rest_nv_antes = int((~nv_raw["restaurante_id"].isin(rs_raw["restaurante_id"])).sum())
    sin_pareja_rest_nv_desp = int((~nv_clean["restaurante_id"].isin(rs_clean["restaurante_id"])).sum())

    mismatch_comida_tr = _verificar_coincidencia_tipo_comida(tr_clean, rs_clean)
    mismatch_comida_nv = _verificar_coincidencia_tipo_comida(nv_clean, rs_clean)

    tz_tr = _auditar_zona_horaria_y_clima(tr_raw, cl_clean, "train")
    tz_nv = _auditar_zona_horaria_y_clima(nv_raw, cl_clean, "nuevos")

    # Estadísticos del objetivo antes y después de filtrar reprogramados
    desc_antes = tr_raw["tiempo_entrega_min"].describe(percentiles=[0.5, 0.95, 0.99])
    desc_desp = tr_clean["tiempo_entrega_min"].describe(percentiles=[0.5, 0.95, 0.99])

    lineas = [
        "=" * 70,
        "AUDITORÍA DE LIMPIEZA E INTEGRACIÓN - CASO 8 (RAPIENTREGA)",
        "=" * 70,
        "",
        "1. INTEGRACIÓN CON CATÁLOGO DE RESTAURANTES (antes vs después)",
        f"   - TRAIN sin pareja  : {sin_pareja_rest_tr_antes} ({100*sin_pareja_rest_tr_antes/len(tr_raw):.2f}%) -> {sin_pareja_rest_tr_desp}",
        f"   - NUEVOS sin pareja : {sin_pareja_rest_nv_antes} ({100*sin_pareja_rest_nv_antes/len(nv_raw):.2f}%) -> {sin_pareja_rest_nv_desp}",
        f"   - Discrepancias en tipo_comida vs catálogo -> train: {mismatch_comida_tr} | nuevos: {mismatch_comida_nv}",
        "",
        "2. AUDITORÍA DE ZONA HORARIA Y CRUCE CON CLIMA (Pregunta 1 y Pregunta 11)",
    ]

    for tz in (tz_tr, tz_nv):
        lineas.extend([
            f"   [{tz['tabla'].upper()}] Total={tz['total']} | UTC ('Z')={tz['en_utc_Z']} ({tz['pct_utc_Z']}%) | Local ('-05:00')={tz['en_local_05']} | Otros={tz['otros_formatos']}",
            f"     - Cambiaban de día calendario al convertir UTC -> Ecuador: {tz['cambio_dia_calendario']}",
            f"     - Sin cruce en clima: antes={tz['clima_sin_cruce_antes']} -> después={tz['clima_sin_cruce_despues']}",
            f"     - Condición climática equivocada sin corregir TZ: {tz['condicion_clima_equivocada']} ({tz['pct_condicion_equivocada_total']}% del total | {tz['pct_condicion_equivocada_en_utc']}% de los UTC)",
            f"     - Lluvia (mm) equivocada: {tz['lluvia_equivocada']} | Temperatura (°C) equivocada: {tz['temp_equivocada']}",
        ])

    lineas.extend([
        "",
        "3. TIEMPO DE ENTREGA EN TRAIN (antes vs después de filtrar reprogramados > 180 min)",
        f"   - Filas: {len(tr_raw)} -> {len(tr_clean)} (eliminadas: {len(tr_raw) - len(tr_clean)} = {100*(len(tr_raw)-len(tr_clean))/len(tr_raw):.2f}%)",
        f"   - Media (min)   : {desc_antes['mean']:.2f} -> {desc_desp['mean']:.2f}",
        f"   - Std (min)     : {desc_antes['std']:.2f} -> {desc_desp['std']:.2f}",
        f"   - Mediana (50%) : {desc_antes['50%']:.2f} -> {desc_desp['50%']:.2f}",
        f"   - Percentil 95% : {desc_antes['95%']:.2f} -> {desc_desp['95%']:.2f}",
        f"   - Percentil 99% : {desc_antes['99%']:.2f} -> {desc_desp['99%']:.2f}",
        f"   - Máximo (min)  : {desc_antes['max']:.2f} -> {desc_desp['max']:.2f}",
        "",
        "4. DISTANCIA_KM FALTANTE (se conserva NaN para imputación dentro de CV en KNIME)",
        f"   - TRAIN limpio  : {int(tr_clean['distancia_km'].isna().sum())} nulos ({100*tr_clean['distancia_km'].isna().mean():.2f}%)",
        f"   - NUEVOS limpio : {int(nv_clean['distancia_km'].isna().sum())} nulos ({100*nv_clean['distancia_km'].isna().mean():.2f}%)",
        "=" * 70,
    ])

    return df_trazabilidad, "\n".join(lineas)