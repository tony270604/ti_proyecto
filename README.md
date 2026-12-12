# 🏥 Clínica SANNA — Sistema Inteligente de Gestión Médica

> **Proyecto Final — Herramientas de TIC | UTP Ciclo X**  
> *Diseño e Implementación de una Solución Automatizada con Integración de Tecnologías Emergentes*

---

## 📋 Descripción del Proyecto

Sistema integral de atención médica para la **Clínica SANNA** que integra tres ejes tecnológicos del curso:

| Eje | Tecnología | Descripción |
|-----|-----------|-------------|
| 🤖 IA Generativa | OpenAI GPT-3.5-turbo | Chatbot MediBot para atención al paciente |
| 📧 Automatización RPA | SMTP + Twilio WhatsApp | Notificaciones automáticas de citas |
| 📊 Visualización | Streamlit + Plotly | Dashboard de gestión y estadísticas |
| 🐳 CI/CD | Docker + Docker Compose | Contenedorización y despliegue automatizado |

---

## 🏗️ Arquitectura del Sistema

```
sanna_clinica/
├── api/                    # Backend REST (FastAPI)
│   └── main.py             # 12 endpoints: chatbot, citas, pacientes, stats
├── chatbot/                # Módulo IA
│   └── chatbot.py          # GPT-3.5-turbo con contexto SANNA
├── db/                     # Capa de datos
│   └── database.py         # SQLite: pacientes, médicos, citas, notificaciones
├── automation/             # Automatización RPA
│   ├── email_sender.py     # Correos HTML con plantillas SANNA
│   └── whatsapp_sender.py  # Mensajes WhatsApp vía Twilio
├── dashboard/              # Interfaz visual
│   └── app.py              # Dashboard Streamlit (5 páginas)
├── Dockerfile              # Imagen Docker del sistema
├── docker-compose.yml      # Orquestación API + Dashboard
├── requirements.txt        # Dependencias Python
└── .env.example            # Plantilla de variables de entorno
```

---

## ⚡ Inicio Rápido

### Opción A — Ejecución Local (sin Docker)

**1. Requisitos previos:**
- Python 3.11 o superior
- pip

**2. Instalar dependencias:**
```bash
pip install -r requirements.txt
```

**3. Configurar variables de entorno:**
```bash
# Windows PowerShell
Copy-Item .env.example .env
# Editar .env con tu clave de OpenAI y credenciales SMTP/Twilio
```

**4. Iniciar la API FastAPI:**
```bash
uvicorn api.main:app --reload --port 8000
```

**5. Iniciar el Dashboard Streamlit** (en otra terminal):
```bash
streamlit run dashboard/app.py
```

**URLs de acceso:**
- 🌐 Dashboard Streamlit: http://localhost:8501
- 🔌 API FastAPI: http://localhost:8000
- 📖 Documentación API (Swagger): http://localhost:8000/docs

---

### Opción B — Ejecución con Docker Compose *(recomendado)*

**1. Requisitos previos:**
- Docker Desktop instalado y ejecutándose
- Archivo `.env` configurado (ver paso 3 arriba)

**2. Construir e iniciar todos los servicios:**
```bash
docker-compose up --build
```

**3. Para ejecutar en segundo plano:**
```bash
docker-compose up --build -d
```

**4. Ver logs en tiempo real:**
```bash
docker-compose logs -f
```

**5. Detener los servicios:**
```bash
docker-compose down
```

**URLs de acceso (igual que local):**
- 🌐 Dashboard: http://localhost:8501
- 🔌 API: http://localhost:8000/docs

---

## 🔑 Configuración de Credenciales

Renombra `.env.example` a `.env` y configura:

### OpenAI API Key
1. Ve a https://platform.openai.com/api-keys
2. Crea una nueva API key
3. Copia el valor en `OPENAI_API_KEY`

### Gmail SMTP (correos automáticos)
1. Activa la verificación en 2 pasos en tu cuenta Google
2. Ve a https://myaccount.google.com/apppasswords
3. Genera una contraseña de aplicación para "Correo"
4. Úsala en `SMTP_PASSWORD`

### Twilio WhatsApp (mensajes automáticos)
1. Regístrate en https://www.twilio.com/try-twilio
2. Activa el sandbox de WhatsApp en la consola
3. Copia `Account SID` y `Auth Token`

> 💡 **Modo simulación:** Si no configuras las credenciales, el sistema funciona igual pero las notificaciones se imprimen en consola en lugar de enviarse. Perfecto para demostración.

---

## 🔌 Endpoints de la API

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/` | Info del sistema |
| GET | `/health` | Health check |
| POST | `/chatbot/mensaje` | Enviar mensaje al MediBot |
| DELETE | `/chatbot/sesion/{id}` | Limpiar historial |
| GET | `/pacientes` | Listar pacientes |
| POST | `/pacientes` | Registrar paciente |
| GET | `/pacientes/buscar?dni=` | Buscar por DNI |
| GET | `/medicos` | Listar médicos |
| GET | `/citas` | Listar citas (con filtros) |
| POST | `/citas` | Agendar cita + notificaciones |
| PATCH | `/citas/{id}/estado` | Actualizar estado + notificaciones |
| GET | `/estadisticas` | Stats para el dashboard |

**Documentación interactiva:** http://localhost:8000/docs

---

## 🤖 Chatbot MediBot — Ejemplo de uso

```python
import requests

# Enviar mensaje al chatbot
respuesta = requests.post("http://localhost:8000/chatbot/mensaje", json={
    "mensaje": "¿Qué especialidades tienen disponibles?",
    "session_id": "mi-sesion-001"
})
print(respuesta.json()["respuesta"])
```

**Capacidades del chatbot:**
- Información de especialidades médicas y horarios
- Orientación sobre síntomas generales
- Proceso para agendar citas
- Precios de consulta y seguros aceptados
- Recomendaciones pre-consulta

---

## 📊 Dashboard Streamlit — Páginas

| Página | Funcionalidad |
|--------|--------------|
| 📊 Dashboard | KPIs, gráfico de barras por especialidad, línea temporal, dona de estados |
| 📅 Citas | Listar con filtros, agendar nueva cita, cambiar estados |
| 🤖 MediBot | Chat interactivo con IA, preguntas frecuentes, nueva sesión |
| 👥 Pacientes | Listar, registrar nuevo, buscar por DNI |
| 📱 Notificaciones | Log de WhatsApp enviados/simulados, prueba de envío |

---

## 🛠️ Tecnologías Utilizadas

- **Python 3.11** — Lenguaje principal
- **FastAPI** — API REST de alto rendimiento
- **OpenAI GPT-3.5-turbo** — IA generativa para el chatbot
- **Streamlit** — Dashboard interactivo de visualización
- **Plotly** — Gráficos interactivos
- **SQLite** — Base de datos ligera y portable
- **smtplib** — Envío de correos electrónicos (stdlib Python)
- **Twilio** — API de WhatsApp Business
- **Docker + Docker Compose** — Contenedorización y CI/CD
- **Pydantic** — Validación de datos

---

## 👥 Equipo de Desarrollo

> Proyecto Final — Curso: Herramientas de TIC  
> Universidad Tecnológica del Perú (UTP) — Ciclo X  
> Sección: 96SI

---

## 📄 Licencia

Proyecto académico desarrollado para UTP. Uso educativo exclusivo.
