"""
Clínica SANNA - Módulo de Automatización de Correos
Envío automático de confirmaciones, recordatorios y cancelaciones de citas
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from typing import Optional

# ─── Configuración SMTP ─────────────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM    = os.getenv("EMAIL_FROM", "noreply@sanna.pe")
EMAIL_ALIAS   = "Clínica SANNA"

# ─── Plantillas HTML ────────────────────────────────────────────────────────────
TEMPLATE_BASE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <style>
    body        {{ font-family: Arial, sans-serif; background:#f4f6f8; margin:0; padding:20px; }}
    .container  {{ max-width:600px; margin:auto; background:#fff; border-radius:10px;
                   overflow:hidden; box-shadow:0 2px 8px rgba(0,0,0,.12); }}
    .header     {{ background:#003087; color:#fff; padding:30px 24px; text-align:center; }}
    .header img {{ height:50px; margin-bottom:10px; }}
    .header h1  {{ margin:0; font-size:22px; letter-spacing:1px; }}
    .body       {{ padding:28px 32px; color:#333; line-height:1.6; }}
    .cita-box   {{ background:#eaf1fb; border-left:4px solid #003087; border-radius:6px;
                   padding:16px 20px; margin:20px 0; }}
    .cita-box p {{ margin:4px 0; }}
    .badge      {{ display:inline-block; padding:4px 12px; border-radius:20px;
                   font-size:13px; font-weight:bold; }}
    .badge-ok   {{ background:#d4edda; color:#155724; }}
    .badge-warn {{ background:#fff3cd; color:#856404; }}
    .badge-err  {{ background:#f8d7da; color:#721c24; }}
    .footer     {{ background:#f0f4f8; text-align:center; padding:16px;
                   font-size:12px; color:#666; }}
    a           {{ color:#003087; }}
  </style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>🏥 Clínica SANNA</h1>
    <p style="margin:4px 0;font-size:14px;">Tu salud, nuestra prioridad</p>
  </div>
  <div class="body">
    {content}
  </div>
  <div class="footer">
    <p>Clínica SANNA | Av. Javier Prado Este 1234, San Isidro, Lima</p>
    <p>📞 (01) 611-9900 | ✉ contacto@sanna.pe | 🌐 www.sanna.pe</p>
    <p style="margin-top:8px;">Este correo fue generado automáticamente. Por favor no responda.</p>
  </div>
</div>
</body>
</html>
"""


def _build_cita_content(tipo: str, paciente: str, medico: str,
                         especialidad: str, fecha: str, hora: str,
                         motivo: str, cita_id: int, badge_class: str,
                         badge_text: str, mensaje_extra: str = "") -> str:
    return f"""
    <p>Estimado/a <strong>{paciente}</strong>,</p>
    <p>{tipo}</p>
    <div class="cita-box">
      <p><strong>🔖 N° de Cita:</strong> #{cita_id}</p>
      <p><strong>👨‍⚕️ Médico:</strong> {medico}</p>
      <p><strong>🩺 Especialidad:</strong> {especialidad}</p>
      <p><strong>📅 Fecha:</strong> {fecha}</p>
      <p><strong>⏰ Hora:</strong> {hora}</p>
      <p><strong>📝 Motivo:</strong> {motivo or 'No especificado'}</p>
      <p><strong>Estado:</strong> <span class="badge {badge_class}">{badge_text}</span></p>
    </div>
    {mensaje_extra}
    <p>Si tiene alguna consulta, escríbanos a <a href="mailto:contacto@sanna.pe">contacto@sanna.pe</a>
    o llámenos al <strong>(01) 611-9900</strong>.</p>
    <p>Atentamente,<br><strong>Equipo de Clínica SANNA</strong></p>
    """


# ─── Función principal de envío ─────────────────────────────────────────────────
def _enviar_correo(destinatario: str, asunto: str, html_body: str) -> dict:
    """Envía un correo HTML. Retorna dict con ok y mensaje."""
    if not SMTP_USER or not SMTP_PASSWORD:
        # Modo simulación cuando no hay credenciales configuradas
        print(f"[SIMULACIÓN EMAIL] Para: {destinatario} | Asunto: {asunto}")
        return {"ok": True, "simulado": True,
                "mensaje": f"Correo simulado enviado a {destinatario}"}

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"]    = f"{EMAIL_ALIAS} <{EMAIL_FROM}>"
        msg["To"]      = destinatario
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(EMAIL_FROM, destinatario, msg.as_string())

        return {"ok": True, "simulado": False,
                "mensaje": f"Correo enviado correctamente a {destinatario}"}

    except smtplib.SMTPAuthenticationError:
        return {"ok": False, "mensaje": "Error de autenticación SMTP. Verifique usuario y contraseña."}
    except smtplib.SMTPException as e:
        return {"ok": False, "mensaje": f"Error SMTP: {str(e)}"}
    except Exception as e:
        return {"ok": False, "mensaje": f"Error inesperado: {str(e)}"}


# ─── Correos de Citas ───────────────────────────────────────────────────────────
def enviar_confirmacion_cita(email: str, paciente: str, medico: str,
                              especialidad: str, fecha: str, hora: str,
                              motivo: str, cita_id: int) -> dict:
    """Envía correo de confirmación cuando se agenda una cita."""
    extra = """
    <div style="background:#d4edda;border-radius:6px;padding:12px 16px;margin:16px 0;">
      <strong>📋 Recuerde traer:</strong>
      <ul style="margin:8px 0;padding-left:20px;">
        <li>DNI o documento de identidad</li>
        <li>Tarjeta de seguro médico (si aplica)</li>
        <li>Exámenes o resultados previos relacionados</li>
        <li>Llegar 15 minutos antes de su cita</li>
      </ul>
    </div>
    """
    content = _build_cita_content(
        "Su cita médica ha sido <strong>agendada exitosamente</strong> en Clínica SANNA.",
        paciente, medico, especialidad, fecha, hora, motivo, cita_id,
        "badge-ok", "✅ Confirmada", extra,
    )
    return _enviar_correo(
        email,
        f"✅ Cita Confirmada #{cita_id} - Clínica SANNA",
        TEMPLATE_BASE.format(content=content),
    )


def enviar_recordatorio_cita(email: str, paciente: str, medico: str,
                              especialidad: str, fecha: str, hora: str,
                              motivo: str, cita_id: int) -> dict:
    """Envía recordatorio 24 horas antes de la cita."""
    extra = """
    <div style="background:#fff3cd;border-radius:6px;padding:12px 16px;margin:16px 0;">
      <strong>⏰ Recordatorio:</strong> Su cita es <strong>mañana</strong>.
      Si necesita cancelar o reprogramar, contáctenos con al menos 2 horas de anticipación.
    </div>
    """
    content = _build_cita_content(
        "Le recordamos que tiene una cita programada para <strong>mañana</strong>.",
        paciente, medico, especialidad, fecha, hora, motivo, cita_id,
        "badge-warn", "⏰ Mañana", extra,
    )
    return _enviar_correo(
        email,
        f"⏰ Recordatorio de Cita #{cita_id} - Clínica SANNA",
        TEMPLATE_BASE.format(content=content),
    )


def enviar_cancelacion_cita(email: str, paciente: str, medico: str,
                             especialidad: str, fecha: str, hora: str,
                             motivo: str, cita_id: int) -> dict:
    """Envía notificación de cancelación de cita."""
    extra = """
    <p>Para reagendar su cita, puede:</p>
    <ul>
      <li>Llamar al <strong>(01) 611-9900</strong></li>
      <li>Escribir a <a href="mailto:citas@sanna.pe">citas@sanna.pe</a></li>
      <li>Visitar nuestro portal web <a href="https://www.sanna.pe">www.sanna.pe</a></li>
    </ul>
    """
    content = _build_cita_content(
        "Le informamos que su cita médica ha sido <strong>cancelada</strong>.",
        paciente, medico, especialidad, fecha, hora, motivo, cita_id,
        "badge-err", "❌ Cancelada", extra,
    )
    return _enviar_correo(
        email,
        f"❌ Cita Cancelada #{cita_id} - Clínica SANNA",
        TEMPLATE_BASE.format(content=content),
    )


def enviar_notificacion_completa(cita_data: dict) -> dict:
    """
    Wrapper que envía el correo adecuado según el estado de la cita.
    cita_data debe contener los campos de obtener_cita() de database.py
    """
    estado = cita_data.get("estado", "pendiente")
    kwargs = dict(
        email        = cita_data["paciente_email"],
        paciente     = cita_data["paciente_nombre"],
        medico       = cita_data["medico_nombre"],
        especialidad = cita_data["especialidad"],
        fecha        = cita_data["fecha"],
        hora         = cita_data["hora"],
        motivo       = cita_data.get("motivo", ""),
        cita_id      = cita_data["id"],
    )
    if estado == "confirmada":
        return enviar_confirmacion_cita(**kwargs)
    elif estado == "cancelada":
        return enviar_cancelacion_cita(**kwargs)
    else:
        return enviar_recordatorio_cita(**kwargs)


if __name__ == "__main__":
    # Prueba rápida en modo simulación
    resultado = enviar_confirmacion_cita(
        email="paciente@test.com",
        paciente="Ana García",
        medico="Dr. Carlos Mendoza",
        especialidad="Medicina General",
        fecha="2026-12-10",
        hora="09:00",
        motivo="Control anual",
        cita_id=1,
    )
    print(resultado)
