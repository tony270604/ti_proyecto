# ─── Clínica SANNA - Dockerfile ────────────────────────────────────────────────
# Imagen base Python 3.11 slim
FROM python:3.11-slim

# Metadatos
LABEL maintainer="Clinica SANNA <devops@sanna.pe>"
LABEL description="Sistema de Gestión Médica - Clínica SANNA"
LABEL version="1.0.0"

# Variables de entorno para Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar e instalar dependencias Python primero (aprovecha caché de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente
COPY . .

# Crear directorio para la base de datos persistente
RUN mkdir -p /app/db/data

# Puerto expuesto por FastAPI
EXPOSE 8000

# Puerto expuesto por Streamlit
EXPOSE 8501

# Healthcheck de la API
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Comando por defecto: iniciar la API FastAPI
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
