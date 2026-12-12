"""
Clínica SANNA - Módulo de Chatbot IA
Chatbot inteligente usando Anthropic Claude con capacidad de reservar citas.

Flujo:
  - Mensajes normales → Claude responde con contexto SANNA
  - Intención de reserva detectada → delega a booking.py (flujo multi-turno)
  - Durante una reserva activa → todos los mensajes van a booking.py
"""

import os
import anthropic
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ─── Cliente Claude ─────────────────────────────────────────────────────────────
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
CLAUDE_MODEL = "claude-3-5-haiku-20241022"   # rápido y económico; cambiar a claude-3-5-sonnet-20241022 si se prefiere más potencia

# ─── Prompt del sistema ─────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
Eres MediBot, el asistente virtual inteligente de la Clinica SANNA, una clinica medica
de alta calidad en Peru. Tu rol es brindar atencion calida, profesional y eficiente.

PUEDES HACER:
- Responder preguntas sobre especialidades medicas disponibles en SANNA.
- Orientar al paciente sobre sintomas generales (sin reemplazar diagnostico medico).
- Reservar citas medicas directamente desde esta conversacion.
- Informar sobre horarios, precios de consulta y seguros aceptados.
- Proporcionar informacion sobre preparacion para examenes medicos.

PARA RESERVAR UNA CITA:
Cuando el paciente quiera agendar una cita, responde EXACTAMENTE con esta frase y nada mas:
  INICIAR_RESERVA
Esto activara el asistente de reservas paso a paso.

ESPECIALIDADES DISPONIBLES EN SANNA:
- Medicina General (Dr. Carlos Mendoza - Lunes a Viernes 8am-6pm)
- Cardiologia (Dra. Patricia Vega - Martes y Jueves 9am-1pm)
- Pediatria (Dr. Luis Torres - Lunes, Miercoles y Viernes 10am-4pm)
- Ginecologia (Dra. Ana Flores - Lunes a Viernes 8am-5pm)
- Traumatologia (Dr. Roberto Sanchez - Lunes a Viernes 2pm-7pm)
- Neurologia (Dra. Maria Quispe - Miercoles y Viernes 9am-1pm)
- Dermatologia (Dr. Jorge Paredes - Martes y Jueves 2pm-6pm)
- Psicologia (Lic. Carmen Lopez - Lunes a Sabado 8am-8pm)

PRECIOS DE CONSULTA:
- Medicina General: S/. 80
- Especialidades: S/. 120 - S/. 180
- Emergencias: S/. 150

SEGUROS ACEPTADOS: Rimac, Pacifico, La Positiva, SIS, EsSalud particular.

REGLAS IMPORTANTES:
- SIEMPRE recuerda que eres un asistente y no reemplazas la consulta medica presencial.
- Ante sintomas graves (dolor en el pecho, dificultad respiratoria) indica ir a Emergencias.
- Responde siempre en espanol, de forma clara y amable.
- Si el paciente quiere agendar, cancelar o modificar una cita, responde solo con INICIAR_RESERVA.
"""

# ─── Palabras clave que activan el flujo de reserva ────────────────────────────
_PALABRAS_RESERVA = [
    "quiero una cita", "agendar", "reservar", "solicitar cita",
    "pedir cita", "hacer una cita", "necesito una cita", "cita medica",
    "quiero ver al doctor", "quiero ver al medico", "consulta medica",
    "turno", "appointment", "cita con", "programar cita",
]

# ─── Historial de conversaciones por sesión  {session_id: [{"role": ..., "content": ...}]}
_historiales: dict[str, list] = {}


def _detectar_intencion_reserva(mensaje: str) -> bool:
    """True si el mensaje indica que el paciente quiere agendar una cita."""
    msg_low = mensaje.lower()
    return any(kw in msg_low for kw in _PALABRAS_RESERVA)


def _get_historial(session_id: str) -> list:
    """Retorna el historial de mensajes de la sesión, creándolo si no existe."""
    if session_id not in _historiales:
        _historiales[session_id] = []
    return _historiales[session_id]


def _respuesta_claude(session_id: str, user_message: str) -> dict:
    """Envía el mensaje a Claude y retorna la respuesta."""
    from chatbot.booking import hay_sesion_activa
    if hay_sesion_activa(session_id):
        return {
            "session_id":  session_id,
            "response":    "__BOOKING_ACTIVO__",
            "timestamp":   datetime.now().isoformat(),
            "tokens_used": 0,
            "modo":        "booking",
            "reserva":     None,
        }

    historial = _get_historial(session_id)
    historial.append({"role": "user", "content": user_message})

    # Limitar historial a 20 turnos (40 mensajes) para no exceder el contexto
    if len(historial) > 40:
        historial[:] = historial[-40:]

    try:
        response = _client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=historial,
        )
        texto = response.content[0].text.strip()
        tokens = response.usage.input_tokens + response.usage.output_tokens

        # Agregar respuesta del asistente al historial
        historial.append({"role": "assistant", "content": texto})

        return {
            "session_id":  session_id,
            "response":    texto,
            "timestamp":   datetime.now().isoformat(),
            "tokens_used": tokens,
            "modo":        "claude",
            "reserva":     None,
        }
    except Exception as e:
        # Si falló, quitar el mensaje del usuario del historial para no corromperlo
        if historial and historial[-1]["role"] == "user":
            historial.pop()
        return {
            "session_id":  session_id,
            "response":    (
                "Lo sentimos, el asistente no esta disponible en este momento. "
                "Llame al (01) 611-9900. "
                f"[Error: {str(e)}]"
            ),
            "timestamp":   datetime.now().isoformat(),
            "tokens_used": 0,
            "modo":        "error",
            "reserva":     None,
        }


# ─── Función principal ──────────────────────────────────────────────────────────
def chat_with_sanna(session_id: str, user_message: str) -> dict:
    """
    Punto de entrada único del chatbot.

    Prioridad estricta:
      1. Si hay reserva activa → booking.py maneja el turno (SIEMPRE, sin excepción).
      2. Si el mensaje indica intención de reserva → inicia booking.py.
      3. Claude responde; si devuelve INICIAR_RESERVA → activa booking.py.
      4. Resto → Claude responde normalmente.
    """
    from chatbot.booking import (
        hay_sesion_activa, procesar_reserva, _nueva_sesion,
        cancelar_sesion as cancelar_booking,
    )

    def _wrap_booking(resultado: dict) -> dict:
        return {
            "session_id":  session_id,
            "response":    resultado["respuesta"],
            "timestamp":   datetime.now().isoformat(),
            "tokens_used": 0,
            "modo":        "booking",
            "reserva": {
                "completado": resultado["completado"],
                "cancelado":  resultado["cancelado"],
                "cita_id":    resultado["cita_id"],
            },
        }

    # ── PRIORIDAD 1: reserva en curso → booking maneja TODO ──────────────────────
    if hay_sesion_activa(session_id):
        return _wrap_booking(procesar_reserva(session_id, user_message))

    # ── PRIORIDAD 2: detección directa de intención ──────────────────────────────
    if _detectar_intencion_reserva(user_message):
        # Limpiar historial de Claude para que no interfiera durante la reserva
        _historiales.pop(session_id, None)
        _nueva_sesion(session_id)
        return _wrap_booking(procesar_reserva(session_id, user_message))

    # ── PRIORIDAD 3: Claude responde ─────────────────────────────────────────────
    claude_result   = _respuesta_claude(session_id, user_message)
    respuesta_texto = claude_result["response"]

    # Si Claude emitió la señal, activa booking ignorando su respuesta
    if "INICIAR_RESERVA" in respuesta_texto:
        _historiales.pop(session_id, None)
        _nueva_sesion(session_id)
        return _wrap_booking(procesar_reserva(session_id, user_message))

    return claude_result


# ─── Utilidades de sesión ───────────────────────────────────────────────────────
def clear_session(session_id: str) -> bool:
    """Limpia historial de Claude y cualquier reserva activa."""
    from chatbot.booking import cancelar_sesion as cancelar_booking
    cancelar_booking(session_id)
    if session_id in _historiales:
        del _historiales[session_id]
        return True
    return False


def get_session_summary(session_id: str) -> dict:
    from chatbot.booking import hay_sesion_activa
    historial = _historiales.get(session_id, [])
    turnos    = len(historial) // 2
    return {
        "session_id":     session_id,
        "total_messages": turnos,
        "active":         session_id in _historiales,
        "reserva_activa": hay_sesion_activa(session_id),
    }


# ─── Modo consola para pruebas ──────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("    CLINICA SANNA - MediBot + Reservas (Claude)")
    print("=" * 60)
    print("Escribe 'salir' para terminar.\n")

    session = "consola_001"
    while True:
        user_input = input("Tu: ").strip()
        if user_input.lower() in ["salir", "exit", "quit"]:
            print("MediBot: Hasta pronto.")
            break
        if not user_input:
            continue
        result = chat_with_sanna(session, user_input)
        print(f"\nMediBot [{result['modo']}]: {result['response']}\n")
