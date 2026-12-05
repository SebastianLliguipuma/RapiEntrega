from src.auditoria import generar_auditoria
from src.config import (
    ARCHIVOS_CRUDOS,
    ARCHIVOS_LIMPIOS,
    ID_CARPETA_CRUDOS,
    ID_CARPETA_LIMPIOS,
    REPORTES_DIR,
)
from src.drive_io import conectar_drive, leer_csv_desde_drive, subir_csv_a_drive
from src.limpieza import limpiar_clima, limpiar_pedidos, limpiar_restaurantes


def main():
    if "1W7FPHletqia-5Scf1qlCmmjc1Og-BeR0" in ID_CARPETA_LIMPIOS:
        raise ValueError(
            "Configura primero ID_CARPETA_LIMPIOS en src/config.py (solo el ID de la carpeta 02_limpios)."
        )

    print("1. Conectando con Google Drive...")
    service = conectar_drive()

    print("2. Descargando archivos crudos desde 01_crudos...")
    dfs_raw = {
        clave: leer_csv_desde_drive(service, ID_CARPETA_CRUDOS, nombre)
        for clave, nombre in ARCHIVOS_CRUDOS.items()
    }

    print("3. Aplicando limpieza determinística a las 4 tablas...")
    dfs_limpios = {
        "train": limpiar_pedidos(dfs_raw["train"], es_entrenamiento=True),
        "nuevos": limpiar_pedidos(dfs_raw["nuevos"], es_entrenamiento=False),
        "restaurantes": limpiar_restaurantes(dfs_raw["restaurantes"]),
        "clima": limpiar_clima(dfs_raw["clima"]),
    }

    print("4. Generando auditoría y tabla de trazabilidad...")
    df_trazabilidad, resumen_texto = generar_auditoria(dfs_raw, dfs_limpios)

    REPORTES_DIR.mkdir(parents=True, exist_ok=True)
    ruta_trazabilidad = REPORTES_DIR / "trazabilidad.csv"
    ruta_resumen = REPORTES_DIR / "resumen_auditoria.txt"
    df_trazabilidad.to_csv(ruta_trazabilidad, index=False, encoding="utf-8-sig")
    ruta_resumen.write_text(resumen_texto, encoding="utf-8")

    print("\n" + resumen_texto)
    print(f"\nReportes locales guardados en:\n  - {ruta_trazabilidad}\n  - {ruta_resumen}")

    print("\n5. Subiendo los 4 archivos limpios por separado a 02_limpios en Google Drive...")
    for clave, nombre_salida in ARCHIVOS_LIMPIOS.items():
        estado = subir_csv_a_drive(service, ID_CARPETA_LIMPIOS, nombre_salida, dfs_limpios[clave])
        print(f"   - {estado} ({len(dfs_limpios[clave])} filas x {dfs_limpios[clave].shape[1]} cols)")

    print("\nProceso finalizado correctamente.")


if __name__ == "__main__":
    main()