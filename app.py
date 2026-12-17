from datetime import date, timedelta
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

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

st.set_page_config(
    page_title="OLIMPO NUTRI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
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

    html, body, .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background: radial-gradient(circle at top, #1b3627 0%, #112218 65%, #0c1811 100%);
        color: #f8faf8;
    }

    .block-container {
        max-width: 1120px;
        padding-top: 1.5rem !important;
        padding-bottom: 3.5rem;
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
                st.caption(
                    f"Los datos y estadísticas se guardan en el archivo Excel aparte: `{EXCEL_ESTADISTICAS_FILE}` "
                    f"(y respaldo `{RECOLECCION_FILE}`). No se muestran tablas de usuarios en la web."
                )
                if os.path.exists(EXCEL_ESTADISTICAS_FILE):
                    with open(EXCEL_ESTADISTICAS_FILE, "rb") as f_xlsx:
                        st.download_button(
                            "📊 Descargar Excel de estadísticas",
                            data=f_xlsx.read(),
                            file_name=EXCEL_ESTADISTICAS_FILE,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
                if st.button("Cerrar sesión de creador"):
                    st.session_state.creador_ok = False
                    st.rerun()

# ==========================================
# 5. SECCIÓN INICIO (HOY + REGISTRO DIARIO)
# ==========================================
if st.session_state.seccion_activa == "Inicio":
    f_iso = st.session_state.fecha_sel.isoformat()
    reg_hoy = st.session_state.comidas_registradas.get(f_iso, [])

    kcal_comidas = sum(x["kcal"] for x in reg_hoy)
    prot_comidas = sum(x["p"] for x in reg_hoy)
    gras_comidas = sum(x["g"] for x in reg_hoy)
    carb_comidas = sum(x["c"] for x in reg_hoy)
    kcal_restantes = max(0, kcal_meta - kcal_comidas)
    faltan_prot = max(0, prot_meta - prot_comidas)

    col_hoy, col_dias = st.columns([0.45, 0.55])
    with col_hoy:
        st.markdown("<div class='titulo-hoy'>Hoy</div>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='estado-chip'>💵 ${pres_u:.2f}/día &nbsp;·&nbsp; 🎯 {est_mac_u}</div>",
            unsafe_allow_html=True
        )
    with col_dias:
        dias_es = ["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM"]
        base_d = st.session_state.fecha_sel
        cols_d = st.columns(5)
        for idx_d in range(5):
            d_item = base_d + timedelta(days=idx_d - 2)
            with cols_d[idx_d]:
                if st.button(
                    f"{dias_es[d_item.weekday()]} {d_item.day}",
                    key=f"d_{d_item.isoformat()}",
                    type="primary" if d_item == base_d else "secondary",
                    use_container_width=True
                ):
                    st.session_state.fecha_sel = d_item
                    st.rerun()

    with st.container():
        st.markdown("<div class='marcador-banner-verde'></div>", unsafe_allow_html=True)
        b_left, b_right = st.columns([0.42, 0.58])

        with b_left:
            pct_rest = min(max(kcal_restantes / kcal_meta if kcal_meta > 0 else 0.0, 0.0), 1.0)
            fig_hoy = go.Figure(data=[go.Pie(
                values=[pct_rest, 1.0 - pct_rest],
                hole=0.78,
                marker_colors=["#e6c478", "rgba(255,255,255,0.18)"],
                textinfo="none",
                showlegend=False,
                sort=False
            )])
            fig_hoy.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                annotations=[dict(
                    text=(
                        f"<span style='color:#ffffff;font-size:24px;font-weight:800;'>{kcal_restantes}</span>"
                        f"<br><span style='color:#e6c478;font-size:11px;font-weight:600;'>calorías restantes</span>"
                    ),
                    x=0.5, y=0.5, showarrow=False
                )],
                margin=dict(t=4, b=4, l=4, r=4),
                height=180
            )
            st.plotly_chart(fig_hoy, use_container_width=True, config={"displayModeBar": False})

        with b_right:
            st.markdown(
                f"<div class='pildora-meta'>Objetivo &nbsp;<b>{kcal_meta}</b></div>"
                f"<div class='pildora-meta'>Comido &nbsp;<b>{kcal_comidas}</b></div>",
                unsafe_allow_html=True
            )
            if st.session_state.ver_macros_user or st.session_state.creador_ok:
                m1, m2, m3 = st.columns(3)
                with m1:
                    st.markdown(
                        f"<div class='macro-mini-card'><b>● Proteína</b><br><span style='font-size:1.15rem;font-weight:800;color:#e6c478;'>{prot_comidas}</span> / {prot_meta}g<br><span style='font-size:0.75rem;color:#b8c7be;'>{faltan_prot}g aún faltan</span></div>",
                        unsafe_allow_html=True
                    )
                with m2:
                    st.markdown(
                        f"<div class='macro-mini-card'><b>● Grasa</b><br><span style='font-size:1.15rem;font-weight:800;color:#e6c478;'>{gras_comidas}</span> g<br><span style='font-size:0.75rem;color:#b8c7be;'>Flexible</span></div>",
                        unsafe_allow_html=True
                    )
                with m3:
                    st.markdown(
                        f"<div class='macro-mini-card'><b>● Carbos</b><br><span style='font-size:1.15rem;font-weight:800;color:#e6c478;'>{carb_comidas}</span> g<br><span style='font-size:0.75rem;color:#b8c7be;'>Flexible</span></div>",
                        unsafe_allow_html=True
                    )

    col_inf1, col_inf2 = st.columns([1.08, 0.92])
    with col_inf1:
        with st.container(border=True):
            st.markdown("### 🔥 Registro de alimentos")
            if not reg_hoy:
                st.info("Aún no has registrado nada. Registra una comida planificada, fuera de plan o por porción.")
            else:
                for it in reg_hoy:
                    st.write(f"• **{it['titulo']}** ({it.get('porcion', 1.0)}x) — {it['kcal']} kcal")

            with st.popover("+ Registrar comida / alimento"):
                tab_r1, tab_r2, tab_r3 = st.tabs(["Plan / Parcial", "Fuera de plan", "Foto / Código"])
                with tab_r1:
                    pool_all = (
                        filtrar_recetas("DESAYUNO", st.session_state.recetas_custom, dieta_u, restr_u, presupuesto_max=pres_u, comidas_dia=comidas_dia_u)
                        + filtrar_recetas("ALMUERZO", st.session_state.recetas_custom, dieta_u, restr_u, presupuesto_max=pres_u, comidas_dia=comidas_dia_u)
                        + filtrar_recetas("CENA", st.session_state.recetas_custom, dieta_u, restr_u, presupuesto_max=pres_u, comidas_dia=comidas_dia_u)
                    )
                    op_nom = st.selectbox("Comida del plan", [x["titulo"] for x in pool_all])
                    porc_reg = st.slider("Porción registrada", 0.25, 2.0, 1.0, step=0.25)
                    if st.button("Añadir registro", type="primary", key="reg_plan"):
                        base = next(x for x in pool_all if x["titulo"] == op_nom)
                        item_reg = {
                            "titulo": base["titulo"],
                            "porcion": porc_reg,
                            "kcal": round(base["kcal"] * porc_reg),
                            "p": round(base["p"] * porc_reg),
                            "g": round(base["g"] * porc_reg),
                            "c": round(base["c"] * porc_reg)
                        }
                        st.session_state.comidas_registradas.setdefault(f_iso, []).append(item_reg)
                        st.rerun()

                with tab_r2:
                    nom_ext = st.text_input("Alimento o comida rápida", placeholder="Ej. Empanada o batido")
                    kcal_ext = st.number_input("Calorías (kcal)", 20, 2000, 250, step=10)
                    p_ext = st.number_input("Proteína (g)", 0, 150, 15)
                    g_ext = st.number_input("Grasa (g)", 0, 120, 10)
                    c_ext = st.number_input("Carbos (g)", 0, 250, 25)
                    if st.button("Guardar alimento", type="primary", key="reg_ext"):
                        if nom_ext.strip():
                            st.session_state.comidas_registradas.setdefault(f_iso, []).append({
                                "titulo": nom_ext.strip(), "porcion": 1.0,
                                "kcal": kcal_ext, "p": p_ext, "g": g_ext, "c": c_ext
                            })
                            st.rerun()

                with tab_r3:
                    st.file_uploader("Subir foto de comida o etiqueta/código", type=["png", "jpg", "jpeg"])
                    cod_in = st.text_input("Código de barras (referencia)", placeholder="Ej. 7861000000000")
                    if st.button("Registrar entrada", key="reg_foto"):
                        etq = f"Foto/Código ({cod_in.strip() or 'comida'})"
                        st.session_state.comidas_registradas.setdefault(f_iso, []).append({
                            "titulo": etq, "porcion": 1.0, "kcal": 300, "p": 18, "g": 10, "c": 32
                        })
                        st.rerun()

    with col_inf2:
        with st.container(border=True):
            rut_data = RUTINAS_DB[st.session_state.rutina_activa]
            st.image(rut_data["img"], use_container_width=True)
            st.markdown("### Plan de entrenamiento")
            st.write(f"**Activa:** {st.session_state.rutina_activa} · {rut_data['periodizacion']}")
            if st.button("🏋️ Ir a Entrenamientos", type="primary", use_container_width=True):
                st.session_state.seccion_activa = "Entrenamientos"
                st.rerun()

# ==========================================
# 6. SECCIÓN MENÚ SEMANAL
# ==========================================
elif st.session_state.seccion_activa == "Menú semanal":
    f_iso = st.session_state.fecha_sel.isoformat()

    with st.expander("🎛️ Filtros de plan, presupuesto, porciones y crear receta propia", expanded=False):
        f_col1, f_col2, f_col3, f_col4 = st.columns(4)
        with f_col1:
            dieta_f = st.selectbox(
                "Dieta",
                ["Omnívora", "Alta proteína", "Vegetariana", "Vegana", "Pescetariana", "Low carb", "Keto", "Paleo"],
                index=0
            )
        with f_col2:
            tiempo_f = st.slider("Tiempo máx. (min)", 5, 60, 35, step=5)
        with f_col3:
            pres_f = st.number_input("Presupuesto diario ($)", min_value=1.0, max_value=500.0, value=pres_u, step=1.0)
            st.session_state.presupuesto_num = float(pres_f)
        with f_col4:
            porciones_f = st.number_input("Porciones", min_value=1, max_value=8, value=1, step=1)

        with st.popover("+ Crear receta propia"):
            nr_mom = st.selectbox("Momento", ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"], key="nr_m")
            nr_tit = st.text_input("Nombre de receta", placeholder="Ej. Arroz con pollo casero")
            nr_kcal = st.number_input("Calorías por ración", 100, 1200, 450, step=10)
            nr_ing = st.text_input("Ingrediente principal", placeholder="Ej. Pechuga de pollo")
            nr_gr = st.number_input("Gramos", 10, 500, 150, step=10)
            if st.button("Guardar receta propia", type="primary"):
                if nr_tit.strip():
                    st.session_state.recetas_custom.append({
                        "id": f"custom_{len(st.session_state.recetas_custom)+1}",
                        "momento": nr_mom,
                        "titulo": nr_tit.strip(),
                        "extra": "Receta personalizada",
                        "dieta": [dieta_f, "Omnívora"],
                        "tiempo_min": 20,
                        "presupuesto": "$$",
                        "kcal": nr_kcal, "p": 30, "g": 12, "c": 45, "f": 5,
                        "ingredientes_base": [nr_ing.lower()],
                        "img": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=300",
                        "ingredientes": [
                            {"nombre": nr_ing.strip() or "Ingrediente", "cantidad": nr_gr, "unidad": "g", "categoria": "Carnes y proteínas"}
                        ]
                    })
                    st.success("Receta añadida.")
                    st.rerun()

    col_izq, col_der = st.columns([0.35, 0.65])
    with col_izq:
        with st.container(border=True):
            st.markdown("### Nutrición")
            st.caption(f"Presupuesto activo: **${st.session_state.presupuesto_num:.2f}/día**")
            if ajuste_auto != 0:
                st.caption(f"Ajuste automático por peso: {ajuste_auto:+d} kcal")
            if st.session_state.ver_macros_user or st.session_state.creador_ok:
                fig_dona = go.Figure(data=[go.Pie(
                    labels=["Proteína", "Grasa", "Carbos", "Fibra"],
                    values=[prot_meta, gras_meta, carb_meta, fibra_meta],
                    hole=0.68,
                    marker_colors=["#e6c478", "#2d7a4c", "#4ea8de", "#95a5a6"],
                    textinfo="none",
                    showlegend=False
                )])
                fig_dona.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    annotations=[dict(
                        text=f"<span style='color:#f8faf8;'><b>{kcal_meta}</b></span><br><span style='font-size:11px;color:#e6c478;'>cal / día</span>",
                        x=0.5, y=0.5, showarrow=False
                    )],
                    margin=dict(t=6, b=6, l=6, r=6),
                    height=180
                )
                st.plotly_chart(fig_dona, use_container_width=True, config={"displayModeBar": False})
                st.write(f"🟡 **Proteína:** {prot_meta}g · 🟢 **Grasa:** {gras_meta}g")
                st.write(f"🔵 **Carbos:** {carb_meta}g · ⚪ **Fibra:** {fibra_meta}g")

    with col_der:
        st.markdown(f"### Plan del día · {f_iso} (${st.session_state.presupuesto_num:.2f}/día)")
        for mom in ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"]:
            opts = filtrar_recetas(
                mom,
                st.session_state.recetas_custom,
                dieta_f,
                restr_u,
                tiempo_f,
                presupuesto_max=st.session_state.presupuesto_num,
                comidas_dia=comidas_dia_u
            )
            k_idx = f"idx_{f_iso}_{mom}"
            idx_cur = st.session_state.get(k_idx, 0) % len(opts)
            c_act = opts[idx_cur]
            fijada = mom in st.session_state.comidas_fijadas

            with st.container(border=True):
                ci1, ci2, ci3, ci4 = st.columns([0.2, 0.48, 0.16, 0.16])
                with ci1:
                    st.image(c_act["img"], use_container_width=True)
                with ci2:
                    st.caption(f"{mom} {'📌 Fijada' if fijada else ''}")
                    st.markdown(f"**{c_act['titulo']}**")
                    st.caption(c_act["extra"])
                with ci3:
                    st.markdown(f"**{c_act['kcal'] * porciones_f} cal**")
                    st.caption(f"{c_act['tiempo_min']} min")
                with ci4:
                    if st.button("⇄", key=f"sw_{mom}_{f_iso}", help="Intercambiar comida"):
                        if not fijada:
                            st.session_state[k_idx] = st.session_state.get(k_idx, 0) + 1
                            st.rerun()
                    if st.button("+ Lista", key=f"al_{mom}_{f_iso}", help="Añadir ingredientes escalados"):
                        st.session_state.lista_compra = consolidar_lista_compras(
                            st.session_state.lista_compra,
                            escalar_ingredientes(c_act["ingredientes"], porciones_f)
                        )
                        if st.session_state.gmail_activo:
                            guardar_lista_gmail(st.session_state.gmail_activo, st.session_state.lista_compra)
                        st.toast(f"Añadido {mom} a compras")

# ==========================================
# 7. SECCIÓN ENTRENAMIENTOS
# ==========================================
elif st.session_state.seccion_activa == "Entrenamientos":
    st.markdown("<div class='titulo-hoy'>Entrenamientos</div>", unsafe_allow_html=True)

    ec1, ec2, ec3 = st.columns([0.5, 0.25, 0.25])
    with ec1:
        rut_sel = st.selectbox(
            "Rutina",
            list(RUTINAS_DB.keys()),
            index=list(RUTINAS_DB.keys()).index(st.session_state.rutina_activa)
        )
        st.session_state.rutina_activa = rut_sel
    with ec2:
        st.session_state.semana_entreno = st.number_input("Semana", 1, 12, int(st.session_state.semana_entreno))
    with ec3:
        st.session_state.modo_deload = st.toggle("Deload (descarga)", value=st.session_state.modo_deload)

    rut = RUTINAS_DB[rut_sel]
    st.caption(f"Entorno: {rut['entorno']} · Enfoque: {rut['enfoque']} · {rut['periodizacion']}")

    volumen_sesion = 0.0
    for idx_e, ej in enumerate(rut["ejercicios"]):
        presc = calcular_prescripcion_ejercicio(ej, st.session_state.semana_entreno, st.session_state.modo_deload)
        volumen_sesion += presc["series"] * presc["reps"] * max(1.0, presc["peso_kg"])

        with st.container(border=True):
            c1, c2, c3 = st.columns([0.52, 0.30, 0.18])
            with c1:
                alt_key = f"alt_ej_{rut_sel}_{idx_e}"
                nombre_ej = ALTERNATIVAS_EJERCICIO.get(ej["nombre"], ej["nombre"]) if st.session_state.get(alt_key, False) else ej["nombre"]
                st.markdown(f"**{nombre_ej}**")
                st.caption(f"{presc['metodo']} · %1RM: {presc['pct_1rm']}% · RPE {presc['rpe']} · {presc['nota']}")
            with c2:
                carga_txt = f"{presc['peso_kg']} kg" if presc["peso_kg"] > 0 else "Peso corporal"
                st.markdown(f"**{presc['series']} series × {presc['reps']} reps**")
                st.caption(f"Carga sugerida: {carga_txt}")
            with c3:
                if st.button("Cambiar", key=f"btn_alt_{idx_e}", use_container_width=True):
                    st.session_state[alt_key] = not st.session_state.get(alt_key, False)
                    st.rerun()
                st.link_button("▶ Video", presc["video_url"], use_container_width=True)

    if st.button("✓ Registrar sesión completada", type="primary"):
        if st.session_state.gmail_activo:
            guardar_registro_seguimiento({
                "Gmail": st.session_state.gmail_activo,
                "Fecha": st.session_state.fecha_sel.isoformat(),
                "Peso_kg": peso_u,
                "Cintura_cm": 0,
                "Cadera_cm": 0,
                "Pasos": st.session_state.pasos_hoy,
                "Volumen_kg": round(volumen_sesion, 1),
                "Nota_coach": f"Sesión {rut_sel} (Sem {st.session_state.semana_entreno})"
            })
        st.success(f"Sesión registrada · Volumen total: {round(volumen_sesion, 1)} kg")

# ==========================================
# 8. SECCIÓN LISTA DE LA COMPRA
# ==========================================
elif st.session_state.seccion_activa == "Lista de la compra":
    c_tit, c_exp = st.columns([0.78, 0.22])
    with c_tit:
        st.markdown("<div class='titulo-hoy'>Lista de la compra</div>", unsafe_allow_html=True)
    with c_exp:
        if st.session_state.lista_compra:
            st.download_button(
                "📄 Descargar lista",
                data=lista_a_texto_resumen(st.session_state.lista_compra).encode("utf-8"),
                file_name="lista_compras_olimpo_nutri.txt",
                mime="text/plain",
                use_container_width=True
            )

    if not st.session_state.lista_compra:
        st.info("Tu lista está vacía. Añade ingredientes desde **Menú semanal** o carga un ejemplo.")
        if st.button("➕ Cargar ingredientes de ejemplo", type="primary"):
            for mom in ["DESAYUNO", "ALMUERZO", "CENA", "MERIENDAS"]:
                primera = filtrar_recetas(
                    mom,
                    st.session_state.recetas_custom,
                    dieta_u,
                    restr_u,
                    presupuesto_max=pres_u,
                    comidas_dia=comidas_dia_u
                )[0]
                st.session_state.lista_compra = consolidar_lista_compras(st.session_state.lista_compra, primera["ingredientes"])
            if st.session_state.gmail_activo:
                guardar_lista_gmail(st.session_state.gmail_activo, st.session_state.lista_compra)
            st.rerun()
    else:
        s1, s2 = st.columns(2)
        pend = [x for x in st.session_state.lista_compra if not x["comprado"]]
        comp = [x for x in st.session_state.lista_compra if x["comprado"]]
        with s1:
            if st.button(
                f"Lista de compras ({len(pend)})",
                type="primary" if st.session_state.subpestana_compra == "Lista de compras" else "secondary",
                use_container_width=True
            ):
                st.session_state.subpestana_compra = "Lista de compras"
                st.rerun()
        with s2:
            if st.button(
                f"Ya lo tengo ({len(comp)})",
                type="primary" if st.session_state.subpestana_compra == "Ya lo tengo" else "secondary",
                use_container_width=True
            ):
                st.session_state.subpestana_compra = "Ya lo tengo"
                st.rerun()

        ver_comp = (st.session_state.subpestana_compra == "Ya lo tengo")
        cats = sorted(list(set(x["categoria"] for x in st.session_state.lista_compra if x["comprado"] == ver_comp)))
        cambio = False
        for cat in cats:
            st.markdown(f"<div class='cat-header-verde'>⚡ {cat}</div>", unsafe_allow_html=True)
            for idx, item in enumerate(st.session_state.lista_compra):
                if item["categoria"] == cat and item["comprado"] == ver_comp:
                    with st.container(border=True):
                        r1, r2 = st.columns([0.86, 0.14])
                        with r1:
                            st.markdown(f"**{item['nombre']}**")
                            st.caption(f"{item['cantidad']} {item['unidad']}")
                        with r2:
                            chk = st.checkbox("", value=item["comprado"], key=f"ck_{idx}")
                            if chk != item["comprado"]:
                                st.session_state.lista_compra[idx]["comprado"] = chk
                                cambio = True
        if cambio:
            if st.session_state.gmail_activo:
                guardar_lista_gmail(st.session_state.gmail_activo, st.session_state.lista_compra)
            st.rerun()

# ==========================================
# 9. SECCIÓN PROGRESO Y ANALÍTICA
# ==========================================
elif st.session_state.seccion_activa == "Progreso":
    st.markdown("<div class='titulo-hoy'>Progreso y analítica</div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("### Registrador de pesos, medidas y pasos")
        p1, p2, p3, p4 = st.columns(4)
        with p1:
            n_peso = st.number_input("Peso actual (kg)", 35.0, 220.0, peso_u, step=0.1)
        with p2:
            n_cint = st.number_input("Cintura (cm)", 40.0, 160.0, 82.0, step=0.5)
        with p3:
            n_cad = st.number_input("Cadera (cm)", 50.0, 170.0, 98.0, step=0.5)
        with p4:
            n_pasos = st.number_input("Pasos hoy", 0, 50000, int(st.session_state.pasos_hoy), step=500)

        if st.button("Guardar seguimiento", type="primary"):
            st.session_state.pasos_hoy = n_pasos
            if st.session_state.gmail_activo:
                guardar_registro_seguimiento({
                    "Gmail": st.session_state.gmail_activo,
                    "Fecha": st.session_state.fecha_sel.isoformat(),
                    "Peso_kg": n_peso,
                    "Cintura_cm": n_cint,
                    "Cadera_cm": n_cad,
                    "Pasos": n_pasos,
                    "Volumen_kg": 0,
                    "Nota_coach": ""
                })
            st.success("Seguimiento guardado.")
            st.rerun()

    if not df_seg.empty:
        sub_df = (
            df_seg
            if not st.session_state.gmail_activo
            else df_seg[df_seg["Gmail"].astype(str).str.strip().str.lower() == st.session_state.gmail_activo]
        )
        if not sub_df.empty:
            fig_w = go.Figure(data=[go.Scatter(
                x=sub_df["Fecha"], y=sub_df["Peso_kg"],
                mode="lines+markers", line=dict(color="#e6c478", width=3)
            )])
            fig_w.update_layout(
                title="Tendencia de peso (kg)",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#f8faf8"),
                height=260,
                margin=dict(t=40, b=20, l=20, r=20)
            )
            st.plotly_chart(fig_w, use_container_width=True)
            st.dataframe(sub_df.tail(10), use_container_width=True, hide_index=True)