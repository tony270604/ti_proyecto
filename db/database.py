"""
Clínica SANNA - Módulo de Base de Datos (MySQL)
Gestión de pacientes, citas y turnos con PyMySQL
"""

import os
import pymysql
import pymysql.cursors
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# ─── Configuración MySQL ────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "3306")),
    "user":     os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", "admin$."),
    "db":       os.getenv("DB_NAME",     "sanna_clinica"),
    "charset":  "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}


def get_connection() -> pymysql.connections.Connection:
    """Retorna una conexión MySQL fresca."""
    return pymysql.connect(**DB_CONFIG)


# ─── Inicialización de tablas ───────────────────────────────────────────────────
def init_db():
    """Crea tablas si no existen e inserta datos de ejemplo."""
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS pacientes (
                    id          INT AUTO_INCREMENT PRIMARY KEY,
                    nombre      VARCHAR(150) NOT NULL,
                    dni         VARCHAR(8)   UNIQUE NOT NULL,
                    email       VARCHAR(150) NOT NULL,
                    telefono    VARCHAR(20)  DEFAULT '',
                    fecha_nac   DATE,
                    creado_en   DATETIME     DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS medicos (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    nombre          VARCHAR(150) NOT NULL,
                    especialidad    VARCHAR(100) NOT NULL,
                    horario         VARCHAR(100) NOT NULL,
                    email           VARCHAR(150) NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS citas (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    paciente_id     INT NOT NULL,
                    medico_id       INT NOT NULL,
                    fecha           DATE NOT NULL,
                    hora            TIME NOT NULL,
                    estado          ENUM('pendiente','confirmada','cancelada','completada')
                                    NOT NULL DEFAULT 'pendiente',
                    motivo          VARCHAR(300) DEFAULT '',
                    notas           TEXT,
                    recordatorio_enviado TINYINT(1) DEFAULT 0,
                    creado_en       DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
                    FOREIGN KEY (medico_id)   REFERENCES medicos(id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS notificaciones (
                    id          INT AUTO_INCREMENT PRIMARY KEY,
                    cita_id     INT NOT NULL,
                    canal       VARCHAR(20) NOT NULL,
                    estado      VARCHAR(20) NOT NULL DEFAULT 'enviado',
                    enviado_en  DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (cita_id) REFERENCES citas(id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            # ── Médicos de ejemplo ──────────────────────────────────────────
            cur.execute("SELECT COUNT(*) AS n FROM medicos")
            if cur.fetchone()["n"] == 0:
                medicos = [
                    ("Dr. Carlos Mendoza",  "Medicina General", "Lun-Vie 8am-6pm",      "c.mendoza@sanna.pe"),
                    ("Dra. Patricia Vega",  "Cardiología",      "Mar-Jue 9am-1pm",      "p.vega@sanna.pe"),
                    ("Dr. Luis Torres",     "Pediatría",        "Lun-Mie-Vie 10am-4pm", "l.torres@sanna.pe"),
                    ("Dra. Ana Flores",     "Ginecología",      "Lun-Vie 8am-5pm",      "a.flores@sanna.pe"),
                    ("Dr. Roberto Sánchez", "Traumatología",    "Lun-Vie 2pm-7pm",      "r.sanchez@sanna.pe"),
                    ("Dra. María Quispe",   "Neurología",       "Mie-Vie 9am-1pm",      "m.quispe@sanna.pe"),
                    ("Dr. Jorge Paredes",   "Dermatología",     "Mar-Jue 2pm-6pm",      "j.paredes@sanna.pe"),
                    ("Lic. Carmen López",   "Psicología",       "Lun-Sab 8am-8pm",      "c.lopez@sanna.pe"),
                ]
                cur.executemany(
                    "INSERT INTO medicos (nombre, especialidad, horario, email) VALUES (%s,%s,%s,%s)",
                    medicos,
                )

            # ── Pacientes de ejemplo ────────────────────────────────────────
            cur.execute("SELECT COUNT(*) AS n FROM pacientes")
            if cur.fetchone()["n"] == 0:
                pacientes = [
                    ("Ana García",    "12345678", "ana.garcia@gmail.com",    "+51987654321", "1990-05-15"),
                    ("Luis Rodríguez","87654321", "luis.rod@hotmail.com",    "+51912345678", "1985-08-22"),
                    ("María López",   "11223344", "maria.lopez@gmail.com",   "+51998877665", "1992-11-30"),
                    ("Carlos Pérez",  "44332211", "carlos.perez@outlook.com","+51955443322", "1978-03-10"),
                ]
                cur.executemany(
                    "INSERT INTO pacientes (nombre, dni, email, telefono, fecha_nac) VALUES (%s,%s,%s,%s,%s)",
                    pacientes,
                )

            # ── Citas de ejemplo ────────────────────────────────────────────
            cur.execute("SELECT COUNT(*) AS n FROM citas")
            if cur.fetchone()["n"] == 0:
                citas = [
                    (1, 1, "2026-12-08", "09:00", "confirmada", "Dolor de cabeza frecuente"),
                    (2, 2, "2026-12-09", "10:30", "pendiente",  "Control anual cardiológico"),
                    (3, 3, "2026-12-10", "11:00", "pendiente",  "Control pediátrico"),
                    (4, 4, "2026-12-08", "14:00", "confirmada", "Dolor en rodilla"),
                    (1, 5, "2026-12-11", "15:00", "cancelada",  "Revisión general"),
                    (2, 6, "2026-12-12", "09:30", "completada", "Seguimiento neurológico"),
                ]
                cur.executemany(
                    "INSERT INTO citas (paciente_id,medico_id,fecha,hora,estado,motivo) VALUES (%s,%s,%s,%s,%s,%s)",
                    citas,
                )


# ─── Pacientes ──────────────────────────────────────────────────────────────────
def crear_paciente(nombre: str, dni: str, email: str,
                   telefono: str = "", fecha_nac: str = "") -> dict:
    with get_connection() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    "INSERT INTO pacientes (nombre, dni, email, telefono, fecha_nac) VALUES (%s,%s,%s,%s,%s)",
                    (nombre, dni, email, telefono, fecha_nac or None),
                )
                return {"ok": True, "id": cur.lastrowid, "mensaje": "Paciente registrado correctamente."}
            except pymysql.err.IntegrityError:
                return {"ok": False, "mensaje": f"Ya existe un paciente con DNI {dni}."}


def buscar_paciente_por_dni(dni: str) -> Optional[dict]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM pacientes WHERE dni = %s", (dni,))
            row = cur.fetchone()
            if row:
                # Convertir campos date a string para serialización JSON
                for k, v in row.items():
                    if hasattr(v, "isoformat"):
                        row[k] = v.isoformat()
            return row


def listar_pacientes() -> list:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM pacientes ORDER BY nombre")
            rows = cur.fetchall()
            for r in rows:
                for k, v in r.items():
                    if hasattr(v, "isoformat"):
                        r[k] = v.isoformat()
            return rows


# ─── Médicos ────────────────────────────────────────────────────────────────────
def listar_medicos(especialidad: str = "") -> list:
    with get_connection() as conn:
        with conn.cursor() as cur:
            if especialidad:
                cur.execute(
                    "SELECT * FROM medicos WHERE especialidad LIKE %s ORDER BY especialidad",
                    (f"%{especialidad}%",),
                )
            else:
                cur.execute("SELECT * FROM medicos ORDER BY especialidad")
            return cur.fetchall()


# ─── Citas ───────────────────────────────────────────────────────────────────────
def crear_cita(paciente_id: int, medico_id: int, fecha: str,
               hora: str, motivo: str = "") -> dict:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM citas WHERE medico_id=%s AND fecha=%s AND hora=%s AND estado!='cancelada'",
                (medico_id, fecha, hora),
            )
            if cur.fetchone():
                return {"ok": False, "mensaje": "El médico ya tiene una cita en ese horario."}
            cur.execute(
                "INSERT INTO citas (paciente_id,medico_id,fecha,hora,estado,motivo) VALUES (%s,%s,%s,%s,'pendiente',%s)",
                (paciente_id, medico_id, fecha, hora, motivo),
            )
            return {"ok": True, "id": cur.lastrowid, "mensaje": "Cita creada exitosamente."}


def obtener_cita(cita_id: int) -> Optional[dict]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT c.*,
                       p.nombre  AS paciente_nombre,
                       p.email   AS paciente_email,
                       p.telefono AS paciente_telefono,
                       m.nombre  AS medico_nombre,
                       m.especialidad
                FROM citas c
                JOIN pacientes p ON c.paciente_id = p.id
                JOIN medicos   m ON c.medico_id   = m.id
                WHERE c.id = %s
            """, (cita_id,))
            row = cur.fetchone()
            if row:
                for k, v in row.items():
                    if hasattr(v, "isoformat"):
                        row[k] = v.isoformat()
            return row


def listar_citas(estado: str = "", fecha: str = "") -> list:
    with get_connection() as conn:
        with conn.cursor() as cur:
            query = """
                SELECT c.*,
                       p.nombre AS paciente_nombre,
                       p.email  AS paciente_email,
                       m.nombre AS medico_nombre,
                       m.especialidad
                FROM citas c
                JOIN pacientes p ON c.paciente_id = p.id
                JOIN medicos   m ON c.medico_id   = m.id
            """
            conditions, params = [], []
            if estado:
                conditions.append("c.estado = %s")
                params.append(estado)
            if fecha:
                conditions.append("c.fecha = %s")
                params.append(fecha)
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += " ORDER BY c.fecha, c.hora"
            cur.execute(query, params)
            rows = cur.fetchall()
            for r in rows:
                for k, v in r.items():
                    if hasattr(v, "isoformat"):
                        r[k] = v.isoformat()
            return rows


def actualizar_estado_cita(cita_id: int, nuevo_estado: str) -> dict:
    estados_validos = {"pendiente", "confirmada", "cancelada", "completada"}
    if nuevo_estado not in estados_validos:
        return {"ok": False, "mensaje": f"Estado inválido. Use: {estados_validos}"}
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE citas SET estado=%s WHERE id=%s", (nuevo_estado, cita_id))
            return {"ok": True, "mensaje": f"Cita #{cita_id} actualizada a '{nuevo_estado}'."}


# ─── Recordatorios ──────────────────────────────────────────────────────────────
def obtener_citas_para_recordatorio() -> list:
    """
    Retorna citas confirmadas o pendientes cuya fecha es MAÑANA
    y cuyo recordatorio aún no fue enviado.
    Usado por el scheduler automático.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT c.*,
                       p.nombre   AS paciente_nombre,
                       p.email    AS paciente_email,
                       p.telefono AS paciente_telefono,
                       m.nombre   AS medico_nombre,
                       m.especialidad
                FROM citas c
                JOIN pacientes p ON c.paciente_id = p.id
                JOIN medicos   m ON c.medico_id   = m.id
                WHERE DATE(c.fecha) = DATE(NOW() + INTERVAL 1 DAY)
                  AND c.estado IN ('pendiente','confirmada')
                  AND c.recordatorio_enviado = 0
            """)
            rows = cur.fetchall()
            for r in rows:
                for k, v in r.items():
                    if hasattr(v, "isoformat"):
                        r[k] = v.isoformat()
            return rows


def marcar_recordatorio_enviado(cita_id: int):
    """Marca una cita para que no se le vuelva a enviar recordatorio."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE citas SET recordatorio_enviado=1 WHERE id=%s", (cita_id,)
            )


# ─── Estadísticas ───────────────────────────────────────────────────────────────
def obtener_estadisticas() -> dict:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM citas")
            total_citas = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) AS n FROM citas WHERE estado='pendiente'")
            pendientes = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) AS n FROM citas WHERE estado='confirmada'")
            confirmadas = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) AS n FROM citas WHERE estado='cancelada'")
            canceladas = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) AS n FROM citas WHERE estado='completada'")
            completadas = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) AS n FROM pacientes")
            total_pacientes = cur.fetchone()["n"]

            cur.execute("""
                SELECT m.especialidad, COUNT(*) AS total
                FROM citas c JOIN medicos m ON c.medico_id = m.id
                GROUP BY m.especialidad ORDER BY total DESC
            """)
            por_especialidad = cur.fetchall()

            cur.execute("""
                SELECT DATE_FORMAT(fecha,'%Y-%m-%d') AS fecha, COUNT(*) AS total
                FROM citas
                GROUP BY fecha ORDER BY fecha DESC LIMIT 7
            """)
            por_fecha = cur.fetchall()

            return {
                "total_citas":      total_citas,
                "pendientes":       pendientes,
                "confirmadas":      confirmadas,
                "canceladas":       canceladas,
                "completadas":      completadas,
                "total_pacientes":  total_pacientes,
                "por_especialidad": list(por_especialidad),
                "por_fecha":        list(por_fecha),
            }


def registrar_notificacion(cita_id: int, canal: str, estado: str = "enviado"):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notificaciones (cita_id, canal, estado) VALUES (%s,%s,%s)",
                (cita_id, canal, estado),
            )


# Inicializar solo si no estamos en CI y hay conexión disponible
if not os.getenv("CI_MODE"):
    try:
        init_db()
    except Exception as _e:
        print(f"[AVISO] No se pudo inicializar la BD al arrancar: {_e}")

if __name__ == "__main__":
    print("MySQL SANNA OK")
    s = obtener_estadisticas()
    print(f"Citas: {s['total_citas']} | Pacientes: {s['total_pacientes']}")
