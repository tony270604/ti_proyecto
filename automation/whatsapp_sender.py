"""
Clínica SANNA - Módulo de Automatización WhatsApp
Envío de notificaciones vía Twilio WhatsApp API (con modo simulación)
"""

import os
from datetime import datetime
from typing import Optional

# ─── Configuración Twilio ───────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID   = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN    = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

# Log interno de mensajes simulados (útil para el dashboard)
_mensajes_log: list[dict] = []


def _get_twilio_client():
    """Retorna cliente Twilio si las credenciales están disponibles."""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        return None
    try:
        from twilio.rest import Client
        return Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    except ImportError:
        return None


def _enviar_whatsapp(numero: str, mensaje: str, tipo: str) -> dict:
    """
    Envía mensaje WhatsApp vía Twilio.
    Si no hay credenciales, simula el envío y lo registra en el log.
    """
    numero_wa = f"whatsapp:{numero}" if not numero.startswith("whatsapp:") else numero
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    registro = {
        "timestamp": timestamp,
        "numero":    numero,
        "tipo":      tipo,
        "mensaje":   mensaje[:80] + "..." if len(mensaje) > 80 else mensaje,
        "estado":    "",
        "simulado":  False,
    }

    client = _get_twilio_client()

    if client is None:
        # ── Modo simulación ──────────────────────────────────────────────────
        print(f"\n{'='*55}")
        print(f"  📱 [SIMULACIÓN WhatsApp] {timestamp}")
        print(f"  Para: {numero}")
        print(f"  Tipo: {tipo}")
        print(f"  Mensaje:\n{mensaje}")
        print(f"{'='*55}\n")
        registro["estado"]   = "simulado"
        registro["simulado"] = True
        _mensajes_log.append(registro)
        return {"ok": True, "simulado": True,
                "mensaje": f"WhatsApp simulado enviado a {numero}"}

    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_FROM,
            to=numero_wa,
            body=mensaje,
        )
        registro["estado"]   = "enviado"
        registro["sid"]      = message.sid
        _mensajes_log.append(registro)
        return {"ok": True, "simulado": False, "sid": message.sid,
                "mensaje": f"WhatsApp enviado a {numero}"}

    except Exception as e:
        registro["estado"] = f"error: {str(e)}"
        _mensajes_log.append(registro)
        return {"ok": False, "mensaje": f"Error Twilio: {str(e)}"}


# ─── Mensajes de Citas ──────────────────────────────────────────────────────────
def notificar_confirmacion(telefono: str, paciente: str, medico: str,
                           especialidad: str, fecha: str, hora: str,
                           cita_id: int) -> dict:
    """Envía confirmación de cita por WhatsApp."""
    mensaje = (
        f"🏥 *Clínica SANNA*\n\n"
        f"¡Hola {paciente}! ✅\n\n"
        f"Tu cita ha sido *confirmada*:\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🔖 N° Cita: #{cita_id}\n"
        f"👨‍⚕️ Médico: {medico}\n"
        f"🩺 Especialidad: {especialidad}\n"
        f"📅 Fecha: {fecha}\n"
        f"⏰ Hora: {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━\n\n"
        f"📋 Por favor llega 15 minutos antes con tu DNI.\n\n"
        f"📞 Consultas: (01) 611-9900\n"
        f"_Clínica SANNA - Tu salud, nuestra prioridad_ 💙"
    )
    return _enviar_whatsapp(telefono, mensaje, "confirmacion")


def notificar_recordatorio(telefono: str, paciente: str, medico: str,
                           especialidad: str, fecha: str, hora: str,
                           cita_id: int) -> dict:
    """Envía recordatorio de cita por WhatsApp (24h antes)."""
    mensaje = (
        f"🏥 *Clínica SANNA*\n\n"
        f"⏰ Recordatorio para {paciente}:\n\n"
        f"Tienes una cita *mañana*:\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🔖 N° Cita: #{cita_id}\n"
        f"👨‍⚕️ Médico: {medico}\n"
        f"🩺 Especialidad: {especialidad}\n"
        f"📅 Fecha: {fecha}\n"
        f"⏰ Hora: {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━\n\n"
        f"Para cancelar o reprogramar llama al (01) 611-9900 con al menos 2h de anticipación.\n\n"
        f"_Clínica SANNA_ 💙"
    )
    return _enviar_whatsapp(telefono, mensaje, "recordatorio")


def notificar_cancelacion(telefono: str, paciente: str, medico: str,
                          especialidad: str, fecha: str, hora: str,
                          cita_id: int) -> dict:
    """Envía notificación de cancelación por WhatsApp."""
    mensaje = (
        f"🏥 *Clínica SANNA*\n\n"
        f"❌ Hola {paciente},\n\n"
        f"Tu cita ha sido *cancelada*:\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🔖 N° Cita: #{cita_id}\n"
        f"👨‍⚕️ Médico: {medico}\n"
        f"📅 Fecha: {fecha} - {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━\n\n"
        f"Para reagendar:\n"
        f"📞 (01) 611-9900\n"
        f"🌐 www.sanna.pe\n\n"
        f"_Clínica SANNA - Tu salud, nuestra prioridad_ 💙"
    )
    return _enviar_whatsapp(telefono, mensaje, "cancelacion")


def notificar_por_cita(cita_data: dict) -> dict:
    """
    Wrapper que envía el mensaje WhatsApp adecuado según el estado de la cita.
    cita_data debe contener los campos retornados por obtener_cita() de database.py
    """
    estado = cita_data.get("estado", "pendiente")
    kwargs = dict(
        telefono     = cita_data.get("paciente_telefono", ""),
        paciente     = cita_data["paciente_nombre"],
        medico       = cita_data["medico_nombre"],
        especialidad = cita_data["especialidad"],
        fecha        = cita_data["fecha"],
        hora         = cita_data["hora"],
        cita_id      = cita_data["id"],
    )
    if not kwargs["telefono"]:
        return {"ok": False, "mensaje": "El paciente no tiene teléfono registrado."}

    if estado == "confirmada":
        return notificar_confirmacion(**kwargs)
    elif estado == "cancelada":
        return notificar_cancelacion(**kwargs)
    else:
        return notificar_recordatorio(**kwargs)


def get_mensajes_log() -> list[dict]:
    """Retorna el log de mensajes enviados/simulados (para el dashboard)."""
    return list(reversed(_mensajes_log))


if __name__ == "__main__":
    resultado = notificar_confirmacion(
        telefono="+51987654321",
        paciente="Ana García",
        medico="Dr. Carlos Mendoza",
        especialidad="Medicina General",
        fecha="2026-12-10",
        hora="09:00",
        cita_id=1,
    )
    print(resultado)
