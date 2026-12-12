"""
Clínica SANNA - Scheduler de Recordatorios Automáticos
Revisa cada hora las citas del día siguiente y envía recordatorios
por correo y WhatsApp a los pacientes que aún no los recibieron.
"""

import sys
import os
import threading
import time
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.database import (
    obtener_citas_para_recordatorio,
    marcar_recordatorio_enviado,
    registrar_notificacion,
)
from automation.email_sender import enviar_recordatorio_cita
from automation.telegram_sender import notificar_recordatorio_tg

# ─── Configuración ──────────────────────────────────────────────────────────────
INTERVALO_SEGUNDOS = int(os.getenv("SCHEDULER_INTERVAL", "3600"))  # 1 hora por defecto
_scheduler_thread: threading.Thread | None = None
_running = False

# Log en memoria para el dashboard
_log: list[dict] = []


def _registrar_log(cita_id: int, paciente: str, canal: str, estado: str, detalle: str = ""):
    entrada = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cita_id":   cita_id,
        "paciente":  paciente,
        "canal":     canal,
        "estado":    estado,
        "detalle":   detalle,
    }
    _log.insert(0, entrada)
    if len(_log) > 100:          # limitar a 100 entradas
        _log.pop()
    print(f"[SCHEDULER] {entrada['timestamp']} | Cita #{cita_id} | {paciente} | {canal} → {estado}")


def procesar_recordatorios() -> dict:
    """
    Consulta MySQL, envía recordatorios a las citas de mañana
    y marca cada una para no repetir el envío.
    Retorna un resumen con contadores.
    """
    citas = obtener_citas_para_recordatorio()
    enviados = 0
    errores  = 0

    for cita in citas:
        cita_id  = cita["id"]
        paciente = cita["paciente_nombre"]
        medico   = cita["medico_nombre"]
        esp      = cita["especialidad"]
        fecha    = str(cita["fecha"])
        hora     = str(cita["hora"])[:5]      # "HH:MM"
        email    = cita["paciente_email"]
        telefono = cita.get("paciente_telefono", "")

        # ── Correo ──────────────────────────────────────────────────────────
        try:
            r_email = enviar_recordatorio_cita(
                email=email, paciente=paciente, medico=medico,
                especialidad=esp, fecha=fecha, hora=hora,
                motivo=cita.get("motivo", ""), cita_id=cita_id,
            )
            estado_email = "enviado" if r_email["ok"] else "error"
            _registrar_log(cita_id, paciente, "email", estado_email,
                           r_email.get("mensaje", ""))
            registrar_notificacion(cita_id, "email_recordatorio", estado_email)
        except Exception as e:
            estado_email = "error"
            _registrar_log(cita_id, paciente, "email", "error", str(e))

        # ── Telegram ─────────────────────────────────────────────────────────
        try:
            r_tg = notificar_recordatorio_tg(
                chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
                paciente=paciente, medico=medico,
                especialidad=esp, fecha=fecha, hora=hora, cita_id=cita_id,
            )
            estado_tg = "enviado" if r_tg["ok"] else "error"
            _registrar_log(cita_id, paciente, "telegram", estado_tg,
                           r_tg.get("mensaje", ""))
            registrar_notificacion(cita_id, "telegram_recordatorio", estado_tg)
        except Exception as e:
            estado_tg = "error"
            _registrar_log(cita_id, paciente, "telegram", "error", str(e))

        # ── Marcar como enviado en MySQL ─────────────────────────────────────
        if estado_email != "error" or estado_tg != "error":
            marcar_recordatorio_enviado(cita_id)
            enviados += 1
        else:
            errores += 1

    resumen = {
        "timestamp":        datetime.now().isoformat(),
        "citas_revisadas":  len(citas),
        "recordatorios_enviados": enviados,
        "errores":          errores,
    }
    if citas:
        print(f"[SCHEDULER] Resumen: {resumen}")
    return resumen


# ─── Hilo del scheduler ─────────────────────────────────────────────────────────
def _loop():
    global _running
    print(f"[SCHEDULER] Iniciado. Revisando cada {INTERVALO_SEGUNDOS}s.")
    while _running:
        try:
            procesar_recordatorios()
        except Exception as e:
            print(f"[SCHEDULER] Error en ciclo: {e}")
        # Esperar el intervalo en segmentos de 5s para poder detenerlo limpiamente
        for _ in range(INTERVALO_SEGUNDOS // 5):
            if not _running:
                break
            time.sleep(5)
    print("[SCHEDULER] Detenido.")


def iniciar_scheduler():
    """Arranca el hilo de recordatorios en background (llamado desde la API)."""
    global _scheduler_thread, _running
    if _scheduler_thread and _scheduler_thread.is_alive():
        return {"mensaje": "El scheduler ya está en ejecución."}
    _running = True
    _scheduler_thread = threading.Thread(target=_loop, daemon=True, name="sanna-scheduler")
    _scheduler_thread.start()
    return {"mensaje": "Scheduler iniciado.", "intervalo_segundos": INTERVALO_SEGUNDOS}


def detener_scheduler():
    """Detiene el hilo de recordatorios."""
    global _running
    _running = False
    return {"mensaje": "Scheduler deteniendo..."}


def estado_scheduler() -> dict:
    """Retorna el estado actual del scheduler."""
    activo = bool(_scheduler_thread and _scheduler_thread.is_alive())
    return {
        "activo":             activo,
        "intervalo_segundos": INTERVALO_SEGUNDOS,
        "logs_recientes":     _log[:20],
    }


# ─── Ejecución directa (prueba manual) ─────────────────────────────────────────
if __name__ == "__main__":
    print("=== Ejecutando revisión manual de recordatorios ===")
    resumen = procesar_recordatorios()
    print(f"Citas revisadas:    {resumen['citas_revisadas']}")
    print(f"Recordatorios env.: {resumen['recordatorios_enviados']}")
    print(f"Errores:            {resumen['errores']}")
    if resumen["citas_revisadas"] == 0:
        print("(No hay citas para mañana con recordatorio pendiente)")
