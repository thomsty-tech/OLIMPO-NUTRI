from datetime import date, timedelta
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="OLIMPO NUTRI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from motor_entrenamiento import ALTERNATIVAS_EJERCICIO, RUTINAS_DB, calcular_prescripcion_ejercicio
from motor_nutricion import (
    calcular_macros_adaptativos,
    consolidar_lista_compras,
    consolidar_restricciones,
    escalar_ingredientes,
    filtrar_recetas,
    lista_a_texto_resumen,
    sugerir_ajuste_por_peso,
)
from persistencia_csv import (
    EXCEL_ESTADISTICAS_FILE,
    RECOLECCION_FILE,
    actualizar_excel_estadisticas,
    cargar_lista_gmail,
    cargar_perfiles,
    cargar_seguimiento,
    es_gmail_valido,
    existe_cuenta_gmail,
    guardar_lista_gmail,
    guardar_perfil_gmail,
    guardar_registro_seguimiento,
    registrar_recoleccion_silenciosa,
)

CLAVE_CREADOR = "nutri2026"

defaults = {
    "en_planificador_entrada": True,
    "modo_form_entrada": "Básico",
    "gmail_activo": "",
    "lista_compra": [],
    "compra_contador": 0,
    "creador_ok": False,
    "ver_macros_user": True,
    "ver_lista_user": True,
    "seccion_activa": "Inicio",
    "seccion_antes_menu": "Inicio",
    "cajon_menu_abierto": False,
    "vista_cajon": "principal",
    "fecha_sel": date(2026, 12, 17),
    "comidas_registradas": {},
    "comidas_fijadas": [],
    "recetas_custom": [],
    "subpestana_compra": "Lista de compras",
    "rutina_activa": list(RUTINAS_DB.keys())[0] if RUTINAS_DB else "Fuerza Gimnasio · Torso/Pierna (4 días)",
    "semana_entreno": 1,
    "modo_deload": False,
    "ventana_ayuno": "Sin ayuno (12h)",
    "estrategia_macros": "Equilibrado",
    "pasos_hoy": 7500,
    "presupuesto_num": 15.0,
    "comidas_dia_num": 4,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    [data-testid="stSidebar"], [data-testid="collapsedControl"], #MainMenu, footer,
    [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
        display: none !important;
    }

    header[data-testid="stHeader"] {
        background: #0d2416 !important;
        background-color: #0d2416 !important;
        color: #0d2416 !important;
    }

    html, body, .stApp, [data-testid="stAppViewContainer"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background: radial-gradient(circle at top, #1b3627 0%, #112218 65%, #0c1811 100%) !important;
        background-color: #0d2416 !important;
        color: #ffffff;
    }

    .block-container {
        max-width: 1120px !important;
        padding-top: 3.5rem !important;
        padding-bottom: 3.5rem !important;
    }

    /* Divisores dorados en lugar de líneas blancas */
    hr, [data-testid="stDivider"] hr {
        border: none !important;
        border-top: 1px solid rgba(230, 196, 120, 0.35) !important;
        background-color: transparent !important;
        opacity: 1 !important;
    }

    /* Contenedores con borde dorado */
    div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        background-color: #162b1f !important;
        border-color: rgba(230, 196, 120, 0.55) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border: 1.5px solid rgba(230, 196, 120, 0.55) !important;
        border-radius: 20px !important;
        padding: 12px 16px;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
        margin-bottom: 16px;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] p,
    div[data-testid="stVerticalBlockBorderWrapper"] span,
    div[data-testid="stVerticalBlockBorderWrapper"] label,
    div[data-testid="stVerticalBlockBorderWrapper"] h1,
    div[data-testid="stVerticalBlockBorderWrapper"] h2,
    div[data-testid="stVerticalBlockBorderWrapper"] h3,
    div[data-testid="stVerticalBlockBorderWrapper"] h4 {
        color: #ffffff !important;
    }

    [data-testid="stExpander"] {
        background-color: #162b1f !important;
        border: 1.5px solid rgba(230, 196, 120, 0.55) !important;
        border-radius: 16px !important;
        color: #ffffff !important;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] div[data-testid="stExpanderDetails"] p,
    [data-testid="stExpander"] div[data-testid="stExpanderDetails"] span {
        background-color: transparent !important;
        color: #ffffff !important;
    }
    [data-testid="stExpander"] summary:hover,
    [data-testid="stExpander"] summary:hover p,
    [data-testid="stExpander"] summary:hover span {
        color: #e6c478 !important;
    }

    .olimpo-brand-kicker {
        font-family: 'Cinzel', Georgia, serif;
        color: #e6c478;
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.22em;
        text-align: center;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .hero-gen-title {
        font-family: 'Cinzel', Georgia, serif;
        font-size: 2.3rem;
        font-weight: 800;
        color: #e6c478;
        text-align: center;
        letter-spacing: 0.04em;
        margin: 0.15rem 0 0.5rem 0;
        line-height: 1.15;
    }
    .hero-gen-sub {
        text-align: center;
        color: #e6c478;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        margin-bottom: 0.65rem;
    }
    .hero-gen-desc {
        max-width: 760px;
        margin: 0 auto 1.4rem auto;
        text-align: center;
        color: #e6efe9;
        font-size: 0.98rem;
        line-height: 1.55;
    }
    .titulo-hoy {
        font-family: 'Cinzel', Georgia, serif;
        font-size: 2rem;
        font-weight: 800;
        color: #e6c478;
        letter-spacing: 0.03em;
        margin: 0 0 4px 0;
        line-height: 1.15;
    }
    .estado-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background-color: rgba(230, 196, 120, 0.14);
        color: #ffffff;
        border: 1.5px solid rgba(230, 196, 120, 0.65);
        border-radius: 999px;
        padding: 4px 13px;
        font-size: 0.82rem;
        font-weight: 600;
        margin-top: 6px;
        margin-bottom: 10px;
    }

    .stNumberInput label, .stSelectbox label, .stTextInput label, .stTextArea label, .stMultiSelect label, .stSlider label, .stDateInput label {
        font-weight: 600 !important;
        color: #ffffff !important;
        font-size: 0.86rem !important;
    }

    /* Campos de entrada con borde dorado y texto blanco de alto contraste */
    div[data-baseweb="input"],
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="textarea"],
    div[data-baseweb="textarea"] > div,
    [data-testid="stTextArea"] > div,
    [data-testid="stTextArea"] textarea {
        border-radius: 14px !important;
        border-color: rgba(230, 196, 120, 0.58) !important;
        outline-color: rgba(230, 196, 120, 0.58) !important;
        background-color: #0f1f16 !important;
        color: #ffffff !important;
    }
    div[data-baseweb="input"] input,
    [data-testid="stTextArea"] textarea {
        background-color: #0f1f16 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        border: none !important;
        outline: none !important;
    }
    div[data-baseweb="input"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder {
        color: rgba(230, 239, 233, 0.58) !important;
        -webkit-text-fill-color: rgba(230, 239, 233, 0.58) !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div {
        color: #ffffff !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="textarea"]:focus-within,
    div[data-baseweb="textarea"] > div:focus-within,
    [data-testid="stTextArea"] > div:focus-within,
    [data-testid="stTextArea"] textarea:focus {
        border-color: #e6c478 !important;
        outline: none !important;
        box-shadow: 0 0 0 2px rgba(230, 196, 120, 0.28) !important;
    }

    /* Botones con borde dorado */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2d7a4c 0%, #3d9861 100%) !important;
        border: 1.5px solid rgba(230, 196, 120, 0.75) !important;
        color: #ffffff !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        padding: 0.52rem 1.15rem !important;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3) !important;
    }
    .stButton > button[kind="primary"]:hover {
        border-color: #e6c478 !important;
        filter: brightness(1.06);
    }
    .stButton > button[kind="secondary"] {
        background-color: #182e21 !important;
        border: 1.5px solid rgba(230, 196, 120, 0.45) !important;
        color: #ffffff !important;
        border-radius: 999px !important;
        font-weight: 600 !important;
        padding: 0.52rem 1.1rem !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: #e6c478 !important;
        color: #e6c478 !important;
    }

    div[data-testid="stVerticalBlock"]:has(.marcador-banner-verde) {
        background: linear-gradient(120deg, #1d4630 0%, #275c3f 58%, #1a3d2a 100%);
        border: 1.5px solid rgba(230, 196, 120, 0.65);
        border-radius: 24px;
        padding: 22px 26px 24px 26px;
        margin-top: 12px;
        margin-bottom: 20px;
        box-shadow: 0 14px 28px rgba(0, 0, 0, 0.32);
    }
    .pildora-meta {
        background-color: #122319;
        color: #ffffff;
        border: 1.5px solid rgba(230, 196, 120, 0.55);
        border-radius: 999px;
        padding: 6px 16px;
        font-size: 0.9rem;
        font-weight: 600;
        display: inline-block;
        margin-bottom: 10px;
        margin-right: 8px;
    }
    .pildora-meta b {
        color: #e6c478;
    }
    .macro-mini-card {
        background-color: #13251b;
        color: #ffffff;
        border: 1.5px solid rgba(230, 196, 120, 0.52);
        border-radius: 16px;
        padding: 13px 15px;
    }
    .cat-header-verde {
        background-color: rgba(230, 196, 120, 0.14);
        color: #e6c478;
        border: 1.5px solid rgba(230, 196, 120, 0.55);
        font-weight: 700;
        padding: 10px 16px;
        border-radius: 14px;
        margin-top: 14px;
        margin-bottom: 10px;
    }
    .ficha-ej-titulo {
        font-family: 'Cinzel', Georgia, serif;
        font-size: 1.25rem;
        font-weight: 800;
        color: #e6c478 !important;
        margin-bottom: 6px;
    }
    .ficha-ej-reps {
        display: inline-block;
        background-color: rgba(230, 196, 120, 0.14);
        color: #ffffff !important;
        border: 1.5px solid rgba(230, 196, 120, 0.58);
        border-radius: 999px;
        padding: 4px 12px;
        font-size: 0.88rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .aviso-estetico {
        background-color: #162b1f;
        color: #ffffff;
        border: 1.5px solid rgba(230, 196, 120, 0.65);
        border-radius: 16px;
        padding: 14px 18px;
        font-size: 0.94rem;
        margin-top: 10px;
        margin-bottom: 14px;
    }
    .banner-creador-ok {
        background: linear-gradient(135deg, #163323 0%, #1d4630 100%);
        color: #ffffff !important;
        border: 1.5px solid rgba(230, 196, 120, 0.85);
        border-radius: 14px;
        padding: 12px 16px;
        font-weight: 700;
        margin-bottom: 12px;
    }

    /* Alertas (st.success / st.info / st.warning / st.error) siempre legibles */
    [data-testid="stAlert"],
    [data-testid="stAlert"] > div,
    div[data-baseweb="notification"],
    div[role="alert"] {
        background: linear-gradient(135deg, #163323 0%, #1d4630 100%) !important;
        background-color: #163323 !important;
        color: #ffffff !important;
        border: 1.5px solid rgba(230, 196, 120, 0.85) !important;
        border-radius: 14px !important;
    }
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] div,
    div[data-baseweb="notification"] p,
    div[data-baseweb="notification"] span,
    div[role="alert"] p,
    div[role="alert"] span {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }

    /* Métricas y checkboxes con borde dorado */
    [data-testid="stMetric"] {
        background-color: #102016 !important;
        border: 1.5px solid rgba(230, 196, 120, 0.72) !important;
        border-radius: 16px !important;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricLabel"] span {
        color: #ffffff !important;
    }
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        color: #e6c478 !important;
    }
    [data-testid="stCheckbox"] label > span:first-child,
    [data-testid="stCheckbox"] [data-baseweb="checkbox"] > div {
        background-color: #0f1f16 !important;
        border: 1.5px solid #e6c478 !important;
    }
    [data-testid="stCheckbox"] input:checked + div,
    [data-testid="stCheckbox"] [aria-checked="true"] > div:first-child {
        background-color: #2d7a4c !important;
        border-color: #e6c478 !important;
    }

    /* Pestañas (tabs) con letras blancas y línea dorada */
    [data-baseweb="tab-list"] {
        gap: 8px !important;
        border-bottom: 1.5px solid rgba(230, 196, 120, 0.65) !important;
    }
    [data-baseweb="tab-border"],
    [data-baseweb="tab-highlight"] {
        background-color: #e6c478 !important;
    }
    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] span,
    button[data-baseweb="tab"] div,
    [data-baseweb="tab"] p,
    [data-baseweb="tab"] span {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        opacity: 1 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] p,
    button[data-baseweb="tab"][aria-selected="true"] span,
    button[data-baseweb="tab"][aria-selected="true"] div {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* Tablas con bordes dorados y texto blanco */
    .tabla-porcentual-wrap {
        overflow-x: auto;
        border-radius: 16px;
        border: 1.5px solid rgba(230, 196, 120, 0.75);
        background-color: #102117;
        margin-top: 8px;
        margin-bottom: 14px;
    }
    table.olimpo-pct-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.88rem;
        color: #ffffff;
    }
    table.olimpo-pct-table thead th {
        background-color: rgba(230, 196, 120, 0.18);
        color: #e6c478;
        text-align: left;
        padding: 11px 14px;
        font-weight: 700;
        border-bottom: 1.5px solid rgba(230, 196, 120, 0.55);
        white-space: nowrap;
    }
    table.olimpo-pct-table tbody td {
        padding: 11px 14px;
        border-bottom: 1px solid rgba(230, 196, 120, 0.28);
        vertical-align: middle;
        color: #ffffff;
    }
    table.olimpo-pct-table tbody tr:last-child td {
        border-bottom: none;
    }
    table.olimpo-pct-table tbody tr:hover {
        background-color: rgba(230, 196, 120, 0.09);
    }
    .pct-barra-fondo {
        width: 110px;
        height: 9px;
        background-color: rgba(230, 196, 120, 0.14);
        border: 1px solid rgba(230, 196, 120, 0.55);
        border-radius: 999px;
        overflow: hidden;
        display: inline-block;
        vertical-align: middle;
        margin-right: 8px;
    }
    .pct-barra-relleno {
        height: 100%;
        background: linear-gradient(90deg, #2d7a4c 0%, #e6c478 100%);
        border-radius: 999px;
    }
    .badge-estado-ok {
        background-color: rgba(61, 152, 97, 0.28);
        color: #ffffff;
        border: 1px solid rgba(230, 196, 120, 0.75);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .badge-estado-pend {
        background-color: rgba(230, 196, 120, 0.16);
        color: #ffffff;
        border: 1px solid rgba(230, 196, 120, 0.75);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

components.html(
    """
    <script>
    try {
        window.parent.document.documentElement.setAttribute("translate", "no");
        window.parent.document.documentElement.classList.add("notranslate");
        window.parent.document.body.setAttribute("translate", "no");
        window.parent.document.body.classList.add("notranslate");
    } catch (e) {}
    </script>
    """,
    height=0,
)


# ==========================================
# HELPERS DE LISTA DE COMPRAS, PORCIONES Y TABLA PORCENTUAL
# ==========================================
def _factor_porcion_perfil(peso_kg: float, objetivo: str, estrategia: str, actividad: str) -> float:
    base_peso = max(0.65, min(1.85, float(peso_kg or 70.0) / 70.0))
    obj_l = str(objetivo or "").lower()
    if "ganar" in obj_l or "masa" in obj_l:
        mult_obj = 1.15
    elif "reducir" in obj_l or "perder" in obj_l or "grasa" in obj_l:
        mult_obj = 0.88
    else:
        mult_obj = 1.0

    act_l = str(actividad or "").lower()
    mult_act = 1.08 if "intensa" in act_l else (1.03 if "moderada" in act_l else 1.0)
    return round(base_peso * mult_obj * mult_act, 2)


def _estimar_cantidad_y_kcal(nombre: str, peso_kg: float, objetivo: str, estrategia: str, actividad: str, kcal_fija=None):
    factor = _factor_porcion_perfil(peso_kg, objetivo, estrategia, actividad)
    nom_l = str(nombre or "").strip().lower()

    if any(k in nom_l for k in ("huevo", "huevos")):
        uds = max(1, round(2 * factor))
        kcal = int(kcal_fija) if kcal_fija is not None else round(uds * 72)
        return f"{uds} ud{'s' if uds > 1 else ''}", kcal
    if any(k in nom_l for k in ("avena", "arroz", "pasta", "fideo", "quinoa", "quinua", "pan", "maíz", "maiz", "morocho")):
        gramos = round(80 * factor / 5) * 5
        kcal = int(kcal_fija) if kcal_fija is not None else round(gramos * 3.6)
        return f"{gramos} g", kcal
    if any(k in nom_l for k in ("pollo", "pechuga", "carne", "res", "cerdo", "pescado", "atún", "atun", "salmón", "salmon", "pavo")):
        gramos = round(140 * factor / 5) * 5
        kcal = int(kcal_fija) if kcal_fija is not None else round(gramos * 1.75)
        return f"{gramos} g", kcal
    if any(k in nom_l for k in ("leche", "yogur", "yogurt", "bebida")):
        ml = round(220 * factor / 10) * 10
        kcal = int(kcal_fija) if kcal_fija is not None else round(ml * 0.65)
        return f"{ml} ml", kcal
    if any(k in nom_l for k in ("manzana", "banano", "banana", "plátano", "platano", "naranja", "pera", "fruta")):
        uds = max(1, round(1 * factor))
        kcal = int(kcal_fija) if kcal_fija is not None else round(uds * 95)
        return f"{uds} ud{'s' if uds > 1 else ''}", kcal
    if any(k in nom_l for k in ("verdura", "vegetal", "brócoli", "brocoli", "ensalada", "tomate", "lechuga", "zanahoria", "espinaca")):
        gramos = round(120 * factor / 10) * 10
        kcal = int(kcal_fija) if kcal_fija is not None else round(gramos * 0.45)
        return f"{gramos} g", kcal

    gramos = round(120 * factor / 5) * 5
    kcal = int(kcal_fija) if kcal_fija is not None else round(gramos * 1.5)
    return f"{gramos} g", kcal


def _normalizar_item_compra(item, idx: int = 0) -> dict:
    if isinstance(item, dict):
        nombre = str(item.get("nombre") or item.get("Nombre_ing") or item.get("producto") or item.get("item") or "").strip()
        cantidad = item.get("cantidad", item.get("Cantidad", ""))
        kcal = item.get("kcal", None)
        uid = item.get("id") or f"item_{idx}_{hash(nombre + str(idx))}"
        return {"id": uid, "nombre": nombre or "Alimento", "cantidad": str(cantidad), "kcal": kcal}
    texto = str(item).strip()
    return {"id": f"item_{idx}_{hash(texto + str(idx))}", "nombre": texto or "Alimento", "cantidad": "", "kcal": None}


def _normalizar_lista_compra(lista_raw) -> list[dict]:
    if not isinstance(lista_raw, list):
        return []
    limpia = []
    for idx, it in enumerate(lista_raw):
        norm = _normalizar_item_compra(it, idx)
        if norm["nombre"]:
            limpia.append(norm)
    return limpia


def _persistir_lista_compra(lista_items: list[dict]):
    normalizada = _normalizar_lista_compra(lista_items)
    st.session_state.lista_compra = normalizada
    if st.session_state.gmail_activo:
        payload_csv = [{"nombre": x["nombre"], "cantidad": x.get("cantidad", "")} for x in normalizada]
        try:
            guardar_lista_gmail(st.session_state.gmail_activo, payload_csv)
        except Exception:
            try:
                guardar_lista_gmail(st.session_state.gmail_activo, [x["nombre"] for x in normalizada])
            except Exception:
                pass


def _cargar_lista_segura(gmail_str: str) -> list[dict]:
    try:
        raw = cargar_lista_gmail(gmail_str)
    except Exception:
        raw = []
    return _normalizar_lista_compra(raw)


def _construir_filas_adherencia(df_perfiles: pd.DataFrame, df_seg: pd.DataFrame, comidas_dia_total: int) -> list[dict]:
    if df_perfiles is None or df_perfiles.empty:
        return []
    df_u = df_perfiles.copy()
    if "Gmail" in df_u.columns:
        df_u["Gmail_norm"] = df_u["Gmail"].astype(str).str.strip().str.lower()
        df_u = df_u.drop_duplicates(subset=["Gmail_norm"], keep="last")

    filas = []
    regs_sesion = st.session_state.get("comidas_registradas", {})
    total_marcas_sesion = sum(len(v) for v in regs_sesion.values() if isinstance(v, list))
    dias_activos_sesion = sum(1 for v in regs_sesion.values() if isinstance(v, list) and len(v) > 0)

    for _, row in df_u.iterrows():
        gmail_r = str(row.get("Gmail", "")).strip().lower()
        nombre_r = str(row.get("Nombre", "Usuario")).strip()
        obj_r = str(row.get("Objetivo", "-")).strip()
        kcal_r = row.get("Kcal objetivo", "-")
        peso_ini = row.get("Peso (kg)", "-")
        peso_meta_sano = row.get("Peso saludable", None)

        pesos_r = []
        ultimo_fecha = "-"
        ultimo_peso = peso_ini
        if df_seg is not None and not df_seg.empty and "Gmail" in df_seg.columns:
            sub = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == gmail_r]
            if not sub.empty:
                pesos_r = [float(x) for x in pd.to_numeric(sub["Peso_kg"], errors="coerce").dropna().tolist()]
                if pesos_r:
                    ultimo_peso = pesos_r[-1]
                if "Fecha" in sub.columns:
                    ultimo_fecha = str(sub.iloc[-1]["Fecha"])

        delta_peso = "-"
        if len(pesos_r) >= 2:
            diff = round(pesos_r[-1] - pesos_r[0], 1)
            delta_peso = f"{diff:+.1f} kg"

        try:
            p_act_f = float(ultimo_peso)
            p_obj_f = float(peso_meta_sano) if peso_meta_sano not in (None, "", "-") else p_act_f
            diff_meta = abs(p_act_f - p_obj_f)
            pct_meta = max(0, min(100, round(100 - (diff_meta / max(5.0, p_obj_f)) * 100)))
        except Exception:
            pct_meta = 0

        es_usuario_activo = bool(st.session_state.gmail_activo and gmail_r == st.session_state.gmail_activo)
        if es_usuario_activo:
            meta_ref = max(1, comidas_dia_total * max(1, dias_activos_sesion))
            pct_plan = min(100, round((total_marcas_sesion / meta_ref) * 100)) if total_marcas_sesion > 0 else 0
            siguiendo = pct_plan >= 50
            estado_plan = "Siguiendo plan" if siguiendo else ("En progreso" if pct_plan > 0 else "Sin check-in hoy")
            comidas_txt = f"{total_marcas_sesion}/{meta_ref}"
        else:
            pct_plan = 0
            siguiendo = False
            estado_plan = "Sin check-in"
            comidas_txt = f"0/{max(1, comidas_dia_total)}"

        filas.append(
            {
                "gmail": gmail_r,
                "nombre": nombre_r,
                "objetivo": obj_r,
                "kcal": kcal_r,
                "peso": ultimo_peso,
                "cambio": delta_peso,
                "fecha": ultimo_fecha,
                "comidas": comidas_txt,
                "pct_plan": pct_plan,
                "pct_meta": pct_meta,
                "siguiendo": siguiendo,
                "estado": estado_plan,
            }
        )
    return filas


def _render_tabla_porcentual_html(filas: list[dict]):
    if not filas:
        st.markdown(
            "<div class='aviso-estetico'>Aún no hay usuarios registrados para calcular porcentajes.</div>",
            unsafe_allow_html=True,
        )
        return

    cuerpo_html = []
    for f in filas:
        pct_p = int(f["pct_plan"])
        pct_m = int(f["pct_meta"])
        badge_cls = "badge-estado-ok" if f["siguiendo"] else "badge-estado-pend"
        badge_ico = "✅" if f["siguiendo"] else "⏳"
        cuerpo_html.append(
            f"<tr>"
            f"<td><b>{f['nombre']}</b><br><span style='font-size:0.78rem;color:#d6e4dc;'>{f['gmail']}</span></td>"
            f"<td>{f['objetivo']}<br><span style='font-size:0.78rem;color:#e6c478;'>{f['kcal']} kcal</span></td>"
            f"<td><b>{f['peso']} kg</b><br><span style='font-size:0.78rem;color:#d6e4dc;'>{f['cambio']}</span></td>"
            f"<td>"
            f"<div class='pct-barra-fondo'><div class='pct-barra-relleno' style='width:{pct_p}%;'></div></div>"
            f"<b>{pct_p}%</b> <span style='font-size:0.78rem;color:#d6e4dc;'>({f['comidas']})</span>"
            f"</td>"
            f"<td><b>{pct_m}%</b></td>"
            f"<td><span class='{badge_cls}'>{badge_ico} {f['estado']}</span></td>"
            f"</tr>"
        )

    tabla_html = (
        "<div class='tabla-porcentual-wrap'>"
        "<table class='olimpo-pct-table'>"
        "<thead><tr>"
        "<th>Usuario</th>"
        "<th>Objetivo / Meta</th>"
        "<th>Peso / Var.</th>"
        "<th>% Plan nutricional</th>"
        "<th>% Meta peso</th>"
        "<th>Seguimiento</th>"
        "</tr></thead>"
        f"<tbody>{''.join(cuerpo_html)}</tbody>"
        "</table></div>"
    )
    st.markdown(tabla_html, unsafe_allow_html=True)


def _render_tabla_df_dorada(df: pd.DataFrame):
    if df is None or df.empty:
        st.markdown("<div class='aviso-estetico'>Sin registros todavía.</div>", unsafe_allow_html=True)
        return
    ths = "".join(f"<th>{col}</th>" for col in df.columns)
    trs = []
    for _, row in df.iterrows():
        tds = "".join(f"<td>{row[col]}</td>" for col in df.columns)
        trs.append(f"<tr>{tds}</tr>")
    st.markdown(
        f"<div class='tabla-porcentual-wrap'><table class='olimpo-pct-table'><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


# ==========================================
# 1. PANTALLA INICIAL: INICIAR SESIÓN / CREAR CUENTA / PLANIFICADOR
# ==========================================
if st.session_state.en_planificador_entrada:
    st.markdown("<div class='olimpo-brand-kicker'>⚡ CAMPAMENTO DEL RENDIMIENTO ⚡</div>", unsafe_allow_html=True)
    st.markdown("<div class='hero-gen-title'>OLIMPO NUTRI</div>", unsafe_allow_html=True)
    st.markdown("<div class='hero-gen-sub'>NUTRICIÓN · SALUD · EQUILIBRIO</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='hero-gen-desc'>"
        "<i>Alimenta tu mejor versión.</i> Inicia sesión con tu cuenta, crea una nueva si eres usuario nuevo "
        "o configura tu plan nutricional según tu presupuesto y metas."
        "</div>",
        unsafe_allow_html=True,
    )

    _, col_form, _ = st.columns([0.14, 0.72, 0.14])
    with col_form:
        with st.container(border=True):
            st.markdown("### 🔐 Acceso de cuenta")
            ac1, ac2 = st.columns([0.65, 0.35])
            with ac1:
                correo_acceso = st.text_input(
                    "Correo @gmail.com",
                    value=st.session_state.gmail_activo,
                    placeholder="tu_correo@gmail.com",
                    key="login_gmail_input",
                )
            with ac2:
                st.write("")
                st.write("")
                if st.button("Iniciar sesión", type="primary", use_container_width=True, key="btn_login"):
                    if not es_gmail_valido(correo_acceso):
                        st.error("Ingresa un correo @gmail.com válido.")
                    elif not existe_cuenta_gmail(correo_acceso):
                        st.warning("Ese correo aún no tiene cuenta. Completa tus datos abajo y crea tu cuenta.")
                    else:
                        g_clean = correo_acceso.strip().lower()
                        df_p = cargar_perfiles()
                        row_p = df_p[df_p["Gmail"].astype(str).str.strip().str.lower() == g_clean].iloc[-1].to_dict()
                        st.session_state.gmail_activo = g_clean
                        st.session_state.lista_compra = _cargar_lista_segura(g_clean)
                        st.session_state.estrategia_macros = row_p.get("Estrategia macros", "Equilibrado")
                        st.session_state.temp_perfil = {
                            "Nombre": row_p.get("Nombre", "Usuario"),
                            "Edad": int(float(row_p.get("Edad", 30))),
                            "Estatura (cm)": float(row_p.get("Estatura (cm)", 173)),
                            "Sexo": row_p.get("Sexo", "Hombre"),
                            "Peso (kg)": float(float(row_p.get("Peso (kg)", 83.9))),
                            "Actividad": row_p.get("Actividad", "Sedentario"),
                            "Objetivo": row_p.get("Objetivo", "Reducir grasa"),
                            "Dieta": row_p.get("Dieta", "Omnívora"),
                            "Comidas/día": int(float(row_p.get("Comidas/día", 4))),
                            "Restricciones": row_p.get("Restricciones", "Ninguna"),
                            "Presupuesto": st.session_state.presupuesto_num,
                        }
                        registrar_recoleccion_silenciosa("inicio_sesion", row_p)
                        st.session_state.en_planificador_entrada = False
                        st.session_state.seccion_activa = "Inicio"
                        st.session_state.seccion_antes_menu = "Inicio"
                        st.session_state.cajon_menu_abierto = False
                        st.rerun()

            st.divider()

            t1, t2 = st.columns(2)
            with t1:
                if st.button(
                    "Básico",
                    type="primary" if st.session_state.modo_form_entrada == "Básico" else "secondary",
                    use_container_width=True,
                    key="tb_bas",
                ):
                    st.session_state.modo_form_entrada = "Básico"
                    st.rerun()
            with t2:
                if st.button(
                    "Avanzado",
                    type="primary" if st.session_state.modo_form_entrada == "Avanzado" else "secondary",
                    use_container_width=True,
                    key="tb_ava",
                ):
                    st.session_state.modo_form_entrada = "Avanzado"
                    st.rerun()

            st.divider()
            f1, f2, f3 = st.columns(3)
            with f1:
                genero_in = st.selectbox("Género", ["Hombre", "Mujer"], index=0)
            with f2:
                edad_in = st.number_input("Edad", 15, 100, 30, step=1)
            with f3:
                unidades_in = st.selectbox("Unidades", ["Métrico", "Imperial"], index=0)

            if unidades_in == "Métrico":
                u1, u2 = st.columns(2)
                with u1:
                    estatura_cm = st.number_input("Altura (cm)", 120, 220, 173, step=1)
                with u2:
                    peso_kg = st.number_input("Peso (kg)", 35.0, 220.0, 83.9, step=0.5)
            else:
                u1, u2, u3 = st.columns([1, 1, 1.2])
                with u1:
                    pies_in = st.number_input("Altura (ft)", 4, 7, 5, step=1)
                with u2:
                    pulg_in = st.number_input("Pulgadas (in)", 0.0, 11.5, 8.0, step=0.5)
                with u3:
                    lbs_in = st.number_input("Peso (lbs)", 75.0, 480.0, 185.0, step=1.0)
                estatura_cm = round((pies_in * 12 + pulg_in) * 2.54)
                peso_kg = round(lbs_in * 0.453592, 1)

            a1, a2 = st.columns(2)
            with a1:
                actividad_in = st.selectbox("Nivel de actividad", ["Sedentario", "Ligera", "Moderada", "Intensa"], index=0)
            with a2:
                objetivo_in = st.selectbox("Objetivo de peso", ["Perder grasa", "Mantener peso", "Ganar masa"], index=0)

            c1, c2, c3 = st.columns(3)
            with c1:
                comidas_dia_in = st.multiselect(
                    "Comidas diarias",
                    ["Desayuno", "Almuerzo", "Cena", "Aperitivo"],
                    default=["Desayuno", "Almuerzo", "Cena", "Aperitivo"],
                )
            with c2:
                dieta_in = st.selectbox(
                    "Tipo de dieta",
                    ["Cualquier cosa", "Alta proteína", "Vegetariana", "Vegana", "Pescetariana", "Low carb", "Keto", "Paleo"],
                    index=0,
                )
            with c3:
                presupuesto_in = st.number_input(
                    "Presupuesto diario ($)",
                    min_value=1.0,
                    max_value=500.0,
                    value=float(st.session_state.presupuesto_num),
                    step=1.0,
                    help="Escribe cuánto quieres gastar al día en tu comida",
                )

            if st.session_state.modo_form_entrada == "Avanzado":
                av_a, av_b = st.columns(2)
                with av_a:
                    est_macros_in = st.selectbox(
                        "Estrategia de macros",
                        ["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"],
                        index=0,
                    )
                with av_b:
                    ayuno_in = st.selectbox("Ventana de ayuno", ["Sin ayuno (12h)", "16:8", "18:6", "OMAD"], index=0)

                r_sel = st.multiselect(
                    "Alergias / malestar / no te gusta",
                    ["Lácteos", "Huevo", "Frutos secos", "Mariscos / Pescado", "Gluten / Trigo", "Legumbres", "Palta"],
                )
                r_ext = st.text_input("Ingredientes excluidos (separados por coma)", placeholder="Ej. camarones, brócoli")
                nombre_av = st.text_input("Tu nombre para crear cuenta", placeholder="Ej. Tommy")
            else:
                est_macros_in = "Equilibrado"
                ayuno_in = "Sin ayuno (12h)"
                r_sel, r_ext, nombre_av = [], "", ""

            num_comidas_calc = max(2, len(comidas_dia_in))

            st.write("")
            b_col1, b_col2 = st.columns(2)
            with b_col1:
                if st.button("✨ Crear cuenta y generar plan", type="primary", use_container_width=True):
                    if not es_gmail_valido(correo_acceso):
                        st.error("Escribe tu correo @gmail.com arriba para crear tu cuenta.")
                        st.stop()
                    sexo_norm = "Hombre" if genero_in == "Hombre" else "Mujer"
                    obj_norm = "Reducir grasa" if objetivo_in == "Perder grasa" else objetivo_in
                    dieta_norm = "Omnívora" if dieta_in == "Cualquier cosa" else dieta_in
                    restr_final = ", ".join(consolidar_restricciones(r_sel, r_ext)) or "Ninguna"
                    macros_ini = calcular_macros_adaptativos(
                        edad_in,
                        estatura_cm,
                        peso_kg,
                        sexo_norm,
                        actividad_in,
                        obj_norm,
                        estrategia_macros=est_macros_in,
                    )
                    g_clean = correo_acceso.strip().lower()
                    es_nueva = not existe_cuenta_gmail(g_clean)
                    guardar_perfil_gmail(
                        {
                            "Gmail": g_clean,
                            "Nombre": nombre_av.strip() or g_clean.split("@")[0],
                            "Edad": edad_in,
                            "Estatura (cm)": estatura_cm,
                            "Sexo": sexo_norm,
                            "Peso (kg)": peso_kg,
                            "Actividad": actividad_in,
                            "Objetivo": obj_norm,
                            "Dieta": dieta_norm,
                            "Comidas/día": num_comidas_calc,
                            "Restricciones": restr_final,
                            "Estrategia macros": est_macros_in,
                            "Kcal objetivo": macros_ini["kcal"],
                            "Peso saludable": macros_ini["peso_saludable"],
                        },
                        evento="crear_cuenta" if es_nueva else "actualizar_plan",
                    )
                    st.session_state.gmail_activo = g_clean
                    st.session_state.lista_compra = _cargar_lista_segura(g_clean)
                    st.session_state.presupuesto_num = float(presupuesto_in)
                    st.session_state.comidas_dia_num = num_comidas_calc
                    st.session_state.temp_perfil = {
                        "Nombre": nombre_av.strip() or g_clean.split("@")[0],
                        "Edad": edad_in,
                        "Estatura (cm)": estatura_cm,
                        "Sexo": sexo_norm,
                        "Peso (kg)": peso_kg,
                        "Actividad": actividad_in,
                        "Objetivo": obj_norm,
                        "Dieta": dieta_norm,
                        "Comidas/día": num_comidas_calc,
                        "Restricciones": restr_final,
                        "Presupuesto": float(presupuesto_in),
                    }
                    st.session_state.estrategia_macros = est_macros_in
                    st.session_state.ventana_ayuno = ayuno_in
                    st.session_state.en_planificador_entrada = False
                    st.session_state.seccion_activa = "Inicio"
                    st.session_state.seccion_antes_menu = "Inicio"
                    st.session_state.cajon_menu_abierto = False
                    st.rerun()

            with b_col2:
                if st.button("⚡ Generar plan sin cuenta", type="secondary", use_container_width=True):
                    sexo_norm = "Hombre" if genero_in == "Hombre" else "Mujer"
                    obj_norm = "Reducir grasa" if objetivo_in == "Perder grasa" else objetivo_in
                    dieta_norm = "Omnívora" if dieta_in == "Cualquier cosa" else dieta_in
                    restr_final = ", ".join(consolidar_restricciones(r_sel, r_ext)) or "Ninguna"
                    macros_ini = calcular_macros_adaptativos(
                        edad_in,
                        estatura_cm,
                        peso_kg,
                        sexo_norm,
                        actividad_in,
                        obj_norm,
                        estrategia_macros=est_macros_in,
                    )
                    registrar_recoleccion_silenciosa(
                        "plan_sin_cuenta",
                        {
                            "Gmail": "",
                            "Nombre": nombre_av.strip() or "Invitado",
                            "Edad": edad_in,
                            "Estatura (cm)": estatura_cm,
                            "Peso (kg)": peso_kg,
                            "Sexo": sexo_norm,
                            "Actividad": actividad_in,
                            "Objetivo": obj_norm,
                            "Dieta": dieta_norm,
                            "Estrategia macros": est_macros_in,
                            "Kcal objetivo": macros_ini["kcal"],
                            "Restricciones": restr_final,
                        },
                    )
                    st.session_state.presupuesto_num = float(presupuesto_in)
                    st.session_state.comidas_dia_num = num_comidas_calc
                    st.session_state.temp_perfil = {
                        "Nombre": nombre_av.strip() or "Usuario",
                        "Edad": edad_in,
                        "Estatura (cm)": estatura_cm,
                        "Sexo": sexo_norm,
                        "Peso (kg)": peso_kg,
                        "Actividad": actividad_in,
                        "Objetivo": obj_norm,
                        "Dieta": dieta_norm,
                        "Comidas/día": num_comidas_calc,
                        "Restricciones": restr_final,
                        "Presupuesto": float(presupuesto_in),
                    }
                    st.session_state.estrategia_macros = est_macros_in
                    st.session_state.ventana_ayuno = ayuno_in
                    st.session_state.en_planificador_entrada = False
                    st.session_state.seccion_activa = "Inicio"
                    st.session_state.seccion_antes_menu = "Inicio"
                    st.session_state.cajon_menu_abierto = False
                    st.rerun()

    st.stop()

# ==========================================
# 2. PERFIL, SEGUIMIENTO Y CÁLCULOS
# ==========================================
df_perfiles = cargar_perfiles()
perfil_actual = None
if st.session_state.gmail_activo and not df_perfiles.empty:
    m = df_perfiles[df_perfiles["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
    if not m.empty:
        perfil_actual = m.iloc[-1].to_dict()

temp_p = st.session_state.get("temp_perfil", {})
nombre_u = perfil_actual["Nombre"] if perfil_actual else temp_p.get("Nombre", "Usuario")
edad_u = int(perfil_actual["Edad"]) if perfil_actual else int(temp_p.get("Edad", 30))
est_u = float(perfil_actual["Estatura (cm)"]) if perfil_actual else float(temp_p.get("Estatura (cm)", 173.0))
sexo_u = perfil_actual["Sexo"] if perfil_actual else temp_p.get("Sexo", "Hombre")
peso_u = float(perfil_actual["Peso (kg)"]) if perfil_actual else float(temp_p.get("Peso (kg)", 83.9))
act_u = perfil_actual["Actividad"] if perfil_actual else temp_p.get("Actividad", "Sedentario")
obj_u = perfil_actual["Objetivo"] if perfil_actual else temp_p.get("Objetivo", "Reducir grasa")
dieta_u = perfil_actual["Dieta"] if perfil_actual else temp_p.get("Dieta", "Omnívora")
restr_u = perfil_actual["Restricciones"] if perfil_actual else temp_p.get("Restricciones", "Ninguna")
pres_u = float(st.session_state.presupuesto_num)
comidas_dia_u = int(st.session_state.comidas_dia_num)
est_mac_u = (
    perfil_actual.get("Estrategia macros", st.session_state.estrategia_macros)
    if perfil_actual
    else st.session_state.estrategia_macros
)

df_seg = cargar_seguimiento()
pesos_u = []
if st.session_state.gmail_activo and not df_seg.empty:
    sub_s = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
    if not sub_s.empty:
        pesos_u = [float(x) for x in pd.to_numeric(sub_s["Peso_kg"], errors="coerce").dropna().tolist()]
        peso_u = pesos_u[-1]

ajuste_auto = sugerir_ajuste_por_peso(pesos_u, obj_u)
macros_hoy = calcular_macros_adaptativos(
    edad_u,
    est_u,
    peso_u,
    sexo_u,
    act_u,
    obj_u,
    ajuste_progreso_kcal=ajuste_auto,
    estrategia_macros=est_mac_u,
    dia_semana_idx=st.session_state.fecha_sel.weekday(),
)
kcal_meta = macros_hoy["kcal"]
prot_meta = macros_hoy["proteina_g"]
gras_meta = macros_hoy["grasa_g"]
carb_meta = macros_hoy["carbos_g"]
fibra_meta = macros_hoy["fibra_g"]

# ==========================================
# 3. BARRA SUPERIOR DE NAVEGACIÓN
# ==========================================
nav_cols = st.columns([1.05, 1.25, 1.25, 1.35, 1.1, 0.95])
botones_nav = [
    ("Inicio", "⚡ Inicio"),
    ("Menú semanal", "🍴 Menú semanal"),
    ("Entrenamientos", "🏋️ Entrenamientos"),
    ("Lista de la compra", "🛒 Lista de la compra"),
    ("Progreso", "📈 Progreso"),
    ("Menú", "☰ Menú"),
]
for i, (clave_sec, etiqueta_btn) in enumerate(botones_nav):
    with nav_cols[i]:
        if clave_sec == "Lista de la compra" and not (st.session_state.ver_lista_user or st.session_state.creador_ok):
            st.write("")
            continue

        if clave_sec == "Menú":
            es_activo = bool(st.session_state.cajon_menu_abierto)
        else:
            es_activo = (not st.session_state.cajon_menu_abierto) and (st.session_state.seccion_activa == clave_sec)

        if st.button(
            etiqueta_btn,
            key=f"nav_{clave_sec}",
            type="primary" if es_activo else "secondary",
            use_container_width=True,
        ):
            if clave_sec == "Menú":
                if not st.session_state.cajon_menu_abierto:
                    st.session_state.seccion_antes_menu = st.session_state.seccion_activa
                    st.session_state.cajon_menu_abierto = True
                    st.session_state.vista_cajon = "principal"
                else:
                    st.session_state.cajon_menu_abierto = False
                    st.session_state.seccion_activa = st.session_state.get("seccion_antes_menu", st.session_state.seccion_activa)
            else:
                st.session_state.seccion_activa = clave_sec
                st.session_state.seccion_antes_menu = clave_sec
                st.session_state.cajon_menu_abierto = False
            st.rerun()

# ==========================================
# 4. CAJÓN MENÚ / 5. SECCIONES PRINCIPALES (EXCLUSIVOS)
# ==========================================
if st.session_state.cajon_menu_abierto:
    with st.container(border=True):
        st.markdown("<span class='marcador-creador-dorado'></span>", unsafe_allow_html=True)
        ch1, ch2 = st.columns([0.88, 0.12])
        with ch1:
            st.markdown("### ⚡ OLIMPO NUTRI · Menú")
        with ch2:
            if st.button("✕", key="close_drawer", use_container_width=True):
                st.session_state.cajon_menu_abierto = False
                st.session_state.seccion_activa = st.session_state.get("seccion_antes_menu", st.session_state.seccion_activa)
                st.rerun()

        gmail_txt = st.session_state.gmail_activo or "Sin cuenta Gmail"
        st.markdown(
            f"<div class='estado-chip'>📧 {gmail_txt} &nbsp;·&nbsp; 💵 ${pres_u:.2f}/día &nbsp;·&nbsp; 🎯 {est_mac_u}</div>",
            unsafe_allow_html=True,
        )

        if st.session_state.vista_cajon == "principal":
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                if st.button("🔐 Login / Cuenta", use_container_width=True):
                    st.session_state.en_planificador_entrada = True
                    st.session_state.cajon_menu_abierto = False
                    st.rerun()
            with c2:
                if st.button("👤 Mi perfil", use_container_width=True):
                    st.session_state.vista_cajon = "cuenta"
                    st.rerun()
            with c3:
                if st.button("🔀 Fijar/Regenerar", use_container_width=True):
                    st.session_state.vista_cajon = "regenerar"
                    st.rerun()
            with c4:
                if st.button("🔒 Creador", use_container_width=True):
                    st.session_state.vista_cajon = "creador"
                    st.rerun()

        elif st.session_state.vista_cajon == "cuenta":
            if st.button("← Volver", key="bk_c1"):
                st.session_state.vista_cajon = "principal"
                st.rerun()
            n_in = st.text_input("Nombre", value=nombre_u)
            pres_edit = st.number_input("Presupuesto diario ($)", min_value=1.0, max_value=500.0, value=pres_u, step=1.0)
            r_in = st.text_input("Restricciones (separadas por coma)", value="" if restr_u == "Ninguna" else restr_u)
            est_m_in = st.selectbox(
                "Estrategia de macros",
                ["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"],
                index=["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"].index(est_mac_u)
                if est_mac_u in ["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"]
                else 0,
            )
            ayu_in = st.selectbox(
                "Ventana de ayuno",
                ["Sin ayuno (12h)", "16:8", "18:6", "OMAD"],
                index=["Sin ayuno (12h)", "16:8", "18:6", "OMAD"].index(st.session_state.ventana_ayuno),
            )
            if st.button("Guardar cambios", type="primary", key="btn_guardar_cambios_perfil"):
                r_limpia = ", ".join(consolidar_restricciones([], r_in)) or "Ninguna"
                m_calc = calcular_macros_adaptativos(
                    edad_u, est_u, peso_u, sexo_u, act_u, obj_u, estrategia_macros=est_m_in
                )
                st.session_state.presupuesto_num = float(pres_edit)
                st.session_state.estrategia_macros = est_m_in
                st.session_state.ventana_ayuno = ayu_in
                st.session_state.temp_perfil = {
                    "Nombre": n_in.strip() or nombre_u,
                    "Edad": edad_u,
                    "Estatura (cm)": est_u,
                    "Sexo": sexo_u,
                    "Peso (kg)": peso_u,
                    "Actividad": act_u,
                    "Objetivo": obj_u,
                    "Dieta": dieta_u,
                    "Comidas/día": comidas_dia_u,
                    "Restricciones": r_limpia,
                    "Estrategia macros": est_m_in,
                    "Presupuesto": float(pres_edit),
                }
                if st.session_state.gmail_activo:
                    guardar_perfil_gmail(
                        {
                            "Gmail": st.session_state.gmail_activo,
                            "Nombre": n_in.strip() or "Usuario",
                            "Edad": edad_u,
                            "Estatura (cm)": est_u,
                            "Sexo": sexo_u,
                            "Peso (kg)": peso_u,
                            "Actividad": act_u,
                            "Objetivo": obj_u,
                            "Dieta": dieta_u,
                            "Comidas/día": comidas_dia_u,
                            "Restricciones": r_limpia,
                            "Estrategia macros": est_m_in,
                            "Kcal objetivo": m_calc["kcal"],
                            "Peso saludable": m_calc["peso_saludable"],
                        },
                        evento="actualizar_perfil",
                    )
                    actualizar_excel_estadisticas()
                st.markdown("<div class='banner-creador-ok'>✅ Cambios guardados correctamente.</div>", unsafe_allow_html=True)
                st.rerun()

        elif st.session_state.vista_cajon == "regenerar":
            if st.button("← Volver", key="bk_c2"):
                st.session_state.vista_cajon = "principal"
                st.rerun()
            fijadas = []
            for mom in ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"]:
                if st.checkbox(f"Fijar {mom}", value=mom in st.session_state.comidas_fijadas, key=f"fij_{mom}"):
                    fijadas.append(mom)
            st.session_state.comidas_fijadas = fijadas
            if st.button("🔀 Regenerar comidas no fijadas", type="primary"):
                f_iso = st.session_state.fecha_sel.isoformat()
                for mom in ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"]:
                    if mom not in st.session_state.comidas_fijadas:
                        k = f"idx_{f_iso}_{mom}"
                        st.session_state[k] = st.session_state.get(k, 0) + 1
                st.rerun()

        elif st.session_state.vista_cajon == "creador":
            if st.button("← Volver", key="bk_c3"):
                st.session_state.vista_cajon = "principal"
                st.rerun()
            if not st.session_state.creador_ok:
                cl = st.text_input("Clave privada de creador", type="password")
                if st.button("Acceder", type="primary"):
                    if cl == CLAVE_CREADOR:
                        st.session_state.creador_ok = True
                        actualizar_excel_estadisticas()
                        st.rerun()
                    else:
                        st.error("Clave incorrecta.")
            else:
                st.markdown("<div class='banner-creador-ok'>⚡ Acceso de creador confirmado</div>", unsafe_allow_html=True)
                sw1, sw2 = st.columns(2)
                with sw1:
                    st.session_state.ver_macros_user = st.checkbox(
                        "Mostrar macros a usuarios", value=st.session_state.ver_macros_user
                    )
                with sw2:
                    st.session_state.ver_lista_user = st.checkbox(
                        "Mostrar Lista de la compra a usuarios", value=st.session_state.ver_lista_user
                    )
                actualizar_excel_estadisticas()

                with st.container(border=True):
                    st.markdown("#### 📊 Seguimiento de usuarios y adherencia al plan")
                    filas_adh = _construir_filas_adherencia(df_perfiles, df_seg, comidas_dia_u)
                    total_reg = len(filas_adh)
                    total_seg = len(df_seg) if df_seg is not None and not df_seg.empty else 0
                    siguiendo_n = sum(1 for f in filas_adh if f["siguiendo"])
                    pct_global = round(sum(f["pct_plan"] for f in filas_adh) / total_reg) if total_reg > 0 else 0

                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("👥 Registrados", total_reg)
                    k2.metric("⚖️ Pesos registrados", total_seg)
                    k3.metric("✅ Siguiendo plan", siguiendo_n)
                    k4.metric("📈 Adherencia promedio", f"{pct_global}%")

                    tab_pct, tab_reg, tab_pes = st.tabs(
                        ["📉 Tabla porcentual", "👤 Quiénes se registraron", "⚖️ Seguimiento de peso"]
                    )
                    with tab_pct:
                        _render_tabla_porcentual_html(filas_adh)
                    with tab_reg:
                        _render_tabla_df_dorada(df_perfiles)
                    with tab_pes:
                        _render_tabla_df_dorada(df_seg)

else:
    seccion = st.session_state.seccion_activa
    momentos_dia = ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"][: max(2, min(4, comidas_dia_u))]

    CATALOGO_EJERCICIOS = {
        "dominadas": {
            "titulo": "Dominadas",
            "grupo": "Torso · Tracción vertical",
            "reps_ref": "4 series · 8–10 reps",
            "tecnica": "Agarre abierto o supino · Rango completo",
            "imagen": "assets/ejercicios/dominadas.png",
            "video": "https://www.youtube.com/watch?v=eGo4IYlbE5g",
        },
        "dominadas asistidas": {
            "titulo": "Dominadas asistidas",
            "grupo": "Torso · Tracción vertical",
            "reps_ref": "3 series · 10–12 reps",
            "tecnica": "Controla el descenso · Escápulas activas",
            "imagen": "assets/ejercicios/dominadas_asistidas.png",
            "video": "https://www.youtube.com/watch?v=eGo4IYlbE5g",
        },
        "jalón al pecho": {
            "titulo": "Jalón al pecho",
            "grupo": "Torso · Tracción vertical",
            "reps_ref": "4 series · 10–12 reps",
            "tecnica": "Agarre frontal · Lleva el pecho hacia la barra",
            "imagen": "assets/ejercicios/jalon_pecho.png",
            "video": "https://www.youtube.com/watch?v=CAwf7n6Luuc",
        },
        "remo con barra": {
            "titulo": "Remo con barra",
            "grupo": "Torso · Tracción horizontal",
            "reps_ref": "4 series · 8–10 reps",
            "tecnica": "Espalda recta · Tracciona hacia el abdomen",
            "imagen": "assets/ejercicios/remo_barra.png",
            "video": "https://www.youtube.com/watch?v=roCP6wCXPqo",
        },
        "remo con mancuerna": {
            "titulo": "Remo con mancuerna",
            "grupo": "Torso · Tracción horizontal",
            "reps_ref": "3 series · 10–12 reps c/brazo",
            "tecnica": "Cada brazo · Apoyo firme y codo atrás",
            "imagen": "assets/ejercicios/remo_mancuerna.png",
            "video": "https://www.youtube.com/watch?v=roCP6wCXPqo",
        },
        "remo invertido": {
            "titulo": "Remo invertido",
            "grupo": "Torso · Tracción horizontal",
            "reps_ref": "3 series · 10–15 reps",
            "tecnica": "Cuerpo alineado · Aprieta espalda arriba",
            "imagen": "assets/ejercicios/remo_invertido.png",
            "video": "https://www.youtube.com/watch?v=roCP6wCXPqo",
        },
        "press de banca": {
            "titulo": "Press de banca",
            "grupo": "Torso · Empuje horizontal",
            "reps_ref": "4 series · 8–10 reps",
            "tecnica": "Escápulas retraídas · Pies firmes en el suelo",
            "imagen": "assets/ejercicios/press_banca.png",
            "video": "https://www.youtube.com/watch?v=rT7DgCr-3pg",
        },
        "prensa banca": {
            "titulo": "Prensa banca",
            "grupo": "Torso · Empuje horizontal",
            "reps_ref": "4 series · 8–10 reps",
            "tecnica": "Escápulas retraídas · Controla el descenso",
            "imagen": "assets/ejercicios/press_banca.png",
            "video": "https://www.youtube.com/watch?v=rT7DgCr-3pg",
        },
        "flexiones": {
            "titulo": "Flexiones",
            "grupo": "Torso · Empuje horizontal",
            "reps_ref": "3 series · 12–20 reps",
            "tecnica": "Core firme · Codos a ~45° del torso",
            "imagen": "assets/ejercicios/flexiones.png",
            "video": "https://www.youtube.com/watch?v=IODxDxX7oi4",
        },
        "press militar": {
            "titulo": "Press militar",
            "grupo": "Torso · Empuje vertical",
            "reps_ref": "4 series · 8–10 reps",
            "tecnica": "Glúteos y abdomen firmes · Bloqueo arriba",
            "imagen": "assets/ejercicios/press_militar.png",
            "video": "https://www.youtube.com/watch?v=2yjwXTZQDDI",
        },
        "fondos en paralelas": {
            "titulo": "Fondos en paralelas",
            "grupo": "Torso · Empuje",
            "reps_ref": "3 series · 8–12 reps",
            "tecnica": "Inclinación controlada · Baja sin perder hombro",
            "imagen": "assets/ejercicios/fondos.png",
            "video": "https://www.youtube.com/watch?v=2z8JmcrW-As",
        },
        "elevaciones laterales": {
            "titulo": "Elevaciones laterales",
            "grupo": "Hombros · Aislamiento",
            "reps_ref": "3–4 series · 12–15 reps",
            "tecnica": "Sube hasta la altura del hombro · Sin impulso",
            "imagen": "assets/ejercicios/elevaciones_laterales.png",
            "video": "https://www.youtube.com/watch?v=3VcKaXpzqRo",
        },
        "curl de bíceps": {
            "titulo": "Curl de bíceps",
            "grupo": "Brazos · Bíceps",
            "reps_ref": "3 series · 10–12 reps",
            "tecnica": "Codos pegados al torso · Contracción arriba",
            "imagen": "assets/ejercicios/curl_biceps.png",
            "video": "https://www.youtube.com/watch?v=ykJmrZ5v0Oo",
        },
        "extensión de tríceps": {
            "titulo": "Extensión de tríceps",
            "grupo": "Brazos · Tríceps",
            "reps_ref": "3 series · 10–15 reps",
            "tecnica": "Codos fijos · Extiende por completo sin balanceo",
            "imagen": "assets/ejercicios/extension_triceps.png",
            "video": "https://www.youtube.com/watch?v=2-LAMcpzODU",
        },
        "sentadilla": {
            "titulo": "Sentadilla",
            "grupo": "Pierna · Cuádriceps",
            "reps_ref": "4 series · 8–12 reps",
            "tecnica": "Torso estable · Profundidad cómoda y segura",
            "imagen": "assets/ejercicios/sentadilla.png",
            "video": "https://www.youtube.com/watch?v=ultWZbUMPL8",
        },
        "sentadilla búlgara": {
            "titulo": "Sentadilla búlgara",
            "grupo": "Pierna · Unilateral",
            "reps_ref": "3 series · 8–10 reps c/pierna",
            "tecnica": "Paso firme al frente · Rodilla alineada",
            "imagen": "assets/ejercicios/sentadilla_bulgara.png",
            "video": "https://www.youtube.com/watch?v=2C-uNgKwPLE",
        },
        "prensa de piernas": {
            "titulo": "Prensa de piernas",
            "grupo": "Pierna · Cuádriceps",
            "reps_ref": "4 series · 10–12 reps",
            "tecnica": "Lumbar pegada al respaldo · No bloquees rodillas",
            "imagen": "assets/ejercicios/prensa.png",
            "video": "https://www.youtube.com/watch?v=IZxyjW7MPJQ",
        },
        "zancadas": {
            "titulo": "Zancadas",
            "grupo": "Pierna · Unilateral",
            "reps_ref": "3 series · 10–12 reps c/pierna",
            "tecnica": "Zancada controlada · Impulsa con el talón delantero",
            "imagen": "assets/ejercicios/zancadas.png",
            "video": "https://www.youtube.com/watch?v=QOVa5v-Q6mM",
        },
        "peso muerto rumano": {
            "titulo": "Peso muerto rumano",
            "grupo": "Pierna · Cadena posterior",
            "reps_ref": "3–4 series · 8–12 reps",
            "tecnica": "Cadera atrás · Barra/mancuernas pegadas a piernas",
            "imagen": "assets/ejercicios/peso_muerto_rumano.png",
            "video": "https://www.youtube.com/watch?v=JCXUYuzwNrM",
        },
        "curl femoral": {
            "titulo": "Curl femoral",
            "grupo": "Pierna · Isquiotibiales",
            "reps_ref": "3 series · 10–15 reps",
            "tecnica": "Movimiento lento · Aprieta isquios al flexionar",
            "imagen": "assets/ejercicios/curl_femoral.png",
            "video": "https://www.youtube.com/watch?v=1Tq3QdYUuHs",
        },
        "elevación de talones": {
            "titulo": "Elevación de talones",
            "grupo": "Pierna · Gemelos",
            "reps_ref": "4 series · 12–15 reps",
            "tecnica": "Pausa arriba de 1s · Estiramiento abajo",
            "imagen": "assets/ejercicios/gemelos.png",
            "video": "https://www.youtube.com/watch?v=-M4-G8p8fmc",
        },
        "plancha abdominal": {
            "titulo": "Plancha abdominal",
            "grupo": "Core · Estabilidad",
            "reps_ref": "3 series · 30–60 seg",
            "tecnica": "Pelvis neutra · Respira sin arquear la espalda",
            "imagen": "assets/ejercicios/plancha.png",
            "video": "https://www.youtube.com/watch?v=ASdvN_XEl_c",
        },
        "crunch abdominal": {
            "titulo": "Crunch abdominal",
            "grupo": "Core · Flexión",
            "reps_ref": "3 series · 15–20 reps",
            "tecnica": "Enrolla el tronco · Sin tirar del cuello",
            "imagen": "assets/ejercicios/crunch.png",
            "video": "https://www.youtube.com/watch?v=Xyd_fa5zoEU",
        },
    }

    def _resolver_ruta_imagen(ruta: str):
        if not ruta or not isinstance(ruta, str):
            return None
        r = ruta.strip()
        if not r or r.lower() in ("none", "null", "nan"):
            return None
        if r.startswith(("http://", "https://", "data:image/")):
            return r
        if os.path.exists(r):
            return r
        base, ext = os.path.splitext(r)
        for alt_ext in (".png", ".jpg", ".jpeg", ".webp", ".pjg"):
            if alt_ext != ext.lower() and os.path.exists(base + alt_ext):
                return base + alt_ext
        return None

    def _es_url_o_ruta_valida(valor) -> bool:
        if not valor or not isinstance(valor, str):
            return False
        v = valor.strip()
        if not v or v.lower() in ("none", "null", "nan"):
            return False
        if v.startswith(("http://", "https://", "data:image/")):
            return True
        return _resolver_ruta_imagen(v) is not None

    def _extraer_imagen_item(item: dict):
        if not isinstance(item, dict):
            return None
        for clave in ("img", "imagen", "image", "foto", "thumbnail", "url_imagen", "imagen_url"):
            val = item.get(clave)
            res = _resolver_ruta_imagen(val)
            if res:
                return res
        return None

    def _extraer_video_item(item: dict):
        if not isinstance(item, dict):
            return None
        for clave in ("video", "url_video", "video_url", "youtube", "link_video", "url"):
            val = item.get(clave)
            if isinstance(val, str):
                v = val.strip()
                if v.startswith(("http://", "https://")) and not any(
                    b in v.lower() for b in ("search_query=", "/results?", "google.com/search")
                ):
                    return v
        return None

    def _buscar_en_catalogo(nombre_ej: str):
        nombre_l = str(nombre_ej).strip().lower()
        if nombre_l in CATALOGO_EJERCICIOS:
            return CATALOGO_EJERCICIOS[nombre_l]
        for clave_ej, cfg in CATALOGO_EJERCICIOS.items():
            if clave_ej in nombre_l:
                return cfg
        for parte in nombre_l.replace("+", "/").split("/"):
            p_limpia = parte.strip()
            if not p_limpia:
                continue
            if p_limpia in CATALOGO_EJERCICIOS:
                return CATALOGO_EJERCICIOS[p_limpia]
            for clave_ej, cfg in CATALOGO_EJERCICIOS.items():
                if clave_ej in p_limpia:
                    return cfg
        return None

    def _media_ejercicio(item: dict, nombre_ej: str):
        img_url = _extraer_imagen_item(item)
        vid_url = _extraer_video_item(item)
        cfg = _buscar_en_catalogo(nombre_ej)
        if cfg:
            if not img_url:
                img_url = _resolver_ruta_imagen(cfg.get("imagen"))
            if not vid_url and isinstance(cfg.get("video"), str) and cfg["video"].strip().startswith(("http://", "https://")):
                vid_url = cfg["video"].strip()
        if not vid_url:
            vid_url = "https://www.youtube.com/watch?v=rT7DgCr-3pg"
        return img_url, vid_url, cfg

    def _extraer_youtube_id(url: str):
        if not url or not isinstance(url, str):
            return None
        u = url.strip()
        if "v=" in u:
            return u.split("v=", 1)[1].split("&", 1)[0].strip()
        if "youtu.be/" in u:
            return u.split("youtu.be/", 1)[1].split("?", 1)[0].strip()
        return None

    def _mostrar_video_seguro(vid_url: str, altura: int = 195):
        yt_id = _extraer_youtube_id(vid_url)
        if yt_id:
            embed_url = f"https://www.youtube-nocookie.com/embed/{yt_id}"
            components.html(
                f"""
                <div style="width:100%;height:{altura}px;border-radius:14px;overflow:hidden;border:1.5px solid rgba(230,196,120,0.55);background:#0c1811;" translate="no" class="notranslate">
                    <iframe
                        src="{embed_url}"
                        style="width:100%;height:100%;border:0;"
                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                        allowfullscreen
                        loading="lazy"
                    ></iframe>
                </div>
                """,
                height=altura + 8,
            )
        else:
            st.link_button("▶️ Abrir video", vid_url)

    def _formatear_reps_y_detalles(item: dict, nombre_ej: str, cfg: dict | None = None):
        if cfg is None:
            cfg = _buscar_en_catalogo(nombre_ej)

        reps_badge = ""
        extras = []

        if isinstance(item, dict):
            series = item.get("series_base") or item.get("series")
            reps = item.get("reps_base") or item.get("reps")
            peso = item.get("peso_base_kg") or item.get("peso")
            rpe = item.get("rpe")
            rm_pct = item.get("1rm_pct")
            metodo = item.get("metodo")

            if series and reps:
                reps_badge = f"{series} series · {reps} reps"
            elif reps:
                reps_badge = f"{reps} reps"
            elif series:
                reps_badge = f"{series} series"

            if peso not in (None, ""):
                extras.append(f"Carga base: **{peso} kg**")
            if metodo not in (None, ""):
                extras.append(f"Método: {metodo}")
            if rpe not in (None, ""):
                extras.append(f"RPE {rpe}")
            if rm_pct not in (None, ""):
                extras.append(f"{rm_pct}% 1RM")

            claves_omitir = {
                "ejercicio",
                "nombre",
                "img",
                "imagen",
                "image",
                "foto",
                "thumbnail",
                "url_imagen",
                "imagen_url",
                "video",
                "url_video",
                "video_url",
                "youtube",
                "link_video",
                "url",
                "series_base",
                "series",
                "reps_base",
                "reps",
                "peso_base_kg",
                "peso",
                "rpe",
                "1rm_pct",
                "metodo",
            }
            for k, v in item.items():
                if k not in claves_omitir and v not in (None, ""):
                    extras.append(f"{k}: {v}")

        if not reps_badge and cfg and cfg.get("reps_ref"):
            reps_badge = cfg["reps_ref"]
        if cfg and cfg.get("tecnica"):
            extras.append(cfg["tecnica"])

        return reps_badge, extras

    def _renderizar_ficha_ejercicio(
        nombre_ej: str,
        img_ej,
        vid_ej,
        reps_badge: str = "",
        extras: list | None = None,
        grupo_txt: str | None = None,
        clave_unica: str = "ej",
    ):
        with st.container(border=True):
            col_izq, col_der = st.columns([0.62, 0.38])

            with col_izq:
                st.markdown(f"<div class='ficha-ej-titulo notranslate' translate='no'>{nombre_ej}</div>", unsafe_allow_html=True)
                if grupo_txt:
                    st.caption(grupo_txt)
                if reps_badge:
                    st.markdown(f"<div class='ficha-ej-reps notranslate' translate='no'>🔁 {reps_badge}</div>", unsafe_allow_html=True)
                if extras:
                    st.markdown("  ·  ".join(extras))
                if img_ej:
                    st.image(img_ej, width=130)

            with col_der:
                if vid_ej:
                    _mostrar_video_seguro(vid_ej, altura=195)

    def _obtener_recetas(momento: str) -> list:
        restr_lista = [r.strip() for r in restr_u.split(",") if r.strip() and r.strip() != "Ninguna"]
        recetas = []
        try:
            res = filtrar_recetas(momento, dieta_u, restr_lista)
            if isinstance(res, list):
                recetas.extend(res)
        except Exception:
            try:
                res = filtrar_recetas()
                if isinstance(res, list):
                    recetas.extend(res)
            except Exception:
                pass
        for rc in st.session_state.recetas_custom:
            if str(rc.get("momento", momento)).upper() == momento.upper():
                recetas.append(rc)
        if not recetas:
            recetas = [
                {
                    "nombre": f"Opción {momento.title()}",
                    "kcal": round(kcal_meta / max(1, len(momentos_dia))),
                    "proteina_g": round(prot_meta / max(1, len(momentos_dia))),
                    "carbos_g": round(carb_meta / max(1, len(momentos_dia))),
                    "grasa_g": round(gras_meta / max(1, len(momentos_dia))),
                    "precio": round(pres_u / max(1, len(momentos_dia)), 2),
                    "ingredientes": ["Proteína base (150 g)", "Carbohidrato base (80 g)", "Vegetales (100 g)"],
                    "preparacion": "Prepara al gusto respetando tus restricciones.",
                }
            ]
        return recetas

    def _receta_actual(fecha_obj: date, momento: str) -> dict:
        pool = _obtener_recetas(momento)
        idx_key = f"idx_{fecha_obj.isoformat()}_{momento}"
        pos = (fecha_obj.toordinal() + abs(int(st.session_state.get(idx_key, 0)))) % len(pool)
        return pool[pos]

    # --- INICIO ---
    if seccion == "Inicio":
        with st.container():
            st.markdown("<span class='marcador-banner-verde'></span>", unsafe_allow_html=True)
            b_izq, b_der = st.columns([0.72, 0.28])
            with b_izq:
                st.markdown(f"<div class='titulo-hoy'>Hola, {nombre_u}</div>", unsafe_allow_html=True)
                st.markdown(
                    f"<div class='estado-chip'>🎯 {obj_u} &nbsp;·&nbsp; ⚖️ {peso_u:.1f} kg &nbsp;·&nbsp; 🕒 {st.session_state.ventana_ayuno}</div>",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"<span class='pildora-meta'>🔥 Meta: <b>{kcal_meta} kcal</b></span>"
                    f"<span class='pildora-meta'>💵 Presupuesto: <b>${pres_u:.2f}/día</b></span>"
                    f"<span class='pildora-meta'>🍽️ Dieta: <b>{dieta_u}</b></span>",
                    unsafe_allow_html=True,
                )
            with b_der:
                f_sel = st.date_input("Fecha", value=st.session_state.fecha_sel, key="inicio_fecha")
                if f_sel != st.session_state.fecha_sel:
                    st.session_state.fecha_sel = f_sel
                    st.rerun()
                pasos_n = st.number_input(
                    "Pasos hoy", min_value=0, max_value=60000, value=int(st.session_state.pasos_hoy), step=500, key="inicio_pasos"
                )
                st.session_state.pasos_hoy = int(pasos_n)

        if st.session_state.ver_macros_user or st.session_state.creador_ok:
            m1, m2, m3, m4 = st.columns(4)
            for col_m, titulo_m, valor_m in [
                (m1, "🥩 Proteína", f"{prot_meta} g"),
                (m2, "🥑 Grasas", f"{gras_meta} g"),
                (m3, "🍚 Carbohidratos", f"{carb_meta} g"),
                (m4, "🌾 Fibra", f"{fibra_meta} g"),
            ]:
                with col_m:
                    st.markdown(
                        f"<div class='macro-mini-card'><div style='font-size:0.82rem;color:#e6efe9;'>{titulo_m}</div>"
                        f"<div style='font-size:1.35rem;font-weight:800;color:#e6c478;margin-top:4px;'>{valor_m}</div></div>",
                        unsafe_allow_html=True,
                    )
            st.write("")

        with st.expander("➕ Agregar cualquier comida libre al día"):
            cl_a, cl_b, cl_c, cl_d = st.columns([0.42, 0.22, 0.18, 0.18])
            with cl_a:
                comida_libre_txt = st.text_input(
                    "¿Qué comiste o quieres poner?",
                    placeholder="Ej. Empanada de morocho + café, pizza, salchipapa...",
                    key="comida_libre_nombre",
                )
            with cl_b:
                comida_libre_mom = st.selectbox("Momento", ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"], key="comida_libre_mom")
            with cl_c:
                comida_libre_kcal = st.number_input("Kcal (opcional)", 0, 3000, 350, step=25, key="comida_libre_kcal")
            with cl_d:
                comida_libre_precio = st.number_input("Costo $", 0.0, 100.0, 2.5, step=0.5, key="comida_libre_precio")
            if st.button("Añadir comida libre", type="primary", key="btn_add_comida_libre"):
                if comida_libre_txt.strip():
                    limpio_c = comida_libre_txt.strip()
                    cant_sug, kcal_sug = _estimar_cantidad_y_kcal(
                        limpio_c, peso_u, obj_u, est_mac_u, act_u, kcal_fija=int(comida_libre_kcal)
                    )
                    st.session_state.recetas_custom.append(
                        {
                            "nombre": limpio_c,
                            "momento": comida_libre_mom,
                            "kcal": kcal_sug,
                            "proteina_g": 15,
                            "carbos_g": 35,
                            "grasa_g": 12,
                            "precio": float(comida_libre_precio),
                            "ingredientes": [f"{limpio_c} ({cant_sug})"],
                            "preparacion": f"Porción sugerida: {cant_sug} · {kcal_sug} kcal.",
                        }
                    )
                    actual_c = _normalizar_lista_compra(st.session_state.lista_compra)
                    st.session_state.compra_contador += 1
                    actual_c.append(
                        {
                            "id": f"libre_{st.session_state.compra_contador}_{hash(limpio_c)}",
                            "nombre": limpio_c,
                            "cantidad": cant_sug,
                            "kcal": kcal_sug,
                        }
                    )
                    _persistir_lista_compra(actual_c)
                    st.rerun()

        st.markdown("<div class='cat-header-verde'>🍽️ Comidas del día</div>", unsafe_allow_html=True)
        dia_iso = st.session_state.fecha_sel.isoformat()
        marcas_hoy = st.session_state.comidas_registradas.get(dia_iso, [])

        for mom in momentos_dia:
            rec = _receta_actual(st.session_state.fecha_sel, mom)
            nom_r = rec.get("nombre", mom.title())
            kcal_r = rec.get("kcal", round(kcal_meta / len(momentos_dia)))
            precio_r = rec.get("precio", round(pres_u / len(momentos_dia), 2))
            etiqueta_r = f"{mom}: {nom_r}"
            hecha = etiqueta_r in marcas_hoy
            img_r = _extraer_imagen_item(rec)
            vid_r = _extraer_video_item(rec)

            with st.container(border=True):
                if img_r:
                    c_img, c_txt, c_btn = st.columns([0.24, 0.56, 0.20])
                    with c_img:
                        st.image(img_r, use_container_width=True)
                else:
                    c_txt, c_btn = st.columns([0.80, 0.20])

                with c_txt:
                    st.markdown(f"**{mom} · {nom_r}**")
                    st.caption(f"🔥 {kcal_r} kcal  ·  💵 ${float(precio_r):.2f}")
                    if rec.get("ingredientes"):
                        st.write("**Ingredientes:** " + ", ".join([str(x) for x in rec["ingredientes"]]))
                    if rec.get("preparacion"):
                        st.write(f"**Preparación:** {rec['preparacion']}")
                    if vid_r:
                        _mostrar_video_seguro(vid_r, altura=180)

                with c_btn:
                    if st.button(
                        "✅ Lista" if hecha else "Marcar",
                        type="primary" if hecha else "secondary",
                        use_container_width=True,
                        key=f"marcar_{dia_iso}_{mom}",
                    ):
                        lista_dia = list(st.session_state.comidas_registradas.get(dia_iso, []))
                        if etiqueta_r in lista_dia:
                            lista_dia.remove(etiqueta_r)
                        else:
                            lista_dia.append(etiqueta_r)
                        st.session_state.comidas_registradas[dia_iso] = lista_dia
                        st.rerun()

    # --- MENÚ SEMANAL ---
    elif seccion == "Menú semanal":
        st.markdown("<div class='titulo-hoy'>Menú semanal</div>", unsafe_allow_html=True)
        s_col1, s_col2 = st.columns([0.5, 0.5])
        lunes = st.session_state.fecha_sel - timedelta(days=st.session_state.fecha_sel.weekday())
        nombres_d = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        mapa_dias = {
            f"{nombres_d[i]} ({(lunes + timedelta(days=i)).strftime('%d/%m')})": lunes + timedelta(days=i)
            for i in range(7)
        }
        with s_col1:
            dia_lbl = st.selectbox("Día", list(mapa_dias.keys()), index=st.session_state.fecha_sel.weekday(), key="menu_sem_dia")
            fecha_m = mapa_dias[dia_lbl]
        with s_col2:
            porcion_f = st.slider("Factor de porción", min_value=0.5, max_value=2.0, value=1.0, step=0.25, key="menu_sem_porcion")

        ings_dia = []
        for mom in momentos_dia:
            rec = _receta_actual(fecha_m, mom)
            base_ings = [str(x) for x in rec.get("ingredientes", [])]
            try:
                esc_ings = escalar_ingredientes(base_ings, porcion_f)
                if not isinstance(esc_ings, list):
                    esc_ings = base_ings
            except Exception:
                esc_ings = [f"{x} (x{porcion_f:.2f})" if porcion_f != 1.0 else x for x in base_ings]
            ings_dia.extend([str(x) for x in esc_ings])
            img_m = _extraer_imagen_item(rec)
            vid_m = _extraer_video_item(rec)

            with st.container(border=True):
                if img_m:
                    m_img, m_body = st.columns([0.24, 0.76])
                    with m_img:
                        st.image(img_m, use_container_width=True)
                    with m_body:
                        st.markdown(f"**{mom} · {rec.get('nombre', mom.title())}**")
                        st.caption(
                            f"🔥 {round(float(rec.get('kcal', 400)) * porcion_f)} kcal  ·  "
                            f"🥩 {round(float(rec.get('proteina_g', 25)) * porcion_f)}g P  ·  "
                            f"🍚 {round(float(rec.get('carbos_g', 40)) * porcion_f)}g C  ·  "
                            f"🥑 {round(float(rec.get('grasa_g', 12)) * porcion_f)}g G"
                        )
                        if esc_ings:
                            st.write("**Ingredientes:** " + ", ".join([str(x) for x in esc_ings]))
                        if rec.get("preparacion"):
                            st.write(f"**Preparación:** {rec['preparacion']}")
                        if vid_m:
                            _mostrar_video_seguro(vid_m, altura=180)
                else:
                    st.markdown(f"**{mom} · {rec.get('nombre', mom.title())}**")
                    st.caption(
                        f"🔥 {round(float(rec.get('kcal', 400)) * porcion_f)} kcal  ·  "
                        f"🥩 {round(float(rec.get('proteina_g', 25)) * porcion_f)}g P  ·  "
                        f"🍚 {round(float(rec.get('carbos_g', 40)) * porcion_f)}g C  ·  "
                        f"🥑 {round(float(rec.get('grasa_g', 12)) * porcion_f)}g G"
                    )
                    if esc_ings:
                        st.write("**Ingredientes:** " + ", ".join([str(x) for x in esc_ings]))
                    if rec.get("preparacion"):
                        st.write(f"**Preparación:** {rec['preparacion']}")
                    if vid_m:
                        _mostrar_video_seguro(vid_m, altura=180)

        if st.button("🛒 Pasar ingredientes a Lista de la compra", type="primary", key="btn_pasar_lista"):
            try:
                cons = consolidar_lista_compras(ings_dia)
                raw_lista = cons if isinstance(cons, list) else list(dict.fromkeys(ings_dia))
            except Exception:
                raw_lista = list(dict.fromkeys(ings_dia))
            actual = _normalizar_lista_compra(st.session_state.lista_compra)
            for idx_n, it_n in enumerate(_normalizar_lista_compra(raw_lista)):
                cant_s, kcal_s = _estimar_cantidad_y_kcal(it_n["nombre"], peso_u, obj_u, est_mac_u, act_u)
                actual.append(
                    {
                        "id": f"sem_{st.session_state.compra_contador}_{idx_n}_{hash(it_n['nombre'])}",
                        "nombre": it_n["nombre"],
                        "cantidad": it_n.get("cantidad") or cant_s,
                        "kcal": kcal_s,
                    }
                )
            st.session_state.compra_contador += 1
            _persistir_lista_compra(actual)
            st.success("Ingredientes añadidos a la lista de la compra.")

    # --- ENTRENAMIENTOS ---
    elif seccion == "Entrenamientos":
        st.markdown("<div class='titulo-hoy'>Entrenamientos</div>", unsafe_allow_html=True)
        e1, e2, e3 = st.columns([0.5, 0.25, 0.25])
        lista_rutinas = list(RUTINAS_DB.keys()) if RUTINAS_DB else ["Rutina general"]
        idx_r = lista_rutinas.index(st.session_state.rutina_activa) if st.session_state.rutina_activa in lista_rutinas else 0
        with e1:
            rut_elegida = st.selectbox("Rutina", lista_rutinas, index=idx_r, key="ent_rutina")
            st.session_state.rutina_activa = rut_elegida
        with e2:
            sem_elegida = st.number_input(
                "Semana", min_value=1, max_value=12, value=int(st.session_state.semana_entreno), step=1, key="ent_semana"
            )
            st.session_state.semana_entreno = int(sem_elegida)
        with e3:
            st.write("")
            st.write("")
            deload_act = st.checkbox("Deload", value=bool(st.session_state.modo_deload), key="ent_deload")
            st.session_state.modo_deload = deload_act

        try:
            plan_ej = calcular_prescripcion_ejercicio(rut_elegida, st.session_state.semana_entreno, st.session_state.modo_deload)
        except Exception:
            plan_ej = RUTINAS_DB.get(rut_elegida, {})

        claves_ocultas_ej = (
            "ejercicio",
            "nombre",
            "img",
            "imagen",
            "image",
            "foto",
            "thumbnail",
            "url_imagen",
            "imagen_url",
            "video",
            "url_video",
            "video_url",
            "youtube",
            "link_video",
            "url",
        )

        if isinstance(plan_ej, dict) and plan_ej:
            for grupo, items in plan_ej.items():
                if str(grupo).lower() in claves_ocultas_ej:
                    continue
                st.markdown(f"<div class='cat-header-verde'>🏋️ {grupo}</div>", unsafe_allow_html=True)

                if isinstance(items, list):
                    for idx_ej, item in enumerate(items):
                        if isinstance(item, dict):
                            nombre_ej = item.get("ejercicio") or item.get("nombre") or "Ejercicio"
                            img_ej, vid_ej, cfg_ej = _media_ejercicio(item, nombre_ej)
                            reps_badge, extras = _formatear_reps_y_detalles(item, nombre_ej, cfg_ej)
                            _renderizar_ficha_ejercicio(
                                nombre_ej,
                                img_ej,
                                vid_ej,
                                reps_badge=reps_badge,
                                extras=extras,
                                clave_unica=f"rut_{grupo}_{idx_ej}_{nombre_ej}",
                            )
                        else:
                            texto_item = str(item)
                            if not _es_url_o_ruta_valida(texto_item):
                                cfg_t = _buscar_en_catalogo(texto_item)
                                img_t = _resolver_ruta_imagen(cfg_t.get("imagen")) if cfg_t else None
                                vid_t = cfg_t.get("video") if cfg_t else "https://www.youtube.com/watch?v=rT7DgCr-3pg"
                                reps_t = cfg_t.get("reps_ref", "") if cfg_t else ""
                                ext_t = [cfg_t["tecnica"]] if cfg_t and cfg_t.get("tecnica") else None
                                _renderizar_ficha_ejercicio(
                                    texto_item,
                                    img_t,
                                    vid_t,
                                    reps_badge=reps_t,
                                    extras=ext_t,
                                    clave_unica=f"rut_txt_{grupo}_{idx_ej}",
                                )
                else:
                    val_str = str(items)
                    if not _es_url_o_ruta_valida(val_str):
                        with st.container(border=True):
                            st.write(items)
        else:
            st.info("No hay ejercicios configurados para esta selección.")

        with st.expander("📋 Fichas separadas de los 22 ejercicios"):
            for idx_cat, (_, cfg_ej) in enumerate(CATALOGO_EJERCICIOS.items()):
                nom_cat = cfg_ej.get("titulo", "Ejercicio")
                grp_cat = cfg_ej.get("grupo", "")
                reps_cat = cfg_ej.get("reps_ref", "")
                img_cat = _resolver_ruta_imagen(cfg_ej.get("imagen"))
                vid_cat = cfg_ej.get("video")
                det_cat = [cfg_ej["tecnica"]] if cfg_ej.get("tecnica") else None
                _renderizar_ficha_ejercicio(
                    nom_cat,
                    img_cat,
                    vid_cat,
                    reps_badge=reps_cat,
                    extras=det_cat,
                    grupo_txt=grp_cat,
                    clave_unica=f"cat_{idx_cat}_{nom_cat}",
                )

        if ALTERNATIVAS_EJERCICIO:
            with st.expander("🔄 Alternativas de ejercicios"):
                for k_alt, v_alt in ALTERNATIVAS_EJERCICIO.items():
                    st.write(f"**{k_alt}:** {', '.join(v_alt) if isinstance(v_alt, (list, tuple)) else v_alt}")

    # --- LISTA DE LA COMPRA ---
    elif seccion == "Lista de la compra":
        st.markdown("<div class='titulo-hoy'>LISTA DE LA COMPRA</div>", unsafe_allow_html=True)
        lista_items = _normalizar_lista_compra(st.session_state.lista_compra)

        input_key = f"compra_nuevo_txt_{st.session_state.compra_contador}"
        item_nuevo = st.text_input(
            "Escribe cualquier comida o producto",
            placeholder="Ej. Cualquier comida, antojo, ingrediente, marca o cantidad...",
            key=input_key,
        )
        if st.button("➕ Agregar", type="primary", key="compra_btn_add"):
            texto_libre = item_nuevo.strip()
            if texto_libre:
                cant_s, kcal_s = _estimar_cantidad_y_kcal(texto_libre, peso_u, obj_u, est_mac_u, act_u)
                st.session_state.compra_contador += 1
                nuevo_item = {
                    "id": f"prod_{st.session_state.compra_contador}_{hash(texto_libre)}",
                    "nombre": texto_libre,
                    "cantidad": cant_s,
                    "kcal": kcal_s,
                }
                _persistir_lista_compra(lista_items + [nuevo_item])
                st.rerun()

        if not lista_items:
            st.markdown(
                "<div class='aviso-estetico'>Lista vacía. Escribe cualquier comida o producto arriba para agregarlo.</div>",
                unsafe_allow_html=True,
            )
        else:
            id_a_borrar = None
            lineas_resumen = []
            total_kcal_lista = 0

            for it_p in lista_items:
                uid_p = it_p["id"]
                nom_p = it_p["nombre"]
                cant_p = it_p.get("cantidad", "")
                kcal_p = it_p.get("kcal", None)
                cant_calc, kcal_calc = _estimar_cantidad_y_kcal(
                    nom_p, peso_u, obj_u, est_mac_u, act_u, kcal_fija=kcal_p
                )
                cant_mostrar = cant_p if cant_p else cant_calc
                total_kcal_lista += kcal_calc

                lineas_resumen.append(f"{nom_p} — {cant_mostrar} ({kcal_calc} kcal)")

                with st.container(border=True):
                    p1, p2 = st.columns([0.84, 0.16])
                    with p1:
                        st.checkbox(f"{nom_p} · {cant_mostrar} · 🔥 {kcal_calc} kcal", value=False, key=f"chk_{uid_p}")
                    with p2:
                        if st.button("🗑️", key=f"del_{uid_p}", use_container_width=True):
                            id_a_borrar = uid_p

            if id_a_borrar is not None:
                restantes = [x for x in lista_items if x["id"] != id_a_borrar]
                _persistir_lista_compra(restantes)
                st.rerun()

            lineas_resumen.append(
                f"Total estimado: {total_kcal_lista} kcal (calculado para {peso_u:.1f} kg · {obj_u} · {est_mac_u})"
            )
            texto_res = "\n".join(lineas_resumen)
            st.text_area("Resumen", value=texto_res, height=150, key="compra_resumen_area")

    # --- PROGRESO ---
    elif seccion == "Progreso":
        st.markdown("<div class='titulo-hoy'>Progreso</div>", unsafe_allow_html=True)
        with st.container(border=True):
            pr1, pr2, pr3 = st.columns([0.35, 0.4, 0.25])
            with pr1:
                peso_nuevo = st.number_input("Peso (kg)", min_value=30.0, max_value=250.0, value=float(peso_u), step=0.1, key="prog_peso")
            with pr2:
                nota_nueva = st.text_input("Nota", placeholder="Opcional", key="prog_nota")
            with pr3:
                st.write("")
                st.write("")
                if st.button("Guardar", type="primary", use_container_width=True, key="prog_btn_save"):
                    if st.session_state.gmail_activo:
                        guardar_registro_seguimiento(
                            {
                                "Gmail": st.session_state.gmail_activo,
                                "Fecha": st.session_state.fecha_sel.isoformat(),
                                "Peso_kg": float(peso_nuevo),
                                "Nota": nota_nueva.strip(),
                            }
                        )
                        st.success("Guardado.")
                        st.rerun()
                    else:
                        st.warning("Inicia sesión con Gmail para guardar el seguimiento.")

        df_hist = cargar_seguimiento()
        if st.session_state.gmail_activo and not df_hist.empty:
            datos_u = df_hist[df_hist["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo].copy()
            if not datos_u.empty and "Peso_kg" in datos_u.columns:
                datos_u["Peso_kg"] = pd.to_numeric(datos_u["Peso_kg"], errors="coerce")
                datos_u = datos_u.dropna(subset=["Peso_kg"])
                if not datos_u.empty:
                    fig = go.Figure()
                    fig.add_trace(
                        go.Scatter(
                            x=datos_u["Fecha"] if "Fecha" in datos_u.columns else list(range(len(datos_u))),
                            y=datos_u["Peso_kg"],
                            mode="lines+markers",
                            line=dict(color="#e6c478", width=3),
                            marker=dict(size=8, color="#3d9861"),
                        )
                    )
                    fig.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(22,43,31,0.65)",
                        font=dict(color="#ffffff"),
                        margin=dict(l=20, r=20, t=25, b=20),
                    )
                    st.plotly_chart(fig, use_container_width=True)