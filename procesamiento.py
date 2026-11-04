import io
import re
from typing import List, Tuple, Optional
import numpy as np
from PIL import Image

from schemas import DatosDDJJ, DatosInformeSocial, Inconsistencia

# =============================================================================
# IMPORTACIÓN DE MÓDULOS LEGACY DESDE SRC/
# =============================================================================
from src.extraction.extractor_ddjj import (
    extraer_ddjj,
    get_easyocr_reader,
    limpiar_dni,
    limpiar_monto
)

try:
    from src.audit.agente_validador import validar_datos
except ImportError:
    # Respaldo de seguridad si validar_datos aún no está expuesta en agente_validador
    def validar_datos(datos: dict) -> dict:
        """Función passthrough / sanitizadora en caso de no existir validar_datos."""
        return datos or {}


# =============================================================================
# FUNCIONES AUXILIARES DE NORMALIZACIÓN
# =============================================================================
def limpiar_semaforo(valor: Optional[str]) -> str:
    """
    Retorna estrictamente el string limpio: 'VERDE', 'AMARILLO' o 'ROJO'
    sin emojis ni caracteres adicionales para cumplir con el contrato del esquema.
    """
    v = str(valor or "").upper().strip()
    if "ROJO" in v:
        return "ROJO"
    elif "AMARILLO" in v:
        return "AMARILLO"
    elif "VERDE" in v:
        return "VERDE"
    return "VERDE"


def separar_nombre_apellido(nombre_completo: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Separa una cadena de nombre completo en (nombre, apellido).
    Realiza un .replace(",", " ") previo al .split() para evitar que comas
    de separación queden pegadas a los nombres.
    Ejemplos:
      - 'Carlos Morales' -> ('Carlos', 'Morales')
      - 'Morales, Carlos' -> ('Morales', 'Carlos')
      - 'Juan Carlos Morales' -> ('Juan Carlos', 'Morales')
      - 'Carlos' -> ('Carlos', None)
      - None -> (None, None)
    """
    if not nombre_completo:
        return None, None
    texto_limpio = str(nombre_completo).replace(",", " ").strip()
    partes = texto_limpio.split()
    if not partes:
        return None, None
    if len(partes) == 1:
        return partes[0], None
    return " ".join(partes[:-1]), partes[-1]


# =============================================================================
# EXTRACCIÓN DIRECTA PARA IMÁGENES (PNG, JPG, JPEG)
# =============================================================================
def _extraer_campos_de_texto(texto: str) -> dict:
    """Extrae los campos de la DDJJ a partir del texto plano reconocido por OCR."""
    datos = {
        "numero_ddjj": None,
        "dj_numero": None,
        "fecha_inscripcion": None,
        "localidad": None,
        "departamento": None,
        "nombre": None,
        "apellido": None,
        "nombre_titular": None,
        "dni_titular": None,
        "domicilio_actual": None,
        "domicilio": None,
        "integrantes": [],
        "cantidad_integrantes": 0,
        "ingresos_total": 0.0,
        "discapacidad": "NO"
    }

    # 1. DJ N°
    m_dj = re.search(r"DDJJ\s*(?:N[°o]?:?|N:?|N)?\s*(\d+)", texto, re.IGNORECASE)
    if m_dj:
        val_dj = m_dj.group(1).strip()
        datos["numero_ddjj"] = val_dj
        datos["dj_numero"] = val_dj

    # 1.1 Fecha de Inscripción
    fecha_encontrada = None
    patron_fecha = r"(\d{1,2}\s*[-/\.]\s*\d{1,2}\s*[-/\.]\s*\d{2,4})"
    m1 = re.search(r"(?:FECHA.*INSCRIPCI[OÓ]N|INSCRIPTO.*EL|ALTA)[:\s]*" + patron_fecha, texto, re.IGNORECASE)
    if m1:
        fecha_encontrada = m1.group(1)
    if not fecha_encontrada:
        m2 = re.search(r"FECHA[:\s]*" + patron_fecha, texto, re.IGNORECASE)
        if m2:
            fecha_encontrada = m2.group(1)
    if not fecha_encontrada:
        m3 = re.search(r"\b" + patron_fecha + r"\b", texto)
        if m3:
            fecha_encontrada = m3.group(1)

    if fecha_encontrada:
        fecha_limpia = re.sub(r"\s*", "", fecha_encontrada)
        fecha_limpia = re.sub(r"[\.\-]", "/", fecha_limpia)
        datos["fecha_inscripcion"] = fecha_limpia

    # 2. Nombre Titular (separación en nombre y apellido)
    m_nom = re.search(r"NOMBRE\s+TITULAR[:\s]*([^\n\r]+)", texto, re.IGNORECASE)
    if m_nom:
        nom = m_nom.group(1).strip()
        nom = re.sub(r"(?:DNI|CELULAR|TEL|DOMICILIO|FECHA|DISCAPACIDAD|TO\s+\d).*", "", nom, flags=re.IGNORECASE).strip()
        datos["nombre_titular"] = nom
        nom_p, ape_p = separar_nombre_apellido(nom)
        datos["nombre"] = nom_p
        datos["apellido"] = ape_p

    # 3. DNI Titular
    m_dni = re.search(r"DNI\s*(?:TITULAR)?[:\s]*([\d.]+)", texto, re.IGNORECASE)
    if m_dni:
        val_dni = limpiar_dni(m_dni.group(1))
        datos["dni_titular"] = val_dni
        datos["dni"] = val_dni

    # 4. Domicilio Actual
    m_dom = re.search(r"DOMICILIO[:\s]*([^\n\r]+)", texto, re.IGNORECASE)
    if m_dom:
        dom = m_dom.group(1).strip()
        dom = re.sub(r"^[_ \t\-]+", "", dom)
        dom = re.sub(r"(?:TO\s+\d|BARRIO|CELULAR|LOCALIDAD|DPTO|FICHA|DDJJ|DISCAPACIDAD).*", "", dom, flags=re.IGNORECASE).strip()
        datos["domicilio_actual"] = dom
        datos["domicilio"] = dom
    
    # 4.1. Localidad y Departamento
    m_loc = re.search(r"LOCALIDAD:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_loc:
        loc = m_loc.group(1).strip()
        loc = re.sub(r"(?:DPTO|BARRIO|CELULAR|TEL).*", "", loc, flags=re.IGNORECASE).strip()
        datos["localidad"] = loc or None

    m_dpto = re.search(r"DPTO:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_dpto:
        dpto = m_dpto.group(1).strip()
        dpto = re.sub(r"(?:BARRIO|LOCALIDAD|CELULAR|TEL).*", "", dpto, flags=re.IGNORECASE).strip()
        datos["departamento"] = dpto or None

    # 5. Discapacidad
    m_disc = re.search(r"DISCAPACIDAD[:\s]*([^\n\r]+)", texto, re.IGNORECASE)
    if m_disc:
        val_disc = m_disc.group(1).strip().upper()
        if any(s in val_disc for s in ["SI", "SÍ"]):
            datos["discapacidad"] = "SI"
        elif "NO" in val_disc:
            datos["discapacidad"] = "NO"
        else:
            datos["discapacidad"] = val_disc

    # 6. Ingresos / Totales
    m_tot = re.search(r"(?:Totales|Total)[:\s]*([\d.,]+)", texto, re.IGNORECASE)
    if m_tot:
        datos["ingresos_total"] = limpiar_monto(m_tot.group(1))

    return datos


def extraer_ddjj_de_imagen(contenido_bytes: bytes) -> dict:
    """
    Procesa un archivo de imagen (.png, .jpg, .jpeg) directamente
    mediante PIL y EasyOCR, sin interactuar con PDFPlumber.
    """
    imagen = Image.open(io.BytesIO(contenido_bytes))
    if imagen.mode != "RGB":
        imagen = imagen.convert("RGB")
    img_np = np.array(imagen)

    texto = ""
    try:
        reader = get_easyocr_reader()
        lineas = reader.readtext(img_np, detail=0, paragraph=False)
        texto = "\n".join(lineas)
    except Exception:
        pass

    return _extraer_campos_de_texto(texto)


def es_archivo_imagen(filename: str = "", contenido_bytes: bytes = b"") -> bool:
    """Determina si el archivo es una imagen a partir de su extensión o magic bytes."""
    nombre = (filename or "").lower().strip()
    if any(nombre.endswith(ext) for ext in [".png", ".jpg", ".jpeg"]):
        return True
    if nombre.endswith(".pdf"):
        return False
    # Detección por firmas de bytes (PNG: \x89PNG, JPEG: \xff\xd8)
    if contenido_bytes.startswith(b"\x89PNG") or contenido_bytes.startswith(b"\xff\xd8"):
        return True
    return False


# =============================================================================
# FASE 1: PROCESAMIENTO Y EXTRACCIÓN DE LA DDJJ (PDF E IMÁGENES)
# =============================================================================
def procesar_documento_ddjj(contenido_bytes: bytes, filename: str = "") -> DatosDDJJ:
    """
    Procesa un documento de Declaración Jurada en formato PDF o Imagen (PNG, JPG, JPEG):
    1. Si es imagen, ejecuta directamente el OCR en memoria vía PIL y EasyOCR.
    2. Si es PDF, ejecuta el pipeline híbrido (PDFPlumber + EasyOCR).
    3. Pasa el resultado por el agente validador y mapea a DatosDDJJ normalizado.
    """
    if es_archivo_imagen(filename, contenido_bytes):
        datos_crudos = extraer_ddjj_de_imagen(contenido_bytes)
    else:
        datos_crudos = extraer_ddjj(contenido_bytes)

    datos_validados = validar_datos(datos_crudos)

    nombre = datos_validados.get("nombre")
    apellido = datos_validados.get("apellido")
    if (not nombre or not apellido) and datos_validados.get("nombre_titular"):
        nom_p, ape_p = separar_nombre_apellido(datos_validados.get("nombre_titular"))
        nombre = nombre or nom_p
        apellido = apellido or ape_p

    if nombre:
        nombre = str(nombre).replace(",", " ").strip()
    if apellido:
        apellido = str(apellido).replace(",", " ").strip()

    return DatosDDJJ(
        numero_ddjj=datos_validados.get("numero_ddjj") or datos_validados.get("dj_numero"),
        nombre=nombre,
        apellido=apellido,
        dni_titular=datos_validados.get("dni_titular") or datos_validados.get("dni"),
        telefono=datos_validados.get("telefono"),
        domicilio_actual=datos_validados.get("domicilio_actual") or datos_validados.get("domicilio"),
        email=datos_validados.get("email"),
        discapacidad=datos_validados.get("discapacidad"),
        fecha_inscripcion=datos_validados.get("fecha_inscripcion"),
        localidad=datos_validados.get("localidad"),
        departamento=datos_validados.get("departamento")
        
    )


def procesar_pdf_ddjj(contenido_bytes: bytes, filename: str = "documento.pdf") -> DatosDDJJ:
    """Alias retrocompatible para procesamiento de documentos DDJJ."""
    return procesar_documento_ddjj(contenido_bytes, filename=filename)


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

    # 3. Regla MEDIA: discapacidad en DDJJ vs Informe Social (Comparación Global Sí/No)
    disc_ddjj = limpiar(ddjj.discapacidad)
    salud_inf = limpiar(informe.situacion_de_salud)

    # Convertimos a booleanos simples para aislar solo la afirmación inicial
    ddjj_tiene_disc = disc_ddjj in ["si", "sí", "s"]
    
    # Busca si el texto que llega de React incluye "si presenta" sin importar el nombre a la derecha
    informe_tiene_disc = "si presenta" in salud_inf or "sí presenta" in salud_inf

    # Compara unívocamente la existencia de discapacidad
    if ddjj_tiene_disc != informe_tiene_disc:
        inconsistencias.append(Inconsistencia(
            campo="discapacidad / salud",
            valor_ddjj=str(ddjj.discapacidad or "NO").upper(),
            # Extraemos la primera parte del string para que el cartel de error sea legible
            valor_informe=str(informe.situacion_de_salud).split("|")[0].strip() if informe.situacion_de_salud else "Sin dato",
            descripcion="Discrepancia global: La existencia de discapacidad (Sí/No) no coincide entre la DDJJ y el Informe Social.",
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

    return limpiar_semaforo(semaforo), inconsistencias