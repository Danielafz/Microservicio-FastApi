import io
import re
import numpy as np
import pdfplumber
from pdf2image import convert_from_bytes
import easyocr
from src.config import POPPLER_PATH

_reader_easyocr = None

def get_easyocr_reader():
    global _reader_easyocr
    if _reader_easyocr is None:
        _reader_easyocr = easyocr.Reader(['es'], gpu=False)
    return _reader_easyocr

def limpiar_dni(texto: str) -> str:
    if not texto:
        return ""
    return re.sub(r"\D", "", str(texto)).strip()

def limpiar_monto(texto: str) -> float:
    if not texto:
        return 0.0
    t = str(texto).replace("$", "").strip()
    if re.search(r"\.\d{2}$", t):
        t = re.sub(r"[^\d.]", "", t)
    elif re.search(r",\d{2}$", t):
        t = t.replace(".", "").replace(",", ".")
        t = re.sub(r"[^\d.]", "", t)
    else:
        t = re.sub(r"[^\d]", "", t)
    try:
        return float(t)
    except ValueError:
        return 0.0

def extraer_ddjj(archivo_bytes: bytes) -> dict:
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

    texto = ""
    tablas = []
    try:
        with pdfplumber.open(io.BytesIO(archivo_bytes)) as pdf:
            for p in pdf.pages:
                texto += (p.extract_text() or "") + "\n"
                tablas.extend(p.extract_tables() or [])
    except Exception:
        pass

    if len(texto.strip()) < 50:
        try:
            paginas = convert_from_bytes(archivo_bytes, dpi=200, poppler_path=POPPLER_PATH)
            if paginas:
                reader = get_easyocr_reader()
                img_np = np.array(paginas[0])
                lineas = reader.readtext(img_np, detail=0, paragraph=True)
                texto = "\n".join(lineas)
        except Exception:
            pass

    # 1. DJ N°
    m_dj = re.search(r"DDJJ\s*(?:N[°o]?:?|N:?)\s*(\d+)", texto, re.IGNORECASE)
    if m_dj:
        val_dj = m_dj.group(1).strip()
        datos["numero_ddjj"] = val_dj
        datos["dj_numero"] = val_dj

    # 1.1 Fecha de Inscripción (Búsqueda en cascada ultra-robusta)
    fecha_encontrada = None
    patron_fecha = r"(\d{1,2}\s*[-/\.]\s*\d{1,2}\s*[-/\.]\s*\d{2,4})"
    
    # Intento 1: Etiquetas muy específicas
    m1 = re.search(r"(?:FECHA.*INSCRIPCI[OÓ]N|INSCRIPTO.*EL|ALTA)[:\s]*" + patron_fecha, texto, re.IGNORECASE)
    if m1:
        fecha_encontrada = m1.group(1)
        
    # Intento 2: Solo la palabra "FECHA"
    if not fecha_encontrada:
        m2 = re.search(r"FECHA[:\s]*" + patron_fecha, texto, re.IGNORECASE)
        if m2:
            fecha_encontrada = m2.group(1)
            
    # Intento 3: Fuerza bruta, agarrar la primera fecha que aparezca en todo el documento
    if not fecha_encontrada:
        m3 = re.search(r"\b" + patron_fecha + r"\b", texto)
        if m3:
            fecha_encontrada = m3.group(1)

    if fecha_encontrada:
        # Limpiar espacios generados por el OCR y estandarizar separadores a "/"
        fecha_limpia = re.sub(r"\s*", "", fecha_encontrada) 
        fecha_limpia = re.sub(r"[\.\-]", "/", fecha_limpia)
        datos["fecha_inscripcion"] = fecha_limpia

    # 2. Titular
    m_nom = re.search(r"NOMBRE\s+TITULAR:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_nom:
        nom = m_nom.group(1).strip()
        nom = re.sub(r"(?:DNI|CELULAR|TEL|DOMICILIO|FECHA|TO\s+\d).*", "", nom, flags=re.IGNORECASE).strip()
        datos["nombre_titular"] = nom
        partes_nom = nom.replace(",", " ").split()
        if len(partes_nom) == 1:
            datos["nombre"] = partes_nom[0]
            datos["apellido"] = None
        elif len(partes_nom) >= 2:
            datos["nombre"] = " ".join(partes_nom[:-1])
            datos["apellido"] = partes_nom[-1]

    # 3. DNI Titular
    m_dni = re.search(r"DNI\s+TITULAR:\s*([\d.]+)", texto, re.IGNORECASE)
    if m_dni:
        datos["dni_titular"] = limpiar_dni(m_dni.group(1))

    # 4. Domicilio
    m_dom = re.search(r"DOMICILIO:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_dom:
        dom = m_dom.group(1).strip()
        dom = re.sub(r"^[_ \t\-]+", "", dom)
        dom = re.sub(r"(?:TO\s+\d|BARRIO|CELULAR|LOCALIDAD|DPTO|FICHA|DDJJ).*", "", dom, flags=re.IGNORECASE).strip()
        datos["domicilio"] = dom
        datos["domicilio_actual"] = dom

# 4.5. Localidad y Departamento
    m_loc = re.search(r"LOCALIDAD:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_loc:
        datos["localidad"] = m_loc.group(1).strip() or None

    m_dpto = re.search(r"DPTO:\s*([^\n\r]+)", texto, re.IGNORECASE)
    if m_dpto:
        datos["departamento"] = m_dpto.group(1).strip() or None 


    # 5. Integrantes e Ingresos
    integrantes = []
    monto_encontrado = 0.0

    for t in tablas:
        if not t:
            continue
        for fila in t:
            fila_limpia = [str(c).strip() for c in fila if c is not None and str(c).strip()]
            fila_str = " ".join(fila_limpia)

            if "totales:" in fila_str.lower() or fila_str.lower().startswith("totales"):
                for celda in reversed(fila_limpia):
                    m = limpiar_monto(celda)
                    if m > 0:
                        monto_encontrado = m
                        break
                continue

            if len(fila_limpia) >= 2:
                primer_elem = fila_limpia[0]
                if any(k in primer_elem.lower() for k in ["nombre", "apellido", "dni", "rol"]):
                    continue
                dni_cand = limpiar_dni(fila_limpia[1])
                if len(dni_cand) >= 6:
                    integrantes.append({"nombre": primer_elem, "dni": dni_cand})

            for c in fila_limpia:
                if c.upper() in ("SI", "SÍ"):
                    datos["discapacidad"] = "SI"

    if monto_encontrado == 0.0:
        m_tot = re.search(r"(?:Totales|Total)[:\s]*([\d.,]+)", texto, re.IGNORECASE)
        if m_tot:
            monto_encontrado = limpiar_monto(m_tot.group(1))

    datos["ingresos_total"] = monto_encontrado
    datos["integrantes"] = integrantes
    datos["cantidad_integrantes"] = len(integrantes)

    return datos

def procesar_ddjj(archivo_bytes: bytes, tipo_pdf: str) -> dict:
    return extraer_ddjj(archivo_bytes)