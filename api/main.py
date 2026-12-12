"""
Clínica SANNA - API Backend con FastAPI
Endpoints para chatbot, gestión de citas, automatización de notificaciones
y scheduler de recordatorios automáticos (MySQL)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid
from contextlib import asynccontextmanager

from db.database import (
    crear_paciente, buscar_paciente_por_dni, listar_pacientes,
    listar_medicos, crear_cita, obtener_cita, listar_citas,
    actualizar_estado_cita, obtener_estadisticas, registrar_notificacion,
)
from chatbot.chatbot import chat_with_sanna, clear_session, get_session_summary
from automation.email_sender import enviar_notificacion_completa
from automation.telegram_sender import notificar_por_cita_tg, get_mensajes_log as get_telegram_log
from automation.scheduler import (
    iniciar_scheduler, detener_scheduler, estado_scheduler, procesar_recordatorios,
)

# ─── Lifespan: arranca/detiene el scheduler junto con la API ───────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    iniciar_scheduler()          # ← arranca al iniciar la API
    yield
    detener_scheduler()          # ← se detiene al apagar la API

# ─── App FastAPI ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Clínica SANNA API",
    description=(
        "API REST para el sistema de atención médica de Clínica SANNA. "
        "Integra chatbot IA (Gemini), gestión de citas con MySQL, "
        "automatización de notificaciones y scheduler de recordatorios."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Schemas Pydantic ───────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    mensaje:    str           = Field(..., min_length=1, max_length=1000,
                                      example="¿Qué especialidades tienen?")
    session_id: Optional[str] = Field(None, example="paciente-abc-123")

class ChatResponse(BaseModel):
    session_id:     str
    respuesta:      str
    timestamp:      str
    tokens_usados:  int
    modo:           str = "gemini"          # gemini | booking | error
    reserva:        Optional[dict] = None   # {completado, cancelado, cita_id}

class PacienteCreate(BaseModel):
    nombre:    str            = Field(..., min_length=2,  example="Ana García")
    dni:       str            = Field(..., min_length=8, max_length=8, example="12345678")
    email:     str            = Field(..., example="ana@gmail.com")
    telefono:  Optional[str]  = Field("",  example="+51987654321")
    fecha_nac: Optional[str]  = Field("",  example="1990-05-15")

class CitaCreate(BaseModel):
    paciente_id: int          = Field(..., example=1)
    medico_id:   int          = Field(..., example=1)
    fecha:       str          = Field(..., example="2026-12-15")
    hora:        str          = Field(..., example="09:00")
    motivo:      Optional[str]= Field("",  example="Control anual")

class EstadoUpdate(BaseModel):
    estado: str = Field(..., example="confirmada")


# ══════════════════════════════════════════════════════════════════════════════
#  SISTEMA
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/", tags=["Sistema"])
def raiz():
    return {
        "sistema":   "Clínica SANNA API",
        "version":   "2.0.0",
        "estado":    "operativo",
        "db":        "MySQL",
        "timestamp": datetime.now().isoformat(),
        "docs":      "/docs",
    }

@app.get("/health", tags=["Sistema"])
def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# ══════════════════════════════════════════════════════════════════════════════
#  CHATBOT IA
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/chatbot/mensaje", response_model=ChatResponse, tags=["Chatbot IA"])
def enviar_mensaje_chatbot(request: ChatRequest):
    """
    Envía un mensaje al asistente virtual MediBot (Google Gemini).
    Detecta automáticamente intención de reserva y activa el flujo
    conversacional para agendar citas con notificaciones en tiempo real.

    Campos de respuesta adicionales:
    - modo: 'gemini' (respuesta IA normal) | 'booking' (flujo de reserva)
    - reserva: null | {completado, cancelado, cita_id}
    """
    session_id = request.session_id or f"session-{uuid.uuid4().hex[:12]}"
    result     = chat_with_sanna(session_id, request.mensaje)
    return ChatResponse(
        session_id    = result["session_id"],
        respuesta     = result["response"],
        timestamp     = result["timestamp"],
        tokens_usados = result.get("tokens_used", 0),
        modo          = result.get("modo", "gemini"),
        reserva       = result.get("reserva"),
    )

@app.delete("/chatbot/sesion/{session_id}", tags=["Chatbot IA"])
def limpiar_sesion(session_id: str):
    clear_session(session_id)
    return {"mensaje": f"Sesión '{session_id}' eliminada."}

@app.get("/chatbot/sesion/{session_id}", tags=["Chatbot IA"])
def info_sesion(session_id: str):
    return get_session_summary(session_id)


# ══════════════════════════════════════════════════════════════════════════════
#  PACIENTES
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/pacientes", tags=["Pacientes"])
def listar_todos_pacientes():
    """Lista todos los pacientes registrados en MySQL."""
    return listar_pacientes()

@app.post("/pacientes", status_code=201, tags=["Pacientes"])
def registrar_paciente(data: PacienteCreate):
    """Registra un nuevo paciente en MySQL."""
    resultado = crear_paciente(
        nombre    = data.nombre,
        dni       = data.dni,
        email     = data.email,
        telefono  = data.telefono or "",
        fecha_nac = data.fecha_nac or "",
    )
    if not resultado["ok"]:
        raise HTTPException(status_code=409, detail=resultado["mensaje"])
    return resultado

@app.get("/pacientes/buscar", tags=["Pacientes"])
def buscar_paciente(dni: str = Query(..., min_length=8, max_length=8)):
    """Busca un paciente por DNI."""
    paciente = buscar_paciente_por_dni(dni)
    if not paciente:
        raise HTTPException(status_code=404, detail=f"No se encontró paciente con DNI {dni}.")
    return paciente


# ══════════════════════════════════════════════════════════════════════════════
#  MÉDICOS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/medicos", tags=["Médicos"])
def listar_todos_medicos(especialidad: str = Query("", description="Filtrar por especialidad")):
    return listar_medicos(especialidad)


# ══════════════════════════════════════════════════════════════════════════════
#  CITAS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/citas", tags=["Citas"])
def listar_todas_citas(
    estado: str = Query("", description="pendiente | confirmada | cancelada | completada"),
    fecha:  str = Query("", description="YYYY-MM-DD"),
):
    return listar_citas(estado=estado, fecha=fecha)

@app.post("/citas", status_code=201, tags=["Citas"])
def agendar_cita(data: CitaCreate):
    """
    Agenda una cita y dispara automáticamente notificaciones
    de confirmación por correo y WhatsApp.
    """
    resultado = crear_cita(
        paciente_id = data.paciente_id,
        medico_id   = data.medico_id,
        fecha       = data.fecha,
        hora        = data.hora,
        motivo      = data.motivo or "",
    )
    if not resultado["ok"]:
        raise HTTPException(status_code=409, detail=resultado["mensaje"])

    cita_data     = obtener_cita(resultado["id"])
    notificaciones = {}
    if cita_data:
        email_r = enviar_notificacion_completa(cita_data)
        tg_r    = notificar_por_cita_tg(cita_data)
        notificaciones = {"email": email_r, "telegram": tg_r}
        registrar_notificacion(resultado["id"], "email",    "enviado" if email_r["ok"] else "error")
        registrar_notificacion(resultado["id"], "telegram", "enviado" if tg_r["ok"]    else "error")

    return {**resultado, "notificaciones": notificaciones}

@app.get("/citas/{cita_id}", tags=["Citas"])
def obtener_detalle_cita(cita_id: int):
    cita = obtener_cita(cita_id)
    if not cita:
        raise HTTPException(status_code=404, detail=f"Cita #{cita_id} no encontrada.")
    return cita

@app.patch("/citas/{cita_id}/estado", tags=["Citas"])
def cambiar_estado_cita(cita_id: int, data: EstadoUpdate):
    """
    Cambia el estado de una cita. Si pasa a 'confirmada' o 'cancelada'
    se envían notificaciones automáticas.
    """
    if not obtener_cita(cita_id):
        raise HTTPException(status_code=404, detail=f"Cita #{cita_id} no encontrada.")
    resultado = actualizar_estado_cita(cita_id, data.estado)
    if not resultado["ok"]:
        raise HTTPException(status_code=400, detail=resultado["mensaje"])

    notificaciones = {}
    if data.estado in ("confirmada", "cancelada"):
        cita_data = obtener_cita(cita_id)
        if cita_data:
            email_r = enviar_notificacion_completa(cita_data)
            tg_r    = notificar_por_cita_tg(cita_data)
            notificaciones = {"email": email_r, "telegram": tg_r}
            registrar_notificacion(cita_id, "email",    "enviado" if email_r["ok"] else "error")
            registrar_notificacion(cita_id, "telegram", "enviado" if tg_r["ok"]    else "error")

    return {**resultado, "notificaciones": notificaciones}


# ══════════════════════════════════════════════════════════════════════════════
#  RECORDATORIOS
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/recordatorios/enviar-ahora", tags=["Recordatorios"])
def enviar_recordatorios_ahora():
    """
    Dispara manualmente el proceso de recordatorios.
    Busca citas de MAÑANA con recordatorio_enviado=0 y envía
    correo + WhatsApp a cada paciente.
    """
    resumen = procesar_recordatorios()
    return resumen

@app.get("/recordatorios/scheduler", tags=["Recordatorios"])
def ver_estado_scheduler():
    """Muestra si el scheduler automático está activo y sus últimos logs."""
    return estado_scheduler()

@app.post("/recordatorios/scheduler/iniciar", tags=["Recordatorios"])
def iniciar_scheduler_endpoint():
    """Inicia el scheduler automático de recordatorios (cada hora)."""
    return iniciar_scheduler()

@app.post("/recordatorios/scheduler/detener", tags=["Recordatorios"])
def detener_scheduler_endpoint():
    """Detiene el scheduler automático."""
    return detener_scheduler()


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD / ESTADÍSTICAS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/estadisticas", tags=["Dashboard"])
def obtener_stats():
    """Estadísticas generales desde MySQL para el dashboard Streamlit."""
    return obtener_estadisticas()

@app.get("/notificaciones/log", tags=["Dashboard"])
def log_notificaciones():
    """Log de mensajes Telegram enviados en esta sesion."""
    return get_telegram_log()
