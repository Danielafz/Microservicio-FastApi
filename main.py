from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from schemas import DatosDDJJ, PeticionSemaforo, EvaluacionResponse
from procesamiento import procesar_pdf_ddjj, comparar_expediente

# =============================================================================
# INICIALIZACIÓN DE LA APLICACIÓN FASTAPI
# =============================================================================
app = FastAPI(
    title="Microservicio de Auditoría e Inconsistencias - IPVU",
    description="Microservicio con integración de motor óptico (OCR) y agente de auditoría lógica.",
    version="2.0.0"
)

# =============================================================================
# CONFIGURACIÓN DE CORS
# =============================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# ENDPOINT DE SALUD (HEALTH CHECK)
# =============================================================================
@app.get("/", tags=["Salud"])
def estado_servidor():
    """Verifica que el servicio esté operativo."""
    return {
        "status": "online",
        "servicio": "API Auditoría IPVU",
        "version": "2.0.0"
    }


# =============================================================================
# ENDPOINT 1: AUTOCOMPLETAR DDJJ (FASE 1)
# =============================================================================
@app.post(
    "/autocompletar-ddjj",
    response_model=DatosDDJJ,
    tags=["Fase 1 - Extracción"],
    summary="Extraer datos de DDJJ a partir del archivo PDF subido"
)
async def autocompletar_ddjj(
    archivo: UploadFile = File(None, description="Archivo PDF de la Declaración Jurada"),
    file: UploadFile = File(None, description="Alias para el archivo PDF")
):
    """
    Recibe un archivo PDF (multipart/form-data), procesa sus bytes con el
    extractor óptico y agente validador, y retorna el objeto DatosDDJJ.
    """
    archivo_subido = archivo or file
    if not archivo_subido:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe adjuntar un archivo PDF en el campo 'archivo' del formulario."
        )

    nombre = archivo_subido.filename or ""
    content_type = archivo_subido.content_type or ""

    if not (nombre.lower().endswith(".pdf") or content_type == "application/pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato de archivo inválido. El documento debe ser obligatoriamente un archivo PDF (.pdf)."
        )

    try:
        contenido_bytes = await archivo_subido.read()
        if not contenido_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo PDF enviado se encuentra vacío (0 bytes)."
            )

        datos_ddjj = procesar_pdf_ddjj(contenido_bytes)
        return datos_ddjj

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fallo durante el procesamiento del archivo PDF: {str(e)}"
        )


# =============================================================================
# ENDPOINT 2: EVALUAR SEMÁFORO (FASE 2)
# =============================================================================
@app.post(
    "/evaluar-semaforo",
    response_model=EvaluacionResponse,
    tags=["Fase 2 - Auditoría"],
    summary="Evaluar inconsistencias y calcular estado del semáforo"
)
async def evaluar_semaforo(peticion: PeticionSemaforo):
    """
    Recibe en formato JSON los datos de la DDJJ y del Informe Social,
    ejecuta el motor de reglas de cotejo y devuelve el semáforo y sus detalles.
    """
    if not peticion.id_tramite or not peticion.id_tramite.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El campo 'id_tramite' es obligatorio y no puede estar vacío."
        )

    try:
        semaforo, inconsistencias = comparar_expediente(
            peticion.datos_ddjj,
            peticion.datos_informe
        )

        return EvaluacionResponse(
            id_tramite=peticion.id_tramite,
            semaforo=semaforo,
            total_inconsistencias=len(inconsistencias),
            detalles=inconsistencias,
            datos_ddjj=peticion.datos_ddjj,
            datos_informe=peticion.datos_informe
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fallo durante la evaluación lógica del expediente: {str(e)}"
        )