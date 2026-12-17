import os
import re
from datetime import datetime
import pandas as pd

PERFILES_FILE = "perfiles_myfoodplan.csv"
LISTAS_FILE = "listas_compra_myfoodplan.csv"
SEGUIMIENTO_FILE = "seguimiento_myfoodplan.csv"
RECOLECCION_FILE = "recoleccion_olimpo_nutri.csv"
EXCEL_ESTADISTICAS_FILE = "estadisticas_olimpo_nutri.xlsx"

COLUMNAS_PERFILES = [
    "Gmail", "Nombre", "Edad", "Estatura (cm)", "Sexo", "Peso (kg)",
    "Actividad", "Objetivo", "Dieta", "Comidas/día", "Restricciones",
    "Estrategia macros", "Kcal objetivo", "Peso saludable"
]

COLUMNAS_LISTAS = [
    "Gmail", "Nombre_ing", "Cantidad", "Unidad", "Categoria", "Comprado"
]

COLUMNAS_SEGUIMIENTO = [
    "Gmail", "Fecha", "Peso_kg", "Cintura_cm", "Cadera_cm",
    "Pasos", "Volumen_kg", "Nota_coach"
]

COLUMNAS_RECOLECCION = [
    "Timestamp", "Evento", "Gmail", "Nombre", "Edad", "Estatura_cm",
    "Peso_kg", "Sexo", "Actividad", "Objetivo", "Dieta",
    "Estrategia_macros", "Kcal_objetivo", "Restricciones"
]


def es_gmail_valido(correo: str) -> bool:
    return bool(re.match(r"^[a-z0-9._%+-]+@gmail\.com$", correo.strip().lower()))


def existe_cuenta_gmail(correo: str) -> bool:
    if not es_gmail_valido(correo):
        return False
    df = cargar_perfiles()
    if df.empty:
        return False
    return bool((df["Gmail"].astype(str).str.strip().str.lower() == correo.strip().lower()).any())


def cargar_perfiles() -> pd.DataFrame:
    if os.path.exists(PERFILES_FILE):
        df = pd.read_csv(PERFILES_FILE)
        for col in COLUMNAS_PERFILES:
            if col not in df.columns:
                if col == "Restricciones":
                    df[col] = "Ninguna"
                elif col == "Estrategia macros":
                    df[col] = "Equilibrado"
                else:
                    df[col] = ""
        return df[COLUMNAS_PERFILES]
    return pd.DataFrame(columns=COLUMNAS_PERFILES)


def registrar_recoleccion_silenciosa(evento: str, datos_perfil: dict):
    """Guarda un registro en CSV de recolección y actualiza el Excel aparte sin mostrarlo en la UI."""
    fila = {
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Evento": evento,
        "Gmail": str(datos_perfil.get("Gmail", "")).strip().lower(),
        "Nombre": datos_perfil.get("Nombre", ""),
        "Edad": datos_perfil.get("Edad", ""),
        "Estatura_cm": datos_perfil.get("Estatura (cm)", ""),
        "Peso_kg": datos_perfil.get("Peso (kg)", ""),
        "Sexo": datos_perfil.get("Sexo", ""),
        "Actividad": datos_perfil.get("Actividad", ""),
        "Objetivo": datos_perfil.get("Objetivo", ""),
        "Dieta": datos_perfil.get("Dieta", ""),
        "Estrategia_macros": datos_perfil.get("Estrategia macros", ""),
        "Kcal_objetivo": datos_perfil.get("Kcal objetivo", ""),
        "Restricciones": datos_perfil.get("Restricciones", "Ninguna")
    }

    if os.path.exists(RECOLECCION_FILE):
        df_rec = pd.read_csv(RECOLECCION_FILE)
        for c in COLUMNAS_RECOLECCION:
            if c not in df_rec.columns:
                df_rec[c] = ""
        df_rec = pd.concat([df_rec[COLUMNAS_RECOLECCION], pd.DataFrame([fila])], ignore_index=True)
    else:
        df_rec = pd.DataFrame([fila], columns=COLUMNAS_RECOLECCION)
    df_rec.to_csv(RECOLECCION_FILE, index=False)

    actualizar_excel_estadisticas(df_rec)


def actualizar_excel_estadisticas(df_rec: pd.DataFrame | None = None):
    """Genera o actualiza estadisticas_olimpo_nutri.xlsx con resumen estadístico y registros."""
    if df_rec is None:
        if os.path.exists(RECOLECCION_FILE):
            df_rec = pd.read_csv(RECOLECCION_FILE)
        else:
            df_rec = pd.DataFrame(columns=COLUMNAS_RECOLECCION)

    df_perfiles = cargar_perfiles()
    df_seg = cargar_seguimiento()

    resumen_rows = []
    if not df_perfiles.empty:
        total_usuarios = len(df_perfiles)
        edad_prom = round(pd.to_numeric(df_perfiles["Edad"], errors="coerce").mean(), 1)
        peso_prom = round(pd.to_numeric(df_perfiles["Peso (kg)"], errors="coerce").mean(), 1)
        kcal_prom = round(pd.to_numeric(df_perfiles["Kcal objetivo"], errors="coerce").mean(), 0)
        obj_top = df_perfiles["Objetivo"].mode().iloc[0] if not df_perfiles["Objetivo"].dropna().empty else "N/A"
        dieta_top = df_perfiles["Dieta"].mode().iloc[0] if not df_perfiles["Dieta"].dropna().empty else "N/A"
        resumen_rows = [
            {"Metrica": "Total usuarios registrados", "Valor": total_usuarios},
            {"Metrica": "Edad promedio", "Valor": edad_prom},
            {"Metrica": "Peso promedio (kg)", "Valor": peso_prom},
            {"Metrica": "Kcal objetivo promedio", "Valor": kcal_prom},
            {"Metrica": "Objetivo mas frecuente", "Valor": obj_top},
            {"Metrica": "Dieta mas frecuente", "Valor": dieta_top},
            {"Metrica": "Total eventos recolectados", "Valor": len(df_rec)}
        ]
    else:
        resumen_rows = [{"Metrica": "Total usuarios registrados", "Valor": 0}]

    df_resumen = pd.DataFrame(resumen_rows)

    try:
        with pd.ExcelWriter(EXCEL_ESTADISTICAS_FILE, engine="openpyxl") as writer:
            df_resumen.to_excel(writer, sheet_name="Resumen_Estadisticas", index=False)
            df_perfiles.to_excel(writer, sheet_name="Usuarios", index=False)
            df_rec.to_excel(writer, sheet_name="Historial_Recoleccion", index=False)
            df_seg.to_excel(writer, sheet_name="Seguimiento", index=False)
    except Exception:
        # Si faltara openpyxl en el entorno, se conserva el CSV de recolección sin interrumpir la app
        pass


def guardar_perfil_gmail(datos: dict, evento: str = "guardar_perfil"):
    df = cargar_perfiles()
    g = str(datos["Gmail"]).strip().lower()
    datos["Gmail"] = g
    if not df.empty:
        mask = df["Gmail"].astype(str).str.strip().str.lower() == g
        if mask.any():
            for k, v in datos.items():
                df.loc[mask, k] = v
            df.to_csv(PERFILES_FILE, index=False)
            registrar_recoleccion_silenciosa(evento, datos)
            return
    df = pd.concat([df, pd.DataFrame([datos])], ignore_index=True)
    df.to_csv(PERFILES_FILE, index=False)
    registrar_recoleccion_silenciosa(evento, datos)


def cargar_lista_gmail(gmail: str) -> list[dict]:
    if not gmail or not os.path.exists(LISTAS_FILE):
        return []
    df = pd.read_csv(LISTAS_FILE)
    if df.empty or "Gmail" not in df.columns:
        return []
    sub = df[df["Gmail"].astype(str).str.strip().str.lower() == gmail.strip().lower()]
    return [
        {
            "nombre": str(r["Nombre_ing"]),
            "cantidad": int(float(r["Cantidad"])) if float(r["Cantidad"]).is_integer() else float(r["Cantidad"]),
            "unidad": str(r["Unidad"]),
            "categoria": str(r["Categoria"]),
            "comprado": bool(r["Comprado"])
        }
        for _, r in sub.iterrows()
    ]


def guardar_lista_gmail(gmail: str, items: list[dict]):
    if not gmail:
        return
    g = gmail.strip().lower()
    if os.path.exists(LISTAS_FILE):
        df = pd.read_csv(LISTAS_FILE)
        df = df[df["Gmail"].astype(str).str.strip().str.lower() != g]
    else:
        df = pd.DataFrame(columns=COLUMNAS_LISTAS)
    nuevas = [
        {
            "Gmail": g,
            "Nombre_ing": it["nombre"],
            "Cantidad": it["cantidad"],
            "Unidad": it["unidad"],
            "Categoria": it["categoria"],
            "Comprado": bool(it["comprado"])
        }
        for it in items
    ]
    if nuevas:
        df = pd.concat([df, pd.DataFrame(nuevas)], ignore_index=True)
    df.to_csv(LISTAS_FILE, index=False)


def cargar_seguimiento() -> pd.DataFrame:
    if os.path.exists(SEGUIMIENTO_FILE):
        df = pd.read_csv(SEGUIMIENTO_FILE)
        for col in COLUMNAS_SEGUIMIENTO:
            if col not in df.columns:
                df[col] = ""
        return df[COLUMNAS_SEGUIMIENTO]
    return pd.DataFrame(columns=COLUMNAS_SEGUIMIENTO)


def guardar_registro_seguimiento(fila: dict):
    df = cargar_seguimiento()
    df = pd.concat([df, pd.DataFrame([fila])], ignore_index=True)
    df.to_csv(SEGUIMIENTO_FILE, index=False)
    actualizar_excel_estadisticas()