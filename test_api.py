import io
import json
import requests

try:
    from reportlab.pdfgen import canvas
except ImportError:
    canvas = None

try:
    import pymupdf
except ImportError:
    pymupdf = None

BASE_URL = "http://127.0.0.1:8000"

def crear_pdf_ddjj_en_memoria() -> bytes:
    """
    Genera un PDF de prueba directamente en memoria sin depender de archivos
    externos del disco, para validar el endpoint /autocompletar-ddjj.
    """
    lineas = [
        "INSTITUTO PROVINCIAL DE VIVIENDA Y URBANISMO - IPVU",
        "REGISTRO DE DEMANDANTES - FICHA DE INSCRIPCIÓN",
        "",
        "FECHA DE INSCRIPCIÓN: 15/04/2023",
        "DDJJ N°: 12345",
        "NOMBRE TITULAR: Carlos Morales",
        "DNI TITULAR: 34.567.890",
        "DOMICILIO: Calle Libertad 742",
        "DISCAPACIDAD: NO",
    ]
    if canvas:
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer)
        t = c.beginText(50, 750)
        t.setFont("Helvetica", 11)
        for linea in lineas:
            t.textLine(linea)
        c.drawText(t)
        c.save()
        return buffer.getvalue()
    elif pymupdf:
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((50, 72), "\n".join(lineas), fontsize=11)
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes
    else:
        raise RuntimeError("Se requiere reportlab o pymupdf para generar el PDF de prueba.")


if __name__ == "__main__":
    print("=" * 65)
    print("TEST DE INTEGRACIÓN: MICROSERVICIO DE AUDITORÍA IPVU (IN-MEMORY)")
    print("=" * 65)

    # -------------------------------------------------------------
    # 0. Verificación de salud del servidor
    # -------------------------------------------------------------
    try:
        resp_health = requests.get(f"{BASE_URL}/")
        print(f"\n[GET /] Conexión al servidor: {resp_health.status_code}")
        print(resp_health.json())
    except requests.exceptions.ConnectionError:
        print(f"\n[ERROR] No se pudo conectar a {BASE_URL}. Asegúrate de ejecutar:")
        print("        uvicorn main:app --reload")
        exit(1)

    # -------------------------------------------------------------
    # FASE 1: AUTOCOMPLETAR DDJJ (POST /autocompletar-ddjj)
    # -------------------------------------------------------------
    print("\n" + "-" * 65)
    print("FASE 1A: Enviando PDF de DDJJ generado en memoria...")
    print("-" * 65)

    pdf_bytes = crear_pdf_ddjj_en_memoria()
    archivos_pdf = {
        "archivo": ("ddjj_prueba.pdf", io.BytesIO(pdf_bytes), "application/pdf")
    }

    resp_ocr = requests.post(f"{BASE_URL}/autocompletar-ddjj", files=archivos_pdf)

    print(f"Código HTTP recibido (PDF): {resp_ocr.status_code}")
    if resp_ocr.status_code != 200:
        print(f"Error en OCR PDF: {resp_ocr.text}")
        exit(1)

    datos_ddjj = resp_ocr.json()
    print("Datos extraídos de DDJJ PDF (JSON):")
    print(json.dumps(datos_ddjj, indent=2, ensure_ascii=False))

    print("\n" + "-" * 65)
    print("FASE 1B: Enviando Imagen PNG de DDJJ generada en memoria...")
    print("-" * 65)
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (800, 600), color=(255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((30, 30), "DDJJ N: 12345\nNOMBRE TITULAR: Carlos Morales\nDNI TITULAR: 34567890\nDOMICILIO: Calle Libertad 742\nDISCAPACIDAD: NO", fill=(0, 0, 0))
        buf_img = io.BytesIO()
        img.save(buf_img, format="PNG")
        buf_img.seek(0)
        archivos_png = {
            "archivo": ("ddjj_prueba.png", buf_img, "image/png")
        }
        resp_img = requests.post(f"{BASE_URL}/autocompletar-ddjj", files=archivos_png)
        print(f"Código HTTP recibido (PNG): {resp_img.status_code}")
        if resp_img.status_code == 200:
            print("Datos extraídos de Imagen PNG (JSON):")
            print(json.dumps(resp_img.json(), indent=2, ensure_ascii=False))
        else:
            print(f"Advertencia/Error en OCR Imagen: {resp_img.text}")
    except Exception as ex_img:
        print(f"Omitiendo prueba de imagen por: {ex_img}")

    # -------------------------------------------------------------
    # FASE 2: AUDITORÍA FINAL (POST /evaluar-semaforo)
    # -------------------------------------------------------------
    print("\n" + "-" * 65)
    print("FASE 2: Auditando expediente contra Informe Social...")
    print("-" * 65)

    # Prueba 1: Informe Social sin discrepancias (esperado VERDE)
    informe_coincidente = {
        "profesional_actuante": "Lic. Marcela Gómez",
        "caso_referencia": "Programa Viviendas IPVU",
        "dj_n": datos_ddjj.get("numero_ddjj"),
        "domicilio": datos_ddjj.get("domicilio_actual"),
        "grupo_familiar_constituyente": "Titular y cónyuge",
        "situacion_habitacional": "Inquilinos",
        "aspecto_economico": "Ingreso formal",
        "situacion_de_salud": "Buen estado de salud general, sin observaciones.",
        "nivel_de_estudios": "Secundario completo",
        "relevamiento_vecinal": "Favorable",
        "observaciones": "Cumple requisitos"
    }

    payload_ok = {
        "id_tramite": "EXP-2026-9876-OK",
        "datos_ddjj": datos_ddjj,
        "datos_informe": informe_coincidente
    }

    resp_ok = requests.post(f"{BASE_URL}/evaluar-semaforo", json=payload_ok)
    print(f"\n[Caso Coincidente] Código HTTP: {resp_ok.status_code}")
    print(json.dumps(resp_ok.json(), indent=2, ensure_ascii=False))

    # Prueba 2: Informe Social con discrepancias (esperado ROJO)
    informe_con_discrepancias = {
        "profesional_actuante": "Lic. Marcela Gómez",
        "caso_referencia": "Programa Viviendas IPVU",
        "dj_n": "OTRO-NUMERO-000",                     # Inconsistencia ALTA
        "domicilio": "Calle Distinta 9999",              # Inconsistencia MEDIA
        "grupo_familiar_constituyente": "Titular",
        "situacion_habitacional": "Ocupante",
        "aspecto_economico": "Informal",
        "situacion_de_salud": "Presenta discapacidad motriz crónica", # Inconsistencia MEDIA
        "nivel_de_estudios": "Primario incompleto",
        "relevamiento_vecinal": "Observado",
        "observaciones": "Revisar documentación"
    }

    payload_discrepancias = {
        "id_tramite": "EXP-2026-9876-ALERTA",
        "datos_ddjj": datos_ddjj,
        "datos_informe": informe_con_discrepancias
    }

    resp_discrepancias = requests.post(f"{BASE_URL}/evaluar-semaforo", json=payload_discrepancias)
    print(f"\n[Caso con Inconsistencias] Código HTTP: {resp_discrepancias.status_code}")
    print(json.dumps(resp_discrepancias.json(), indent=2, ensure_ascii=False))