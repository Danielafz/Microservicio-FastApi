from typing import List, Optional
from pydantic import BaseModel, Field

# =============================================================================
# 1. MODELOS DE DATOS DE EXPEDIENTES
# =============================================================================

class DatosDDJJ(BaseModel):
    """
    Datos extraídos de la Declaración Jurada (DDJJ).
    Todos los campos son opcionales para evitar errores ante documentos incompletos.
    """
    numero_ddjj: Optional[str] = Field(None, description="Número de Declaración Jurada")
    nombre: Optional[str] = Field(None, description="Nombre del titular")
    apellido: Optional[str] = Field(None, description="Apellido del titular")
    dni_titular: Optional[str] = Field(None, description="DNI del titular")
    telefono: Optional[str] = Field(None, description="Teléfono de contacto")
    domicilio_actual: Optional[str] = Field(None, description="Domicilio actual declarado")
    email: Optional[str] = Field(None, description="Correo electrónico")
    discapacidad: Optional[str] = Field(None, description="Declaración de discapacidad")
    fecha_inscripcion: Optional[str] = Field(None, description="Fecha de inscripción")
    localidad: Optional[str] = Field(None, description="Localidad del titular")
    departamento: Optional[str] = Field(None, description="Departamento del titular")


class DatosInformeSocial(BaseModel):
    """
    Datos correspondientes al Informe Social realizado por la trabajadora social.
    Todos los campos son opcionales.
    """
    profesional_actuante: Optional[str] = Field(None, description="Profesional actuante")
    caso_referencia: Optional[str] = Field(None, description="Caso de referencia")
    dj_n: Optional[str] = Field(None, description="DJ N° constatado en el informe")
    domicilio: Optional[str] = Field(None, description="Domicilio constatado")
    grupo_familiar_constituyente: Optional[str] = Field(None, description="Grupo familiar constituyente")
    situacion_habitacional: Optional[str] = Field(None, description="Situación habitacional")
    aspecto_economico: Optional[str] = Field(None, description="Aspecto económico")
    situacion_de_salud: Optional[str] = Field(None, description="Situación de salud constatada")
    nivel_de_estudios: Optional[str] = Field(None, description="Nivel de estudios")
    relevamiento_vecinal: Optional[str] = Field(None, description="Relevamiento vecinal")
    observaciones: Optional[str] = Field(None, description="Observaciones generales")


# =============================================================================
# 2. MODELOS DE AUDITORÍA Y EVALUACIÓN
# =============================================================================

class Inconsistencia(BaseModel):
    """
    Representa una discrepancia detectada entre la DDJJ y el Informe Social.
    """
    campo: str = Field(..., description="Nombre del campo o concepto evaluado")
    valor_ddjj: Optional[str] = Field(None, description="Valor en la DDJJ")
    valor_informe: Optional[str] = Field(None, description="Valor en el Informe Social")
    descripcion: str = Field(..., description="Descripción detallada de la discrepancia")
    severidad: str = Field(..., description="Nivel de severidad: ALTA, MEDIA o BAJA")


class PeticionSemaforo(BaseModel):
    """
    Payload de entrada para la evaluación de inconsistencias del expediente.
    """
    id_tramite: str = Field(..., description="Identificador único del trámite o expediente")
    datos_ddjj: DatosDDJJ = Field(..., description="Datos de la DDJJ")
    datos_informe: DatosInformeSocial = Field(..., description="Datos del Informe Social")


class EvaluacionResponse(BaseModel):
    """
    Respuesta final de la auditoría con el semáforo y las alertas detectadas.
    """
    id_tramite: str = Field(..., description="Identificador del trámite evaluado")
    semaforo: str = Field(..., description="Estado del semáforo: VERDE, AMARILLO o ROJO")
    total_inconsistencias: int = Field(..., description="Total de inconsistencias encontradas")
    detalles: List[Inconsistencia] = Field(default_factory=list, description="Lista de inconsistencias detalladas")
    datos_ddjj: DatosDDJJ = Field(..., description="Datos evaluados de la DDJJ")
    datos_informe: DatosInformeSocial = Field(..., description="Datos evaluados del Informe Social")