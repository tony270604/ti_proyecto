"""
Clínica SANNA - Módulo de Notificaciones Telegram
Envío de notificaciones de citas vía Telegram Bot API
"""

import os
import urllib.request
import json
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

# Cargar .env al importar el módulo
load_dotenv()

# Log interno de mensajes (para el dashboard)
_mensajes_log: list[dict] = []


def _get_config():
    """Lee token y chat_id en cada llamada para respetar load_dotenv tardío."""
    return (
        os.getenv("TELEGRAM_BOT_TOKEN", ""),
        os.getenv("TELEGRAM_CHAT_ID",   ""),
    )


def _enviar_telegram(chat_id: str, mensaje: str, tipo: str) -> dict:
    """
    Envía un mensaje vía Telegram Bot API usando urllib (sin dependencias externas).
    Si no hay token/chat_id configurados, simula el envío.
    """
    token, default_chat = _get_config()
    effective_chat_id   = chat_id or default_chat

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    registro  = {
        "timestamp": timestamp,
        "chat_id":   effective_chat_id,
        "tipo":      tipo,
        "mensaje":   mensaje[:80] + "..." if len(mensaje) > 80 else mensaje,
        "estado":    "",
        "simulado":  False,
    }

    if not token or not effective_chat_id:
        print(f"\n{'='*55}")
        print(f"  [SIMULACION Telegram] {timestamp}")
        print(f"  Chat ID: {effective_chat_id or 'no configurado'}")
        print(f"  Token disponible: {'si' if token else 'no'}")
        print(f"  Tipo: {tipo}")
        print(f"{'='*55}\n")
        registro["estado"]   = "simulado"
        registro["simulado"] = True
        _mensajes_log.insert(0, registro)
        return {"ok": True, "simulado": True,
                "mensaje": f"Telegram simulado — chat_id={effective_chat_id}"}

    try:
        url     = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = json.dumps({
            "chat_id":    effective_chat_id,
            "text":       mensaje,
            "parse_mode": "Markdown",
        }).encode("utf-8")

        req = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())

        if result.get("ok"):
            registro["estado"]     = "enviado"
            registro["message_id"] = result["result"]["message_id"]
            _mensajes_log.insert(0, registro)
            return {"ok": True, "simulado": False,
                    "mensaje": f"Telegram enviado a chat_id={effective_chat_id}",
                    "message_id": result["result"]["message_id"]}
        else:
            raise Exception(result.get("description", "Error desconocido"))

    except Exception as e:
        registro["estado"] = f"error: {str(e)}"
        _mensajes_log.insert(0, registro)
        return {"ok": False, "mensaje": f"Error Telegram: {str(e)}"}


# ─── Mensajes de Citas ──────────────────────────────────────────────────────────
def notificar_confirmacion_tg(chat_id: str, paciente: str, medico: str,
                               especialidad: str, fecha: str, hora: str,
                               cita_id: int) -> dict:
    mensaje = (
        f"*Clinica SANNA*\n\n"
        f"Estimado/a *{paciente}*, su cita ha sido *confirmada*.\n\n"
        f"*N de Cita:* #{cita_id}\n"
        f"*Medico:* {medico}\n"
        f"*Especialidad:* {especialidad}\n"
        f"*Fecha:* {fecha}\n"
        f"*Hora:* {hora}\n\n"
        f"Le pedimos llegar 15 minutos antes con su DNI.\n\n"
        f"Consultas: (01) 611-9900\n"
        f"_Tu salud, nuestra prioridad._"
    )
    return _enviar_telegram(chat_id, mensaje, "confirmacion")


def notificar_recordatorio_tg(chat_id: str, paciente: str, medico: str,
                               especialidad: str, fecha: str, hora: str,
                               cita_id: int) -> dict:
    mensaje = (
        f"*Clinica SANNA — Recordatorio*\n\n"
        f"Estimado/a *{paciente}*, le recordamos que tiene una cita *manana*.\n\n"
        f"*N de Cita:* #{cita_id}\n"
        f"*Medico:* {medico}\n"
        f"*Especialidad:* {especialidad}\n"
        f"*Fecha:* {fecha}\n"
        f"*Hora:* {hora}\n\n"
        f"Para cancelar o reprogramar llame al (01) 611-9900 con al menos 2 horas de anticipacion.\n\n"
        f"_Tu salud, nuestra prioridad._"
    )
    return _enviar_telegram(chat_id, mensaje, "recordatorio")


def notificar_cancelacion_tg(chat_id: str, paciente: str, medico: str,
                              especialidad: str, fecha: str, hora: str,
                              cita_id: int) -> dict:
    mensaje = (
        f"*Clinica SANNA*\n\n"
        f"Estimado/a *{paciente}*, su cita ha sido *cancelada*.\n\n"
        f"*N de Cita:* #{cita_id}\n"
        f"*Medico:* {medico}\n"
        f"*Fecha:* {fecha} — {hora}\n\n"
        f"Para reagendar:\n"
        f"Telefono: (01) 611-9900\n"
        f"Web: www.sanna.pe\n\n"
        f"_Tu salud, nuestra prioridad._"
    )
    return _enviar_telegram(chat_id, mensaje, "cancelacion")


def notificar_por_cita_tg(cita_data: dict) -> dict:
    """
    Wrapper que elige el mensaje correcto según el estado de la cita.
    Usa TELEGRAM_CHAT_ID del .env si el paciente no tiene chat_id propio.
    """
    _, default_chat_id = _get_config()
    estado  = cita_data.get("estado", "pendiente")
    chat_id = cita_data.get("telegram_chat_id") or default_chat_id

    if not chat_id:
        return {"ok": False, "mensaje": "No hay chat_id de Telegram configurado."}

    kwargs = dict(
        chat_id      = chat_id,
        paciente     = cita_data["paciente_nombre"],
        medico       = cita_data["medico_nombre"],
        especialidad = cita_data["especialidad"],
        fecha        = str(cita_data["fecha"]),
        hora         = str(cita_data["hora"])[:5],
        cita_id      = cita_data["id"],
    )
    if estado == "confirmada":
        return notificar_confirmacion_tg(**kwargs)
    elif estado == "cancelada":
        return notificar_cancelacion_tg(**kwargs)
    else:
        return notificar_recordatorio_tg(**kwargs)


def get_chat_id_from_telegram() -> Optional[str]:
    """Consulta la API para obtener el chat_id del último mensaje recibido."""
    token, _ = _get_config()
    if not token:
        return None
    try:
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read())
        if data.get("ok") and data["result"]:
            chat = data["result"][-1].get("message", {}).get("chat", {})
            return str(chat.get("id", ""))
    except Exception:
        pass
    return None


def get_mensajes_log() -> list[dict]:
    """Retorna el log de mensajes Telegram para el dashboard."""
    return list(_mensajes_log)


if __name__ == "__main__":
    chat_id = get_chat_id_from_telegram()
    if chat_id:
        print(f"Chat ID detectado: {chat_id}")
        r = notificar_confirmacion_tg(
            chat_id=chat_id, paciente="Ana Garcia",
            medico="Dr. Carlos Mendoza", especialidad="Medicina General",
            fecha="2026-12-10", hora="09:00", cita_id=1,
        )
        print(r)
    else:
        print("No se encontro chat_id. Escribe algo al bot primero.")
