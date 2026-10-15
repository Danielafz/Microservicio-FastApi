# Microservicio de Auditoría e Inconsistencias - IPVU

[![FastAPI](https://img.shields.io/badge/FastAPI-0.114+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.14-blue.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2.0+-e92063.svg?style=flat&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![OCR](https://img.shields.io/badge/OCR-PDFPlumber%20%7C%20EasyOCR%20%7C%20PyMuPDF-orange.svg?style=flat)](https://github.com/JaidedAI/EasyOCR)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-success.svg?style=flat)]()
[![License](https://img.shields.io/badge/License-MIT-purple.svg?style=flat)](LICENSE)

Microservicio backend desarrollado en **Python** y **FastAPI** para el **Instituto Provincial de Vivienda y Urbanismo (IPVU)**. Su propósito es modernizar, automatizar y agilizar los procesos de fiscalización y cruce documental de expedientes habitacionales de demandantes, reduciendo drásticamente los tiempos de carga manual y minimizando errores humanos en la detección de irregularidades.

El sistema funciona como un **asistente en dos etapas desacopladas**:
1. **Motor Óptico de Lectura (OCR)** para autocompletar formularios digitales a partir de Declaraciones Juradas (DDJJ) físicas o fotografías (PDF, PNG, JPG, JPEG).
2. **Auditor Lógico de Inconsistencias (Motor de Semáforo)** para cotejar las declaraciones juradas contra los informes socio-habitacionales elaborados en territorio por trabajadoras sociales.

---

## Índice

- [1. Arquitectura y Flujo del Asistente](#1-arquitectura-y-flujo-del-asistente)
  - [Fase 1: Autocompletado de DDJJ (OCR Híbrido)](#fase-1-autocompletado-de-ddjj-ocr-híbrido)
  - [Fase 2: Auditoría y Cálculo del Semáforo](#fase-2-auditoría-y-cálculo-del-semáforo)
- [2. Estructura del Proyecto](#2-estructura-del-proyecto)
- [3. Endpoints de la API](#3-endpoints-de-la-api)
  - [GET / (Health Check)](#get---health-check)
  - [POST /autocompletar-ddjj (Fase 1)](#post-autocompletar-ddjj-fase-1)
  - [POST /evaluar-semaforo (Fase 2)](#post-evaluar-semaforo-fase-2)
- [4. Matriz de Reglas y Semáforo](#4-matriz-de-reglas-y-semáforo)
- [5. Requisitos y Configuración Local](#5-requisitos-y-configuración-local)
  - [Dependencias del Sistema (Poppler)](#dependencias-del-sistema-poppler)
  - [Instalación Paso a Paso](#instalación-paso-a-paso)
  - [Documentación Interactiva (Swagger / ReDoc)](#documentación-interactiva-swagger--redoc)
- [6. Suite de Pruebas](#6-suite-de-pruebas)
- [7. Buenas Prácticas y Seguridad](#7-buenas-prácticas-y-seguridad)

---

## 1. Arquitectura y Flujo del Asistente

El microservicio desacopla intencionalmente la digitalización del análisis de consistencia, adaptándose al flujo de trabajo real de las trabajadoras sociales y data entry del IPVU:

```mermaid
sequenceDiagram
    autonumber
    actor IPVU as IPVU (Trabajadora Social / Data Entry)
    participant Front as Sistema Web (Frontend)
    participant API as Microservicio FastAPI (Backend)
    participant Engine as Motor OCR y Auditoría Lógica

    rect rgb(240, 248, 255)
    Note over IPVU, Engine: FASE 1: LECTURA Y AUTOCOMPLETADO
    IPVU->>Front: Adjunta DDJJ física (PDF o Imagen PNG, JPG, JPEG)
    Front->>API: POST /autocompletar-ddjj (multipart/form-data)
    API->>Engine: Procesa bytes en RAM (PDFPlumber/PyMuPDF o EasyOCR/Pillow)
    Engine-->>API: Diccionario normalizado y validado
    API-->>Front: JSON con DatosDDJJ
    Front->>IPVU: Autocompleta los casilleros en pantalla
    end

    rect rgb(255, 245, 238)
    Note over IPVU, Engine: FASE 2: AUDITORÍA Y SEMÁFORO
    IPVU->>Front: Carga Informe Social presencial y hace clic en 'Guardar'
    Front->>API: POST /evaluar-semaforo (JSON PeticionSemaforo)
    API->>Engine: Evalúa reglas lógicas de discrepancia
    Engine-->>API: Semáforo (VERDE/AMARILLO/ROJO) + desglose
    API-->>Front: JSON con EvaluacionResponse
    Front->>IPVU: Muestra tarjeta del semáforo con detalle de alertas
    end
```

### Fase 1: Autocompletado de DDJJ (OCR Híbrido)
- **Carga en Memoria RAM**: El archivo binario no se persiste en disco, garantizando eficiencia y protección de datos sensibles. Admite documentos en formato **PDF** e imágenes directas (**PNG, JPG, JPEG**).
- **Estrategia Adaptativa de Extracción**:
  - Para **imágenes directas o capturas** (`.png`, `.jpg`, `.jpeg`): Se cargan en memoria con `Pillow` y se procesan directamente mediante `EasyOCR` (con fallback de `pytesseract`), evitando invocar `pdfplumber`.
  - Para **documentos PDF** (`.pdf`): Si el documento contiene texto digital embebido, `pdfplumber` extrae texto y tablas estructuradas. Si es un escaneo rasterizado, el pipeline convierte páginas a imágenes a 200 DPI y delega en `EasyOCR` / `pytesseract`.
- **Validación y Mapeo**: Los datos crudos pasan por el agente validador y se transforman en el modelo tipado `DatosDDJJ`.

### Fase 2: Auditoría y Cálculo del Semáforo
- Cruza en memoria los datos declarados en la DDJJ frente a los constatados de hecho en el informe socio-habitacional.
- Normaliza cadenas (eliminación de tildes, mayúsculas, espacios sobrantes y puntuación).
- Clasifica las irregularidades en severidad **ALTA** y **MEDIA**, determinando el estado visual del expediente.

---

## 2. Estructura del Proyecto

```text
api_inconsistencias/
├── main.py                     # Instancia de FastAPI, middleware CORS y definición de endpoints
├── procesamiento.py            # Orquestador del flujo OCR, puente con src/ y motor de reglas
├── schemas.py                  # Modelos Pydantic v2 (contratos de entrada y salida)
├── test_api.py                 # Suite de integración end-to-end con PDFs generados en memoria
├── generar_documentacion_pdf.py# Compilador ReportLab para generar manual técnico en PDF
├── Documentacion_API_IPVU.pdf  # Manual técnico formal autogenerado
├── requirements.txt            # Dependencias del proyecto
├── .gitignore                  # Exclusiones de Git (venv, __pycache__, .env, etc.)
└── src/                        # Paquete de extracción avanzada y auditoría legacy
    ├── __init__.py
    ├── config.py               # Constantes de negocio, umbrales y rutas de Poppler
    ├── router.py               # Enrutadores complementarios
    ├── audit/
    │   ├── __init__.py
    │   └── agente_validador.py # Lógica de validación, distancias Levenshtein y tolerancias
    └── extraction/
        ├── __init__.py
        └── extractor_ddjj.py   # Extracción híbrida con pdfplumber y EasyOCR
```

---

## 3. Endpoints de la API

### GET `/` - Health Check
Permite verificar la disponibilidad operativa del microservicio y monitoreo de uptime.

- **Respuesta (200 OK)**:
```json
{
  "status": "online",
  "servicio": "API Auditoría IPVU",
  "version": "2.0.0"
}
```

---

### POST `/autocompletar-ddjj` (Fase 1)
Recibe el documento de la Declaración Jurada en formato PDF o imagen (PNG, JPG, JPEG), aplica el pipeline de lectura óptica en memoria y devuelve los campos estructurados.

- **Content-Type**: `multipart/form-data`
- **Parámetros**:
  - `archivo` (o alias `file`): Archivo binario con formato admitido: PDF (`.pdf`), PNG (`.png`), JPG (`.jpg`) o JPEG (`.jpeg`).
- **Códigos de respuesta**:
  - `200 OK`: Extracción completada exitosamente.
  - `400 Bad Request`: Archivo vacío o formato no permitido (distinto a `.pdf`, `.png`, `.jpg`, `.jpeg`).
  - `500 Internal Server Error`: Fallo interno durante la rasterización o el OCR.

- **Ejemplo de Respuesta (`DatosDDJJ`)**:
```json
{
  "numero_ddjj": "12345",
  "nombre": "Carlos",
  "apellido": "Morales",
  "dni_titular": "34567890",
  "telefono": null,
  "domicilio_actual": "Calle Libertad 742",
  "email": null,
  "discapacidad": "NO",
  "fecha_inscripcion": "15/04/2023"
}
```

---

### POST `/evaluar-semaforo` (Fase 2)
Cruza los datos de ambos legajos y emite el dictamen de auditoría con la lista de inconsistencias y el color del semáforo.

- **Content-Type**: `application/json`
- **Body (`PeticionSemaforo`)**:
```json
{
  "id_tramite": "EXP-2026-9876",
  "datos_ddjj": {
    "numero_ddjj": "12345",
    "nombre": "Carlos",
    "apellido": "Morales",
    "dni_titular": "34567890",
    "domicilio_actual": "Calle Libertad 742",
    "discapacidad": "NO"
  },
  "datos_informe": {
    "dj_n": "12345",
    "domicilio": "Calle Libertad 742",
    "situacion_de_salud": "Buen estado de salud general, sin observaciones."
  }
}
```

- **Códigos de respuesta**:
  - `200 OK`: Evaluación completada exitosamente.
  - `400 Bad Request`: `id_tramite` faltante o vacío.
  - `500 Internal Server Error`: Error interno de cómputo de reglas.

- **Ejemplo de Respuesta con Alertas (`EvaluacionResponse`)**:
```json
{
  "id_tramite": "EXP-2026-9876-ALERTA",
  "semaforo": "ROJO",
  "total_inconsistencias": 3,
  "detalles": [
    {
      "campo": "numero_ddjj / dj_n",
      "valor_ddjj": "12345",
      "valor_informe": "OTRO-NUMERO-000",
      "descripcion": "El número de Declaración Jurada (DDJJ) no coincide con el número registrado en el Informe Social (DJ N°).",
      "severidad": "ALTA"
    },
    {
      "campo": "domicilio",
      "valor_ddjj": "Calle Libertad 742",
      "valor_informe": "Calle Distinta 9999",
      "descripcion": "El domicilio actual declarado difiere del constatado en el informe social.",
      "severidad": "MEDIA"
    },
    {
      "campo": "discapacidad / salud",
      "valor_ddjj": "NO",
      "valor_informe": "Presenta discapacidad motriz crónica",
      "descripcion": "En la DDJJ se declaró sin discapacidad, pero el informe constató una condición médica o discapacidad.",
      "severidad": "MEDIA"
    }
  ],
  "datos_ddjj": { ... },
  "datos_informe": { ... }
}
```

---

## 4. Matriz de Reglas y Semáforo

| Regla | Comparación | Severidad | Criterio de Activación |
| :---: | :--- | :---: | :--- |
| **1** | `numero_ddjj` vs `dj_n` | **ALTA** | Ambos legajos refieren a números de trámite diferentes. |
| **2** | `domicilio_actual` vs `domicilio` | **MEDIA** | La dirección jurada no coincide con la constatada en territorio. |
| **3** | `discapacidad` vs `situacion_de_salud` | **MEDIA** | La DDJJ declara no tener discapacidad (*"no"*, *"ninguna"*), pero el informe reporta patologías (*"discapacidad"*, *"motriz"*, *"invalidez"*, *"crónica"*) sin cláusulas de negación. |

### Lógica de Determinación del Semáforo

```text
┌────────────────────────────────────────────────────────┐
│ ¿Total de alertas == 0? ───► 🟢 VERDE (Expediente OK) │
├────────────────────────────────────────────────────────┤
│ ¿Alertas ALTAS >= 1  O  Total alertas >= 2? ──► 🔴 ROJO│
├────────────────────────────────────────────────────────┤
│ ¿Exactamente 1 alerta MEDIA? ──► 🟡 AMARILLO (Observar)│
└────────────────────────────────────────────────────────┘
```

---

## 5. Requisitos y Configuración Local

### Requisitos Previos
- **Python**: 3.10 o superior (verificado compatible con Python 3.10, 3.11, 3.12 y 3.14).
- **Poppler** (necesario para `pdf2image` / renderizado PDF a imagen en Windows):
  - **Windows**: Descargar los binarios de Poppler (ej. en `C:\poppler\Library\bin`) o definir la variable de entorno `POPPLER_PATH`.
  - **Linux (Ubuntu/Debian)**: `sudo apt-get install poppler-utils`
  - **macOS**: `brew install poppler`

### Instalación Paso a Paso

1. **Clonar el repositorio**:
```bash
git clone https://github.com/Danielafz/Microservicio-FastApi.git
cd Microservicio-FastApi
```

2. **Crear y activar el entorno virtual**:
```powershell
# En Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# En Linux / macOS (Bash)
python3 -m venv venv
source venv/bin/activate
```

3. **Instalar dependencias**:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

4. **Iniciar el servidor en modo desarrollo**:
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

El servidor estará escuchando en `http://127.0.0.1:8000`.

### Documentación Interactiva (Swagger / ReDoc)
Con el servidor encendido, puedes explorar y ejecutar peticiones directamente desde el navegador:
- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 6. Suite de Pruebas

El proyecto cuenta con un script de integración integral (`test_api.py`) que **no requiere PDFs externos del disco**. Genera un documento en memoria RAM y ejecuta pruebas contra ambos endpoints:

```bash
# Con el servidor corriendo en otra terminal:
python test_api.py
```

Resultados cubiertos:
- Verificación del endpoint de salud (`GET /`).
- Prueba de autocompletado multipart (`POST /autocompletar-ddjj`).
- Evaluación de expediente plenamente consistente (Semáforo **VERDE**, 0 inconsistencias).
- Evaluación de expediente con discrepancias intencionales (Semáforo **ROJO**, 3 inconsistencias).

---

## 7. Buenas Prácticas y Seguridad

- **Seguridad en Memoria**: Los archivos subidos se leen como flujos de bytes en RAM mediante `await archivo.read()`. No se crean archivos huérfanos ni temporales en disco.
- **Validación Estricta de Entradas**: Verificación de extensiones `.pdf`, encabezados `Content-Type: application/pdf` y tamaño de archivo mayor a cero bytes.
- **Manejo Granular de Excepciones**: Uso estandarizado de `HTTPException(status_code=400)` para errores de cliente y `HTTPException(status_code=500)` para fallos de motor, garantizando que el servidor Uvicorn permanezca en línea ante documentos corruptos.
- **Políticas CORS**: Habilitación abierta (`allow_origins=["*"]`) lista para integración inmediata con SPAs desarrolladas en React, Vue, Angular o Next.js.
- **Contratos Fuertemente Tipados**: Toda la serialización y deserialización utiliza Pydantic v2, asegurando tipado predictivo en TypeScript al consumir la API.

---

*Desarrollado para la modernización y digitalización de procesos de auditoría del IPVU.*
