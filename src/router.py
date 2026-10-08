import io
import pdfplumber
from src.config import UMBRAL_DENSIDAD_TEXTO

def clasificar_pdf(archivo_bytes: bytes, umbral: int = UMBRAL_DENSIDAD_TEXTO) -> str:
    """
    Evalúa la densidad de caracteres vectoriales en el archivo PDF.
    
    Parámetros:
        archivo_bytes (bytes): Contenido binario del documento.
        umbral (int): Cantidad mínima de caracteres legibles para considerarlo nativo.
        
    Retorna:
        str: 'nativo' si posee texto vectorial suficiente.
             'escaneado' si es imagen pura o carece de capa de texto.
    """
    texto_acumulado = ""
    try:
        with pdfplumber.open(io.BytesIO(archivo_bytes)) as pdf:
            # Inspeccionamos las dos primeras páginas como muestra suficiente
            for pagina in pdf.pages[:2]:
                extraido = pagina.extract_text() or ""
                texto_acumulado += extraido.strip()
    except Exception:
        # Ante streams corruptos o PDFs sin cabecera estándar, enviamos a pipeline de imagen
        return "escaneado"

    if len(texto_acumulado) >= umbral:
        return "nativo"
    return "escaneado"