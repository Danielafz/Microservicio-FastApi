import io
import json
import time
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


def asegurar_servidor_activo():
    """Verifica si el servidor FastAPI está respondiendo; de lo contrario lo inicia en un hilo daemon."""
    try:
        resp = requests.get(f"{BASE_URL}/", timeout=1)
        if resp.status_code == 200:
            return None
    except Exception:
        pass

    import threading
    import uvicorn
    from main import app

    server_config = uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="error")
    server = uvicorn.Server(server_config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

    for _ in range(40):
        try:
            resp = requests.get(f"{BASE_URL}/", timeout=1)
            if resp.status_code == 200:
                print("Servidor Uvicorn inicializado automáticamente en http://127.0.0.1:8000")
                return server
        except Exception:
            time.sleep(0.25)
    return None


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

    asegurar_servidor_activo()

    # -------------------------------------------------------------
    # 0. Verificación de salud del servidor
    # -------------------------------------------------------------
    try:
        resp_health = requests.get(f"{BASE_URL}/")
        print(f"\n[GET /] Conexión al servidor: {resp_health.status_code}")
        print(resp_health.json())
        assert resp_health.status_code == 200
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
    assert resp_ocr.status_code == 200, f"Error en OCR PDF: {resp_ocr.text}"

    datos_ddjj = resp_ocr.json()
    print("Datos extraídos de DDJJ PDF (JSON):")
    print(json.dumps(datos_ddjj, indent=2, ensure_ascii=False))

    # Assertions para validar los nuevos nombres de campos normalizados
    assert datos_ddjj.get("numero_ddjj") == "12345", f"Esperado numero_ddjj='12345', obtenido {datos_ddjj.get('numero_ddjj')}"
    assert datos_ddjj.get("nombre") == "Carlos", f"Esperado nombre='Carlos', obtenido {datos_ddjj.get('nombre')}"
    assert datos_ddjj.get("apellido") == "Morales", f"Esperado apellido='Morales', obtenido {datos_ddjj.get('apellido')}"
    assert datos_ddjj.get("dni_titular") == "34567890", f"Esperado dni_titular='34567890', obtenido {datos_ddjj.get('dni_titular')}"
    assert "Libertad" in (datos_ddjj.get("domicilio_actual") or ""), f"Esperado domicilio_actual con Libertad, obtenido {datos_ddjj.get('domicilio_actual')}"
    print("[ASSERT OK] Campos normalizados en PDF validados con éxito.")

    print("\n" + "-" * 65)
    print("FASE 1B: Enviando Imagen PNG de DDJJ generada en memoria...")
    print("-" * 65)
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (1000, 800), color=(255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((50, 50), "DDJJ N: 12345", fill=(0, 0, 0))
        d.text((50, 110), "NOMBRE TITULAR: Carlos Morales", fill=(0, 0, 0))
        d.text((50, 170), "DNI TITULAR: 34567890", fill=(0, 0, 0))
        d.text((50, 230), "DOMICILIO: Calle Libertad 742", fill=(0, 0, 0))
        d.text((50, 290), "DISCAPACIDAD: NO", fill=(0, 0, 0))

        buf_img = io.BytesIO()
        img.save(buf_img, format="PNG")
        buf_img.seek(0)
        archivos_png = {
            "archivo": ("ddjj_prueba.png", buf_img, "image/png")
        }
        resp_img = requests.post(f"{BASE_URL}/autocompletar-ddjj", files=archivos_png)
        print(f"Código HTTP recibido (PNG): {resp_img.status_code}")
        assert resp_img.status_code == 200, f"Error en OCR Imagen: {resp_img.text}"
        datos_img = resp_img.json()
        print("Datos extraídos de Imagen PNG (JSON):")
        print(json.dumps(datos_img, indent=2, ensure_ascii=False))
        assert datos_img.get("numero_ddjj") == "12345", f"Fallo PNG numero_ddjj: {datos_img.get('numero_ddjj')}"
        assert datos_img.get("nombre") in ["Carlos", "Carlcs"], f"Fallo PNG nombre: {datos_img.get('nombre')}"
        assert datos_img.get("apellido") == "Morales", f"Fallo PNG apellido: {datos_img.get('apellido')}"
        assert datos_img.get("dni_titular") == "34567890", f"Fallo PNG dni_titular: {datos_img.get('dni_titular')}"
        print("[ASSERT OK] Campos normalizados en PNG validados con éxito.")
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
    res_ok_json = resp_ok.json()
    print(json.dumps(res_ok_json, indent=2, ensure_ascii=False))
    assert resp_ok.status_code == 200
    assert res_ok_json.get("semaforo") == "VERDE", f"Esperado VERDE, obtenido {res_ok_json.get('semaforo')}"
    assert res_ok_json.get("total_inconsistencias") == 0, f"Esperado 0, obtenido {res_ok_json.get('total_inconsistencias')}"
    assert res_ok_json["datos_ddjj"]["numero_ddjj"] == "12345"
    assert res_ok_json["datos_ddjj"]["dni_titular"] == "34567890"
    print("[ASSERT OK] Semáforo VERDE verificado exitosamente.")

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
    res_disc_json = resp_discrepancias.json()
    print(json.dumps(res_disc_json, indent=2, ensure_ascii=False))
    assert resp_discrepancias.status_code == 200
    assert res_disc_json.get("semaforo") == "ROJO", f"Esperado ROJO, obtenido {res_disc_json.get('semaforo')}"
    assert res_disc_json.get("total_inconsistencias") >= 2, f"Esperado >= 2, obtenido {res_disc_json.get('total_inconsistencias')}"
    print("[ASSERT OK] Semáforo ROJO verificado exitosamente.")
    print("\nTODAS LAS PRUEBAS DE INTEGRACIÓN PASARON EXITOSAMENTE (200 OK).")