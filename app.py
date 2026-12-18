from base64 import b64encode
from datetime import date, timedelta
import re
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

from motor_entrenamiento import RUTINAS_DB
from motor_nutricion import calcular_macros_adaptativos
from persistencia_csv import (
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
SECCIONES_VALIDAS = {"Inicio", "Menú semanal", "Entrenamientos", "Lista de la compra", "Progreso"}

# ==========================================
# PERSISTENCIA AL RECARGAR / ENTRAR A LA PÁGINA
# ==========================================
_sesion_url = str(st.query_params.get("sesion", "") or "").strip().lower()
_sesion_valida_url = _sesion_url if (es_gmail_valido(_sesion_url) and existe_cuenta_gmail(_sesion_url)) else ""

_sec_url = str(st.query_params.get("seccion", "") or "").strip()
if _sec_url not in SECCIONES_VALIDAS:
    _sec_url = "Inicio"

_cajon_url = str(st.query_params.get("cajon", "") or "").strip().lower() in ("1", "true", "si", "yes")

defaults = {
    "en_planificador_entrada": not bool(_sesion_valida_url),
    "modo_form_entrada": "Básico",
    "gmail_activo": _sesion_valida_url,
    "lista_compra": [],
    "compra_contador": 0,
    "creador_ok": False,
    "ver_macros_user": True,
    "ver_lista_user": True,
    "seccion_activa": _sec_url,
    "seccion_antes_menu": _sec_url,
    "cajon_menu_abierto": _cajon_url,
    "vista_cajon": "principal",
    "fecha_sel": date(2026, 12, 17),
    "comidas_registradas": {},
    "comidas_kcal_registradas": {},
    "ejercicios_registrados": {},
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
    "factor_porcion_menu": 1.00,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _sincronizar_url_sesion():
    if st.session_state.get("_forzar_logout"):
        for clave_q in ("sesion", "seccion", "cajon"):
            if clave_q in st.query_params:
                del st.query_params[clave_q]
        return

    if st.session_state.gmail_activo and not st.session_state.en_planificador_entrada:
        st.query_params["sesion"] = st.session_state.gmail_activo
        st.query_params["seccion"] = st.session_state.seccion_activa
        if st.session_state.cajon_menu_abierto:
            st.query_params["cajon"] = "1"
        elif "cajon" in st.query_params:
            del st.query_params["cajon"]
    elif not st.session_state.gmail_activo:
        for clave_q in ("sesion", "seccion", "cajon"):
            if clave_q in st.query_params:
                del st.query_params[clave_q]


def _cerrar_sesion_olimpo():
    correo_act = str(st.session_state.get("gmail_activo") or "").strip().lower()
    if correo_act:
        try:
            guardar_perfil_gmail(correo_act, st.session_state.get("temp_perfil", {}))
        except Exception:
            pass
        try:
            guardar_lista_gmail(correo_act, st.session_state.get("lista_compra", []))
        except Exception:
            pass
    # ... resto del borrado, _forzar_logout = True, query_params.clear() y st.rerun()


if _sesion_valida_url and not st.session_state.get("_sesion_hidratada"):
    _df_p_init = cargar_perfiles()
    _m_init = _df_p_init[_df_p_init["Gmail"].astype(str).str.strip().str.lower() == _sesion_valida_url]
    if not _m_init.empty:
        _row_i = _m_init.iloc[-1].to_dict()
        st.session_state.gmail_activo = _sesion_valida_url
        st.session_state.en_planificador_entrada = False
        st.session_state.seccion_activa = _sec_url
        st.session_state.seccion_antes_menu = _sec_url
        st.session_state.cajon_menu_abierto = _cajon_url
        st.session_state.estrategia_macros = _row_i.get("Estrategia macros", "Equilibrado")
        st.session_state.comidas_dia_num = int(float(_row_i.get("Comidas/día", 4)))
        st.session_state.temp_perfil = {
            "Nombre": _row_i.get("Nombre", "Usuario"),
            "Edad": int(float(_row_i.get("Edad", 30))),
            "Estatura (cm)": float(_row_i.get("Estatura (cm)", 173)),
            "Sexo": _row_i.get("Sexo", "Hombre"),
            "Peso (kg)": float(_row_i.get("Peso (kg)", 83.9)),
            "Actividad": _row_i.get("Actividad", "Sedentario"),
            "Objetivo": _row_i.get("Objetivo", "Reducir grasa"),
            "Dieta": _row_i.get("Dieta", "Omnívora"),
            "Comidas/día": int(float(_row_i.get("Comidas/día", 4))),
            "Restricciones": _row_i.get("Restricciones", "Ninguna"),
            "Presupuesto": float(st.session_state.presupuesto_num),
        }
        try:
            _raw_l = cargar_lista_gmail(_sesion_valida_url)
            if isinstance(_raw_l, list):
                st.session_state.lista_compra = [
                    x
                    if isinstance(x, dict)
                    else {"id": f"url_{idx}", "nombre": str(x), "cantidad": "", "kcal": None, "precio": None}
                    for idx, x in enumerate(_raw_l)
                ]
        except Exception:
            pass
    st.session_state["_sesion_hidratada"] = True

_sincronizar_url_sesion()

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

    hr, [data-testid="stDivider"] hr {
        border: none !important;
        border-top: 1px solid rgba(230, 196, 120, 0.35) !important;
        background-color: transparent !important;
        opacity: 1 !important;
    }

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

    div[data-baseweb="input"],
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="textarea"],
    div[data-baseweb="textarea"] > div,
    [data-testid="stTextArea"] > div,
    [data-testid="stTextArea"] textarea {
        border-radius: 14px !important;
        border-color: rgba(230, 196, 120, 0.58) !important;
        background-color: #0f1f16 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }
    div[data-baseweb="input"] input,
    [data-testid="stTextArea"] textarea {
        background-color: #0f1f16 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }

    div[data-testid="stSlider"] [data-baseweb="slider"] > div > div {
        background: rgba(230, 196, 120, 0.25) !important;
    }
    div[data-testid="stSlider"] [role="slider"] {
        background-color: #e6c478 !important;
        border: 2px solid #162b1f !important;
    }
    div[data-testid="stSlider"] [data-testid="stThumbValue"] {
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
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2d7a4c 0%, #3d9861 100%) !important;
        border: 1.5px solid rgba(230, 196, 120, 0.75) !important;
        color: #ffffff !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
    }
    .stButton > button[kind="secondary"] {
        background-color: #182e21 !important;
        border: 1.5px solid rgba(230, 196, 120, 0.45) !important;
        color: #ffffff !important;
        border-radius: 999px !important;
        font-weight: 600 !important;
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
    .pildora-meta b { color: #e6c478; }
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
    .ing-card-row {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 4px 0;
    }
    .ing-thumb {
        width: 48px;
        height: 48px;
        border-radius: 12px;
        border: 1.5px solid rgba(230, 196, 120, 0.65);
        object-fit: cover;
        flex-shrink: 0;
        background: #0f1f16;
    }
    [data-testid="stMetric"] {
        background-color: #102016 !important;
        border: 1.5px solid rgba(230, 196, 120, 0.72) !important;
        border-radius: 16px !important;
    }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] div { color: #e6c478 !important; }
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
# VIDEOS ÚNICOS POR EJERCICIO + MINIATURAS SVG DE INGREDIENTES
# ==========================================
VIDEOS_POR_EJERCICIO = {
    "press banca": "https://www.youtube.com/watch?v=xRDeg9X1_28",
    "press en máquina": "https://www.youtube.com/watch?v=N7DjfGB8-xY",
    "sentadilla libre": "https://www.youtube.com/watch?v=BjixzWEw4EY",
    "prensa de pierna": "https://www.youtube.com/watch?v=xvCynwyNoP4",
    "remo con barra": "https://www.youtube.com/watch?v=3uiWjik2yEQ",
    "remo": "https://www.youtube.com/watch?v=Pkr1WW3p05A",
    "jalón": "https://www.youtube.com/watch?v=x2Y6Mb41zjY",
    "elevaciones laterales": "https://www.youtube.com/watch?v=gXTA7pmVndE",
    "face pull": "https://www.youtube.com/watch?v=UaZPhyztYNU",
    "press militar": "https://www.youtube.com/watch?v=o5M9RZ-vWrc",
    "peso muerto": "https://www.youtube.com/watch?v=RMycTD5LU74",
    "curl de bíceps": "https://www.youtube.com/watch?v=lI5r6DnQhC4",
    "tríceps": "https://www.youtube.com/watch?v=fQ-KB40W3d8",
    "fondos": "https://www.youtube.com/watch?v=H6r0fh2-YNU",
    "hip thrust": "https://www.youtube.com/watch?v=tu3w5HbLgoU",
    "zancadas": "https://www.youtube.com/watch?v=-iGRWD09Jn8",
    "cardio 30 minutos": "https://www.youtube.com/watch?v=QhuMeVnn_qU",
    "calistenia": "https://www.youtube.com/watch?v=91axiqF5Tco",
}

VIDEOS_RESPALDO_UNICOS = [
    "https://www.youtube.com/watch?v=Om8a7d8ryzk",
    "https://www.youtube.com/watch?v=OgPucD5PCoY",
    "https://www.youtube.com/watch?v=ZZbQ8x9BW4U",
    "https://www.youtube.com/watch?v=I1ldVU44gBQ",
    "https://www.youtube.com/watch?v=QhuMeVnn_qU",
    "https://www.youtube.com/watch?v=91axiqF5Tco",
    "https://www.youtube.com/watch?v=CAwf7n6Luuc",
    "https://www.youtube.com/watch?v=rep-qVOkqgk",
    "https://www.youtube.com/watch?v=ykJmrZ5v0Oo",
    "https://www.youtube.com/watch?v=2-LAMcpzODU",
    "https://www.youtube.com/watch?v=IZxyjW7MPJQ",
    "https://www.youtube.com/watch?v=FWJR5Ve8bnQ",
    "https://www.youtube.com/watch?v=2z8JmcrW-As",
    "https://www.youtube.com/watch?v=QOVa5v-Q6mM",
]


def _svg_data_uri(emoji: str, bg_a: str, bg_b: str) -> str:
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'>"
        f"<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        f"<stop offset='0%' stop-color='{bg_a}'/><stop offset='100%' stop-color='{bg_b}'/></linearGradient></defs>"
        f"<rect width='96' height='96' rx='20' fill='url(#g)'/>"
        f"<circle cx='48' cy='48' r='34' fill='rgba(230,196,120,0.14)' stroke='rgba(230,196,120,0.55)' stroke-width='2'/>"
        f"<text x='50%' y='56%' dominant-baseline='middle' text-anchor='middle' font-size='40'>{emoji}</text>"
        f"</svg>"
    )
    return "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode("ascii")


IMAGENES_INGREDIENTES = {
    "huevo": _svg_data_uri("🥚", "#294635", "#172b1f"),
    "huevos": _svg_data_uri("🥚", "#294635", "#172b1f"),
    "claras de huevo": _svg_data_uri("🍳", "#274433", "#16291e"),
    "avena": _svg_data_uri("🥣", "#3a4528", "#1d2717"),
    "arroz": _svg_data_uri("🍚", "#2a4736", "#16281d"),
    "arroz integral": _svg_data_uri("🌾", "#394429", "#1c2718"),
    "pasta": _svg_data_uri("🍝", "#423c24", "#212116"),
    "quinoa": _svg_data_uri("🫘", "#3b4328", "#1b2617"),
    "pan": _svg_data_uri("🍞", "#4a3822", "#241c13"),
    "pan integral": _svg_data_uri("🍞", "#42321f", "#211912"),
    "morocho": _svg_data_uri("🌽", "#473f1e", "#222114"),
    "pollo": _svg_data_uri("🍗", "#473524", "#221b15"),
    "pechuga de pollo": _svg_data_uri("🍗", "#453625", "#211b15"),
    "carne": _svg_data_uri("🥩", "#4d2727", "#231416"),
    "pescado": _svg_data_uri("🐟", "#1f414d", "#12262e"),
    "atún": _svg_data_uri("🥫", "#1f414d", "#12262e"),
    "salmón": _svg_data_uri("🍣", "#4f3229", "#241816"),
    "tofu": _svg_data_uri("🧈", "#374734", "#1b291d"),
    "tempeh": _svg_data_uri("🧆", "#3d3b27", "#1f2016"),
    "lentejas": _svg_data_uri("🍲", "#423322", "#211a14"),
    "frijoles": _svg_data_uri("🫘", "#3b2824", "#1d1515"),
    "garbanzos": _svg_data_uri("🧆", "#453b22", "#221f14"),
    "leche": _svg_data_uri("🥛", "#28404d", "#15252d"),
    "bebida de almendra": _svg_data_uri("🥛", "#3b3a2b", "#1f2018"),
    "bebida de soya": _svg_data_uri("🥛", "#2f4437", "#192920"),
    "yogur griego": _svg_data_uri("🫙", "#2b4248", "#16262a"),
    "queso": _svg_data_uri("🧀", "#4a401d", "#242113"),
    "café": _svg_data_uri("☕", "#3b2a1e", "#1d1612"),
    "banano": _svg_data_uri("🍌", "#4a441a", "#232312"),
    "manzana": _svg_data_uri("🍎", "#4a2224", "#221315"),
    "frutos rojos": _svg_data_uri("🫐", "#362547", "#1b1526"),
    "palta": _svg_data_uri("🥑", "#24472c", "#14291a"),
    "brócoli": _svg_data_uri("🥦", "#1e4728", "#112918"),
    "espinaca": _svg_data_uri("🥬", "#1f4528", "#122818"),
    "ensalada": _svg_data_uri("🥗", "#21462b", "#122919"),
    "verdura": _svg_data_uri("🥕", "#45321e", "#221a13"),
    "aceite de oliva": _svg_data_uri("🫒", "#36451e", "#1c2613"),
    "nueces": _svg_data_uri("🥜", "#3f2e20", "#201812"),
    "semillas de chía": _svg_data_uri("🌱", "#234235", "#13261f"),
}


def _imagen_ingrediente_uri(nombre: str) -> str:
    nom_l = str(nombre or "").strip().lower()
    if nom_l in IMAGENES_INGREDIENTES:
        return IMAGENES_INGREDIENTES[nom_l]
    for clave, uri in IMAGENES_INGREDIENTES.items():
        if clave in nom_l:
            return uri
    return _svg_data_uri("🍽️", "#263d2f", "#14241a")


def _youtube_embed_url(url: str) -> str:
    u = str(url or "").strip()
    m = re.search(r"(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{6,})", u)
    if m:
        return f"https://www.youtube.com/embed/{m.group(1)}"
    return ""


def _resolver_video_ejercicio(nombre_ej: str, item_dict: dict, videos_usados: set) -> str:
    nom_l = str(nombre_ej or "").strip().lower()

    for clave, url in VIDEOS_POR_EJERCICIO.items():
        if clave in nom_l:
            embed = _youtube_embed_url(url)
            if embed and embed not in videos_usados:
                videos_usados.add(embed)
                return url
            return url

    for campo in ("video", "url_video", "youtube", "url"):
        url = str(item_dict.get(campo) or "").strip()
        embed = _youtube_embed_url(url)
        if embed and embed not in videos_usados:
            videos_usados.add(embed)
            return url

    for url in VIDEOS_RESPALDO_UNICOS:
        embed = _youtube_embed_url(url)
        if embed and embed not in videos_usados:
            videos_usados.add(embed)
            return url

    return VIDEOS_RESPALDO_UNICOS[0]


def _estimar_kcal_ejercicio(nombre_ej: str, series_val, peso_kg: float) -> int:
    nom_l = str(nombre_ej or "").strip().lower()
    series_n = max(1, int(series_val)) if str(series_val or "").isdigit() else 3
    if any(k in nom_l for k in ("cardio", "correr", "trote", "hiit", "bicicleta")):
        base_kcal = 220
    elif any(k in nom_l for k in ("sentadilla", "peso muerto", "prensa", "hip thrust", "calistenia")):
        base_kcal = 28 * series_n
    else:
        base_kcal = 20 * series_n
    factor_peso = max(0.75, min(1.5, float(peso_kg or 70.0) / 70.0))
    return int(round(base_kcal * factor_peso))


# ==========================================
# CATÁLOGO DE INGREDIENTES Y RECETAS SEMANALES
# ==========================================
CATALOGO_INGREDIENTES = {
    "huevo": {"unidad": "ud", "base": 2, "kcal_ud": 72, "precio_ud": 0.22},
    "huevos": {"unidad": "ud", "base": 2, "kcal_ud": 72, "precio_ud": 0.22},
    "claras de huevo": {"unidad": "ml", "base": 120, "kcal_100ml": 52, "precio_100ml": 0.35},
    "avena": {"unidad": "g", "base": 80, "kcal_100g": 389, "precio_100g": 0.35},
    "arroz": {"unidad": "g", "base": 90, "kcal_100g": 130, "precio_100g": 0.22},
    "arroz integral": {"unidad": "g", "base": 90, "kcal_100g": 112, "precio_100g": 0.26},
    "pasta": {"unidad": "g", "base": 90, "kcal_100g": 131, "precio_100g": 0.25},
    "quinoa": {"unidad": "g", "base": 85, "kcal_100g": 120, "precio_100g": 0.55},
    "pan": {"unidad": "ud", "base": 2, "kcal_ud": 80, "precio_ud": 0.20},
    "pan integral": {"unidad": "ud", "base": 2, "kcal_ud": 82, "precio_ud": 0.24},
    "morocho": {"unidad": "g", "base": 80, "kcal_100g": 140, "precio_100g": 0.28},
    "pollo": {"unidad": "g", "base": 150, "kcal_100g": 165, "precio_100g": 0.72},
    "pechuga de pollo": {"unidad": "g", "base": 160, "kcal_100g": 165, "precio_100g": 0.78},
    "carne": {"unidad": "g", "base": 140, "kcal_100g": 220, "precio_100g": 0.95},
    "pescado": {"unidad": "g", "base": 150, "kcal_100g": 140, "precio_100g": 0.90},
    "atún": {"unidad": "g", "base": 120, "kcal_100g": 130, "precio_100g": 0.85},
    "salmón": {"unidad": "g", "base": 150, "kcal_100g": 208, "precio_100g": 1.60},
    "tofu": {"unidad": "g", "base": 160, "kcal_100g": 76, "precio_100g": 0.65},
    "tempeh": {"unidad": "g", "base": 140, "kcal_100g": 192, "precio_100g": 0.75},
    "lentejas": {"unidad": "g", "base": 120, "kcal_100g": 116, "precio_100g": 0.30},
    "frijoles": {"unidad": "g", "base": 120, "kcal_100g": 127, "precio_100g": 0.32},
    "garbanzos": {"unidad": "g", "base": 120, "kcal_100g": 164, "precio_100g": 0.34},
    "leche": {"unidad": "ml", "base": 240, "kcal_100ml": 62, "precio_100ml": 0.14},
    "bebida de almendra": {"unidad": "ml", "base": 240, "kcal_100ml": 24, "precio_100ml": 0.25},
    "bebida de soya": {"unidad": "ml", "base": 240, "kcal_100ml": 45, "precio_100ml": 0.22},
    "yogur griego": {"unidad": "g", "base": 180, "kcal_100g": 73, "precio_100g": 0.48},
    "queso": {"unidad": "g", "base": 45, "kcal_100g": 350, "precio_100g": 0.85},
    "café": {"unidad": "ml", "base": 200, "kcal_100ml": 5, "precio_100ml": 0.20},
    "banano": {"unidad": "ud", "base": 1, "kcal_ud": 105, "precio_ud": 0.18},
    "manzana": {"unidad": "ud", "base": 1, "kcal_ud": 95, "precio_ud": 0.35},
    "frutos rojos": {"unidad": "g", "base": 100, "kcal_100g": 50, "precio_100g": 0.65},
    "palta": {"unidad": "g", "base": 70, "kcal_100g": 160, "precio_100g": 0.55},
    "brócoli": {"unidad": "g", "base": 120, "kcal_100g": 34, "precio_100g": 0.35},
    "espinaca": {"unidad": "g", "base": 80, "kcal_100g": 23, "precio_100g": 0.30},
    "ensalada": {"unidad": "g", "base": 130, "kcal_100g": 35, "precio_100g": 0.45},
    "verdura": {"unidad": "g", "base": 120, "kcal_100g": 38, "precio_100g": 0.35},
    "aceite de oliva": {"unidad": "ml", "base": 12, "kcal_100ml": 884, "precio_100ml": 1.20},
    "nueces": {"unidad": "g", "base": 30, "kcal_100g": 654, "precio_100g": 1.40},
    "semillas de chía": {"unidad": "g", "base": 20, "kcal_100g": 486, "precio_100g": 0.70},
}

RECETAS_SEMANALES = {
    "Omnívora": {
        "DESAYUNO": [
            ("Tostadas de huevo y palta con café", ["Huevos", "Pan integral", "Palta", "Café"], "Tuesta el pan integral, prepara los huevos al gusto y acompaña con palta y café."),
            ("Bowl tibio de avena con banano y nueces", ["Avena", "Leche", "Banano", "Nueces"], "Cocina la avena con leche a fuego suave y termina con banano y nueces."),
            ("Copa de yogur griego con frutos rojos", ["Yogur griego", "Frutos rojos", "Pan integral", "Café"], "Sirve el yogur con frutos rojos y acompaña con pan integral y café."),
            ("Revuelto de claras y huevo con espinaca", ["Claras de huevo", "Huevos", "Espinaca", "Pan"], "Saltea la espinaca, incorpora huevos y claras y sirve con pan."),
            ("Morocho cremoso con manzana", ["Morocho", "Leche", "Manzana", "Café"], "Calienta el morocho con leche y acompaña con manzana picada."),
            ("Omelette de queso y palta", ["Huevos", "Queso", "Palta", "Pan integral"], "Cuaja los huevos con queso y sirve con palta y pan integral."),
            ("Avena nocturna con chía y frutos rojos", ["Avena", "Semillas de chía", "Frutos rojos", "Café"], "Hidrata avena y chía en frío y corona con frutos rojos."),
        ],
        "ALMUERZO": [
            ("Pechuga de pollo grillada con arroz y ensalada", ["Pechuga de pollo", "Arroz", "Ensalada", "Aceite de oliva"], "Sella la pechuga a la plancha y sírvela con arroz, ensalada y aceite."),
            ("Salteado de carne con brócoli y arroz integral", ["Carne", "Arroz integral", "Brócoli", "Aceite de oliva"], "Saltea carne y brócoli y acompaña con arroz integral."),
            ("Filete de pescado con quinoa y verduras", ["Pescado", "Quinoa", "Verdura", "Aceite de oliva"], "Plancha el pescado y combínalo con quinoa y verduras."),
            ("Pasta con pollo, espinaca y queso", ["Pollo", "Pasta", "Espinaca", "Queso"], "Mezcla pasta con pollo, espinaca salteada y queso."),
            ("Menestra ligera de lentejas con arroz y palta", ["Lentejas", "Arroz", "Ensalada", "Palta"], "Cocina las lentejas y sírvelas con arroz, ensalada y palta."),
            ("Bowl de pechuga de pollo, quinoa y brócoli", ["Pechuga de pollo", "Quinoa", "Brócoli", "Aceite de oliva"], "Arma el bowl con quinoa, brócoli y pollo."),
            ("Carne asada con frijoles, arroz y ensalada", ["Carne", "Frijoles", "Arroz", "Ensalada"], "Acompaña la carne con frijoles, arroz y ensalada."),
        ],
        "CENA": [
            ("Pescado al horno con verdura y quinoa", ["Pescado", "Verdura", "Quinoa", "Aceite de oliva"], "Hornea el pescado con aceite y sírvelo con verduras y quinoa."),
            ("Pollo con espinaca, pan integral y palta", ["Pechuga de pollo", "Espinaca", "Pan integral", "Palta"], "Saltea espinaca con pollo y acompaña con pan y palta."),
            ("Ensalada completa de atún y arroz integral", ["Atún", "Ensalada", "Arroz integral", "Aceite de oliva"], "Mezcla atún con ensalada, arroz integral y aceite."),
            ("Tortilla de verdura y queso", ["Huevos", "Verdura", "Queso", "Aceite de oliva"], "Cuaja los huevos con verduras picadas y queso."),
            ("Salmón a la sartén con brócoli y quinoa", ["Salmón", "Brócoli", "Quinoa", "Aceite de oliva"], "Dora el salmón y acompaña con brócoli y quinoa."),
            ("Pollo al limón con arroz y ensalada", ["Pollo", "Ensalada", "Arroz", "Aceite de oliva"], "Cocina el pollo a la plancha y sírvelo con arroz y ensalada."),
            ("Pescado con espinaca, pan y palta", ["Pescado", "Espinaca", "Pan", "Palta"], "Acompaña el pescado con espinaca, pan y palta."),
        ],
        "MERIENDAS": [
            ("Yogur griego con banano y nueces", ["Yogur griego", "Banano", "Nueces"], "Mezcla yogur griego con banano y nueces."),
            ("Manzana con queso y café", ["Manzana", "Queso", "Café"], "Combina manzana con queso y café."),
            ("Pudín rápido de chía con frutos rojos", ["Frutos rojos", "Semillas de chía", "Leche"], "Integra chía con leche y añade frutos rojos."),
            ("Batido de banano, avena y nueces", ["Banano", "Nueces", "Avena"], "Licúa banano con avena y termina con nueces."),
            ("Yogur griego con manzana y nueces", ["Yogur griego", "Manzana", "Nueces"], "Sirve manzana sobre yogur griego con nueces."),
            ("Tostadas integrales con palta y atún", ["Atún", "Pan integral", "Palta"], "Unta palta sobre pan integral y corona con atún."),
            ("Copa de yogur, frutos rojos y nueces", ["Frutos rojos", "Yogur griego", "Nueces"], "Alterna capas de yogur, frutos rojos y nueces."),
        ],
    },
    "Alta proteína": {
        "DESAYUNO": [
            ("Revuelto de claras y huevo con avena", ["Claras de huevo", "Huevos", "Avena", "Yogur griego"], "Cuaja claras y huevo con avena suave y acompaña con yogur."),
            ("Bowl proteico de yogur y frutos rojos", ["Yogur griego", "Avena", "Frutos rojos", "Semillas de chía"], "Mezcla yogur, avena y chía y corona con frutos rojos."),
            ("Tostadas integrales con huevos y queso", ["Huevos", "Pan integral", "Queso", "Café"], "Sirve los huevos con queso sobre pan integral y café."),
            ("Claras salteadas con espinaca y palta", ["Claras de huevo", "Espinaca", "Pan integral", "Palta"], "Saltea espinaca con claras y acompaña con pan y palta."),
            ("Avena licuada con leche y claras", ["Avena", "Leche", "Claras de huevo", "Banano"], "Integra avena, leche y banano con cocción suave."),
            ("Huevos duros con yogur y manzana", ["Huevos", "Yogur griego", "Manzana", "Nueces"], "Acompaña los huevos con yogur, manzana y nueces."),
            ("Quinoa tibia con claras y verduras", ["Claras de huevo", "Quinoa", "Verdura", "Café"], "Mezcla quinoa caliente con claras y verduras."),
        ],
        "ALMUERZO": [
            ("Pechuga con arroz integral y brócoli", ["Pechuga de pollo", "Arroz integral", "Brócoli", "Aceite de oliva"], "Plancha la pechuga y sírvela con arroz integral y brócoli."),
            ("Carne magra con quinoa y espinaca", ["Carne", "Quinoa", "Espinaca", "Aceite de oliva"], "Saltea carne con espinaca y acompaña con quinoa."),
            ("Ensalada alta en proteína de atún", ["Atún", "Arroz integral", "Ensalada", "Palta"], "Combina atún, arroz integral, ensalada y palta."),
            ("Pasta proteica con pollo y brócoli", ["Pechuga de pollo", "Pasta", "Brócoli", "Queso"], "Mezcla pasta con pollo, brócoli y queso."),
            ("Salmón con arroz y verduras", ["Salmón", "Arroz", "Verdura", "Aceite de oliva"], "Sella el salmón y sírvelo con arroz y verduras."),
            ("Pollo y lentejas con ensalada", ["Pollo", "Lentejas", "Ensalada", "Aceite de oliva"], "Une pollo con lentejas y ensalada."),
            ("Carne con arroz integral y palta", ["Carne", "Arroz integral", "Brócoli", "Palta"], "Acompaña la carne con arroz integral, brócoli y palta."),
        ],
        "CENA": [
            ("Salmón al horno con verdura y quinoa", ["Salmón", "Verdura", "Quinoa"], "Hornea el salmón y sírvelo con verduras y quinoa."),
            ("Pechuga con brócoli al aceite", ["Pechuga de pollo", "Brócoli", "Aceite de oliva"], "Dora la pechuga y acompaña con brócoli."),
            ("Pescado con espinaca y arroz integral", ["Pescado", "Espinaca", "Arroz integral"], "Plancha el pescado con espinaca y arroz."),
            ("Atún gratinado con verduras y queso", ["Atún", "Verdura", "Queso"], "Mezcla atún con verduras y queso."),
            ("Bowl nocturno de pollo y quinoa", ["Pechuga de pollo", "Ensalada", "Quinoa"], "Sirve pollo sobre quinoa y ensalada."),
            ("Pescado con brócoli y palta", ["Pescado", "Brócoli", "Palta"], "Acompaña el pescado con brócoli y palta."),
            ("Revuelto de huevos y claras con espinaca", ["Huevos", "Claras de huevo", "Espinaca"], "Cuaja huevos y claras con espinaca."),
        ],
        "MERIENDAS": [
            ("Yogur griego, atún ligero y manzana", ["Yogur griego", "Atún", "Manzana"], "Combina yogur con manzana y reserva atún para salado."),
            ("Queso con frutos rojos y nueces", ["Queso", "Frutos rojos", "Nueces"], "Plato rápido de queso, frutos rojos y nueces."),
            ("Yogur con chía y banano", ["Yogur griego", "Semillas de chía", "Banano"], "Mezcla yogur y chía con banano."),
            ("Atún con ensalada y palta", ["Atún", "Ensalada", "Palta"], "Ensalada exprés de atún con palta."),
            ("Avena con leche y manzana", ["Leche", "Avena", "Manzana"], "Tazón tibio de avena con leche y manzana."),
            ("Yogur con nueces y café", ["Yogur griego", "Nueces", "Café"], "Yogur griego con nueces y café."),
            ("Queso con claras cocidas", ["Queso", "Claras de huevo", "Manzana"], "Snack proteico de queso, claras y manzana."),
        ],
    },
    "Vegetariana": {
        "DESAYUNO": [
            ("Avena con leche, huevo y banano", ["Huevos", "Avena", "Leche", "Banano"], "Avena con leche y banano acompañada de huevo."),
            ("Yogur con frutos rojos y pan integral", ["Yogur griego", "Frutos rojos", "Pan integral", "Café"], "Yogur con frutos rojos, pan tostado y café."),
            ("Huevos con queso y palta", ["Huevos", "Queso", "Palta", "Pan"], "Revuelto con queso sobre pan y palta."),
            ("Avena con chía, manzana y leche", ["Avena", "Semillas de chía", "Manzana", "Leche"], "Avena remojada con chía, leche y manzana."),
            ("Morocho con leche y nueces", ["Morocho", "Leche", "Nueces", "Pan"], "Morocho caliente con leche y nueces."),
            ("Omelette de espinaca y queso", ["Huevos", "Espinaca", "Queso", "Pan integral"], "Tortilla de espinaca y queso con pan."),
            ("Yogur con banano y avena", ["Yogur griego", "Banano", "Avena", "Café"], "Yogur cremoso con avena y banano."),
        ],
        "ALMUERZO": [
            ("Lentejas con arroz integral y queso", ["Lentejas", "Arroz integral", "Ensalada", "Queso"], "Lentejas con arroz integral, ensalada y queso."),
            ("Garbanzos con quinoa y verduras", ["Garbanzos", "Quinoa", "Verdura", "Aceite de oliva"], "Garbanzos salteados con quinoa y verduras."),
            ("Frijoles con arroz, palta y ensalada", ["Frijoles", "Arroz", "Palta", "Ensalada"], "Plato de frijoles, arroz y palta."),
            ("Tofu al wok con pasta y brócoli", ["Tofu", "Pasta", "Brócoli", "Aceite de oliva"], "Tofu dorado con pasta y brócoli."),
            ("Lentejas con quinoa y espinaca", ["Lentejas", "Quinoa", "Espinaca", "Queso"], "Quinoa con lentejas, espinaca y queso."),
            ("Garbanzos con arroz y nueces", ["Garbanzos", "Arroz integral", "Ensalada", "Nueces"], "Garbanzos con arroz, ensalada y nueces."),
            ("Frijoles con quinoa y verduras", ["Frijoles", "Quinoa", "Verdura", "Aceite de oliva"], "Frijoles suaves sobre quinoa y verduras."),
        ],
        "CENA": [
            ("Tofu con verduras y quinoa", ["Tofu", "Verdura", "Quinoa", "Aceite de oliva"], "Tofu salteado con verduras y quinoa."),
            ("Tortilla de brócoli y queso", ["Huevos", "Brócoli", "Queso", "Aceite de oliva"], "Huevos con brócoli y queso."),
            ("Tempeh con espinaca y arroz integral", ["Tempeh", "Espinaca", "Arroz integral", "Aceite de oliva"], "Tempeh dorado con espinaca y arroz."),
            ("Ensalada con queso, pan y palta", ["Queso", "Ensalada", "Pan integral", "Palta"], "Ensalada fresca con queso, palta y pan."),
            ("Tofu con quinoa y chía", ["Tofu", "Ensalada", "Quinoa", "Semillas de chía"], "Bowl ligero de tofu y quinoa."),
            ("Huevos con verduras y pan", ["Huevos", "Verdura", "Pan", "Aceite de oliva"], "Revuelto de verduras con pan."),
            ("Tempeh con brócoli y quinoa", ["Tempeh", "Brócoli", "Quinoa", "Aceite de oliva"], "Tempeh con brócoli y quinoa."),
        ],
        "MERIENDAS": [
            ("Yogur con frutos rojos y nueces", ["Yogur griego", "Frutos rojos", "Nueces"], "Yogur con frutos rojos y nueces."),
            ("Manzana con queso y café", ["Manzana", "Queso", "Café"], "Manzana con queso y café."),
            ("Banano con chía y leche", ["Banano", "Semillas de chía", "Leche"], "Leche con chía y banano."),
            ("Yogur con palta y pan integral", ["Yogur griego", "Palta", "Pan integral"], "Tostada con palta y yogur."),
            ("Frutos rojos con avena y nueces", ["Frutos rojos", "Avena", "Nueces"], "Avena con frutos rojos y nueces."),
            ("Queso con manzana y chía", ["Queso", "Manzana", "Semillas de chía"], "Queso, manzana y chía."),
            ("Yogur con banano y café", ["Yogur griego", "Banano", "Café"], "Yogur con banano y café."),
        ],
    },
    "Vegana": {
        "DESAYUNO": [
            ("Avena con soya, chía y banano", ["Avena", "Bebida de soya", "Semillas de chía", "Banano"], "Avena con bebida de soya, chía y banano."),
            ("Pan integral con palta y almendra", ["Bebida de almendra", "Pan integral", "Palta", "Café"], "Tostadas con palta, café y almendra."),
            ("Avena con frutos rojos y nueces", ["Avena", "Frutos rojos", "Nueces", "Bebida de soya"], "Avena con soya, frutos rojos y nueces."),
            ("Quinoa dulce con banano", ["Quinoa", "Banano", "Bebida de almendra", "Semillas de chía"], "Quinoa cocida con banano y chía."),
            ("Tostadas con palta y semillas", ["Pan integral", "Palta", "Semillas de chía", "Café"], "Pan integral con palta, chía y café."),
            ("Avena con manzana y soya", ["Avena", "Manzana", "Bebida de soya", "Nueces"], "Avena tibia con manzana y nueces."),
            ("Soya con frutos rojos y pan", ["Bebida de soya", "Frutos rojos", "Pan integral", "Palta"], "Pan con palta y soya con frutos."),
        ],
        "ALMUERZO": [
            ("Garbanzos con arroz integral y ensalada", ["Garbanzos", "Arroz integral", "Ensalada", "Aceite de oliva"], "Garbanzos con arroz integral y ensalada."),
            ("Lentejas con quinoa y brócoli", ["Lentejas", "Quinoa", "Brócoli", "Aceite de oliva"], "Lentejas con quinoa y brócoli."),
            ("Frijoles con arroz y palta", ["Frijoles", "Arroz", "Palta", "Ensalada"], "Frijoles con arroz, ensalada y palta."),
            ("Tofu con arroz integral y espinaca", ["Tofu", "Arroz integral", "Espinaca", "Aceite de oliva"], "Tofu salteado con espinaca y arroz."),
            ("Tempeh con quinoa y verduras", ["Tempeh", "Quinoa", "Verdura", "Aceite de oliva"], "Tempeh con quinoa y verduras."),
            ("Garbanzos con pasta y ensalada", ["Garbanzos", "Pasta", "Ensalada", "Aceite de oliva"], "Pasta con garbanzos y ensalada."),
            ("Lentejas y frijoles con palta", ["Lentejas", "Frijoles", "Arroz integral", "Palta"], "Legumbres con arroz y palta."),
        ],
        "CENA": [
            ("Tempeh con brócoli y quinoa", ["Tempeh", "Brócoli", "Quinoa"], "Tempeh con brócoli y quinoa."),
            ("Tofu con verduras y arroz integral", ["Tofu", "Verdura", "Arroz integral", "Aceite de oliva"], "Tofu con verduras y arroz integral."),
            ("Garbanzos con espinaca y ensalada", ["Garbanzos", "Espinaca", "Ensalada", "Aceite de oliva"], "Garbanzos sobre espinaca y ensalada."),
            ("Lentejas con brócoli y quinoa", ["Lentejas", "Brócoli", "Quinoa", "Aceite de oliva"], "Lentejas con quinoa y brócoli."),
            ("Tofu con ensalada, pan y palta", ["Tofu", "Ensalada", "Pan integral", "Palta"], "Tofu a la plancha con palta y pan."),
            ("Tempeh con verduras y chía", ["Tempeh", "Verdura", "Semillas de chía", "Aceite de oliva"], "Tempeh con verduras y semillas."),
            ("Frijoles con brócoli y quinoa", ["Frijoles", "Brócoli", "Quinoa", "Aceite de oliva"], "Frijoles con brócoli y quinoa."),
        ],
        "MERIENDAS": [
            ("Almendra, manzana y nueces", ["Bebida de almendra", "Manzana", "Nueces"], "Manzana con nueces y bebida de almendra."),
            ("Banano con chía y café", ["Banano", "Semillas de chía", "Café"], "Banano con chía y café."),
            ("Frutos rojos con soya y nueces", ["Frutos rojos", "Bebida de soya", "Nueces"], "Soya con frutos rojos y nueces."),
            ("Palta con pan y chía", ["Palta", "Pan integral", "Semillas de chía"], "Tostada con palta y chía."),
            ("Manzana con nueces", ["Manzana", "Nueces", "Bebida de almendra"], "Rodajas de manzana con nueces."),
            ("Soya con banano y avena", ["Bebida de soya", "Banano", "Avena"], "Batido ligero de soya, banano y avena."),
            ("Frutos rojos con chía y almendra", ["Frutos rojos", "Semillas de chía", "Bebida de almendra"], "Copa vegetal de chía y frutos rojos."),
        ],
    },
    "Pescetariana": {
        "DESAYUNO": [
            ("Huevos con pan integral y palta", ["Huevos", "Pan integral", "Palta", "Café"], "Pan integral con huevo, palta y café."),
            ("Yogur con avena y frutos rojos", ["Yogur griego", "Avena", "Frutos rojos", "Café"], "Yogur con avena y frutos rojos."),
            ("Huevos con queso y espinaca", ["Huevos", "Queso", "Espinaca", "Pan"], "Revuelto con queso y espinaca con pan."),
            ("Avena con leche, banano y nueces", ["Avena", "Leche", "Banano", "Nueces"], "Avena con leche, banano y nueces."),
            ("Huevos con palta y chía", ["Huevos", "Palta", "Semillas de chía", "Café"], "Huevos con palta y semillas."),
            ("Yogur con manzana y pan", ["Yogur griego", "Manzana", "Pan integral", "Café"], "Yogur con manzana y pan integral."),
            ("Huevos con frutos rojos y leche", ["Huevos", "Frutos rojos", "Leche", "Avena"], "Desayuno con avena, leche y huevos."),
        ],
        "ALMUERZO": [
            ("Atún con arroz integral y ensalada", ["Atún", "Arroz integral", "Ensalada", "Aceite de oliva"], "Atún con arroz integral y ensalada."),
            ("Salmón con quinoa y brócoli", ["Salmón", "Quinoa", "Brócoli", "Aceite de oliva"], "Salmón con quinoa y brócoli."),
            ("Pescado con arroz, verduras y palta", ["Pescado", "Arroz", "Verdura", "Palta"], "Pescado con arroz, verduras y palta."),
            ("Atún con pasta y espinaca", ["Atún", "Pasta", "Espinaca", "Aceite de oliva"], "Pasta con atún y espinaca."),
            ("Salmón con lentejas y ensalada", ["Salmón", "Lentejas", "Ensalada", "Aceite de oliva"], "Salmón con lentejas y ensalada."),
            ("Pescado con quinoa y brócoli", ["Pescado", "Quinoa", "Brócoli", "Aceite de oliva"], "Pescado con quinoa y brócoli."),
            ("Atún con garbanzos y palta", ["Atún", "Garbanzos", "Ensalada", "Palta"], "Ensalada de atún, garbanzos y palta."),
        ],
        "CENA": [
            ("Salmón con verduras y quinoa", ["Salmón", "Verdura", "Quinoa"], "Salmón con verduras y quinoa."),
            ("Pescado con espinaca y arroz integral", ["Pescado", "Espinaca", "Arroz integral", "Aceite de oliva"], "Pescado con espinaca y arroz."),
            ("Atún con brócoli y palta", ["Atún", "Brócoli", "Palta", "Aceite de oliva"], "Atún con brócoli y palta."),
            ("Salmón con ensalada y pan", ["Salmón", "Ensalada", "Pan integral", "Aceite de oliva"], "Salmón con ensalada y pan."),
            ("Pescado con verduras y chía", ["Pescado", "Verdura", "Semillas de chía", "Aceite de oliva"], "Pescado con verduras y aceite."),
            ("Atún con espinaca y quinoa", ["Atún", "Espinaca", "Quinoa", "Aceite de oliva"], "Atún con quinoa y espinaca."),
            ("Salmón con brócoli y ensalada", ["Salmón", "Brócoli", "Ensalada", "Aceite de oliva"], "Salmón con brócoli y ensalada."),
        ],
        "MERIENDAS": [
            ("Copa marina de yogur y frutos rojos", ["Yogur griego", "Frutos rojos"], "Yogur con frutos rojos."),
            ("Atún con palta y pan integral", ["Atún", "Palta", "Pan integral"], "Tostadas con atún y palta."),
            ("Manzana con nueces y café", ["Manzana", "Nueces", "Café"], "Manzana con nueces y café."),
            ("Yogur con banano y chía", ["Yogur griego", "Banano", "Semillas de chía"], "Yogur con banano y chía."),
            ("Queso con frutos rojos y nueces", ["Queso", "Frutos rojos", "Nueces"], "Queso, frutos rojos y nueces."),
            ("Atún con ensalada y aceite", ["Atún", "Ensalada", "Aceite de oliva"], "Atún con ensalada fresca."),
            ("Yogur con manzana y nueces", ["Yogur griego", "Manzana", "Nueces"], "Yogur con manzana y nueces."),
        ],
    },
    "Low carb": {
        "DESAYUNO": [
            ("Huevos con palta, queso y café", ["Huevos", "Palta", "Queso", "Café"], "Huevos con palta, queso y café."),
            ("Huevos con espinaca y aceite", ["Huevos", "Espinaca", "Aceite de oliva", "Café"], "Revuelto de espinaca y café."),
            ("Yogur con chía y nueces", ["Yogur griego", "Semillas de chía", "Nueces", "Café"], "Yogur con chía y nueces."),
            ("Huevos con brócoli y queso", ["Huevos", "Brócoli", "Queso", "Aceite de oliva"], "Tortilla de brócoli y queso."),
            ("Palta con queso y chía", ["Palta", "Queso", "Semillas de chía", "Café"], "Palta, queso y chía."),
            ("Huevos con atún y ensalada", ["Huevos", "Atún", "Ensalada", "Aceite de oliva"], "Ensalada con huevo y atún."),
            ("Yogur con palta y nueces", ["Yogur griego", "Palta", "Nueces", "Café"], "Yogur, palta y nueces."),
        ],
        "ALMUERZO": [
            ("Carne con brócoli y espinaca", ["Carne", "Brócoli", "Espinaca", "Aceite de oliva"], "Carne con brócoli y espinaca."),
            ("Pechuga con ensalada y palta", ["Pechuga de pollo", "Ensalada", "Palta", "Aceite de oliva"], "Pollo con ensalada y palta."),
            ("Salmón con brócoli y espinaca", ["Salmón", "Brócoli", "Espinaca", "Aceite de oliva"], "Salmón con vegetales verdes."),
            ("Carne con verduras y queso", ["Carne", "Verdura", "Queso", "Aceite de oliva"], "Carne con verduras y queso."),
            ("Pescado con ensalada y brócoli", ["Pescado", "Ensalada", "Brócoli", "Aceite de oliva"], "Pescado con ensalada y brócoli."),
            ("Pollo con espinaca y palta", ["Pollo", "Espinaca", "Palta", "Aceite de oliva"], "Pollo con espinaca y palta."),
            ("Carne con ensalada y verduras", ["Carne", "Ensalada", "Verdura", "Aceite de oliva"], "Carne asada con vegetales."),
        ],
        "CENA": [
            ("Pescado con ensalada y aceite", ["Pescado", "Ensalada", "Aceite de oliva"], "Pescado con ensalada fresca."),
            ("Salmón con brócoli", ["Salmón", "Brócoli", "Aceite de oliva"], "Salmón con brócoli."),
            ("Huevos con espinaca y queso", ["Huevos", "Espinaca", "Queso", "Aceite de oliva"], "Tortilla de espinaca y queso."),
            ("Atún con ensalada y palta", ["Atún", "Ensalada", "Palta", "Aceite de oliva"], "Atún con ensalada y palta."),
            ("Pechuga con brócoli", ["Pechuga de pollo", "Brócoli", "Aceite de oliva"], "Pechuga con brócoli."),
            ("Pescado con verduras y palta", ["Pescado", "Verdura", "Palta", "Aceite de oliva"], "Pescado con verduras y palta."),
            ("Salmón con espinaca", ["Salmón", "Espinaca", "Aceite de oliva"], "Salmón con espinaca."),
        ],
        "MERIENDAS": [
            ("Yogur griego con nueces", ["Yogur griego", "Nueces"], "Yogur con nueces."),
            ("Queso con palta", ["Queso", "Palta", "Aceite de oliva"], "Queso y palta."),
            ("Huevos con ensalada y café", ["Huevos", "Ensalada", "Café"], "Huevos con ensalada y café."),
            ("Nueces con chía y café", ["Nueces", "Semillas de chía", "Café"], "Nueces y chía con café."),
            ("Yogur con espinaca y nueces", ["Yogur griego", "Espinaca", "Nueces"], "Yogur con nueces y espinaca."),
            ("Queso con atún", ["Queso", "Atún", "Aceite de oliva"], "Queso con atún."),
            ("Palta con nueces y café", ["Palta", "Nueces", "Café"], "Palta y nueces con café."),
        ],
    },
    "Keto": {
        "DESAYUNO": [
            ("Huevos, palta, queso y aceite", ["Huevos", "Palta", "Queso", "Aceite de oliva"], "Desayuno keto con huevo, palta y queso."),
            ("Huevos con espinaca y nueces", ["Huevos", "Espinaca", "Nueces", "Aceite de oliva"], "Revuelto con espinaca y nueces."),
            ("Palta y queso con café", ["Palta", "Queso", "Aceite de oliva", "Café"], "Palta con queso y café."),
            ("Huevos con brócoli y aceite", ["Huevos", "Brócoli", "Aceite de oliva", "Café"], "Huevos con brócoli."),
            ("Queso, nueces y chía", ["Queso", "Nueces", "Semillas de chía", "Café"], "Snack keto con café."),
            ("Huevos con salmón y palta", ["Huevos", "Salmón", "Palta", "Aceite de oliva"], "Huevos con salmón y palta."),
            ("Espinaca, queso y nueces", ["Espinaca", "Queso", "Nueces", "Aceite de oliva"], "Espinaca salteada con queso y nueces."),
        ],
        "ALMUERZO": [
            ("Carne con espinaca y aceite", ["Carne", "Espinaca", "Aceite de oliva"], "Carne con espinaca."),
            ("Salmón con brócoli y palta", ["Salmón", "Brócoli", "Palta", "Aceite de oliva"], "Salmón con brócoli y palta."),
            ("Pechuga con espinaca y queso", ["Pechuga de pollo", "Espinaca", "Queso", "Aceite de oliva"], "Pollo con espinaca y queso."),
            ("Carne con brócoli y palta", ["Carne", "Brócoli", "Palta", "Aceite de oliva"], "Carne con brócoli y palta."),
            ("Pescado con espinaca", ["Pescado", "Espinaca", "Aceite de oliva"], "Pescado con espinaca."),
            ("Carne con queso y ensalada", ["Carne", "Queso", "Ensalada", "Aceite de oliva"], "Carne con queso y ensalada."),
            ("Salmón con espinaca y palta", ["Salmón", "Espinaca", "Palta", "Aceite de oliva"], "Salmón con espinaca y palta."),
        ],
        "CENA": [
            ("Salmón con brócoli", ["Salmón", "Brócoli", "Aceite de oliva"], "Salmón con brócoli."),
            ("Carne con espinaca y palta", ["Carne", "Espinaca", "Palta", "Aceite de oliva"], "Carne con espinaca y palta."),
            ("Pescado con queso", ["Pescado", "Queso", "Aceite de oliva"], "Pescado con queso."),
            ("Huevos con palta y espinaca", ["Huevos", "Palta", "Espinaca", "Aceite de oliva"], "Huevos con palta y espinaca."),
            ("Salmón con ensalada", ["Salmón", "Ensalada", "Aceite de oliva"], "Salmón con ensalada."),
            ("Carne con brócoli", ["Carne", "Brócoli", "Aceite de oliva"], "Carne con brócoli."),
            ("Pescado con palta", ["Pescado", "Palta", "Aceite de oliva"], "Pescado con palta."),
        ],
        "MERIENDAS": [
            ("Nueces y queso", ["Nueces", "Queso"], "Nueces con queso."),
            ("Palta con aceite de oliva", ["Palta", "Aceite de oliva"], "Palta con aceite."),
            ("Queso y chía", ["Queso", "Semillas de chía"], "Queso con chía."),
            ("Nueces y espinaca", ["Nueces", "Espinaca", "Aceite de oliva"], "Nueces y espinaca."),
            ("Huevos y queso", ["Huevos", "Queso"], "Huevos con queso."),
            ("Palta y nueces", ["Palta", "Nueces"], "Palta y nueces."),
            ("Queso con aceite", ["Queso", "Aceite de oliva"], "Queso con aceite."),
        ],
    },
    "Paleo": {
        "DESAYUNO": [
            ("Huevos con palta, banano y café", ["Huevos", "Palta", "Banano", "Café"], "Huevos con palta, banano y café."),
            ("Huevos con frutos rojos y nueces", ["Huevos", "Frutos rojos", "Nueces", "Café"], "Huevos con frutos rojos y nueces."),
            ("Banano, nueces y chía", ["Banano", "Nueces", "Semillas de chía", "Café"], "Banano con nueces y chía."),
            ("Huevos con espinaca y palta", ["Huevos", "Espinaca", "Palta", "Aceite de oliva"], "Revuelto paleo con palta."),
            ("Manzana con nueces y huevos", ["Manzana", "Nueces", "Huevos", "Café"], "Huevos con manzana y nueces."),
            ("Huevos con brócoli y palta", ["Huevos", "Brócoli", "Palta", "Café"], "Huevos con brócoli y palta."),
            ("Frutos rojos con palta y nueces", ["Frutos rojos", "Palta", "Nueces", "Café"], "Frutos rojos, palta y nueces."),
        ],
        "ALMUERZO": [
            ("Pechuga con verduras", ["Pechuga de pollo", "Verdura", "Aceite de oliva"], "Pollo con verduras."),
            ("Carne con brócoli y palta", ["Carne", "Brócoli", "Palta", "Aceite de oliva"], "Carne con brócoli y palta."),
            ("Salmón con espinaca", ["Salmón", "Espinaca", "Aceite de oliva"], "Salmón con espinaca."),
            ("Pechuga con ensalada y banano", ["Pechuga de pollo", "Ensalada", "Banano", "Aceite de oliva"], "Pollo con ensalada y banano."),
            ("Carne con verduras y frutos rojos", ["Carne", "Verdura", "Frutos rojos", "Aceite de oliva"], "Carne con verduras y frutos rojos."),
            ("Pescado con brócoli y palta", ["Pescado", "Brócoli", "Palta", "Aceite de oliva"], "Pescado con brócoli y palta."),
            ("Pollo con espinaca y manzana", ["Pollo", "Espinaca", "Manzana", "Aceite de oliva"], "Pollo con espinaca y manzana."),
        ],
        "CENA": [
            ("Salmón con espinaca y frutos rojos", ["Salmón", "Espinaca", "Frutos rojos"], "Salmón con espinaca y frutos rojos."),
            ("Pescado con verduras", ["Pescado", "Verdura", "Aceite de oliva"], "Pescado con verduras."),
            ("Pechuga con brócoli y palta", ["Pechuga de pollo", "Brócoli", "Palta"], "Pollo con brócoli y palta."),
            ("Carne con espinaca", ["Carne", "Espinaca", "Aceite de oliva"], "Carne con espinaca."),
            ("Salmón con verduras y nueces", ["Salmón", "Verdura", "Nueces"], "Salmón con verduras y nueces."),
            ("Pescado con brócoli", ["Pescado", "Brócoli", "Aceite de oliva"], "Pescado con brócoli."),
            ("Pollo con espinaca y frutos rojos", ["Pollo", "Espinaca", "Frutos rojos"], "Pollo con espinaca y frutos rojos."),
        ],
        "MERIENDAS": [
            ("Nueces y manzana", ["Nueces", "Manzana"], "Nueces con manzana."),
            ("Banano y chía", ["Banano", "Semillas de chía"], "Banano con chía."),
            ("Frutos rojos y nueces", ["Frutos rojos", "Nueces"], "Frutos rojos con nueces."),
            ("Palta y manzana", ["Palta", "Manzana"], "Palta y manzana."),
            ("Nueces y chía", ["Nueces", "Semillas de chía"], "Nueces con chía."),
            ("Banano y café", ["Banano", "Café"], "Banano con café."),
            ("Frutos rojos y palta", ["Frutos rojos", "Palta"], "Frutos rojos con palta."),
        ],
    },
}

DIETAS_INGREDIENTES_BASE = {
    dieta: {mom: variantes[0][1] for mom, variantes in momentos.items()}
    for dieta, momentos in RECETAS_SEMANALES.items()
}

OFFSETS_MOMENTO = {
    "DESAYUNO": 0,
    "ALMUERZO": 1,
    "CENA": 2,
    "MERIENDAS": 3,
}

SUSTITUCIONES_RESTRICCION = {
    "lacteos": {"Leche": "Bebida de soya", "Yogur griego": "Semillas de chía", "Queso": "Palta"},
    "huevo": {"Huevos": "Tofu", "Claras de huevo": "Lentejas"},
    "frutos_secos": {"Nueces": "Semillas de chía", "Bebida de almendra": "Bebida de soya"},
    "pescado": {"Pescado": "Pechuga de pollo", "Atún": "Lentejas", "Salmón": "Carne"},
    "gluten": {"Pan integral": "Arroz", "Pan": "Quinoa", "Pasta": "Arroz integral", "Avena": "Quinoa"},
    "legumbres": {"Lentejas": "Quinoa", "Frijoles": "Arroz", "Garbanzos": "Verdura", "Tofu": "Huevos", "Tempeh": "Pescado"},
    "palta": {"Palta": "Aceite de oliva"},
}


def _normalizar_dieta_clave(dieta: str) -> str:
    d = str(dieta or "").strip().lower()
    mapa = {
        "omnívora": "Omnívora", "omnivora": "Omnívora", "cualquier cosa": "Omnívora",
        "alta proteína": "Alta proteína", "alta proteina": "Alta proteína",
        "vegetariana": "Vegetariana", "vegana": "Vegana", "pescetariana": "Pescetariana",
        "low carb": "Low carb", "keto": "Keto", "keto / low carb": "Keto", "paleo": "Paleo",
    }
    return mapa.get(d, "Omnívora")


def _factor_porcion_persona(peso_kg, estatura_cm, edad, sexo, objetivo, estrategia, actividad) -> float:
    base_sexo = 1.06 if "hombre" in str(sexo or "").lower() else 0.92
    base_peso = float(peso_kg or 70.0) / 70.0
    base_est = float(estatura_cm or 170.0) / 170.0
    edad_i = int(edad or 30)
    mult_edad = 1.04 if edad_i < 25 else (0.94 if edad_i > 55 else 1.0)
    obj_l = str(objetivo or "").lower()
    mult_obj = 1.18 if ("ganar" in obj_l or "masa" in obj_l) else (0.86 if ("reducir" in obj_l or "perder" in obj_l or "grasa" in obj_l) else 1.0)
    act_l = str(actividad or "").lower()
    mult_act = 1.12 if "intensa" in act_l else (1.05 if "moderada" in act_l else (1.02 if "ligera" in act_l else 0.96))
    est_l = str(estrategia or "").lower()
    mult_est = 1.05 if ("alta proteína" in est_l or "alta proteina" in est_l) else 1.0
    return round(max(0.55, min(2.10, ((base_peso * 0.65) + (base_est * 0.35)) * base_sexo * mult_edad * mult_obj * mult_act * mult_est)), 2)


def _restricciones_activas_tags(restricciones_txt: str):
    raw = [x.strip().lower() for x in str(restricciones_txt or "").split(",") if x.strip() and x.strip().lower() != "ninguna"]
    tags, extras = set(), []
    for r in raw:
        if "láct" in r or "lact" in r:
            tags.add("lacteos")
        elif "huevo" in r:
            tags.add("huevo")
        elif "frutos secos" in r or "nuez" in r or "almendra" in r:
            tags.add("frutos_secos")
        elif "marisco" in r or "pescado" in r or "atún" in r or "salmón" in r:
            tags.add("pescado")
        elif "gluten" in r or "trigo" in r or "pan" in r:
            tags.add("gluten")
        elif "legumbre" in r or "frijol" in r or "lenteja" in r or "garbanzo" in r:
            tags.add("legumbres")
        elif "palta" in r or "aguacate" in r:
            tags.add("palta")
        else:
            extras.append(r)
    return tags, extras


def _adaptar_ingrediente_a_persona(nombre: str, dieta: str, restricciones_txt: str) -> str:
    dieta_k = _normalizar_dieta_clave(dieta)
    tags_restr, extras_restr = _restricciones_activas_tags(restricciones_txt)
    nom_l = str(nombre or "").strip().lower()
    actual = str(nombre or "").strip()
    if dieta_k == "Vegana":
        if any(k in nom_l for k in ("pollo", "carne", "res", "cerdo", "pescado", "atún", "salmón", "huevo", "claras", "yogur", "queso", "leche")):
            actual = "Tofu" if any(k in nom_l for k in ("pollo", "carne", "huevo")) else "Bebida de soya"
    elif dieta_k == "Vegetariana":
        if any(k in nom_l for k in ("pollo", "carne", "res", "cerdo", "pescado", "atún", "salmón")):
            actual = "Lentejas"
    elif dieta_k == "Pescetariana":
        if any(k in nom_l for k in ("pollo", "carne", "res", "cerdo")):
            actual = "Salmón"
    elif dieta_k in ("Keto", "Low carb"):
        if any(k in nom_l for k in ("arroz", "pasta", "pan", "morocho", "avena", "banano")):
            actual = "Brócoli" if dieta_k == "Keto" else "Quinoa"
    for tag in tags_restr:
        for origen, reemplazo in SUSTITUCIONES_RESTRICCION.get(tag, {}).items():
            if origen.lower() in actual.lower():
                actual = reemplazo
                break
    for ex in extras_restr:
        if ex and ex in actual.lower():
            actual = "Verdura"
    return actual


def _buscar_cfg_ingrediente(nombre: str):
    nom_l = str(nombre or "").strip().lower()
    if nom_l in CATALOGO_INGREDIENTES:
        return CATALOGO_INGREDIENTES[nom_l]
    for clave, cfg in CATALOGO_INGREDIENTES.items():
        if clave in nom_l:
            return cfg
    return None


def _estimar_ingrediente_persona(nombre: str, persona: dict, cantidad_previa: str = "", kcal_fija=None, precio_fijo=None) -> dict:
    nom_adaptado = _adaptar_ingrediente_a_persona(nombre, persona.get("dieta", "Omnívora"), persona.get("restricciones", "Ninguna"))
    factor = _factor_porcion_persona(
        persona.get("peso_kg", 70.0), persona.get("estatura_cm", 170.0), persona.get("edad", 30),
        persona.get("sexo", "Hombre"), persona.get("objetivo", "Mantener peso"),
        persona.get("estrategia", "Equilibrado"), persona.get("actividad", "Moderada"),
    )
    cfg = _buscar_cfg_ingrediente(nom_adaptado)
    if cfg:
        unidad = cfg["unidad"]
        if unidad in ("ud", "porción"):
            cant_num = max(1, round(cfg["base"] * factor))
            cant_str = f"{cant_num} {unidad}{'s' if cant_num > 1 and unidad == 'ud' else ''}"
            kcal_est = int(kcal_fija) if kcal_fija is not None else round(cant_num * cfg.get("kcal_ud", 100))
            precio_est = float(precio_fijo) if precio_fijo is not None else round(cant_num * cfg.get("precio_ud", 0.5), 2)
        elif unidad == "ml":
            cant_num = max(10, round((cfg["base"] * factor) / 10) * 10)
            cant_str = f"{cant_num} ml"
            kcal_est = int(kcal_fija) if kcal_fija is not None else round((cant_num / 100.0) * cfg.get("kcal_100ml", 60))
            precio_est = float(precio_fijo) if precio_fijo is not None else round((cant_num / 100.0) * cfg.get("precio_100ml", 0.25), 2)
        else:
            cant_num = max(5, round((cfg["base"] * factor) / 5) * 5)
            cant_str = f"{cant_num} g"
            kcal_est = int(kcal_fija) if kcal_fija is not None else round((cant_num / 100.0) * cfg.get("kcal_100g", 140))
            precio_est = float(precio_fijo) if precio_fijo is not None else round((cant_num / 100.0) * cfg.get("precio_100g", 0.45), 2)
    else:
        cant_num = max(50, round((120 * factor) / 5) * 5)
        cant_str = f"{cant_num} g"
        kcal_est = int(kcal_fija) if kcal_fija is not None else round(cant_num * 1.4)
        precio_est = float(precio_fijo) if precio_fijo is not None else round((cant_num / 100.0) * 0.50, 2)
    return {
        "nombre": nom_adaptado,
        "cantidad": cantidad_previa.strip() if cantidad_previa else cant_str,
        "kcal": int(kcal_est),
        "precio": round(float(precio_est), 2),
        "img": _imagen_ingrediente_uri(nom_adaptado),
    }


def _parsear_valor_unidad(cant_str: str):
    partes = str(cant_str or "").strip().split()
    if len(partes) >= 2:
        try:
            return float(partes[0].replace(",", ".")), " ".join(partes[1:])
        except ValueError:
            pass
    return None, str(cant_str or "").strip()


def _normalizar_item_compra(item, idx: int = 0) -> dict:
    if isinstance(item, dict):
        nombre = str(item.get("nombre") or item.get("Nombre_ing") or item.get("producto") or item.get("item") or "").strip()
        return {
            "id": item.get("id") or f"item_{idx}_{hash(nombre + str(idx))}",
            "nombre": nombre or "Alimento",
            "cantidad": str(item.get("cantidad", item.get("Cantidad", ""))).strip(),
            "kcal": item.get("kcal", None),
            "precio": item.get("precio", None),
        }
    texto = str(item).strip()
    return {"id": f"item_{idx}_{hash(texto + str(idx))}", "nombre": texto or "Alimento", "cantidad": "", "kcal": None, "precio": None}


def _normalizar_lista_compra(lista_raw) -> list[dict]:
    if not isinstance(lista_raw, list):
        return []
    return [n for idx, it in enumerate(lista_raw) if (n := _normalizar_item_compra(it, idx))["nombre"]]


def _fusionar_en_lista_compra(lista_actual: list[dict], nuevos_items: list[dict]) -> list[dict]:
    resultado = [dict(x) for x in _normalizar_lista_compra(lista_actual)]
    indice_por_nombre = {item["nombre"].strip().lower(): i for i, item in enumerate(resultado)}
    for nuevo in nuevos_items:
        clave = nuevo["nombre"].strip().lower()
        if not clave:
            continue
        if clave in indice_por_nombre:
            existente = resultado[indice_por_nombre[clave]]
            val_a, uni_a = _parsear_valor_unidad(existente.get("cantidad", ""))
            val_b, uni_b = _parsear_valor_unidad(nuevo.get("cantidad", ""))
            if val_a is not None and val_b is not None and uni_a == uni_b:
                suma = val_a + val_b
                existente["cantidad"] = f"{int(suma) if suma.is_integer() else round(suma, 1)} {uni_a}"
            existente["kcal"] = int(existente.get("kcal") or 0) + int(nuevo.get("kcal") or 0)
            existente["precio"] = round(float(existente.get("precio") or 0.0) + float(nuevo.get("precio") or 0.0), 2)
        else:
            st.session_state.compra_contador += 1
            resultado.append({
                "id": nuevo.get("id") or f"ing_{st.session_state.compra_contador}_{hash(clave)}",
                "nombre": nuevo["nombre"].strip(),
                "cantidad": nuevo.get("cantidad", ""),
                "kcal": int(nuevo.get("kcal") or 0),
                "precio": round(float(nuevo.get("precio") or 0.0), 2),
            })
            indice_por_nombre[clave] = len(resultado) - 1
    return resultado


def _persistir_lista_compra(lista_items: list[dict]):
    normalizada = _normalizar_lista_compra(lista_items)
    st.session_state.lista_compra = normalizada
    if st.session_state.gmail_activo:
        try:
            guardar_lista_gmail(st.session_state.gmail_activo, [{"nombre": x["nombre"], "cantidad": x.get("cantidad", "")} for x in normalizada])
        except Exception:
            pass


# ==========================================
# 2. PERFIL Y NAVEGACIÓN
# ==========================================
_autenticado_olimpo = bool(st.session_state.get("autenticado", False)) and (
    st.session_state.get("auth_vista") != "cargando"
)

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
act_u = perfil_actual["Actividad"] if perfil_actual else temp_p.get("Actividad", "Moderada")
obj_u = perfil_actual["Objetivo"] if perfil_actual else temp_p.get("Objetivo", "Reducir grasa")
dieta_u = _normalizar_dieta_clave(perfil_actual["Dieta"] if perfil_actual else temp_p.get("Dieta", "Omnívora"))
restr_u = perfil_actual["Restricciones"] if perfil_actual else temp_p.get("Restricciones", "Ninguna")
pres_u = float(st.session_state.presupuesto_num)
comidas_dia_u = int(st.session_state.comidas_dia_num)
est_mac_u = perfil_actual.get("Estrategia macros", st.session_state.estrategia_macros) if perfil_actual else st.session_state.estrategia_macros

persona_ctx = {
    "nombre": nombre_u, "edad": edad_u, "estatura_cm": est_u, "sexo": sexo_u,
    "peso_kg": peso_u, "actividad": act_u, "objetivo": obj_u, "dieta": dieta_u,
    "restricciones": restr_u, "estrategia": est_mac_u, "presupuesto": pres_u,
}

df_seg = cargar_seguimiento()
pesos_u = []
if st.session_state.gmail_activo and not df_seg.empty:
    sub_s = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
    if not sub_s.empty:
        pesos_u = [float(x) for x in pd.to_numeric(sub_s["Peso_kg"], errors="coerce").dropna().tolist()]
        if pesos_u:
            peso_u = pesos_u[-1]

_autenticado_olimpo = bool(st.session_state.get("autenticado", False)) and (
    st.session_state.get("auth_vista") != "cargando"
)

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
act_u = perfil_actual["Actividad"] if perfil_actual else temp_p.get("Actividad", "Moderada")
obj_u = perfil_actual["Objetivo"] if perfil_actual else temp_p.get("Objetivo", "Reducir grasa")
dieta_u = _normalizar_dieta_clave(perfil_actual["Dieta"] if perfil_actual else temp_p.get("Dieta", "Omnívora"))
restr_u = perfil_actual["Restricciones"] if perfil_actual else temp_p.get("Restricciones", "Ninguna")
pres_u = float(st.session_state.presupuesto_num)
comidas_dia_u = int(st.session_state.comidas_dia_num)
est_mac_u = perfil_actual.get("Estrategia macros", st.session_state.estrategia_macros) if perfil_actual else st.session_state.estrategia_macros

persona_ctx = {
    "nombre": nombre_u, "edad": edad_u, "estatura_cm": est_u, "sexo": sexo_u,
    "peso_kg": peso_u, "actividad": act_u, "objetivo": obj_u, "dieta": dieta_u,
    "restricciones": restr_u, "estrategia": est_mac_u, "presupuesto": pres_u,
}

df_seg = cargar_seguimiento()
pesos_u = []
if st.session_state.gmail_activo and not df_seg.empty:
    sub_s = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
    if not sub_s.empty:
        pesos_u = [float(x) for x in pd.to_numeric(sub_s["Peso_kg"], errors="coerce").dropna().tolist()]
        if pesos_u:
            peso_u = pesos_u[-1]
def calcular_plan_exacto_olimpo(perfil: dict, estrategia_macros: str = "Equilibrada") -> dict:
    peso = float(perfil.get("Peso (kg)", perfil.get("Peso", 70.0)) or 70.0)
    altura = float(perfil.get("Estatura (cm)", perfil.get("Altura", 170.0)) or 170.0)
    edad = int(perfil.get("Edad", 22) or 22)
    sexo = str(perfil.get("Sexo", "Hombre")).strip().lower()
    estructura = str(perfil.get("Estructura", "Mesomorfo")).strip().lower()
    actividad = str(perfil.get("Actividad", "Moderada")).strip().lower()
    objetivo = str(perfil.get("Objetivo", "Ponerse en forma")).strip().lower()

    if sexo.startswith("h"):
        tmb = (10.0 * peso) + (6.25 * altura) - (5.0 * edad) + 5.0
    elif sexo.startswith("m"):
        tmb = (10.0 * peso) + (6.25 * altura) - (5.0 * edad) - 161.0
    else:
        tmb = (10.0 * peso) + (6.25 * altura) - (5.0 * edad) - 78.0

    factores_act = {
        "sedentari": 1.2,
        "liger": 1.375,
        "moderad": 1.55,
        "alt": 1.725,
        "atleta": 1.9,
    }
    factor_act = next((v for k, v in factores_act.items() if k in actividad), 1.55)
    tdee = tmb * factor_act

    if "ecto" in estructura:
        factor_est = 1.05
    elif "endo" in estructura:
        factor_est = 0.95
    else:
        factor_est = 1.0

    tdee_ajustado = tdee * factor_est

    if any(k in objetivo for k in ("bajar", "defin", "perder", "reducir", "grasa")):
        delta_kcal = -400
    elif any(k in objetivo for k in ("ganar", "masa", "volumen")):
        delta_kcal = 300
    else:
        delta_kcal = 0

    kcal_meta = max(1200, int(round(tdee_ajustado + delta_kcal)))

    estrategia = str(estrategia_macros).strip().lower()
    if "alta" in estrategia and "prot" in estrategia:
        pct_p, pct_g = 0.35, 0.25
    elif "baja" in estrategia and "carb" in estrategia:
        pct_p, pct_g = 0.35, 0.35
    else:
        pct_p, pct_g = 0.25, 0.25

    proteina_g = max(int(round(peso * 1.6)), int(round((kcal_meta * pct_p) / 4.0)))
    grasas_g = max(int(round(peso * 0.6)), int(round((kcal_meta * pct_g) / 9.0)))

    kcal_restantes = max(0, kcal_meta - (proteina_g * 4 + grasas_g * 9))
    carbos_g = int(round(kcal_restantes / 4.0))
    fibra_g = max(25, int(round(kcal_meta / 1000.0 * 14)))
    kcal_reales = (proteina_g * 4) + (carbos_g * 4) + (grasas_g * 9)

    return {
        "tmb": round(tmb, 1),
        "tdee": round(tdee_ajustado, 1),
        "kcal": kcal_meta,
        "kcal_macros": kcal_reales,
        "proteina_g": proteina_g,
        "carbos_g": carbos_g,
        "grasa_g": grasas_g,
        "fibra_g": fibra_g,
    }

perfil_efectivo = dict(temp_p)
if perfil_actual:
    perfil_efectivo.update(perfil_actual)
perfil_efectivo.update({
    "Peso (kg)": peso_u,
    "Estatura (cm)": est_u,
    "Edad": edad_u,
    "Sexo": sexo_u,
    "Actividad": act_u,
    "Objetivo": obj_u,
})

macros_hoy = calcular_plan_exacto_olimpo(perfil_efectivo, estrategia_macros=est_mac_u)
st.session_state.kcal_meta_sesion = macros_hoy["kcal"]
st.session_state.macros_meta_sesion = {
    "proteina_g": macros_hoy["proteina_g"],
    "carbohidratos_g": macros_hoy["carbos_g"],
    "grasas_g": macros_hoy["grasa_g"],
}
kcal_meta, prot_meta, gras_meta, carb_meta, fibra_meta = (
    macros_hoy["kcal"], macros_hoy["proteina_g"], macros_hoy["grasa_g"], macros_hoy["carbos_g"], macros_hoy["fibra_g"]
)
_p = perfil_efectivo
_peso = float(_p.get("Peso (kg)") or _p.get("peso") or 70)
_est = float(_p.get("Estatura (cm)") or _p.get("estatura") or 170)
_edad = int(float(_p.get("Edad") or _p.get("edad") or 25))
_sexo = str(_p.get("Sexo") or _p.get("sexo") or "Hombre")
_act = str(_p.get("Actividad") or _p.get("actividad") or "Moderada")
_obj = str(_p.get("Objetivo") or _p.get("objetivo") or "Mantenimiento")

_tmb = (10 * _peso) + (6.25 * _est) - (5 * _edad) + (5 if _sexo.lower().startswith("h") else -161)
_mult = {"sedentaria": 1.2, "ligera": 1.375, "moderada": 1.55, "alta": 1.725, "intensa": 1.9}.get(_act.lower().split()[0], 1.55)
_tdee = _tmb * _mult
_delta = -400 if "perder" in _obj.lower() or "déficit" in _obj.lower() or "deficits" in _obj.lower() else (350 if "ganar" in _obj.lower() or "masa" in _obj.lower() or "volumen" in _obj.lower() else 0)
kcal_meta = max(1200, round(_tdee + _delta))

_est_txt = str(locals().get("estrategia_mac", "Balanceada")).lower()
if "alta" in _est_txt or "prote" in _est_txt:
    prot_meta = round(_peso * 2.0)
    gras_meta = round((kcal_meta * 0.25) / 9)
elif "baja" in _est_txt or "low" in _est_txt or "carb" in _est_txt:
    prot_meta = round(_peso * 1.8)
    gras_meta = round((kcal_meta * 0.35) / 9)
else:
    prot_meta = round(_peso * 1.6)
    gras_meta = round((kcal_meta * 0.28) / 9)

carb_meta = max(0, round((kcal_meta - (prot_meta * 4) - (gras_meta * 9)) / 4))
fibra_meta = max(14, round(kcal_meta / 1000 * 14))

macros_hoy = {
    "kcal": kcal_meta,
    "proteina_g": prot_meta,
    "carbos_g": carb_meta,
    "grasa_g": gras_meta,
    "fibra_g": fibra_meta,
}
st.session_state.kcal_meta_sesion = kcal_meta
st.session_state.macros_meta_sesion = {
    "proteinas_g": prot_meta,
    "carbohidratos_g": carb_meta,
    "grasas_g": gras_meta,
    "fibra_g": fibra_meta,
}
if _autenticado_olimpo:
    nav_cols = st.columns([1.05, 1.25, 1.25, 1.35, 1.1, 0.95])
    for i, (clave_sec, etiqueta_btn) in enumerate([
        ("Inicio", "⚡ Inicio"), ("Menú semanal", "🍴 Menú semanal"), ("Entrenamientos", "🏋️ Entrenamientos"),
        ("Lista de la compra", "🛒 Lista de la compra"), ("Progreso", "📈 Progreso"), ("Menú", "☰ Menú"),
    ]):
        with nav_cols[i]:
            if clave_sec == "Lista de la compra" and not (st.session_state.ver_lista_user or st.session_state.creador_ok):
                st.write("")
                continue
            es_activo = bool(st.session_state.cajon_menu_abierto) if clave_sec == "Menú" else (not st.session_state.cajon_menu_abierto and st.session_state.seccion_activa == clave_sec)
            if st.button(etiqueta_btn, key=f"nav_{clave_sec}", type="primary" if es_activo else "secondary", use_container_width=True):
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
                _sincronizar_url_sesion()
                st.rerun()


import hashlib
import json
import time
from datetime import date
from pathlib import Path
import streamlit as st

USUARIOS_DB_PATH = Path("olimpo_usuarios_db.json")


def _hash_password(password: str, salt: str = "olimpo_nutri_2026") -> str:
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def _cargar_usuarios_db() -> dict:
    if USUARIOS_DB_PATH.exists():
        try:
            return json.loads(USUARIOS_DB_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _guardar_usuarios_db(db: dict) -> None:
    USUARIOS_DB_PATH.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")

def _calcular_meta_y_macros(perfil: dict) -> tuple[int, dict]:
    plan = calcular_plan_exacto_olimpo(perfil)
    macros = {
        "proteina_g": plan["proteina_g"],
        "carbohidratos_g": plan["carbos_g"],
        "grasas_g": plan["grasa_g"],
    }
    return plan["kcal"], macros
def _calcular_meta_y_macros(perfil: dict) -> tuple[int, dict]:
    peso = float(perfil.get("Peso (kg)", perfil.get("Peso", 70)) or 70)
    altura = float(perfil.get("Estatura (cm)", perfil.get("Altura", 170)) or 170)
    edad = int(perfil.get("Edad", 22) or 22)
    sexo = str(perfil.get("Sexo", "Hombre")).strip().lower()
    estructura = str(perfil.get("Estructura", "Mesomorfo")).strip().lower()
    actividad = str(perfil.get("Actividad", "Moderada")).strip().lower()
    objetivo = str(perfil.get("Objetivo", "Ponerse en forma")).strip().lower()

    if sexo.startswith("h"):
        tmb = (10 * peso) + (6.25 * altura) - (5 * edad) + 5
    elif sexo.startswith("m"):
        tmb = (10 * peso) + (6.25 * altura) - (5 * edad) - 161
    else:
        tmb = (10 * peso) + (6.25 * altura) - (5 * edad) - 78

    factores_act = {
        "sedentari": 1.2,
        "liger": 1.375,
        "moderad": 1.55,
        "alt": 1.725,
        "atleta": 1.9,
    }
    factor = next((v for k, v in factores_act.items() if k in actividad), 1.55)
    tdee = tmb * factor

    if "ecto" in estructura:
        tdee *= 1.05
    elif "endo" in estructura:
        tdee *= 0.95

    if any(k in objetivo for k in ("bajar", "defin", "perder", "reducir")):
        kcal_meta = tdee - 400
    elif any(k in objetivo for k in ("ganar", "masa")):
        kcal_meta = tdee + 300
    else:
        kcal_meta = tdee

    kcal_meta = max(1200, int(round(kcal_meta)))
    macros = {
        "proteina_g": int(round((kcal_meta * 0.25) / 4)),
        "carbohidratos_g": int(round((kcal_meta * 0.50) / 4)),
        "grasas_g": int(round((kcal_meta * 0.25) / 9)),
    }
    return kcal_meta, macros

st.session_state.pop("_cerrando_sesion", None)
def _activar_sesion_usuario(correo: str, registro: dict, recalcular_meta: bool = True) -> None:
    perfil = dict(registro.get("perfil", {}))
    if st.session_state.get("_cerrando_sesion") or not correo:
        return
    if "Peso (kg)" not in perfil and "Peso" in perfil:
        perfil["Peso (kg)"] = perfil["Peso"]
    if "Estatura (cm)" not in perfil and "Altura" in perfil:
        perfil["Estatura (cm)"] = perfil["Altura"]

    st.session_state.autenticado = True
    st.session_state.en_planificador_entrada = False
    st.session_state.gmail_activo = correo
    st.session_state.temp_perfil = perfil
    st.session_state.fecha_sel = date.today()
    st.session_state.comidas_registradas = dict(registro.get("comidas_registradas", {}))
    st.session_state.comidas_kcal_registradas = dict(registro.get("comidas_kcal_registradas", {}))

    if recalcular_meta or "kcal_meta_sesion" not in st.session_state:
        kcal_meta, macros_meta = _calcular_meta_y_macros(perfil)
        st.session_state.kcal_meta_sesion = kcal_meta
        st.session_state.macros_meta_sesion = macros_meta

    if "_sincronizar_url_sesion" in globals():
        _sincronizar_url_sesion()


def cerrar_sesion_olimpo() -> None:
    db = _cargar_usuarios_db()
    correo_act = st.session_state.get("gmail_activo")
    if correo_act and correo_act in db:
        db[correo_act]["perfil"] = dict(st.session_state.get("temp_perfil", {}))
        db[correo_act]["comidas_registradas"] = dict(st.session_state.get("comidas_registradas", {}))
        db[correo_act]["comidas_kcal_registradas"] = dict(st.session_state.get("comidas_kcal_registradas", {}))
        _guardar_usuarios_db(db)

    for k in (
        "autenticado",
        "gmail_activo",
        "temp_perfil",
        "kcal_meta_sesion",
        "macros_meta_sesion",
        "comidas_registradas",
        "comidas_kcal_registradas",
        "seccion_activa",
        "seccion_antes_menu",
        "vista_cajon",
        "sub_hist",
        "df_plot",
    ):
        st.session_state.pop(k, None)

    st.session_state["autenticado"] = False
    st.session_state["cajon_menu_abierto"] = False
    st.session_state["vista_cajon"] = "principal"

    try:
        st.query_params.clear()
    except Exception:
        pass

    if "_sincronizar_url_sesion" in globals():
        try:
            _sincronizar_url_sesion()
        except Exception:
            pass

    st.rerun()


def _bloqueo_nav_css() -> str:
    return """
    <style>
    header[data-testid="stHeader"], .stApp > header, nav,
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }
    </style>
    """


def render_acceso_y_onboarding_olimpo() -> bool:
    st.session_state.setdefault("autenticado", False)
    st.session_state.setdefault("auth_vista", "login")

    if st.session_state.autenticado and st.session_state.auth_vista != "cargando":
        return True

    # Contenedor reservado para tapar cualquier barra superior previa si el gate quedó abajo
    gate_nav = st.empty()
    gate_nav.markdown(_bloqueo_nav_css(), unsafe_allow_html=True)

    st.markdown(
        """
        <style>
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] span,
        label[data-testid="stWidgetLabel"] {
            color: #e6c478 !important;
            -webkit-text-fill-color: #e6c478 !important;
            font-weight: 700 !important;
            font-size: 0.92rem !important;
            opacity: 1 !important;
        }
        [data-testid="stTextInput"] > div > div,
        [data-testid="stNumberInput"] > div > div,
        [data-testid="stTextArea"] > div > div,
        [data-testid="stSelectbox"] > div > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div > div {
            background-color: #0e1e15 !important;
            border-color: rgba(230, 196, 120, 0.55) !important;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [data-baseweb="select"] span,
        [data-testid="stSelectbox"] [data-baseweb="select"] div,
        [data-testid="stSelectbox"] input {
            background-color: transparent !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            opacity: 1 !important;
        }
        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stTextArea"] textarea::placeholder {
            color: rgba(255, 255, 255, 0.72) !important;
            -webkit-text-fill-color: rgba(255, 255, 255, 0.72) !important;
        }
        [data-testid="stTextInput"] button,
        [data-testid="stTextInput"] [data-testid="InputInstructions"],
        div[data-baseweb="input"] button,
        [data-testid="stNumberInput"] button,
        [data-testid="stNumberInput"] button:disabled {
            background-color: #152b1e !important;
            color: #e6c478 !important;
            border-color: rgba(230, 196, 120, 0.45) !important;
        }
        [data-testid="stTextInput"] button svg,
        div[data-baseweb="input"] button svg,
        [data-testid="stNumberInput"] button svg,
        [data-testid="stSelectbox"] svg {
            color: #e6c478 !important;
            fill: #e6c478 !important;
        }
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="select"]:focus-within > div,
        [data-testid="stNumberInput"] > div > div:focus-within,
        [data-testid="stTextArea"] > div > div:focus-within {
            border-color: #e6c478 !important;
            box-shadow: 0 0 0 1px #e6c478 !important;
        }
        input:-webkit-autofill,
        input:-webkit-autofill:hover,
        input:-webkit-autofill:focus,
        textarea:-webkit-autofill {
            -webkit-box-shadow: 0 0 0 1000px #0e1e15 inset !important;
            -webkit-text-fill-color: #ffffff !important;
            caret-color: #e6c478 !important;
            transition: background-color 9999s ease-in-out 0s;
        }
        [data-baseweb="popover"] ul,
        [data-baseweb="menu"],
        ul[role="listbox"] {
            background-color: #122419 !important;
            border: 1px solid rgba(230, 196, 120, 0.55) !important;
        }
        li[role="option"] {
            background-color: #122419 !important;
            color: #ffffff !important;
        }
        li[role="option"]:hover,
        li[aria-selected="true"] {
            background-color: #244732 !important;
            color: #e6c478 !important;
        }
        button[kind="primary"],
        [data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #e6c478 0%, #c49a45 100%) !important;
            color: #0e1e15 !important;
            -webkit-text-fill-color: #0e1e15 !important;
            border: none !important;
            font-weight: 800 !important;
        }
        </style>
        <div style="text-align:center;padding:18px 12px 12px 12px;">
            <div style="color:#e6c478;letter-spacing:0.22em;font-size:0.82rem;font-weight:700;">
                ⚡ CAMPAMENTO DEL RENDIMIENTO ⚡
            </div>
            <div style="font-family:'Cinzel',serif;color:#e6c478;font-size:2.4rem;font-weight:800;margin:4px 0;">
                OLIMPO NUTRI
            </div>
            <div style="color:#e6c478;letter-spacing:0.18em;font-size:0.78rem;font-weight:700;margin-bottom:8px;">
                NUTRICIÓN · SALUD · EQUILIBRIO
            </div>
            <div style="color:#eef5ef;font-style:italic;font-size:0.95rem;max-width:720px;margin:0 auto;">
                Alimenta tu mejor versión. Inicia sesión con tu cuenta o crea una nueva para calcular tu plan.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    db = _cargar_usuarios_db()

    if st.session_state.auth_vista == "cargando":
        borrador = st.session_state.get("registro_borrador", {})
        correo = borrador.get("correo", "")
        perfil = borrador.get("perfil", {})

        _, col_load, _ = st.columns([1, 2.2, 1])
        with col_load:
            with st.container(border=True):
                st.markdown(
                    """
                    <div style="text-align:center;padding:8px 4px;">
                        <div style="font-family:'Cinzel',serif;color:#e6c478;font-size:1.45rem;font-weight:800;margin-bottom:6px;">
                            ⚡ Calculando tu plan nutricional
                        </div>
                        <div style="color:#d6e2d9;font-size:0.92rem;margin-bottom:12px;">
                            Procesando TMB/TDEE, estructura corporal, objetivo y propósito...
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                barra = st.progress(0)
                estado = st.empty()
                for pct, msg in [
                    (25, "Leyendo peso, altura y sexo..."),
                    (55, "Ajustando por estructura corporal y actividad..."),
                    (85, "Calculando calorías y macros para tu meta..."),
                    (100, "¡Listo! Abriendo OLIMPO NUTRI..."),
                ]:
                    estado.caption(msg)
                    barra.progress(pct)
                    time.sleep(0.35)

        kcal_meta, macros_meta = _calcular_meta_y_macros(perfil)
        registro = {
            "password_hash": borrador["password_hash"],
            "perfil": perfil,
            "comidas_registradas": {},
            "comidas_kcal_registradas": {},
        }
        db[correo] = registro
        _guardar_usuarios_db(db)
        _activar_sesion_usuario(correo, registro, recalcular_meta=True)
        st.session_state.kcal_meta_sesion = kcal_meta
        st.session_state.macros_meta_sesion = macros_meta
        st.session_state.seccion_activa = "Inicio"
        st.session_state.auth_vista = "login"
        st.session_state.pop("registro_borrador", None)
        st.rerun()

    if st.session_state.auth_vista == "login":
        _, col_mid, _ = st.columns([1, 2.1, 1])
        with col_mid:
            with st.container(border=True):
                st.markdown(
                    "<div style='font-size:1.35rem;font-weight:800;color:#ffffff;margin-bottom:8px;'>"
                    "Acceso de cuenta</div>",
                    unsafe_allow_html=True,
                )
                with st.form("form_login_olimpo"):
                    correo_in = st.text_input("Correo", placeholder="usuario")
                    pass_in = st.text_input("Contraseña", type="password", placeholder="Tu contraseña")
                    entrar_btn = st.form_submit_button("Iniciar sesión", type="primary", use_container_width=True)

                if entrar_btn:
                    correo_norm = correo_in.strip().lower()
                    registro = db.get(correo_norm)
                    if not correo_norm or not pass_in:
                        st.error("Ingresa tu correo y contraseña.")
                    elif not registro:
                        st.warning("No existe una cuenta con ese correo. Pulsa 'Crear cuenta' abajo.")
                    elif registro.get("password_hash") != _hash_password(pass_in):
                        st.error("Contraseña incorrecta.")
                        st.session_state.pop("_cerrando_sesion", None)
                        _activar_sesion_usuario(correo, registro, recalcular_meta=True)
                    else:
                        _activar_sesion_usuario(correo_norm, registro, recalcular_meta=True)
                        st.session_state.seccion_activa = "Inicio"
                        st.rerun()

                st.divider()
                if st.button("Crear cuenta", use_container_width=True, key="btn_ir_crear_cuenta"):
                    st.session_state.auth_vista = "registro"
                    st.rerun()
        return False

    _, col_reg, _ = st.columns([0.5, 3.0, 0.5])
    with col_reg:
        with st.container(border=True):
            st.markdown(
                "<div style='font-family:Cinzel,serif;color:#e6c478;font-size:1.35rem;font-weight:800;'>"
                "Crear cuenta</div>",
                unsafe_allow_html=True,
            )
            st.caption("")

            with st.form("form_registro_olimpo"):
                c1, c2, c3 = st.columns(3)
                with c1:
                    nombre_reg = st.text_input("Nombre", placeholder="Tu nombre")
                with c2:
                    correo_reg = st.text_input("Correo ", placeholder="nuevo")
                with c3:
                    pass_reg = st.text_input("Contraseña", type="password", placeholder="Mínimo 6 caracteres")

                f1, f2, f3, f4 = st.columns(4)
                with f1:
                    sexo_reg = st.selectbox("Sexo", ["Hombre", "Mujer", "Otro"])
                with f2:
                    edad_reg = st.number_input("Edad", min_value=12, max_value=100, value=21, step=1)
                with f3:
                    peso_reg = st.number_input("Peso (kg)", min_value=35.0, max_value=250.0, value=70.0, step=0.5)
                with f4:
                    altura_reg = st.number_input("Altura (cm)", min_value=120.0, max_value=230.0, value=172.0, step=1.0)

                g1, g2, g3 = st.columns(3)
                with g1:
                    estructura_reg = st.selectbox("Estructura del cuerpo", ["Ectomorfo", "Mesomorfo", "Endomorfo"], index=1)
                with g2:
                    actividad_reg = st.selectbox(
                        "Nivel de actividad",
                        ["Sedentario", "Ligero", "Moderado", "Alto", "Atleta"],
                        index=2,
                    )
                with g3:
                    objetivo_reg = st.selectbox(
                        "Meta que quieres alcanzar",
                        ["Bajar de peso", "Ponerse en forma", "Ganar masa"],
                        index=1,
                    )

                proposito_reg = st.text_area(
                    "Tu propósito",
                    placeholder="Ej. Bajar grasa sin perder fuerza o mantener constancia en el gym",
                    height=70,
                )

                listo_btn = st.form_submit_button("Listo", type="primary", use_container_width=True)

            if listo_btn:
                correo_norm = correo_reg.strip().lower()
                if not correo_norm or "@" not in correo_norm:
                    st.error("Ingresa un correo válido.")
                elif len(pass_reg) < 6:
                    st.error("La contraseña debe tener al menos 6 caracteres.")
                elif correo_norm in db:
                    st.warning("Ese correo ya está registrado. Vuelve a Iniciar sesión.")
                else:
                    st.session_state.registro_borrador = {
                        "correo": correo_norm,
                        "password_hash": _hash_password(pass_reg),
                        "perfil": {
                            "Nombre": nombre_reg.strip() or "Atleta",
                            "Edad": int(edad_reg),
                            "Peso (kg)": float(peso_reg),
                            "Estatura (cm)": float(altura_reg),
                            "Sexo": sexo_reg,
                            "Estructura": estructura_reg,
                            "Actividad": actividad_reg,
                            "Objetivo": objetivo_reg,
                            "Proposito": proposito_reg.strip(),
                        },
                    }
                    st.session_state.auth_vista = "cargando"
                    st.rerun()

            if st.button("← Atrás (Ya tengo cuenta)", use_container_width=True, key="btn_volver_login"):
                st.session_state.auth_vista = "login"
                st.rerun()

    return False


# Bloqueo definitivo: corta la app antes de cualquier menú si no está autenticado
if not render_acceso_y_onboarding_olimpo():
    st.stop()
# ==========================================
# 3. CAJÓN MENÚ
# ==========================================
if st.session_state.cajon_menu_abierto:
    with st.container(border=True):
        if st.session_state.gmail_activo:
            st.markdown(
                f"<div class='estado-chip'>📧 {st.session_state.gmail_activo} · 💵 ${pres_u:.2f}/día · 🎯 {est_mac_u}</div>",
                unsafe_allow_html=True,
            )
        ch1, ch2 = st.columns([0.88, 0.12])
        with ch1:
            st.markdown(f"### ⚡ OLIMPO NUTRI · {nombre_u} · Dieta {dieta_u}")
        with ch2:
            if st.button("✕", key="close_drawer", use_container_width=True):
                st.session_state.cajon_menu_abierto = False
                _sincronizar_url_sesion()
                st.rerun()

        if st.session_state.vista_cajon == "principal":
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                if st.button(" Cerrar sesión", use_container_width=True):
                    st.session_state.gmail_activo = ""
                    st.session_state["_sesion_hidratada"] = False
                    st.session_state.creador_ok = False
                    st.session_state.cajon_menu_abierto = False
                    st.session_state.en_planificador_entrada = True
                    _sincronizar_url_sesion()
                    st.rerun()
            with c2:
                if st.button(" Cambiar cuenta", use_container_width=True):
                    st.session_state.en_planificador_entrada = True
                    st.session_state.cajon_menu_abierto = False
                    st.rerun()
            with c3:
                if st.button(" Mi perfil", use_container_width=True):
                    st.session_state.vista_cajon = "cuenta"
                    st.rerun()
        elif st.session_state.vista_cajon == "cuenta":
            if st.button("← Volver", key="bk_c1"):
                st.session_state.vista_cajon = "principal"
                st.rerun()
            n_in = st.text_input("Nombre", value=nombre_u)
            dieta_lista = list(DIETAS_INGREDIENTES_BASE.keys())
            dieta_ed = st.selectbox("Dieta", dieta_lista, index=dieta_lista.index(dieta_u))
            pres_edit = st.number_input("Presupuesto diario ($)", 1.0, 500.0, pres_u, step=1.0)
            r_in = st.text_input("Restricciones", value="" if restr_u == "Ninguna" else restr_u)
            if st.button("Guardar cambios", type="primary"):
                st.session_state.presupuesto_num = float(pres_edit)
                st.session_state.temp_perfil = {
                    **persona_ctx, "Nombre": n_in.strip() or nombre_u, "Dieta": dieta_ed,
                    "Restricciones": r_in.strip() or "Ninguna", "Presupuesto": float(pres_edit),
                    "Estatura (cm)": est_u, "Peso (kg)": peso_u, "Edad": edad_u,
                    "Sexo": sexo_u, "Actividad": act_u, "Objetivo": obj_u, "Comidas/día": comidas_dia_u,
                }
                if st.session_state.gmail_activo:
                    guardar_perfil_gmail({
                        "Gmail": st.session_state.gmail_activo, "Nombre": n_in.strip() or nombre_u,
                        "Edad": edad_u, "Estatura (cm)": est_u, "Sexo": sexo_u, "Peso (kg)": peso_u,
                        "Actividad": act_u, "Objetivo": obj_u, "Dieta": dieta_ed, "Comidas/día": comidas_dia_u,
                        "Restricciones": r_in.strip() or "Ninguna", "Estrategia macros": est_mac_u,
                        "Kcal objetivo": kcal_meta, "Peso saludable": macros_hoy["peso_saludable"],
                    }, evento="actualizar_perfil")
                _sincronizar_url_sesion()
                st.rerun()    
# ==========================================
# 4. SECCIONES PRINCIPALES
# ==========================================
else:
    seccion = st.session_state.seccion_activa
    momentos_dia = ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"][: max(2, min(4, comidas_dia_u))]

    def _receta_momento_dia(momento: str, fecha_obj: date, usadas: set | None = None) -> dict:
        mapa_dieta = RECETAS_SEMANALES.get(dieta_u) or RECETAS_SEMANALES["Omnívora"]
        variantes = list(mapa_dieta.get(momento) or RECETAS_SEMANALES["Omnívora"]["ALMUERZO"])

        if len(variantes) < 7:
            for otro_mom, lista_otro in mapa_dieta.items():
                if otro_mom != momento:
                    variantes.extend(lista_otro)

        extra_idx = int(st.session_state.get(f"idx_{fecha_obj.isoformat()}_{momento}", 0))
        base_idx = (fecha_obj.toordinal() + OFFSETS_MOMENTO.get(momento, 0) + extra_idx) % len(variantes)
        ordenadas = variantes[base_idx:] + variantes[:base_idx]

        elegida = None
        if usadas is not None:
            for item in ordenadas:
                titulo_c, ings_c, _ = item
                firma = (titulo_c.strip().lower(), tuple(sorted(x.strip().lower() for x in ings_c)))
                if titulo_c.strip().lower() not in usadas and firma not in usadas:
                    elegida = item
                    usadas.add(titulo_c.strip().lower())
                    usadas.add(firma)
                    break

        if elegida is None:
            elegida = ordenadas[0]

        titulo, base_ings, prep = elegida
        ings = [_estimar_ingrediente_persona(ing, persona_ctx) for ing in base_ings]
        return {"titulo": titulo, "ingredientes": ings, "preparacion": prep}

    if seccion == "Inicio":
        from datetime import timedelta

        st.session_state.setdefault("comidas_registradas", {})
        st.session_state.setdefault("comidas_kcal_registradas", {})
        st.session_state.setdefault("fecha_sel", date.today())

        fecha_hoy_real = date.today()
        fecha_ayer_inicio = fecha_hoy_real - timedelta(days=1)
        fecha_manana_inicio = fecha_hoy_real + timedelta(days=1)

        fecha_actual_inicio = st.session_state.fecha_sel
        if isinstance(fecha_actual_inicio, str):
            fecha_actual_inicio = date.fromisoformat(fecha_actual_inicio)
            st.session_state.fecha_sel = fecha_actual_inicio

        d1, d2, d3, d4 = st.columns([1, 1, 1, 1.35])
        nuevo_dia = None
        with d1:
            if st.button(
                "Ayer",
                type="primary" if fecha_actual_inicio == fecha_ayer_inicio else "secondary",
                use_container_width=True,
                key="btn_dia_ayer_inicio",
            ):
                nuevo_dia = fecha_ayer_inicio
        with d2:
            if st.button(
                "Hoy",
                type="primary" if fecha_actual_inicio == fecha_hoy_real else "secondary",
                use_container_width=True,
                key="btn_dia_hoy_inicio",
            ):
                nuevo_dia = fecha_hoy_real
        with d3:
            if st.button(
                "Mañana",
                type="primary" if fecha_actual_inicio == fecha_manana_inicio else "secondary",
                use_container_width=True,
                key="btn_dia_manana_inicio",
            ):
                nuevo_dia = fecha_manana_inicio

        if nuevo_dia is not None and nuevo_dia != fecha_actual_inicio:
            st.session_state.fecha_sel = nuevo_dia
            try:
                st.query_params["fecha"] = nuevo_dia.isoformat()
            except Exception:
                pass
            st.rerun()

        fecha_iso_inicio = fecha_actual_inicio.isoformat()
        objetivo_actual = st.session_state.temp_perfil.get("Objetivo", "Ganar masa")
        usuario_chip = st.session_state.get("gmail_activo") or st.session_state.temp_perfil.get("Nombre", "Atleta")

        with d4:
            st.markdown(
                f"<div class='estado-chip' style='margin:4px 0;width:100%;justify-content:center;'>👤 {usuario_chip} · {fecha_iso_inicio}</div>",
                unsafe_allow_html=True,
            )

        dia_kcal_actual = st.session_state.comidas_kcal_registradas.get(fecha_iso_inicio, {})
        if not dia_kcal_actual and isinstance(st.session_state.get("kcal_por_dia"), dict):
            dia_kcal_actual = st.session_state["kcal_por_dia"].get(fecha_iso_inicio, {})

        usadas_hoy = set(st.session_state.comidas_registradas.get(fecha_iso_inicio, []))

        kcal_meta_int = max(1, int(kcal_meta))
        if isinstance(dia_kcal_actual, dict):
            kcal_consumidas_hoy = int(sum(float(v) for v in dia_kcal_actual.values() if isinstance(v, (int, float))))
        elif isinstance(dia_kcal_actual, (int, float)):
            kcal_consumidas_hoy = int(dia_kcal_actual)
        else:
            kcal_consumidas_hoy = 0

        kcal_restantes = max(0, kcal_meta_int - kcal_consumidas_hoy)
        pct_kcal_inicio = max(0, min(100, int(round((kcal_consumidas_hoy / kcal_meta_int) * 100))))
        deg_anillo = int(round((pct_kcal_inicio / 100.0) * 360))

        if kcal_consumidas_hoy > 0:
            prot_g = int(round((kcal_consumidas_hoy * 0.25) / 4))
            carb_g = int(round((kcal_consumidas_hoy * 0.50) / 4))
            gras_g = int(round((kcal_consumidas_hoy * 0.25) / 9))
        else:
            prot_g = carb_g = gras_g = 0

        meta_prot = max(1, int(round((kcal_meta_int * 0.25) / 4)))
        meta_carb = max(1, int(round((kcal_meta_int * 0.50) / 4)))
        meta_gras = max(1, int(round((kcal_meta_int * 0.25) / 9)))

        pct_carb_bar = max(0, min(100, int(round(carb_g * 100 / meta_carb))))
        pct_prot_bar = max(0, min(100, int(round(prot_g * 100 / meta_prot))))
        pct_gras_bar = max(0, min(100, int(round(gras_g * 100 / meta_gras))))

        st.markdown(
            f"""
            <div class="olimpo-hero-wrap" style="padding-bottom:36px;margin-bottom:24px;">
                <div class="olimpo-hero-top">
                    <div>
                        <div class="olimpo-hero-kicker">⚡ OLIMPO NUTRI · DIARIO</div>
                        <div class="olimpo-hero-title">Planes de alimentación /<span>{objetivo_actual}</span></div>
                    </div> 
                </div>
            </div>
            <div class="olimpo-kcal-float" style="margin:-68px auto 18px auto;max-width:560px;">
                <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;justify-content:center;">
                    <div style="width:128px;height:128px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#e6c478 {deg_anillo}deg, rgba(230,196,120,0.16) 0deg);">
                        <div style="width:104px;height:104px;border-radius:50%;background:#102016;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;">
                            <div class="olimpo-kcal-num" style="font-size:1.55rem;">{kcal_restantes}</div>
                            <div style="font-size:0.7rem;color:#e6c478;font-weight:700;">kcal restantes</div>
                            <div style="font-size:0.68rem;color:#ffffff;">{kcal_consumidas_hoy} consumidas</div>
                        </div>
                    </div>
                    <div style="flex:1;min-width:210px;">
                        <div style="margin-bottom:9px;">
                            <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#ffffff;font-weight:700;">
                                <span>CARBS</span><span>{carb_g}g / {meta_carb}g</span>
                            </div>
                            <div class="olimpo-kcal-bar" style="margin:4px 0 0 0;height:7px;">
                                <div class="olimpo-kcal-fill" style="width:{pct_carb_bar}%;"></div>
                            </div>
                        </div>
                        <div style="margin-bottom:9px;">
                            <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#ffffff;font-weight:700;">
                                <span>PROTEÍNA</span><span>{prot_g}g / {meta_prot}g</span>
                            </div>
                            <div class="olimpo-kcal-bar" style="margin:4px 0 0 0;height:7px;">
                                <div class="olimpo-kcal-fill" style="width:{pct_prot_bar}%;"></div>
                            </div>
                        </div>
                        <div>
                            <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#ffffff;font-weight:700;">
                                <span>GRASA</span><span>{gras_g}g / {meta_gras}g</span>
                            </div>
                            <div class="olimpo-kcal-bar" style="margin:4px 0 0 0;height:7px;">
                                <div class="olimpo-kcal-fill" style="width:{pct_gras_bar}%;"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("📋 Ver Menú semanal", use_container_width=True, key="btn_ir_menu_inicio"):
                st.session_state.seccion_activa = "Menú semanal"
                _sincronizar_url_sesion()
                st.rerun()
        with b2:
            if st.button("📈 Ver Progreso", use_container_width=True, key="btn_ir_progreso_inicio"):
                st.session_state.seccion_activa = "Progreso"
                _sincronizar_url_sesion()
                st.rerun()
        with b3:
            if st.button("🛒 Lista de compras", use_container_width=True, key="btn_ir_compra_inicio"):
                st.session_state.seccion_activa = "Lista de la compra"
                _sincronizar_url_sesion()
                st.rerun()

        columnas_comidas = [
            ("Desayuno", "DESAYUNO", "🌅"),
            ("Comida", "ALMUERZO", "🍽️"),
            ("Aperitivos", "MERIENDAS", "🥜"),
            ("Cena", "CENA", "🌙"),
        ]
        cols_ui = st.columns(4)

        for col_ui, (titulo_col, momento_key, icono_col) in zip(cols_ui, columnas_comidas):
            with col_ui:
                st.markdown(f"<div class='olimpo-col-title'>{icono_col} {titulo_col}</div>", unsafe_allow_html=True)
                receta_info = _receta_momento_dia(momento_key, fecha_actual_inicio, None)
                raw_ings = (
                    receta_info.get("ingredientes", [])
                    if isinstance(receta_info, dict)
                    else (receta_info[1] if len(receta_info) > 1 else [])
                )

                kcal_bloque_total = 0
                for idx_i, item in enumerate(raw_ings[:3]):
                    if isinstance(item, dict):
                        nombre_ing = str(item.get("nombre") or "Alimento")
                        cant_ing = str(item.get("cantidad") or "").strip()
                        kcal_raw = item.get("kcal")
                        if kcal_raw not in (None, ""):
                            try:
                                kcal_ing = int(round(float(kcal_raw) * float(st.session_state.factor_porcion_menu)))
                            except Exception:
                                kcal_ing = 0
                        else:
                            ing_key = nombre_ing.strip().lower()
                            meta_ing = CATALOGO_INGREDIENTES.get(ing_key, {})
                            if "kcal_ud" in meta_ing:
                                kcal_ing = int(round(meta_ing["kcal_ud"] * meta_ing.get("base", 1) * st.session_state.factor_porcion_menu))
                            else:
                                kcal_ing = int(
                                    round(
                                        (meta_ing.get("kcal_100g", meta_ing.get("kcal_100ml", 100)) * meta_ing.get("base", 100) / 100.0)
                                        * st.session_state.factor_porcion_menu
                                    )
                                )
                        sub_txt = f"{cant_ing} · {kcal_ing} kcal" if cant_ing else f"{kcal_ing} kcal"
                    else:
                        nombre_ing = str(item).strip()
                        ing_key = nombre_ing.lower()
                        meta_ing = CATALOGO_INGREDIENTES.get(ing_key, {})
                        if "kcal_ud" in meta_ing:
                            kcal_ing = int(round(meta_ing["kcal_ud"] * meta_ing.get("base", 1) * st.session_state.factor_porcion_menu))
                        else:
                            kcal_ing = int(
                                round(
                                    (meta_ing.get("kcal_100g", meta_ing.get("kcal_100ml", 100)) * meta_ing.get("base", 100) / 100.0)
                                    * st.session_state.factor_porcion_menu
                                )
                            )
                        sub_txt = f"{kcal_ing} kcal"

                    kcal_bloque_total += kcal_ing
                    clave_comida = f"{momento_key}_{nombre_ing}"
                    ya_marcada = clave_comida in usadas_hoy

                    c_txt, c_btn = st.columns([0.80, 0.20])
                    with c_txt:
                        st.markdown(
                            f"""
                            <div class="olimpo-food-card" style="padding:10px 12px;margin-bottom:6px;">
                                <div>
                                    <div class="olimpo-food-name">{nombre_ing}</div>
                                    <div class="olimpo-food-kcal">{sub_txt}</div>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with c_btn:
                        if st.button(
                            "✓" if ya_marcada else "+",
                            key=f"add_inicio_{momento_key}_{idx_i}_{fecha_iso_inicio}_{nombre_ing}",
                            use_container_width=True,
                        ):
                            dia_reg = set(st.session_state.comidas_registradas.get(fecha_iso_inicio, []))
                            dia_kcal = dict(st.session_state.comidas_kcal_registradas.get(fecha_iso_inicio, {}))
                            if ya_marcada:
                                dia_reg.discard(clave_comida)
                                dia_kcal.pop(clave_comida, None)
                            else:
                                dia_reg.add(clave_comida)
                                dia_kcal[clave_comida] = kcal_ing
                            st.session_state.comidas_registradas[fecha_iso_inicio] = list(dia_reg)
                            st.session_state.comidas_kcal_registradas[fecha_iso_inicio] = dia_kcal
                            st.rerun()

                st.caption(f"Total sugerido: {kcal_bloque_total} kcal")
    elif seccion == "Menú semanal":
        from datetime import timedelta

        def _es_misma_comida(entry, momento: str, titulo: str, clave: str) -> bool:
            if entry == clave:
                return True
            if isinstance(entry, (tuple, list)) and len(entry) >= 2:
                return str(entry[0]).upper() == momento.upper() and str(entry[1]) == titulo
            if isinstance(entry, str):
                return entry == clave
            return False

        fecha_sel_menu = st.session_state.fecha_sel
        fecha_iso_menu = fecha_sel_menu.isoformat()
        lunes_sem = fecha_sel_menu - timedelta(days=fecha_sel_menu.weekday())

        dias_cortos = ["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM"]
        meses_es = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
        ]
        dias_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

        franjas_menu = [
            ("06:30", "DESAYUNO", "🌅"),
            ("10:30", "MERIENDAS", "🥜"),
            ("13:30", "ALMUERZO", "🍽️"),
            ("20:00", "CENA", "🌙"),
        ]

        dia_reg_lista = list(st.session_state.comidas_registradas.get(fecha_iso_menu, []))
        dia_kcal_map = dict(st.session_state.comidas_kcal_registradas.get(fecha_iso_menu, {}))

        # Precalcular recetas fijas del día (sin depender de comidas ya marcadas)
        recetas_dia = []
        for hora_txt, momento_key, icono_m in franjas_menu:
            receta_info = _receta_momento_dia(momento_key, fecha_sel_menu, None)
            if isinstance(receta_info, dict):
                titulo_receta = str(receta_info.get("titulo") or momento_key.title())
                raw_ings = receta_info.get("ingredientes", [])
            else:
                titulo_receta = str(receta_info[0]) if len(receta_info) > 0 else momento_key.title()
                raw_ings = receta_info[1] if len(receta_info) > 1 else []
            clave_franja = f"{momento_key}_{titulo_receta}"
            recetas_dia.append((hora_txt, momento_key, icono_m, titulo_receta, raw_ings, clave_franja))

        marcadas_hoy_menu = sum(
            1
            for _, m_key, _, t_rec, _, c_fran in recetas_dia
            if any(_es_misma_comida(k, m_key, t_rec, c_fran) for k in dia_reg_lista)
        )
        pendientes_menu = max(0, len(recetas_dia) - marcadas_hoy_menu)

        h1, h2 = st.columns([0.65, 0.35])
        with h1:
            st.markdown("<div class='titulo-hoy'>Esta semana</div>", unsafe_allow_html=True)
        with h2:
            st.markdown(
                f"<div class='estado-chip' style='float:right;'>• Pendientes ({pendientes_menu})</div>",
                unsafe_allow_html=True,
            )

        cols_sem = st.columns(7)
        for i, col_d in enumerate(cols_sem):
            d_obj = lunes_sem + timedelta(days=i)
            es_sel = d_obj == fecha_sel_menu
            etiqueta_d = f"{dias_cortos[i]}\n{d_obj.day}" + (" · HOY" if d_obj == date.today() else "")
            with col_d:
                if st.button(
                    etiqueta_d,
                    type="primary" if es_sel else "secondary",
                    use_container_width=True,
                    key=f"sem_dia_{d_obj.isoformat()}",
                ):
                    st.session_state.fecha_sel = d_obj
                    st.rerun()

        st.markdown(
            f"<div style='font-family:Cinzel,Georgia,serif;font-size:1.55rem;font-weight:800;color:#e6c478;margin:14px 0 10px 0;'>"
            f"{dias_es[fecha_sel_menu.weekday()]}, {fecha_sel_menu.day} de {meses_es[fecha_sel_menu.month - 1]}</div>",
            unsafe_allow_html=True,
        )

        for hora_txt, momento_key, icono_m, titulo_receta, raw_ings, clave_franja in recetas_dia:
            kcal_comida = 0
            lineas_vineta = []
            for item in raw_ings:
                if isinstance(item, dict):
                    nombre_i = str(item.get("nombre") or "Alimento")
                    cant_i = str(item.get("cantidad") or "").strip()
                    kcal_raw = item.get("kcal")
                    if kcal_raw not in (None, ""):
                        try:
                            kcal_i = int(round(float(kcal_raw) * float(st.session_state.factor_porcion_menu)))
                        except Exception:
                            kcal_i = 0
                    else:
                        meta_i = CATALOGO_INGREDIENTES.get(nombre_i.strip().lower(), {})
                        kcal_i = int(
                            round(
                                (meta_i.get("kcal_100g", 100) * meta_i.get("base", 100) / 100.0)
                                * st.session_state.factor_porcion_menu
                            )
                        )
                    detalle_i = f"{nombre_i} ({cant_i})" if cant_i else nombre_i
                else:
                    nombre_i = str(item).strip()
                    meta_i = CATALOGO_INGREDIENTES.get(nombre_i.lower(), {})
                    kcal_i = int(
                        round(
                            (meta_i.get("kcal_100g", 100) * meta_i.get("base", 100) / 100.0)
                            * st.session_state.factor_porcion_menu
                        )
                    )
                    detalle_i = nombre_i

                kcal_comida += kcal_i
                lineas_vineta.append(f"<li>{detalle_i} — <b>{kcal_i} kcal</b></li>")

            ya_comida = any(
                _es_misma_comida(k, momento_key, titulo_receta, clave_franja) for k in dia_reg_lista
            )

            with st.container(border=True):
                c_info, c_chk = st.columns([0.78, 0.22])
                with c_info:
                    marca_estado = "• Consumida" if ya_comida else "• Pendiente"
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;'>"
                        f"<span style='font-family:Cinzel,Georgia,serif;font-weight:800;color:#e6c478;font-size:1.05rem;'>"
                        f"{icono_m} {hora_txt} {momento_key}</span>"
                        f"<span class='estado-chip' style='margin:0;'>{marca_estado} · {kcal_comida} kcal</span>"
                        f"</div>"
                        f"<div style='font-weight:800;color:#ffffff;font-size:1rem;margin-top:6px;'>{titulo_receta}</div>"
                        f"<ul style='margin:6px 0 2px 18px;color:#ffffff;font-size:0.9rem;line-height:1.45;'>"
                        f"{''.join(lineas_vineta)}</ul>",
                        unsafe_allow_html=True,
                    )
                with c_chk:
                    st.write("")
                    nuevo_estado = st.checkbox(
                        "Comida",
                        value=ya_comida,
                        key=f"chk_menu_{momento_key}_{fecha_iso_menu}_{titulo_receta}",
                    )
                    if nuevo_estado != ya_comida:
                        if nuevo_estado:
                            if not any(
                                _es_misma_comida(k, momento_key, titulo_receta, clave_franja)
                                for k in dia_reg_lista
                            ):
                                dia_reg_lista.append(clave_franja)
                            dia_kcal_map[clave_franja] = kcal_comida
                        else:
                            dia_reg_lista = [
                                k
                                for k in dia_reg_lista
                                if not _es_misma_comida(k, momento_key, titulo_receta, clave_franja)
                            ]
                            for k_kcal in list(dia_kcal_map.keys()):
                                if _es_misma_comida(k_kcal, momento_key, titulo_receta, clave_franja):
                                    dia_kcal_map.pop(k_kcal, None)

                        st.session_state.comidas_registradas[fecha_iso_menu] = dia_reg_lista
                        st.session_state.comidas_kcal_registradas[fecha_iso_menu] = dia_kcal_map
                        st.rerun()
    elif seccion == "Entrenamientos":
        st.markdown("<div class='titulo-hoy'>ENTRENAMIENTOS</div>", unsafe_allow_html=True)
        fecha_iso = st.session_state.fecha_sel.isoformat()
        ej_hoy = list(st.session_state.ejercicios_registrados.get(fecha_iso, []))
        nombres_ej_hoy = {e.get("ejercicio") for e in ej_hoy}

        e1, e2, e3 = st.columns([0.5, 0.25, 0.25])
        lista_rutinas = list(RUTINAS_DB.keys()) if RUTINAS_DB else ["Rutina general"]
        idx_r = lista_rutinas.index(st.session_state.rutina_activa) if st.session_state.rutina_activa in lista_rutinas else 0
        with e1:
            rut_elegida = st.selectbox("Rutina", lista_rutinas, index=idx_r, key="ent_rutina")
            st.session_state.rutina_activa = rut_elegida
        with e2:
            sem_elegida = st.number_input("Semana", 1, 12, int(st.session_state.semana_entreno), step=1, key="ent_semana")
            st.session_state.semana_entreno = int(sem_elegida)
        with e3:
            st.write("")
            st.write("")
            deload_act = st.checkbox("Deload", value=bool(st.session_state.modo_deload), key="ent_deload")
            st.session_state.modo_deload = deload_act

        datos_rutina = RUTINAS_DB.get(rut_elegida, {})
        dias_rutina = datos_rutina.get("dias", datos_rutina) if isinstance(datos_rutina, dict) else {}
        videos_usados = set()

        if isinstance(dias_rutina, dict) and dias_rutina:
            for grupo, items in dias_rutina.items():
                if str(grupo).lower() in ("img", "imagen", "video", "enfoque", "periodizacion", "nivel"):
                    continue
                st.markdown(f"<div class='cat-header-verde'>🏋️ {grupo}</div>", unsafe_allow_html=True)
                if isinstance(items, list):
                    for idx_ej, it in enumerate(items):
                        if isinstance(it, dict):
                            nom_ej = it.get("ejercicio") or it.get("nombre") or "Ejercicio"
                            series = it.get("series_base") or it.get("series")
                            reps = it.get("reps_base") or it.get("reps")
                            duracion = it.get("duracion") or it.get("tiempo")
                            carga = it.get("peso_base_kg")
                            metodo = it.get("metodo", "Sobrecarga progresiva")
                            kcal_ej = _estimar_kcal_ejercicio(nom_ej, series, peso_u)
                            ya_hecho = nom_ej in nombres_ej_hoy

                            partes_badge = []
                            if series not in (None, "", 0):
                                partes_badge.append(f"{series} series")
                            if reps not in (None, ""):
                                partes_badge.append(f"{reps} reps")
                            elif duracion not in (None, ""):
                                partes_badge.append(str(duracion))
                            partes_badge.append(f"🔥 {kcal_ej} kcal")
                            badge_txt = " · ".join(partes_badge)

                            vid = _resolver_video_ejercicio(nom_ej, it, videos_usados)
                            embed_url = _youtube_embed_url(vid)
                            with st.container(border=True):
                                c_izq, c_der = st.columns([0.58, 0.42])
                                with c_izq:
                                    st.markdown(f"<div class='ficha-ej-titulo'>{nom_ej}</div>", unsafe_allow_html=True)
                                    st.markdown(f"<div class='ficha-ej-reps'>🔁 {badge_txt}</div>", unsafe_allow_html=True)
                                    extra = f"Carga base: **{carga} kg** · " if carga not in (None, "") else ""
                                    st.markdown(f"{extra}Método: {metodo}")
                                    if st.button(
                                        "✅ Completado" if ya_hecho else "Marcar ejercicio",
                                        key=f"ej_done_{fecha_iso}_{grupo}_{idx_ej}",
                                        type="primary" if ya_hecho else "secondary",
                                    ):
                                        actuales_ej = [e for e in st.session_state.ejercicios_registrados.get(fecha_iso, [])]
                                        if ya_hecho:
                                            actuales_ej = [e for e in actuales_ej if e.get("ejercicio") != nom_ej]
                                        else:
                                            actuales_ej.append({
                                                "ejercicio": nom_ej,
                                                "grupo": grupo,
                                                "rutina": rut_elegida,
                                                "kcal": kcal_ej,
                                            })
                                        st.session_state.ejercicios_registrados[fecha_iso] = actuales_ej
                                        st.rerun()
                                with c_der:
                                    if embed_url:
                                        sep = "&" if "?" in embed_url else "?"
                                        components.iframe(f"{embed_url}{sep}rel=0", height=195)
                                    else:
                                        st.video(vid)
                        else:
                            with st.container(border=True):
                                st.write(it)

    elif seccion == "Lista de la compra":
        st.markdown("<div class='titulo-hoy'>LISTA DE LA COMPRA</div>", unsafe_allow_html=True)
        lista_items = _normalizar_lista_compra(st.session_state.lista_compra)

        if not lista_items:
            st.markdown("<div class='aviso-estetico'>Lista vacía.</div>", unsafe_allow_html=True)
        else:
            borrar_id = None
            for it_p in lista_items:
                est = _estimar_ingrediente_persona(
                    it_p["nombre"], persona_ctx,
                    cantidad_previa=it_p.get("cantidad", ""),
                    kcal_fija=it_p.get("kcal"),
                    precio_fijo=it_p.get("precio"),
                )
                with st.container(border=True):
                    p0, p1, p2 = st.columns([0.10, 0.76, 0.14])
                    with p0:
                        st.markdown(f"<img class='ing-thumb' src='{est['img']}'/>", unsafe_allow_html=True)
                    with p1:
                        st.checkbox(f"{est['nombre']} · {est['cantidad']} · 🔥 {est['kcal']} kcal · 💵 ${est['precio']:.2f}", key=f"chk_{it_p['id']}")
                    with p2:
                        if st.button("🗑️", key=f"del_{it_p['id']}", use_container_width=True):
                            borrar_id = it_p["id"]
            if borrar_id:
                _persistir_lista_compra([x for x in lista_items if x["id"] != borrar_id])
                st.rerun()

    elif seccion == "Progreso":
        st.markdown("<div class='titulo-hoy'>Progreso</div>", unsafe_allow_html=True)
        fecha_iso = st.session_state.fecha_sel.isoformat()
        mapa_kcal_comidas = dict(st.session_state.comidas_kcal_registradas.get(fecha_iso, {}))
        lista_ej_hoy = list(st.session_state.ejercicios_registrados.get(fecha_iso, []))

        kcal_comidas_hoy = sum(int(v) for v in mapa_kcal_comidas.values())
        kcal_ej_hoy = sum(int(x.get("kcal", 0)) for x in lista_ej_hoy)
        balance_neto = kcal_comidas_hoy - kcal_ej_hoy
        pct_meta = min(100, int(round((kcal_comidas_hoy / max(1, kcal_meta)) * 100)))

        with st.container():
            st.markdown("<span class='marcador-banner-verde'></span>", unsafe_allow_html=True)
            st.markdown(
                f"<span class='pildora-meta'>📅 Fecha: <b>{fecha_iso}</b></span>"
                f"<span class='pildora-meta'>🔥 Meta diaria: <b>{kcal_meta} kcal</b></span>"
                f"<span class='pildora-meta'>🥗 Consumido: <b>{kcal_comidas_hoy} kcal ({pct_meta}%)</b></span>"
                f"<span class='pildora-meta'>🏋️ Quemado: <b>{kcal_ej_hoy} kcal</b></span>"
                f"<span class='pildora-meta'>⚖️ Balance neto: <b>{balance_neto} kcal</b></span>",
                unsafe_allow_html=True,
            )

        c_com, c_ej = st.columns(2)
        with c_com:
            with st.container(border=True):
                st.markdown("<div class='cat-header-verde'>🍽️ Comidas marcadas</div>", unsafe_allow_html=True)
                if mapa_kcal_comidas:
                    for mom_k, kcal_k in mapa_kcal_comidas.items():
                        st.markdown(f"<span class='pildora-meta'>✅ <b>{mom_k}</b> · {kcal_k} kcal</span>", unsafe_allow_html=True)
                else:
                    st.markdown("*Marca tus comidas en Inicio para sumar sus calorías aquí.*")

        with c_ej:
            with st.container(border=True):
                st.markdown("<div class='cat-header-verde'>🏋️ Ejercicios completados</div>", unsafe_allow_html=True)
                if lista_ej_hoy:
                    for ej_item in lista_ej_hoy:
                        st.markdown(
                            f"<span class='pildora-meta'>✅ <b>{ej_item.get('ejercicio')}</b> · {ej_item.get('kcal', 0)} kcal</span>",
                            unsafe_allow_html=True,
                        )
                else:
                    st.markdown("*Marca tus ejercicios en Entrenamientos para registrar tu gasto.*")

        with st.container(border=True):
            st.markdown("<div class='cat-header-verde'>⚖️ Control de peso</div>", unsafe_allow_html=True)
            pr1, pr2, pr3 = st.columns([0.35, 0.4, 0.25])
            with pr1:
                peso_nuevo = st.number_input("Peso (kg)", 30.0, 250.0, float(peso_u), step=0.1)
            with pr2:
                nota_nueva = st.text_input("Nota", placeholder="Opcional")
            with pr3:
                st.write("")
                st.write("")
                if st.button("Guardar", type="primary", use_container_width=True):
                    if st.session_state.gmail_activo:
                        guardar_registro_seguimiento({
                            "Gmail": st.session_state.gmail_activo,
                            "Fecha": fecha_iso,
                            "Peso_kg": float(peso_nuevo),
                            "Nota": nota_nueva.strip(),
                        })
                    st.session_state.temp_perfil = {**persona_ctx, "Peso (kg)": float(peso_nuevo)}
                    st.rerun()

            if st.session_state.gmail_activo and not df_seg.empty:
                sub_hist = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo].copy()
                if not sub_hist.empty:
                    sub_hist["Peso_kg"] = pd.to_numeric(sub_hist["Peso_kg"], errors="coerce")
                    sub_hist = sub_hist.dropna(subset=["Peso_kg"]).sort_values("Fecha")
                    if not sub_hist.empty:
                        df_plot = sub_hist.copy()
if "df_plot" in locals() and df_plot is not None and not df_plot.empty and "Fecha" in df_plot:
            df_plot["_fecha_dt"] = pd.to_datetime(df_plot["Fecha"], errors="coerce")
            df_plot["_etiqueta"] = df_plot["_fecha_dt"].dt.strftime("%d/%m %H:%M").fillna(df_plot["Fecha"].astype(str))
            df_bar = df_plot.groupby("_etiqueta", as_index=False, sort=False)["Peso_kg"].mean()

            pesos = df_bar["Peso_kg"].dropna()
            y_min = max(0, float(pesos.min()) - 1.5) if len(pesos) else 0
            y_max = float(pesos.max()) + 1.5 if len(pesos) else 100

            fig = go.Figure(
                go.Bar(
                    x=df_bar["_etiqueta"],
                    y=df_bar["Peso_kg"],
                    marker=dict(color="#e6c478", line=dict(color="#3d9861", width=1)),
                    hovertemplate="<b>%{x}</b><br>Peso: %{y:.2f} kg<extra></extra>",
                )
            )
            fig.update_layout(
                paper_bgcolor="#162b1f",
                plot_bgcolor="#102117",
                font=dict(color="#ffffff"),
                margin=dict(l=20, r=20, t=20, b=20),
                height=250,
                xaxis=dict(type="category", title="Fecha"),
                yaxis=dict(range=[y_min, y_max], title="Peso (kg)"),
            )
           

            # Lectura directa desde sub_hist / session_state (sin locals() para que Pylance no marque error)
            _df_base = sub_hist if "sub_hist" in locals() and not sub_hist.empty else pd.DataFrame()

            if not _df_base.empty and "Peso_kg" in _df_base.columns:
                _pesos = pd.to_numeric(_df_base["Peso_kg"], errors="coerce")
            else:
                _pesos = pd.Series(dtype="float64")

            _col_comidas = next(
                (c for c in ("Kcal_comidas", "Calorias_comidas", "Kcal", "Calorias", "Calorias_consumidas", "Consumidas") if c in _df_base.columns),
                None,
            )
            _col_perdidas = next(
                (c for c in ("Kcal_perdidas", "Calorias_perdidas", "Kcal_quemadas", "Quemadas", "Calorias_quemadas", "Perdidas") if c in _df_base.columns),
                None,
            )

            if _col_comidas:
                _kcal_ganadas = pd.to_numeric(_df_base[_col_comidas], errors="coerce").fillna(0.0)
            else:
                _fallback_comidas = float(
                    st.session_state.get("kcal_objetivo", st.session_state.get("calorias_consumidas", st.session_state.get("kcal_meta", 0))) or 0.0
                )
                _kcal_ganadas = pd.Series([_fallback_comidas] if len(_df_base) else [0.0], dtype="float64")

            if _col_perdidas:
                _kcal_perdidas = pd.to_numeric(_df_base[_col_perdidas], errors="coerce").fillna(0.0)
            else:
                _fallback_perdidas = float(
                    st.session_state.get("kcal_quemadas", st.session_state.get("calorias_quemadas", st.session_state.get("kcal_perdidas", 0))) or 0.0
                )
                _kcal_perdidas = pd.Series([_fallback_perdidas] if len(_df_base) else [0.0], dtype="float64")

            prom_ganadas = float(_kcal_ganadas.mean()) if len(_kcal_ganadas) else 0.0
            prom_perdidas = float(_kcal_perdidas.mean()) if len(_kcal_perdidas) else 0.0
            balance_diario = prom_ganadas - prom_perdidas
            delta_peso_mes = (balance_diario * 30.0) / 7700.0

            ultimo_peso = float(_pesos.dropna().iloc[-1]) if _pesos.notna().any() else 0.0
            peso_proyectado_mes = max(0.0, ultimo_peso + delta_peso_mes)

            signo_delta = "+" if delta_peso_mes >= 0 else ""
            color_delta = "#8be0ad" if delta_peso_mes >= 0 else "#f28b82"
            st.markdown(
                f"""
                <div style="
                    box-sizing:border-box;
                    width:100%;
                    display:grid;
                    grid-template-columns:repeat(3, minmax(0, 1fr));
                    gap:14px;
                    margin:14px 0 6px 0;
                    padding:4px;
                ">
                    <div style="
                        box-sizing:border-box;
                        background:linear-gradient(180deg, #162d20 0%, #102218 100%);
                        border:1px solid rgba(230,196,120,0.35);
                        border-radius:14px;
                        padding:16px 18px;
                        text-align:center;
                        box-shadow:0 6px 18px rgba(0,0,0,0.22);
                    ">
                        <div style="color:#c8d8ce; font-size:11px; font-weight:600; text-transform:uppercase; letter-spacing:0.9px;">Calorías ganadas</div>
                        <div style="color:#e6c478; font-size:24px; font-weight:800; margin-top:6px; line-height:1.15;">{prom_ganadas:,.0f} kcal</div>
                        <div style="color:#8ea899; font-size:12px; margin-top:5px;">Promedio por registro</div>
                    </div>
                    <div style="
                        box-sizing:border-box;
                        background:linear-gradient(180deg, #162d20 0%, #102218 100%);
                        border:1px solid rgba(78,168,222,0.35);
                        border-radius:14px;
                        padding:16px 18px;
                        text-align:center;
                        box-shadow:0 6px 18px rgba(0,0,0,0.22);
                    ">
                        <div style="color:#c8d8ce; font-size:11px; font-weight:600; text-transform:uppercase; letter-spacing:0.9px;">Calorías perdidas</div>
                        <div style="color:#5cb6eb; font-size:24px; font-weight:800; margin-top:6px; line-height:1.15;">{prom_perdidas:,.0f} kcal</div>
                        <div style="color:#8ea899; font-size:12px; margin-top:5px;">Promedio por registro</div>
                    </div>
                    <div style="
                        box-sizing:border-box;
                        background:linear-gradient(180deg, #162d20 0%, #102218 100%);
                        border:1px solid rgba(139,224,173,0.38);
                        border-radius:14px;
                        padding:16px 18px;
                        text-align:center;
                        box-shadow:0 6px 18px rgba(0,0,0,0.22);
                    ">
                        <div style="color:#c8d8ce; font-size:11px; font-weight:600; text-transform:uppercase; letter-spacing:0.9px;">Peso al mes (plan)</div>
                        <div style="color:#f3f8f5; font-size:24px; font-weight:800; margin-top:6px; line-height:1.15;">{peso_proyectado_mes:.2f} kg</div>
                        <div style="color:{color_delta}; font-size:12px; font-weight:600; margin-top:5px;">Proyección: {signo_delta}{delta_peso_mes:.2f} kg / 30 días</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            