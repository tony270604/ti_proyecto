"""
Clínica SANNA - Dashboard Streamlit
Diseño corporativo formal - v2
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import uuid
from dotenv import load_dotenv

# Cargar variables de entorno al inicio
load_dotenv()

from db.database import (
    obtener_estadisticas, listar_citas, listar_medicos,
    listar_pacientes, crear_cita, crear_paciente,
    actualizar_estado_cita, buscar_paciente_por_dni,
    obtener_cita, registrar_notificacion,
)
from chatbot.chatbot import chat_with_sanna, clear_session
from automation.email_sender import enviar_notificacion_completa
from automation.telegram_sender import notificar_por_cita_tg, get_mensajes_log

# ─── Configuración de página ────────────────────────────────────────────────────
st.set_page_config(
    page_title="Clínica SANNA — Sistema de Gestión",
    page_icon="assets/favicon.ico" if os.path.exists("assets/favicon.ico") else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS corporativo ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Tipografía base ─────────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 14px;
    color: #1a1a2e;
}

/* ── Ocultar decoración por defecto de Streamlit ─────────────── */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
header    { visibility: hidden; }

/* ── Sidebar siempre visible ─────────────────────────────────── */
section[data-testid="stSidebar"] {
    background-color: #f7f8fa;
    border-right: 1px solid #e0e4ea;
    min-width: 240px !important;
    transform: none !important;
}
/* Ocultar el botón de colapsar sidebar */
button[data-testid="collapsedControl"],
button[kind="header"] {
    display: none !important;
}
section[data-testid="stSidebar"] * {
    color: #1a1a2e !important;
}
section[data-testid="stSidebar"] .stSelectbox label {
    color: #4a5568 !important;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: .05em;
}

/* ── Header institucional ───────────────────────────────────── */
.sanna-header {
    background: #003087;
    color: #ffffff;
    padding: 22px 32px;
    border-radius: 6px;
    margin-bottom: 28px;
    border-left: 5px solid #c8a84b;
}
.sanna-header h1 {
    margin: 0 0 4px 0;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: .02em;
    color: #ffffff;
}
.sanna-header p {
    margin: 0;
    font-size: 13px;
    color: rgba(255,255,255,.75);
    font-weight: 400;
}

/* ── Tarjetas KPI ────────────────────────────────────────────── */
.kpi-card {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 6px;
    padding: 20px 18px 16px;
    text-align: center;
    border-top: 3px solid #003087;
}
.kpi-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: .07em;
    color: #6b7280;
    margin-bottom: 8px;
}
.kpi-value {
    font-size: 32px;
    font-weight: 700;
    color: #003087;
    line-height: 1;
}

/* ── Badges de estado ───────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 3px;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: .04em;
}
.badge-pendiente  { background:#fef3c7; color:#92400e; }
.badge-confirmada { background:#d1fae5; color:#065f46; }
.badge-cancelada  { background:#fee2e2; color:#991b1b; }
.badge-completada { background:#dbeafe; color:#1e40af; }

/* ── Separador de sección ────────────────────────────────────── */
.section-title {
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .08em;
    color: #6b7280;
    border-bottom: 1px solid #e0e4ea;
    padding-bottom: 8px;
    margin: 24px 0 16px;
}

/* ── Chat ────────────────────────────────────────────────────── */
.chat-wrapper {
    border: 1px solid #e0e4ea;
    border-radius: 6px;
    background: #ffffff;
    padding: 0;
    overflow: hidden;
}
.msg-user {
    background: #003087;
    color: #ffffff;
    padding: 10px 16px;
    border-radius: 4px 4px 0 4px;
    margin: 10px 0 10px auto;
    max-width: 78%;
    font-size: 13.5px;
    line-height: 1.5;
}
.msg-bot {
    background: #f7f8fa;
    color: #1a1a2e;
    padding: 10px 16px;
    border-radius: 4px 4px 4px 0;
    margin: 10px auto 10px 0;
    max-width: 82%;
    font-size: 13.5px;
    line-height: 1.5;
    border-left: 3px solid #c8a84b;
}
.msg-label {
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: .06em;
    color: #9ca3af;
    margin-bottom: 2px;
}
.msg-label-right { text-align: right; }

/* ── Tabla corporativa ───────────────────────────────────────── */
.dataframe thead th {
    background: #f1f4f8 !important;
    color: #374151 !important;
    font-size: 11px !important;
    text-transform: uppercase;
    letter-spacing: .05em;
    font-weight: 700 !important;
    border-bottom: 2px solid #d1d5db !important;
}

/* ── Botones ─────────────────────────────────────────────────── */
.stButton > button {
    background: #003087;
    color: #ffffff;
    border: none;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: .02em;
    padding: 8px 20px;
    transition: background .2s;
}
.stButton > button:hover {
    background: #002060;
    color: #ffffff;
}

/* ── Inputs ──────────────────────────────────────────────────── */
.stTextInput input, .stSelectbox select, .stTextArea textarea {
    border: 1px solid #d1d5db !important;
    border-radius: 4px !important;
    font-size: 13.5px !important;
    color: #1a1a2e !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #003087 !important;
    box-shadow: 0 0 0 2px rgba(0,48,135,.12) !important;
}

/* ── Alertas ─────────────────────────────────────────────────── */
.stSuccess, .stInfo, .stWarning, .stError {
    border-radius: 4px !important;
    font-size: 13.5px !important;
}

/* ── Tabs ────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab"] {
    font-size: 13px;
    font-weight: 600;
    color: #6b7280;
    padding: 8px 20px;
}
.stTabs [aria-selected="true"] {
    color: #003087 !important;
    border-bottom: 2px solid #003087 !important;
}

/* ── Expander ────────────────────────────────────────────────── */
.streamlit-expanderHeader {
    font-size: 13px !important;
    font-weight: 600 !important;
    color: #374151 !important;
    background: #f7f8fa !important;
    border: 1px solid #e0e4ea !important;
    border-radius: 4px !important;
}
</style>
""", unsafe_allow_html=True)


# ─── Estado de sesión ───────────────────────────────────────────────────────────
if "chat_session_id" not in st.session_state:
    st.session_state.chat_session_id = f"session-{uuid.uuid4().hex[:10]}"
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []


# ─── Sidebar ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        "<div style='padding:16px 0 8px'>"
        "<span style='font-size:18px;font-weight:800;color:#003087;letter-spacing:.02em'>"
        "SANNA</span>"
        "<span style='font-size:12px;color:#6b7280;display:block;margin-top:2px'>"
        "Sistema de Gestión Médica</span>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<hr style='border:none;border-top:1px solid #e0e4ea;margin:8px 0 16px'>",
                unsafe_allow_html=True)

    pagina = st.selectbox(
        "NAVEGACION",
        ["Resumen General", "Gestion de Citas", "Asistente Virtual",
         "Pacientes", "Notificaciones"],
        index=0,
    )

    st.markdown("<hr style='border:none;border-top:1px solid #e0e4ea;margin:16px 0 12px'>",
                unsafe_allow_html=True)

    st.markdown(
        "<p style='font-size:11px;font-weight:700;text-transform:uppercase;"
        "letter-spacing:.07em;color:#6b7280;margin-bottom:10px'>Estado del sistema</p>",
        unsafe_allow_html=True,
    )
    st.success("API operativa")
    st.success("Base de datos conectada")
    st.info("Asistente virtual activo")

    st.markdown("<hr style='border:none;border-top:1px solid #e0e4ea;margin:16px 0 12px'>",
                unsafe_allow_html=True)
    st.markdown(
        "<p style='font-size:12px;color:#6b7280;line-height:1.7'>"
        "Central: (01) 611-9900<br>"
        "contacto@sanna.pe<br>"
        "<span style='color:#9ca3af'>© 2026 Clinica SANNA</span>"
        "</p>",
        unsafe_allow_html=True,
    )


# ─── Header ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="sanna-header">
  <h1>Clinica SANNA</h1>
  <p>Sistema Inteligente de Gestion Medica &nbsp;|&nbsp; Tu salud, nuestra prioridad</p>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGINA: RESUMEN GENERAL
# ══════════════════════════════════════════════════════════════════════════════
if pagina == "Resumen General":
    st.markdown('<p class="section-title">Indicadores Operativos</p>', unsafe_allow_html=True)

    stats = obtener_estadisticas()

    c1, c2, c3, c4, c5 = st.columns(5)
    kpis = [
        ("Total de Citas",   stats["total_citas"]),
        ("Pendientes",       stats["pendientes"]),
        ("Confirmadas",      stats["confirmadas"]),
        ("Canceladas",       stats["canceladas"]),
        ("Pacientes",        stats["total_pacientes"]),
    ]
    for col, (label, valor) in zip([c1, c2, c3, c4, c5], kpis):
        with col:
            st.markdown(
                f'<div class="kpi-card">'
                f'<div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{valor}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<p class="section-title">Distribucion de Citas</p>', unsafe_allow_html=True)

    col_izq, col_der = st.columns(2)

    with col_izq:
        if stats["por_especialidad"]:
            df_esp = pd.DataFrame(stats["por_especialidad"])
            fig = px.bar(
                df_esp, x="total", y="especialidad", orientation="h",
                labels={"total": "Citas", "especialidad": "Especialidad"},
                color_discrete_sequence=["#003087"],
            )
            fig.update_layout(
                height=300,
                margin=dict(l=0, r=0, t=24, b=0),
                plot_bgcolor="#ffffff",
                paper_bgcolor="#ffffff",
                font=dict(family="Segoe UI, sans-serif", size=12, color="#374151"),
                title=dict(text="Citas por Especialidad", font=dict(size=13, color="#374151")),
                xaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
                yaxis=dict(showgrid=False),
            )
            st.plotly_chart(fig, use_container_width=True)

    with col_der:
        if stats["por_fecha"]:
            df_fecha = pd.DataFrame(stats["por_fecha"])
            fig2 = px.line(
                df_fecha, x="fecha", y="total", markers=True,
                labels={"total": "Citas", "fecha": "Fecha"},
                color_discrete_sequence=["#003087"],
            )
            fig2.update_layout(
                height=300,
                margin=dict(l=0, r=0, t=24, b=0),
                plot_bgcolor="#ffffff",
                paper_bgcolor="#ffffff",
                font=dict(family="Segoe UI, sans-serif", size=12, color="#374151"),
                title=dict(text="Evolucion Ultimos 7 Dias", font=dict(size=13, color="#374151")),
                xaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
                yaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
            )
            fig2.update_traces(line=dict(width=2), marker=dict(size=7))
            st.plotly_chart(fig2, use_container_width=True)

    col_dona, col_tabla = st.columns([1, 2])

    with col_dona:
        df_est = pd.DataFrame({
            "Estado":   ["Pendientes", "Confirmadas", "Canceladas", "Completadas"],
            "Cantidad": [stats["pendientes"], stats["confirmadas"],
                         stats["canceladas"], stats["completadas"]],
        })
        fig3 = px.pie(
            df_est, names="Estado", values="Cantidad", hole=0.5,
            color_discrete_sequence=["#f59e0b", "#10b981", "#ef4444", "#3b82f6"],
        )
        fig3.update_layout(
            height=260,
            margin=dict(l=0, r=0, t=24, b=0),
            paper_bgcolor="#ffffff",
            font=dict(family="Segoe UI, sans-serif", size=12),
            title=dict(text="Estados", font=dict(size=13, color="#374151")),
            legend=dict(font=dict(size=11)),
        )
        fig3.update_traces(textfont_size=11)
        st.plotly_chart(fig3, use_container_width=True)

    with col_tabla:
        st.markdown('<p class="section-title">Ultimas Citas Registradas</p>',
                    unsafe_allow_html=True)
        citas = listar_citas()[-8:][::-1]
        if citas:
            df_c = pd.DataFrame(citas)[[
                "id", "paciente_nombre", "medico_nombre",
                "especialidad", "fecha", "hora", "estado"
            ]]
            df_c.columns = ["ID", "Paciente", "Medico", "Especialidad", "Fecha", "Hora", "Estado"]
            st.dataframe(df_c, use_container_width=True, hide_index=True, height=240)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGINA: GESTION DE CITAS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "Gestion de Citas":
    st.markdown('<p class="section-title">Gestion de Citas Medicas</p>',
                unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["Listado de Citas", "Nueva Cita", "Actualizar Estado"])

    with tab1:
        col_f1, col_f2, col_f3 = st.columns([2, 2, 1])
        with col_f1:
            filtro_estado = st.selectbox(
                "Estado",
                ["Todos", "pendiente", "confirmada", "cancelada", "completada"],
            )
        with col_f2:
            filtro_fecha = st.date_input("Fecha", value=None)
        with col_f3:
            st.markdown("<br>", unsafe_allow_html=True)
            buscar = st.button("Filtrar", use_container_width=True)

        estado_q = "" if filtro_estado == "Todos" else filtro_estado
        fecha_q  = str(filtro_fecha) if filtro_fecha else ""
        citas    = listar_citas(estado=estado_q, fecha=fecha_q)

        st.markdown(
            f"<p style='font-size:12px;color:#6b7280;margin:12px 0 8px'>"
            f"{len(citas)} resultado(s) encontrado(s)</p>",
            unsafe_allow_html=True,
        )

        if citas:
            for c in citas:
                estado_map = {
                    "pendiente":  "Pendiente",
                    "confirmada": "Confirmada",
                    "cancelada":  "Cancelada",
                    "completada": "Completada",
                }
                badge_map = {
                    "pendiente":  "badge-pendiente",
                    "confirmada": "badge-confirmada",
                    "cancelada":  "badge-cancelada",
                    "completada": "badge-completada",
                }
                e_label = estado_map.get(c["estado"], c["estado"])
                b_class = badge_map.get(c["estado"], "badge-pendiente")
                titulo  = (f"Cita #{c['id']}  —  {c['paciente_nombre']}  |  "
                           f"{c['medico_nombre']}  |  {c['fecha']}  {c['hora']}")
                with st.expander(titulo):
                    ca, cb = st.columns(2)
                    with ca:
                        st.markdown(f"**Paciente:** {c['paciente_nombre']}")
                        st.markdown(f"**Correo:** {c['paciente_email']}")
                        st.markdown(f"**Medico:** {c['medico_nombre']}")
                    with cb:
                        st.markdown(f"**Especialidad:** {c['especialidad']}")
                        st.markdown(f"**Fecha / Hora:** {c['fecha']} — {c['hora']}")
                        st.markdown(f"**Motivo:** {c.get('motivo') or 'No especificado'}")
                        st.markdown(
                            f'<span class="badge {b_class}">{e_label}</span>',
                            unsafe_allow_html=True,
                        )
        else:
            st.info("No se encontraron citas con los filtros seleccionados.")

    with tab2:
        st.markdown(
            "<p style='font-size:13px;color:#374151;margin-bottom:16px'>"
            "Complete los datos para registrar una nueva cita medica.</p>",
            unsafe_allow_html=True,
        )
        with st.form("form_nueva_cita", clear_on_submit=True):
            pacientes    = listar_pacientes()
            medicos      = listar_medicos()
            pac_opciones = {f"{p['nombre']}  (DNI {p['dni']})": p["id"] for p in pacientes}
            med_opciones = {f"{m['nombre']}  —  {m['especialidad']}": m["id"] for m in medicos}

            pac_sel = st.selectbox("Paciente", list(pac_opciones.keys()))
            med_sel = st.selectbox("Medico / Especialidad", list(med_opciones.keys()))

            col_fd, col_hr = st.columns(2)
            with col_fd:
                fecha_cita = st.date_input("Fecha de la cita", min_value=date.today())
            with col_hr:
                hora_cita = st.selectbox("Hora", [
                    "08:00","08:30","09:00","09:30","10:00","10:30","11:00","11:30",
                    "12:00","14:00","14:30","15:00","15:30","16:00","16:30","17:00","17:30",
                ])
            motivo    = st.text_area("Motivo de consulta", max_chars=200)
            submitted = st.form_submit_button("Registrar Cita", use_container_width=True)

            if submitted:
                res = crear_cita(
                    paciente_id=pac_opciones[pac_sel],
                    medico_id=med_opciones[med_sel],
                    fecha=str(fecha_cita), hora=hora_cita, motivo=motivo,
                )
                if res["ok"]:
                    st.success(f"{res['mensaje']}  (ID #{res['id']})")
                    cita_data = obtener_cita(res["id"])
                    if cita_data:
                        er = enviar_notificacion_completa(cita_data)
                        tgr = notificar_por_cita_tg(cita_data)
                        registrar_notificacion(res["id"], "email",    "enviado")
                        registrar_notificacion(res["id"], "telegram", "enviado")
                        st.info(f"Correo: {er['mensaje']}")
                        st.info(f"Telegram: {tgr['mensaje']}")
                else:
                    st.error(res["mensaje"])

    with tab3:
        st.markdown(
            "<p style='font-size:13px;color:#374151;margin-bottom:16px'>"
            "Modifique el estado de una cita existente.</p>",
            unsafe_allow_html=True,
        )
        col_id, col_st = st.columns([1, 2])
        with col_id:
            cita_id_input = st.number_input("ID de la cita", min_value=1, step=1)
        with col_st:
            nuevo_estado = st.selectbox(
                "Nuevo estado",
                ["pendiente", "confirmada", "cancelada", "completada"],
            )
        if st.button("Actualizar Estado", use_container_width=False):
            res = actualizar_estado_cita(int(cita_id_input), nuevo_estado)
            if res["ok"]:
                st.success(res["mensaje"])
                if nuevo_estado in ("confirmada", "cancelada"):
                    cita_data = obtener_cita(int(cita_id_input))
                    if cita_data:
                        er = enviar_notificacion_completa(cita_data)
                        tgr = notificar_por_cita_tg(cita_data)
                        registrar_notificacion(int(cita_id_input), "email",    "enviado")
                        registrar_notificacion(int(cita_id_input), "telegram", "enviado")
                        st.info(f"Correo: {er['mensaje']}")
                        st.info(f"Telegram: {tgr['mensaje']}")
            else:
                st.error(res["mensaje"])


# ══════════════════════════════════════════════════════════════════════════════
#  PAGINA: ASISTENTE VIRTUAL
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "Asistente Virtual":
    st.markdown('<p class="section-title">MediBot — Asistente Virtual de Clinica SANNA</p>',
                unsafe_allow_html=True)

    col_chat, col_panel = st.columns([3, 1])

    with col_panel:
        st.markdown(
            "<p style='font-size:11px;font-weight:700;text-transform:uppercase;"
            "letter-spacing:.07em;color:#6b7280;margin-bottom:10px'>Capacidades</p>",
            unsafe_allow_html=True,
        )
        capacidades = [
            "Informacion sobre especialidades",
            "Orientacion para agendar citas",
            "Consultas sobre sintomas",
            "Preparacion para examenes",
            "Precios y seguros aceptados",
            "Datos de contacto",
        ]
        for cap in capacidades:
            st.markdown(
                f"<p style='font-size:12px;color:#374151;margin:4px 0;padding-left:10px;"
                f"border-left:2px solid #c8a84b'>{ cap }</p>",
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Nueva conversacion", use_container_width=True):
            clear_session(st.session_state.chat_session_id)
            st.session_state.chat_session_id = f"session-{uuid.uuid4().hex[:10]}"
            st.session_state.chat_messages   = []
            st.rerun()

        st.markdown(
            "<p style='font-size:11px;font-weight:700;text-transform:uppercase;"
            "letter-spacing:.07em;color:#6b7280;margin:16px 0 10px'>Consultas frecuentes</p>",
            unsafe_allow_html=True,
        )
        preguntas = [
            "Que especialidades tienen?",
            "Cuanto cuesta una consulta?",
            "Que seguros aceptan?",
            "Tengo dolor de cabeza frecuente",
            "Como agendo una cita?",
        ]
        for pregunta in preguntas:
            if st.button(pregunta, key=f"q_{pregunta[:18]}", use_container_width=True):
                st.session_state.chat_messages.append({"role": "user", "content": pregunta})
                result = chat_with_sanna(st.session_state.chat_session_id, pregunta)
                st.session_state.chat_messages.append(
                    {"role": "assistant", "content": result["response"]}
                )
                st.rerun()

    with col_chat:
        if not st.session_state.chat_messages:
            st.markdown(
                "<div style='background:#f7f8fa;border:1px solid #e0e4ea;border-radius:6px;"
                "padding:24px;text-align:center;margin-bottom:16px'>"
                "<p style='font-size:15px;font-weight:700;color:#003087;margin:0 0 6px'>MediBot</p>"
                "<p style='font-size:13px;color:#6b7280;margin:0'>"
                "Asistente virtual de Clinica SANNA.<br>"
                "Escriba su consulta para comenzar.</p>"
                "</div>",
                unsafe_allow_html=True,
            )

        chat_container = st.container(height=440)
        with chat_container:
            for msg in st.session_state.chat_messages:
                if msg["role"] == "user":
                    st.markdown(
                        f'<p class="msg-label msg-label-right">Usted</p>'
                        f'<div class="msg-user">{msg["content"]}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<p class="msg-label">MediBot</p>'
                        f'<div class="msg-bot">{msg["content"]}</div>',
                        unsafe_allow_html=True,
                    )

        with st.form("chat_form", clear_on_submit=True):
            col_inp, col_btn = st.columns([5, 1])
            with col_inp:
                user_input = st.text_input(
                    "Mensaje",
                    placeholder="Escriba su consulta aqui...",
                    label_visibility="collapsed",
                )
            with col_btn:
                send = st.form_submit_button("Enviar", use_container_width=True)

            if send and user_input.strip():
                st.session_state.chat_messages.append({"role": "user", "content": user_input})
                with st.spinner("Procesando respuesta..."):
                    result = chat_with_sanna(st.session_state.chat_session_id, user_input)
                st.session_state.chat_messages.append(
                    {"role": "assistant", "content": result["response"]}
                )
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  PAGINA: PACIENTES
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "Pacientes":
    st.markdown('<p class="section-title">Gestion de Pacientes</p>', unsafe_allow_html=True)

    tab_ver, tab_nuevo, tab_buscar = st.tabs(["Listado", "Registrar Paciente", "Buscar por DNI"])

    with tab_ver:
        pacientes = listar_pacientes()
        if pacientes:
            df = pd.DataFrame(pacientes)[
                ["id","nombre","dni","email","telefono","fecha_nac","creado_en"]
            ]
            df.columns = ["ID","Nombre","DNI","Correo","Telefono","Fecha Nac.","Registrado"]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.markdown(
                f"<p style='font-size:12px;color:#9ca3af;margin-top:8px'>"
                f"Total: {len(pacientes)} registro(s)</p>",
                unsafe_allow_html=True,
            )
        else:
            st.info("No hay pacientes registrados.")

    with tab_nuevo:
        st.markdown(
            "<p style='font-size:13px;color:#374151;margin-bottom:16px'>"
            "Complete el formulario para registrar un nuevo paciente.</p>",
            unsafe_allow_html=True,
        )
        with st.form("form_nuevo_paciente", clear_on_submit=True):
            col_a, col_b = st.columns(2)
            with col_a:
                nombre   = st.text_input("Nombre completo *")
                dni      = st.text_input("DNI (8 digitos) *", max_chars=8)
                email    = st.text_input("Correo electronico *")
            with col_b:
                telefono  = st.text_input("Telefono", placeholder="+51987654321")
                fecha_nac = st.date_input("Fecha de nacimiento", value=date(1990, 1, 1))
            sub = st.form_submit_button("Registrar Paciente", use_container_width=True)

            if sub:
                if not nombre or not dni or not email:
                    st.error("Los campos marcados con * son obligatorios.")
                elif len(dni) != 8 or not dni.isdigit():
                    st.error("El DNI debe tener exactamente 8 digitos numericos.")
                else:
                    res = crear_paciente(nombre, dni, email, telefono, str(fecha_nac))
                    if res["ok"]:
                        st.success(f"{res['mensaje']}  (ID #{res['id']})")
                    else:
                        st.error(res["mensaje"])

    with tab_buscar:
        col_dni, col_btn = st.columns([2, 1])
        with col_dni:
            dni_q = st.text_input("Numero de DNI", max_chars=8, placeholder="12345678",
                                  label_visibility="collapsed")
        with col_btn:
            if st.button("Buscar", use_container_width=True):
                if len(dni_q) == 8 and dni_q.isdigit():
                    pac = buscar_paciente_por_dni(dni_q)
                    if pac:
                        st.success(f"Paciente encontrado: {pac['nombre']}")
                        c1, c2 = st.columns(2)
                        with c1:
                            st.markdown(f"**ID:** {pac['id']}")
                            st.markdown(f"**Nombre:** {pac['nombre']}")
                            st.markdown(f"**DNI:** {pac['dni']}")
                        with c2:
                            st.markdown(f"**Correo:** {pac['email']}")
                            st.markdown(f"**Telefono:** {pac['telefono']}")
                            st.markdown(f"**Fecha Nac.:** {pac['fecha_nac']}")
                    else:
                        st.warning(f"No se encontro ningun paciente con DNI {dni_q}.")
                else:
                    st.error("Ingrese un DNI valido de 8 digitos.")


# ══════════════════════════════════════════════════════════════════════════════
#  PAGINA: NOTIFICACIONES
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "Notificaciones":
    st.markdown('<p class="section-title">Registro de Notificaciones</p>', unsafe_allow_html=True)

    tab_log, tab_prueba = st.tabs(["Historial de Mensajes", "Prueba de Envio"])

    with tab_log:
        mensajes = get_mensajes_log()
        if mensajes:
            st.markdown(
                f"<p style='font-size:12px;color:#6b7280;margin-bottom:12px'>"
                f"{len(mensajes)} mensaje(s) registrado(s) en esta sesion</p>",
                unsafe_allow_html=True,
            )
            for m in mensajes:
                modo   = "SIMULADO" if m.get("simulado") else "ENVIADO"
                titulo = f"[{modo}]  {m['tipo'].upper()}  —  Chat {m.get('chat_id','?')}  —  {m['timestamp']}"
                with st.expander(titulo):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**Tipo:** {m['tipo'].capitalize()}")
                        st.markdown(f"**Chat ID:** {m.get('chat_id','N/A')}")
                        st.markdown(f"**Estado:** {m['estado']}")
                    with c2:
                        st.markdown(f"**Fecha/hora:** {m['timestamp']}")
                        st.markdown(f"**Modo:** {'Simulacion' if m.get('simulado') else 'Real'}")
                    st.markdown(
                        f"<p style='font-size:12px;color:#6b7280;font-style:italic;"
                        f"margin-top:8px'>{m['mensaje']}</p>",
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No hay mensajes registrados. Se generan al agendar o actualizar citas.")

    with tab_prueba:
        st.markdown(
            "<p style='font-size:13px;color:#374151;margin-bottom:16px'>"
            "Pruebe el envio de notificaciones sin crear una cita real.</p>",
            unsafe_allow_html=True,
        )
        with st.form("form_prueba_notif"):
            col_a, col_b = st.columns(2)
            with col_a:
                test_nombre   = st.text_input("Nombre del paciente", value="Paciente de Prueba")
                test_email    = st.text_input("Correo electronico",   value="prueba@test.com")
            with col_b:
                test_telefono = st.text_input("Telefono", value="+51987654321")
                test_tipo     = st.selectbox(
                    "Tipo de notificacion",
                    ["confirmacion", "recordatorio", "cancelacion"],
                )
            enviar = st.form_submit_button("Enviar Notificacion de Prueba", use_container_width=True)

            if enviar:
                from automation.email_sender import (
                    enviar_confirmacion_cita, enviar_recordatorio_cita, enviar_cancelacion_cita
                )
                from automation.telegram_sender import (
                    notificar_confirmacion_tg, notificar_recordatorio_tg, notificar_cancelacion_tg
                )
                kw_email = dict(
                    email=test_email, paciente=test_nombre,
                    medico="Dr. Carlos Mendoza", especialidad="Medicina General",
                    fecha=str(date.today() + timedelta(days=1)),
                    hora="09:00", motivo="Prueba del sistema", cita_id=0,
                )
                kw_tg = dict(
                    chat_id=os.getenv("TELEGRAM_CHAT_ID", "5339568527"),
                    paciente=test_nombre,
                    medico="Dr. Carlos Mendoza", especialidad="Medicina General",
                    fecha=str(date.today() + timedelta(days=1)),
                    hora="09:00", cita_id=0,
                )
                fn_e  = {"confirmacion": enviar_confirmacion_cita,
                         "recordatorio": enviar_recordatorio_cita,
                         "cancelacion":  enviar_cancelacion_cita}[test_tipo]
                fn_tg = {"confirmacion": notificar_confirmacion_tg,
                         "recordatorio": notificar_recordatorio_tg,
                         "cancelacion":  notificar_cancelacion_tg}[test_tipo]
                re  = fn_e(**kw_email)
                rtg = fn_tg(**kw_tg)
                if re["ok"]:
                    st.success(f"Correo: {re['mensaje']}")
                else:
                    st.error(f"Correo: {re['mensaje']}")
                if rtg["ok"]:
                    st.success(f"Telegram: {rtg['mensaje']}")
                else:
                    st.error(f"Telegram: {rtg['mensaje']}")
