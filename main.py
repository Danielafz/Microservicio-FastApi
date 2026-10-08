from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from schemas import DatosDDJJ, PeticionSemaforo, EvaluacionResponse
from procesamiento import procesar_documento_ddjj, procesar_pdf_ddjj, comparar_expediente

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
# CONSTANTES DE FORMATOS VÁLIDOS
# =============================================================================
FORMATOS_PERMITIDOS = (".pdf", ".png", ".jpg", ".jpeg")
MIME_PERMITIDOS = {"application/pdf", "image/png", "image/jpeg", "image/jpg"}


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
    summary="Extraer datos de DDJJ a partir del archivo subido (PDF, PNG, JPG, JPEG)"
)
async def autocompletar_ddjj(
    archivo: UploadFile = File(None, description="Archivo del documento (PDF, PNG, JPG, JPEG)"),
    file: UploadFile = File(None, description="Alias para el archivo subido")
):
    """
    Recibe un documento de Declaración Jurada en formato PDF o Imagen (.png, .jpg, .jpeg)
    vía multipart/form-data. Procesa el contenido en memoria con OCR y el agente validador,
    retornando el modelo normalizado DatosDDJJ.
    """
    archivo_subido = archivo or file
    if not archivo_subido:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe adjuntar un archivo en el campo 'archivo' del formulario."
        )

    nombre = (archivo_subido.filename or "").lower().strip()
    content_type = (archivo_subido.content_type or "").lower().strip()

    es_ext_valida = any(nombre.endswith(ext) for ext in FORMATOS_PERMITIDOS)
    es_mime_valido = content_type in MIME_PERMITIDOS

    if not (es_ext_valida or es_mime_valido):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Formato de archivo inválido. Los formatos permitidos son: "
                "PDF (.pdf), PNG (.png), JPG (.jpg) y JPEG (.jpeg)."
            )
        )

    try:
        contenido_bytes = await archivo_subido.read()
        if not contenido_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo enviado se encuentra vacío (0 bytes)."
            )

        datos_ddjj = procesar_documento_ddjj(contenido_bytes, filename=nombre)
        return datos_ddjj

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fallo durante el procesamiento del documento: {str(e)}"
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