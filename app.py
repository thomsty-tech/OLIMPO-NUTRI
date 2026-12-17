from datetime import date, timedelta
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="OLIMPO NUTRI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

from motor_entrenamiento import ALTERNATIVAS_EJERCICIO, RUTINAS_DB, calcular_prescripcion_ejercicio
from motor_nutricion import (
    calcular_macros_adaptativos,
    consolidar_lista_compras,
    consolidar_restricciones,
    escalar_ingredientes,
    filtrar_recetas,
    lista_a_texto_resumen,
    sugerir_ajuste_por_peso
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
    registrar_recoleccion_silenciosa
)

CLAVE_CREADOR = "nutri2026"

defaults = {
    "en_planificador_entrada": True,
    "modo_form_entrada": "Básico",
    "gmail_activo": "",
    "lista_compra": [],
    "creador_ok": False,
    "ver_macros_user": True,
    "ver_lista_user": True,
    "seccion_activa": "Inicio",
    "cajon_menu_abierto": False,
    "vista_cajon": "principal",
    "fecha_sel": date(2026, 12, 17),
    "comidas_registradas": {},
    "comidas_fijadas": [],
    "recetas_custom": [],
    "subpestana_compra": "Lista de compras",
    "rutina_activa": "Fuerza Gimnasio · Torso/Pierna (4 días)",
    "semana_entreno": 1,
    "modo_deload": False,
    "ventana_ayuno": "Sin ayuno (12h)",
    "estrategia_macros": "Equilibrado",
    "pasos_hoy": 7500,
    "presupuesto_num": 15.0,
    "comidas_dia_num": 4
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

st.markdown("""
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
        color: #f8faf8;
    }

    .block-container {
        max-width: 1120px !important;
        padding-top: 3.5rem !important;
        padding-bottom: 3.5rem !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #162b1f;
        border: 1px solid rgba(230, 196, 120, 0.28) !important;
        border-radius: 20px !important;
        padding: 10px 14px;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
        margin-bottom: 14px;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] p,
    div[data-testid="stVerticalBlockBorderWrapper"] span,
    div[data-testid="stVerticalBlockBorderWrapper"] label,
    div[data-testid="stVerticalBlockBorderWrapper"] h1,
    div[data-testid="stVerticalBlockBorderWrapper"] h2,
    div[data-testid="stVerticalBlockBorderWrapper"] h3 {
        color: #f8faf8 !important;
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
        color: #d1ddd6;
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
        background-color: rgba(230, 196, 120, 0.12);
        color: #f3dc9e;
        border: 1px solid rgba(230, 196, 120, 0.35);
        border-radius: 999px;
        padding: 4px 13px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-top: 6px;
        margin-bottom: 10px;
    }

    .stNumberInput label, .stSelectbox label, .stTextInput label, .stMultiSelect label, .stSlider label {
        font-weight: 600 !important;
        color: #e2ebe5 !important;
        font-size: 0.86rem !important;
    }
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        border-radius: 12px !important;
        border-color: rgba(230, 196, 120, 0.3) !important;
        background-color: #0f1f16 !important;
        color: #f8faf8 !important;
    }
    div[data-baseweb="input"] input {
        color: #f8faf8 !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: #e6c478 !important;
        box-shadow: 0 0 0 2px rgba(230, 196, 120, 0.2) !important;
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2d7a4c 0%, #3d9861 100%) !important;
        border: 1px solid rgba(230, 196, 120, 0.55) !important;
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
        border: 1px solid rgba(230, 196, 120, 0.25) !important;
        color: #f8faf8 !important;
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
        border: 1px solid rgba(230, 196, 120, 0.42);
        border-radius: 24px;
        padding: 22px 26px 24px 26px;
        margin-top: 12px;
        margin-bottom: 20px;
        box-shadow: 0 14px 28px rgba(0, 0, 0, 0.32);
    }
    .pildora-meta {
        background-color: #122319;
        color: #f8faf8;
        border: 1px solid rgba(230, 196, 120, 0.35);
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
        color: #f8faf8;
        border: 1px solid rgba(230, 196, 120, 0.25);
        border-radius: 16px;
        padding: 13px 15px;
    }
    .cat-header-verde {
        background-color: rgba(230, 196, 120, 0.14);
        color: #e6c478;
        border: 1px solid rgba(230, 196, 120, 0.32);
        font-weight: 700;
        padding: 10px 16px;
        border-radius: 14px;
        margin-top: 12px;
        margin-bottom: 8px;
    }
    </style>
""", unsafe_allow_html=True)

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
        unsafe_allow_html=True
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
                    key="login_gmail_input"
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
                        st.session_state.lista_compra = cargar_lista_gmail(g_clean)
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
                            "Presupuesto": st.session_state.presupuesto_num
                        }
                        registrar_recoleccion_silenciosa("inicio_sesion", row_p)
                        st.session_state.en_planificador_entrada = False
                        st.session_state.seccion_activa = "Inicio"
                        st.rerun()

            st.divider()

            t1, t2 = st.columns(2)
            with t1:
                if st.button(
                    "Básico",
                    type="primary" if st.session_state.modo_form_entrada == "Básico" else "secondary",
                    use_container_width=True,
                    key="tb_bas"
                ):
                    st.session_state.modo_form_entrada = "Básico"
                    st.rerun()
            with t2:
                if st.button(
                    "Avanzado",
                    type="primary" if st.session_state.modo_form_entrada == "Avanzado" else "secondary",
                    use_container_width=True,
                    key="tb_ava"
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
                    default=["Desayuno", "Almuerzo", "Cena", "Aperitivo"]
                )
            with c2:
                dieta_in = st.selectbox(
                    "Tipo de dieta",
                    ["Cualquier cosa", "Alta proteína", "Vegetariana", "Vegana", "Pescetariana", "Low carb", "Keto", "Paleo"],
                    index=0
                )
            with c3:
                presupuesto_in = st.number_input(
                    "Presupuesto diario ($)",
                    min_value=1.0,
                    max_value=500.0,
                    value=float(st.session_state.presupuesto_num),
                    step=1.0,
                    help="Escribe cuánto quieres gastar al día en tu comida"
                )

            if st.session_state.modo_form_entrada == "Avanzado":
                av_a, av_b = st.columns(2)
                with av_a:
                    est_macros_in = st.selectbox(
                        "Estrategia de macros",
                        ["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"],
                        index=0
                    )
                with av_b:
                    ayuno_in = st.selectbox("Ventana de ayuno", ["Sin ayuno (12h)", "16:8", "18:6", "OMAD"], index=0)

                r_sel = st.multiselect(
                    "Alergias / malestar / no te gusta",
                    ["Lácteos", "Huevo", "Frutos secos", "Mariscos / Pescado", "Gluten / Trigo", "Legumbres", "Palta"]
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
                        edad_in, estatura_cm, peso_kg, sexo_norm, actividad_in, obj_norm,
                        estrategia_macros=est_macros_in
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
                            "Peso saludable": macros_ini["peso_saludable"]
                        },
                        evento="crear_cuenta" if es_nueva else "actualizar_plan"
                    )
                    st.session_state.gmail_activo = g_clean
                    st.session_state.lista_compra = cargar_lista_gmail(g_clean)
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
                        "Presupuesto": float(presupuesto_in)
                    }
                    st.session_state.estrategia_macros = est_macros_in
                    st.session_state.ventana_ayuno = ayuno_in
                    st.session_state.en_planificador_entrada = False
                    st.session_state.seccion_activa = "Inicio"
                    st.rerun()

            with b_col2:
                if st.button("⚡ Generar plan sin cuenta", type="secondary", use_container_width=True):
                    sexo_norm = "Hombre" if genero_in == "Hombre" else "Mujer"
                    obj_norm = "Reducir grasa" if objetivo_in == "Perder grasa" else objetivo_in
                    dieta_norm = "Omnívora" if dieta_in == "Cualquier cosa" else dieta_in
                    restr_final = ", ".join(consolidar_restricciones(r_sel, r_ext)) or "Ninguna"
                    macros_ini = calcular_macros_adaptativos(
                        edad_in, estatura_cm, peso_kg, sexo_norm, actividad_in, obj_norm,
                        estrategia_macros=est_macros_in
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
                            "Restricciones": restr_final
                        }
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
                        "Presupuesto": float(presupuesto_in)
                    }
                    st.session_state.estrategia_macros = est_macros_in
                    st.session_state.ventana_ayuno = ayuno_in
                    st.session_state.en_planificador_entrada = False
                    st.session_state.seccion_activa = "Inicio"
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
est_mac_u = perfil_actual.get("Estrategia macros", st.session_state.estrategia_macros) if perfil_actual else st.session_state.estrategia_macros

df_seg = cargar_seguimiento()
pesos_u = []
if st.session_state.gmail_activo and not df_seg.empty:
    sub_s = df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
    if not sub_s.empty:
        pesos_u = [float(x) for x in pd.to_numeric(sub_s["Peso_kg"], errors="coerce").dropna().tolist()]
        peso_u = pesos_u[-1]

ajuste_auto = sugerir_ajuste_por_peso(pesos_u, obj_u)
macros_hoy = calcular_macros_adaptativos(
    edad_u, est_u, peso_u, sexo_u, act_u, obj_u,
    ajuste_progreso_kcal=ajuste_auto,
    estrategia_macros=est_mac_u,
    dia_semana_idx=st.session_state.fecha_sel.weekday()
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
    ("Menú", "☰ Menú")
]
for i, (clave_sec, etiqueta_btn) in enumerate(botones_nav):
    with nav_cols[i]:
        if clave_sec == "Lista de la compra" and not (st.session_state.ver_lista_user or st.session_state.creador_ok):
            st.write("")
            continue
        es_activo = (clave_sec != "Menú" and st.session_state.seccion_activa == clave_sec)
        if st.button(etiqueta_btn, key=f"nav_{clave_sec}", type="primary" if es_activo else "secondary", use_container_width=True):
            if clave_sec == "Menú":
                st.session_state.cajon_menu_abierto = not st.session_state.cajon_menu_abierto
                st.session_state.vista_cajon = "principal"
            else:
                st.session_state.seccion_activa = clave_sec
                st.session_state.cajon_menu_abierto = False
            st.rerun()

# ==========================================
# 4. CAJÓN MENÚ Y MODO CREADOR PRIVADO
# ==========================================
if st.session_state.cajon_menu_abierto:
    with st.container(border=True):
        ch1, ch2 = st.columns([0.88, 0.12])
        with ch1:
            st.markdown("### ⚡ OLIMPO NUTRI · Menú")
        with ch2:
            if st.button("✕", key="close_drawer", use_container_width=True):
                st.session_state.cajon_menu_abierto = False
                st.rerun()

        gmail_txt = st.session_state.gmail_activo or "Sin cuenta Gmail"
        st.markdown(
            f"<div class='estado-chip'>📧 {gmail_txt} &nbsp;·&nbsp; 💵 ${pres_u:.2f}/día &nbsp;·&nbsp; 🎯 {est_mac_u}</div>",
            unsafe_allow_html=True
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
                if est_mac_u in ["Equilibrado", "Alta proteína", "Keto / Low Carb", "Carb Cycling"] else 0
            )
            ayu_in = st.selectbox(
                "Ventana de ayuno",
                ["Sin ayuno (12h)", "16:8", "18:6", "OMAD"],
                index=["Sin ayuno (12h)", "16:8", "18:6", "OMAD"].index(st.session_state.ventana_ayuno)
            )
            if st.button("Guardar cambios", type="primary"):
                r_limpia = ", ".join(consolidar_restricciones([], r_in)) or "Ninguna"
                m_calc = calcular_macros_adaptativos(edad_u, est_u, peso_u, sexo_u, act_u, obj_u, estrategia_macros=est_m_in)
                st.session_state.presupuesto_num = float(pres_edit)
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
                            "Peso saludable": m_calc["peso_saludable"]
                        },
                        evento="actualizar_perfil"
                    )
                st.session_state.estrategia_macros = est_m_in
                st.session_state.ventana_ayuno = ayu_in
                st.success("Guardado.")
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
                st.success("Acceso de creador confirmado")
                st.session_state.ver_macros_user = st.checkbox("Mostrar macros a usuarios", value=st.session_state.ver_macros_user)
                st.session_state.ver_lista_user = st.checkbox("Mostrar Lista de la compra a usuarios", value=st.session_state.ver_lista_user)
                actualizar_excel_estadisticas()