<!-- ═══════════════════════════════════════════════════════════════════════
     🏥 Clínica SANNA — Plantilla de Pull Request
     Completa cada sección antes de solicitar revisión.
     Las casillas vacías bloquean el merge automático.
     ═══════════════════════════════════════════════════════════════════════ -->

## 📋 Descripción del cambio

> _¿Qué problema resuelve este PR? ¿Qué funcionalidad agrega o modifica?_

<!-- Escribe aquí una descripción clara y concisa -->


## 🔗 Issue relacionado

Cierra # <!-- número del issue, ej: Cierra #42 -->


## 🏷️ Tipo de cambio

<!-- Marca con una X todas las que apliquen -->

| Tipo | Aplica |
|------|--------|
| 🐛 Corrección de bug | [ ] |
| ✨ Nueva funcionalidad | [ ] |
| 🔥 Cambio que rompe compatibilidad (_breaking change_) | [ ] |
| 🎨 Mejora de calidad/estilo de código | [ ] |
| 📦 Actualización de dependencias | [ ] |
| 🐳 Cambio en Docker / CI-CD | [ ] |
| 📝 Documentación | [ ] |


## 🗂️ Módulos afectados

<!-- Marca todos los que se modificaron -->

- [ ] `api/` — Backend FastAPI
- [ ] `chatbot/` — Asistente IA (Claude)
- [ ] `db/` — Base de datos MySQL
- [ ] `automation/` — Email / Telegram / Scheduler
- [ ] `dashboard/` — Streamlit
- [ ] `Dockerfile` / `docker-compose.yml`
- [ ] `.github/workflows/` — Pipeline CI/CD
- [ ] `requirements.txt`


## ✅ Checklist antes del merge

### Código
- [ ] El código sigue el estilo PEP-8 (verificado con `flake8`)
- [ ] No hay variables ni imports sin usar
- [ ] Las funciones críticas tienen docstring
- [ ] No quedan `print()` de debug ni credenciales hardcodeadas

### Base de datos
- [ ] Los cambios en `database.py` son compatibles con MySQL 8+
- [ ] No se eliminaron tablas ni columnas sin migración documentada

### Docker
- [ ] `docker-compose up --build` levanta sin errores en local
- [ ] No se agregaron secretos al `Dockerfile` ni al `docker-compose.yml`

### CI/CD
- [ ] El pipeline **lint** pasa en local (`flake8`, `radon`, `bandit`)
- [ ] El pipeline **ci** pasa (sintaxis + imports + Docker build)
- [ ] Se actualizó `requirements.txt` si se agregó una nueva dependencia


## 🧪 ¿Cómo probar este cambio?

```bash
# 1. Clonar y cambiar a esta rama
git checkout <nombre-de-la-rama>

# 2. Levantar el entorno
docker-compose up --build

# 3. Pasos de verificación manual
# Describe aquí los pasos concretos para validar el cambio
```


## 📸 Capturas de pantalla (si aplica)

<!-- Arrastra imágenes aquí si el cambio tiene impacto visual en el Dashboard -->


## 📝 Notas adicionales para el revisor

<!-- Contexto extra, decisiones de diseño, deuda técnica introducida, etc. -->


---
> 🏥 **Clínica SANNA** — _"Tu salud, nuestra prioridad"_
