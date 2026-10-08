from typing import List, Tuple, Optional
from schemas import DatosDDJJ, DatosInformeSocial, Inconsistencia

# =============================================================================
# IMPORTACIÓN DE MÓDULOS LEGACY DESDE SRC/
# =============================================================================
from src.extraction.extractor_ddjj import extraer_ddjj

try:
    from src.audit.agente_validador import validar_datos
except ImportError:
    # Respaldo de seguridad si validar_datos aún no está expuesta en agente_validador
    def validar_datos(datos: dict) -> dict:
        """Función passthrough / sanitizadora en caso de no existir validar_datos."""
        return datos or {}


# =============================================================================
# FASE 1: PROCESAMIENTO Y EXTRACCIÓN DE LA DDJJ
# =============================================================================
def procesar_pdf_ddjj(contenido_bytes: bytes) -> DatosDDJJ:
    """
    1. Ejecuta el extractor óptico legacy 'extraer_ddjj(contenido_bytes)'.
    2. Ejecuta el agente validador 'validar_datos(datos_crudos)' para limpiar errores de OCR y auditar tolerancias.
    3. Mapea 'datos_validados' al esquema Pydantic DatosDDJJ:
       - 'dj_numero' -> numero_ddjj
       - 'nombre_titular' -> nombre
       - 'dni_titular' -> dni
       - 'domicilio' -> domicilio_actual
       - 'discapacidad' -> discapacidad
    """
    datos_crudos = extraer_ddjj(contenido_bytes)
    datos_validados = validar_datos(datos_crudos)

    return DatosDDJJ(
        numero_ddjj=datos_validados.get("dj_numero"),
        nombre=datos_validados.get("nombre_titular"),
        apellido=datos_validados.get("apellido"),
        dni=datos_validados.get("dni_titular"),
        telefono=datos_validados.get("telefono"),
        domicilio_actual=datos_validados.get("domicilio"),
        email=datos_validados.get("email"),
        discapacidad=datos_validados.get("discapacidad"),
        fecha_inscripcion=datos_validados.get("fecha_inscripcion")
    )


# =============================================================================
# FASE 2: MOTOR DE REGLAS Y EVALUACIÓN DE INCONSISTENCIAS
# =============================================================================
def limpiar(val: Optional[str]) -> str:
    """Normaliza texto a minúsculas y sin espacios adicionales."""
    if val is None:
        return ""
    return " ".join(str(val).strip().lower().split())


def comparar_expediente(ddjj: DatosDDJJ, informe: DatosInformeSocial) -> Tuple[str, List[Inconsistencia]]:
    """
    Cruza la información de la DDJJ con el Informe Social aplicando 3 reglas:
      - Regla ALTA: 'numero_ddjj' difiere de 'dj_n'.
      - Regla MEDIA: 'domicilio_actual' difiere de 'domicilio'.
      - Regla MEDIA: 'discapacidad' en DDJJ dice 'ninguna' o 'no', y
        'situacion_de_salud' contiene 'discapacidad', 'motriz', 'invalidez' o 'cronica'.
    
    Cálculo del Semáforo:
      - ROJO: si hay >= 1 inconsistencia ALTA o >= 2 inconsistencias en total.
      - AMARILLO: si hay exactamente 1 inconsistencia MEDIA.
      - VERDE: si hay 0 inconsistencias.
    """
    inconsistencias: List[Inconsistencia] = []

    # 1. Regla ALTA: numero_ddjj difiere de dj_n
    num_ddjj = limpiar(ddjj.numero_ddjj)
    num_inf = limpiar(informe.dj_n)
    if ddjj.numero_ddjj and informe.dj_n and num_ddjj != num_inf:
        inconsistencias.append(Inconsistencia(
            campo="numero_ddjj / dj_n",
            valor_ddjj=str(ddjj.numero_ddjj),
            valor_informe=str(informe.dj_n),
            descripcion="El número de Declaración Jurada (DDJJ) no coincide con el número registrado en el Informe Social (DJ N°).",
            severidad="ALTA"
        ))

    # 2. Regla MEDIA: domicilio_actual difiere de domicilio
    dom_ddjj = limpiar(ddjj.domicilio_actual)
    dom_inf = limpiar(informe.domicilio)
    if ddjj.domicilio_actual and informe.domicilio and dom_ddjj != dom_inf:
        inconsistencias.append(Inconsistencia(
            campo="domicilio",
            valor_ddjj=str(ddjj.domicilio_actual),
            valor_informe=str(informe.domicilio),
            descripcion="El domicilio actual declarado difiere del constatado en el informe social.",
            severidad="MEDIA"
        ))

    # 3. Regla MEDIA: discapacidad en DDJJ dice 'ninguna' o 'no' y situacion_de_salud contiene alertas
    disc_ddjj = limpiar(ddjj.discapacidad)
    salud_inf = limpiar(informe.situacion_de_salud)
    alertas = ["discapacidad", "motriz", "invalidez", "cronica"]

    if disc_ddjj in ["ninguna", "no", "no detectado", ""] and any(p in salud_inf for p in alertas):
        inconsistencias.append(Inconsistencia(
            campo="discapacidad / salud",
            valor_ddjj=str(ddjj.discapacidad or "No"),
            valor_informe=str(informe.situacion_de_salud),
            descripcion="En la DDJJ se declaró sin discapacidad, pero el informe constató una condición médica o discapacidad.",
            severidad="MEDIA"
        ))

    # Cálculo del Semáforo
    altas = [i for i in inconsistencias if i.severidad == "ALTA"]
    total = len(inconsistencias)

    if len(altas) >= 1 or total >= 2:
        semaforo = "ROJO"
    elif total == 1 and inconsistencias[0].severidad == "MEDIA":
        semaforo = "AMARILLO"
    elif total == 0:
        semaforo = "VERDE"
    else:
        semaforo = "AMARILLO"

    return semaforo, inconsistencias