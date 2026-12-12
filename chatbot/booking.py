"""
Clínica SANNA - Módulo de Reserva Conversacional
Gestiona el flujo multi-turno para agendar citas desde el chatbot.

Flujo:
  1. Chatbot detecta intención → inicia sesión de reserva
  2. Solicita DNI del paciente
  3. Verifica si existe; si no, ofrece registrarlo (nombre + email + teléfono)
  4. Solicita especialidad (muestra lista)
  5. Solicita fecha preferida
  6. Solicita hora (muestra disponibles)
  7. Solicita motivo breve
  8. Confirma resumen y pregunta si procede
  9. Crea la cita en MySQL y envía correo + Telegram
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
from datetime import datetime, date, timedelta
from dotenv import load_dotenv

load_dotenv()

from db.database import (
    buscar_paciente_por_dni, crear_paciente,
    listar_medicos, crear_cita, obtener_cita,
    registrar_notificacion,
)
from automation.email_sender import enviar_notificacion_completa
from automation.telegram_sender import notificar_por_cita_tg

# ─── Constantes ─────────────────────────────────────────────────────────────────
HORAS_DISPONIBLES = [
    "08:00", "08:30", "09:00", "09:30", "10:00", "10:30",
    "11:00", "11:30", "14:00", "14:30", "15:00", "15:30",
    "16:00", "16:30", "17:00", "17:30",
]

# Estados del flujo de reserva
PASO_DNI          = "dni"
PASO_NOMBRE       = "nombre_nuevo"
PASO_EMAIL        = "email_nuevo"
PASO_TELEFONO     = "telefono_nuevo"
PASO_ESPECIALIDAD = "especialidad"
PASO_FECHA        = "fecha"
PASO_HORA         = "hora"
PASO_MOTIVO       = "motivo"
PASO_CONFIRMAR    = "confirmar"

# Sesiones activas de reserva  {session_id: dict}
_sesiones: dict[str, dict] = {}


# ─── Helpers ────────────────────────────────────────────────────────────────────
def _nueva_sesion(session_id: str) -> dict:
    sesion = {
        "paso":         PASO_DNI,
        "paciente_id":  None,
        "paciente_nombre": None,
        "paciente_email":  None,
        "paciente_tel":    None,
        "dni":          None,
        "medico_id":    None,
        "medico_nombre": None,
        "especialidad": None,
        "fecha":        None,
        "hora":         None,
        "motivo":       "",
        "es_nuevo":     False,
    }
    _sesiones[session_id] = sesion
    return sesion


def hay_sesion_activa(session_id: str) -> bool:
    return session_id in _sesiones


def cancelar_sesion(session_id: str):
    _sesiones.pop(session_id, None)


def _medicos_por_especialidad() -> dict[str, list]:
    """Retorna {especialidad: [lista de médicos]}."""
    medicos = listar_medicos()
    resultado: dict[str, list] = {}
    for m in medicos:
        esp = m["especialidad"]
        resultado.setdefault(esp, []).append(m)
    return resultado


def _lista_especialidades_texto() -> str:
    grupos = _medicos_por_especialidad()
    lineas = []
    for i, (esp, docs) in enumerate(grupos.items(), 1):
        nombres = ", ".join(d["nombre"] for d in docs)
        lineas.append(f"  {i}. {esp} — {nombres}")
    return "\n".join(lineas)


def _horas_texto() -> str:
    mitad = len(HORAS_DISPONIBLES) // 2
    fila1 = "  ".join(HORAS_DISPONIBLES[:mitad])
    fila2 = "  ".join(HORAS_DISPONIBLES[mitad:])
    return f"{fila1}\n{fila2}"


def _parsear_fecha(texto: str) -> str | None:
    """Intenta interpretar una fecha en varios formatos. Retorna 'YYYY-MM-DD' o None."""
    texto = texto.strip()
    formatos = ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d de %B de %Y"]
    for fmt in formatos:
        try:
            return datetime.strptime(texto, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    # Intento con nombres de mes en español
    meses = {"enero":"01","febrero":"02","marzo":"03","abril":"04","mayo":"05",
              "junio":"06","julio":"07","agosto":"08","septiembre":"09",
              "octubre":"10","noviembre":"11","diciembre":"12"}
    patron = r"(\d{1,2})\s+de\s+(\w+)(?:\s+de\s+(\d{4}))?"
    m = re.search(patron, texto.lower())
    if m:
        dia, mes_txt, anio = m.groups()
        mes = meses.get(mes_txt)
        if mes:
            anio = anio or str(date.today().year)
            try:
                return datetime.strptime(f"{dia}/{mes}/{anio}", "%d/%m/%Y").strftime("%Y-%m-%d")
            except ValueError:
                pass
    return None


def _parsear_hora(texto: str) -> str | None:
    """Busca una hora válida en el texto. Retorna 'HH:MM' o None."""
    texto = texto.strip().upper().replace(".", ":").replace(" ", "")
    # Buscar patrón HH:MM o HHMM
    patron = r"\b(\d{1,2})[:\.]?(\d{2})?\s*(AM|PM|am|pm)?\b"
    for match in re.finditer(patron, texto):
        hora_str = match.group(0).replace("AM","").replace("PM","").replace("am","").replace("pm","").strip()
        if ":" not in hora_str and len(hora_str) == 4:
            hora_str = hora_str[:2] + ":" + hora_str[2:]
        elif ":" not in hora_str:
            hora_str = hora_str.zfill(2) + ":00"
        # Buscar la hora más cercana disponible
        for h in HORAS_DISPONIBLES:
            if h == hora_str or h.startswith(hora_str[:2] + ":"):
                return h
    return None


# ─── Motor principal del flujo ───────────────────────────────────────────────────
def procesar_reserva(session_id: str, mensaje_usuario: str) -> dict:
    """
    Recibe el mensaje del usuario y avanza el flujo de reserva.
    Retorna:
      {
        "respuesta": str,       # Texto para mostrar al usuario
        "completado": bool,     # True cuando la cita fue creada
        "cancelado":  bool,     # True si el usuario canceló
        "cita_id":    int|None, # ID de la cita creada
      }
    """
    sesion  = _sesiones.get(session_id) or _nueva_sesion(session_id)
    msg     = mensaje_usuario.strip()
    msg_low = msg.lower()

    # Cancelación en cualquier momento
    if any(p in msg_low for p in ["cancelar", "salir", "no quiero", "dejalo", "olvida"]):
        cancelar_sesion(session_id)
        return {
            "respuesta":  "Entendido. He cancelado el proceso de reserva. Si desea agendar una cita en otro momento, escriba 'quiero una cita'.",
            "completado": False,
            "cancelado":  True,
            "cita_id":    None,
        }

    paso = sesion["paso"]

    # ── PASO 1: Pedir DNI ────────────────────────────────────────────────────────
    if paso == PASO_DNI:
        dni = re.sub(r"\D", "", msg)
        if len(dni) != 8:
            return _resp(
                "Para comenzar con su reserva, necesito su número de DNI (8 dígitos).\n"
                "Por favor indíquelo:",
                sesion,
            )
        sesion["dni"] = dni
        paciente = buscar_paciente_por_dni(dni)
        if paciente:
            sesion["paciente_id"]     = paciente["id"]
            sesion["paciente_nombre"] = paciente["nombre"]
            sesion["paciente_email"]  = paciente["email"]
            sesion["paciente_tel"]    = paciente.get("telefono", "")
            sesion["paso"]            = PASO_ESPECIALIDAD
            return _resp(
                f"Bienvenido/a, **{paciente['nombre']}**. Le encontré en nuestro sistema.\n\n"
                f"¿Qué especialidad necesita?\n\n{_lista_especialidades_texto()}\n\n"
                "Puede escribir el número o el nombre de la especialidad.",
                sesion,
            )
        else:
            sesion["es_nuevo"] = True
            sesion["paso"]     = PASO_NOMBRE
            return _resp(
                f"No encuentro un paciente con DNI {dni} en nuestro sistema.\n"
                "Para registrarle, ¿cuál es su nombre completo?",
                sesion,
            )

    # ── PASO 1b: Registrar paciente nuevo — Nombre ───────────────────────────────
    if paso == PASO_NOMBRE:
        if len(msg.split()) < 2:
            return _resp("Por favor ingrese su nombre y apellido completos:", sesion)
        sesion["paciente_nombre"] = msg.title()
        sesion["paso"]            = PASO_EMAIL
        return _resp(
            f"Gracias, **{sesion['paciente_nombre']}**.\n"
            "¿Cuál es su correo electrónico?",
            sesion,
        )

    # ── PASO 1c: Registrar paciente nuevo — Email ────────────────────────────────
    if paso == PASO_EMAIL:
        if "@" not in msg or "." not in msg:
            return _resp("Por favor ingrese un correo electrónico válido:", sesion)
        sesion["paciente_email"] = msg.lower()
        sesion["paso"]           = PASO_TELEFONO
        return _resp("¿Cuál es su número de teléfono (con código de país, ej: +51987654321)?", sesion)

    # ── PASO 1d: Registrar paciente nuevo — Teléfono ─────────────────────────────
    if paso == PASO_TELEFONO:
        sesion["paciente_tel"] = msg
        res = crear_paciente(
            nombre    = sesion["paciente_nombre"],
            dni       = sesion["dni"],
            email     = sesion["paciente_email"],
            telefono  = sesion["paciente_tel"],
        )
        if not res["ok"]:
            cancelar_sesion(session_id)
            return _resp(f"Hubo un problema al registrarle: {res['mensaje']} Por favor intente nuevamente.", sesion, fin=True)
        sesion["paciente_id"] = res["id"]
        sesion["paso"]        = PASO_ESPECIALIDAD
        return _resp(
            f"Le hemos registrado exitosamente (ID #{res['id']}).\n\n"
            f"¿Qué especialidad necesita?\n\n{_lista_especialidades_texto()}\n\n"
            "Escriba el número o el nombre:",
            sesion,
        )

    # ── PASO 2: Especialidad ─────────────────────────────────────────────────────
    if paso == PASO_ESPECIALIDAD:
        grupos   = _medicos_por_especialidad()
        esp_list = list(grupos.keys())

        # Intentar por número
        if msg.isdigit():
            idx = int(msg) - 1
            if 0 <= idx < len(esp_list):
                esp_elegida = esp_list[idx]
            else:
                return _resp(f"Por favor elija un número entre 1 y {len(esp_list)}:", sesion)
        else:
            # Buscar coincidencia parcial
            esp_elegida = next(
                (e for e in esp_list if e.lower() in msg_low or msg_low in e.lower()),
                None,
            )
            if not esp_elegida:
                return _resp(
                    f"No encontré esa especialidad. Por favor elija:\n\n{_lista_especialidades_texto()}",
                    sesion,
                )

        medico = grupos[esp_elegida][0]  # primer médico disponible
        sesion["especialidad"] = esp_elegida
        sesion["medico_id"]    = medico["id"]
        sesion["medico_nombre"]= medico["nombre"]
        sesion["paso"]         = PASO_FECHA
        return _resp(
            f"Perfecto. Le asignaré con **{medico['nombre']}** ({esp_elegida}).\n"
            f"Horario disponible: {medico['horario']}.\n\n"
            "¿Qué fecha prefiere para su cita?\n"
            "Puede escribirla como: 15/12/2026 o 15 de diciembre de 2026\n"
            f"(Fecha mínima: {(date.today() + timedelta(days=1)).strftime('%d/%m/%Y')})",
            sesion,
        )

    # ── PASO 3: Fecha ────────────────────────────────────────────────────────────
    if paso == PASO_FECHA:
        fecha = _parsear_fecha(msg)
        if not fecha:
            return _resp(
                "No pude interpretar esa fecha. Por favor escríbala así: **15/12/2026**",
                sesion,
            )
        if fecha <= date.today().strftime("%Y-%m-%d"):
            return _resp(
                f"La fecha debe ser a partir de mañana ({(date.today()+timedelta(days=1)).strftime('%d/%m/%Y')}).\n"
                "¿Qué fecha prefiere?",
                sesion,
            )
        sesion["fecha"] = fecha
        sesion["paso"]  = PASO_HORA
        return _resp(
            f"Fecha seleccionada: **{fecha}**.\n\n"
            f"¿A qué hora prefiere su cita?\nHorarios disponibles:\n\n{_horas_texto()}\n\n"
            "Escriba la hora (ejemplo: 09:00):",
            sesion,
        )

    # ── PASO 4: Hora ─────────────────────────────────────────────────────────────
    if paso == PASO_HORA:
        hora = _parsear_hora(msg)
        if not hora:
            return _resp(
                f"No reconocí esa hora. Horarios disponibles:\n\n{_horas_texto()}\n\nEscriba la hora:",
                sesion,
            )
        sesion["hora"] = hora
        sesion["paso"] = PASO_MOTIVO
        return _resp(
            f"Hora seleccionada: **{hora}**.\n\n"
            "¿Cuál es el motivo de su consulta? (breve descripción):",
            sesion,
        )

    # ── PASO 5: Motivo ───────────────────────────────────────────────────────────
    if paso == PASO_MOTIVO:
        sesion["motivo"] = msg[:200]
        sesion["paso"]   = PASO_CONFIRMAR
        fecha_fmt = datetime.strptime(sesion["fecha"], "%Y-%m-%d").strftime("%d/%m/%Y")
        return _resp(
            f"Por favor confirme los datos de su cita:\n\n"
            f"  Paciente:      {sesion['paciente_nombre']}\n"
            f"  Medico:        {sesion['medico_nombre']}\n"
            f"  Especialidad:  {sesion['especialidad']}\n"
            f"  Fecha:         {fecha_fmt}\n"
            f"  Hora:          {sesion['hora']}\n"
            f"  Motivo:        {sesion['motivo']}\n\n"
            "¿Confirma la reserva? Escriba **si** para confirmar o **no** para cancelar.",
            sesion,
        )

    # ── PASO 6: Confirmación final ───────────────────────────────────────────────
    if paso == PASO_CONFIRMAR:
        if any(p in msg_low for p in ["si", "sí", "confirmo", "confirmar", "ok", "yes", "correcto", "adelante"]):
            return _crear_cita_y_notificar(session_id, sesion)
        else:
            cancelar_sesion(session_id)
            return {
                "respuesta":  "Reserva cancelada. Si desea intentarlo de nuevo, escriba 'quiero una cita'.",
                "completado": False,
                "cancelado":  True,
                "cita_id":    None,
            }

    # Fallback
    cancelar_sesion(session_id)
    return _resp("Ha ocurrido un error en el flujo. Por favor escriba 'quiero una cita' para comenzar de nuevo.", sesion, fin=True)


# ─── Crear cita y enviar notificaciones ─────────────────────────────────────────
def _crear_cita_y_notificar(session_id: str, sesion: dict) -> dict:
    res = crear_cita(
        paciente_id = sesion["paciente_id"],
        medico_id   = sesion["medico_id"],
        fecha       = sesion["fecha"],
        hora        = sesion["hora"],
        motivo      = sesion["motivo"],
    )
    cancelar_sesion(session_id)

    if not res["ok"]:
        return {
            "respuesta":  f"No fue posible crear la cita: {res['mensaje']}\nPor favor intente con otra fecha u hora.",
            "completado": False,
            "cancelado":  False,
            "cita_id":    None,
        }

    cita_id   = res["id"]
    cita_data = obtener_cita(cita_id)

    # Notificaciones
    email_ok = tg_ok = False
    email_msg = tg_msg = ""
    if cita_data:
        er = enviar_notificacion_completa(cita_data)
        tgr = notificar_por_cita_tg(cita_data)
        email_ok  = er.get("ok", False)
        tg_ok     = tgr.get("ok", False)
        email_msg = er.get("mensaje", "")
        tg_msg    = tgr.get("mensaje", "")
        canal_email = "enviado" if email_ok else "error"
        canal_tg    = "enviado" if tg_ok    else "error"
        registrar_notificacion(cita_id, "email",    canal_email)
        registrar_notificacion(cita_id, "telegram", canal_tg)

    fecha_fmt = datetime.strptime(sesion["fecha"], "%Y-%m-%d").strftime("%d/%m/%Y")
    notif_linea = ""
    if email_ok:
        notif_linea += f"\n  Correo de confirmacion enviado a {sesion['paciente_email']}."
    if tg_ok:
        notif_linea += "\n  Notificacion enviada por Telegram."

    respuesta = (
        f"Cita registrada exitosamente (ID #{cita_id}).\n\n"
        f"  Paciente:      {sesion['paciente_nombre']}\n"
        f"  Medico:        {sesion['medico_nombre']}\n"
        f"  Especialidad:  {sesion['especialidad']}\n"
        f"  Fecha:         {fecha_fmt}\n"
        f"  Hora:          {sesion['hora']}\n"
        f"  Motivo:        {sesion['motivo']}\n"
        f"{notif_linea}\n\n"
        "Recuerde llegar 15 minutos antes con su DNI. "
        "Para cualquier consulta llame al (01) 611-9900."
    )
    return {
        "respuesta":  respuesta,
        "completado": True,
        "cancelado":  False,
        "cita_id":    cita_id,
    }


def _resp(texto: str, sesion: dict, fin: bool = False) -> dict:
    return {
        "respuesta":  texto,
        "completado": fin,
        "cancelado":  fin,
        "cita_id":    None,
    }
