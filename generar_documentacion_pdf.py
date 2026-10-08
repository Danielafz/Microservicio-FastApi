import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Canvas personalizado para calcular el total dinámico de páginas
    y renderizar encabezados y pies de página profesionales.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        if self._pageNumber == 1:
            return  # Portada limpia

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#0F294A"))
        
        # Encabezado superior
        self.drawString(54, 752, "INSTITUTO PROVINCIAL DE VIVIENDA Y URBANISMO (IPVU)")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#4A5568"))
        self.drawRightString(558, 752, "Microservicio de Auditoría e Inconsistencias (FastAPI)")
        
        # Línea divisoria de encabezado
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.75)
        self.line(54, 744, 558, 744)

        # Línea divisoria de pie de página
        self.line(54, 46, 558, 46)
        
        # Pie de página
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawString(54, 34, "Documentación Técnica del Código Fuente - API REST / OCR / Motor de Reglas")
        texto_pagina = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(558, 34, texto_pagina)
        self.restoreState()


def generar_pdf(ruta_salida="Documentacion_API_IPVU.pdf"):
    doc = SimpleDocTemplate(
        ruta_salida,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Paleta institucional
    c_primary = colors.HexColor("#0F294A")      # Azul marino
    c_secondary = colors.HexColor("#1E5F8A")    # Azul medio
    c_accent = colors.HexColor("#0284C7")       # Celeste corporativo
    c_dark = colors.HexColor("#1E293B")         # Texto principal
    c_code_bg = colors.HexColor("#F8FAFC")      # Fondo código
    c_code_border = colors.HexColor("#E2E8F0")  # Borde código

    # Estilos tipográficos
    estilo_titulo_portada = ParagraphStyle(
        "TituloPortada",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=29,
        textColor=c_primary,
        spaceAfter=10
    )

    estilo_subtitulo_portada = ParagraphStyle(
        "SubtituloPortada",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11.5,
        leading=16,
        textColor=c_secondary,
        spaceAfter=20
    )

    estilo_meta_portada = ParagraphStyle(
        "MetaPortada",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=c_dark
    )

    estilo_h1 = ParagraphStyle(
        "Encabezado1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )

    estilo_h2 = ParagraphStyle(
        "Encabezado2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=c_secondary,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    estilo_h3 = ParagraphStyle(
        "Encabezado3",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=c_primary,
        spaceBefore=7,
        spaceAfter=3,
        keepWithNext=True
    )

    estilo_cuerpo = ParagraphStyle(
        "Cuerpo",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=c_dark,
        spaceAfter=5
    )

    estilo_cuerpo_negrita = ParagraphStyle(
        "CuerpoNegrita",
        parent=estilo_cuerpo,
        fontName="Helvetica-Bold"
    )

    estilo_bullet = ParagraphStyle(
        "Bullet",
        parent=estilo_cuerpo,
        leftIndent=14,
        bulletIndent=5,
        spaceAfter=3
    )

    estilo_codigo = ParagraphStyle(
        "BloqueCodigo",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#0F172A")
    )

    def crear_caja_codigo(texto_codigo):
        lineas = [Paragraph(l.replace(" ", "&nbsp;").replace("<", "&lt;").replace(">", "&gt;"), estilo_codigo) for l in texto_codigo.strip().split("\n")]
        t = Table([[lineas]], colWidths=[504])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_code_bg),
            ('BOX', (0, 0), (-1, -1), 0.75, c_code_border),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        return t

    def crear_callout(titulo, descripcion, color_borde=c_accent, color_fondo=colors.HexColor("#F0F9FF")):
        contenido = [
            Paragraph(f"<b>{titulo}</b>", estilo_cuerpo_negrita),
            Spacer(1, 2),
            Paragraph(descripcion, estilo_cuerpo)
        ]
        t = Table([[contenido]], colWidths=[504])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), color_fondo),
            ('LINELEFT', (0, 0), (0, 0), 3.5, color_borde),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # PORTADA
    # =========================================================================
    story.append(Spacer(1, 30))
    tag_portada = Table([
        [Paragraph("<font color='#0284C7'><b>SISTEMA DE AUDITORÍA Y COTEJO DE EXPEDIENTES - IPVU</b></font>", estilo_meta_portada)]
    ], colWidths=[504])
    tag_portada.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#EFF6FF")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#BFDBFE")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(tag_portada)
    story.append(Spacer(1, 20))

    story.append(Paragraph("Microservicio REST de Auditoría e Inconsistencias", estilo_titulo_portada))
    story.append(Paragraph("Manual Técnico Exhaustivo de Código Fuente y Arquitectura de Asistencia en Dos Fases", estilo_subtitulo_portada))

    story.append(HRFlowable(width="100%", thickness=2, color=c_primary, spaceBefore=0, spaceAfter=16))

    info_portada = [
        [Paragraph("<b>Organismo:</b>", estilo_cuerpo), Paragraph("Instituto Provincial de Vivienda y Urbanismo (IPVU)", estilo_cuerpo)],
        [Paragraph("<b>Tecnologías Núcleo:</b>", estilo_cuerpo), Paragraph("FastAPI, Pydantic v2, PyMuPDF, Tesseract OCR (lang='spa'), Uvicorn", estilo_cuerpo)],
        [Paragraph("<b>Arquitectura:</b>", estilo_cuerpo), Paragraph("Microservicio desacoplado en memoria RAM (Fase 1: OCR + Fase 2: Auditoría)", estilo_cuerpo)],
        [Paragraph("<b>Módulos del Sistema:</b>", estilo_cuerpo), Paragraph("<code>schemas.py</code>, <code>procesamiento.py</code>, <code>main.py</code>, <code>test_api.py</code>", estilo_cuerpo)],
        [Paragraph("<b>Versión de la API:</b>", estilo_cuerpo), Paragraph("1.0.0 (Producción / Integración Frontend)", estilo_cuerpo)],
        [Paragraph("<b>Fecha de Emisión:</b>", estilo_cuerpo), Paragraph("Septiembre 2026", estilo_cuerpo)],
    ]
    t_portada = Table(info_portada, colWidths=[130, 374])
    t_portada.setStyle(TableStyle([
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, colors.HexColor("#F1F5F9")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_portada)

    story.append(Spacer(1, 25))
    story.append(crear_callout(
        "Alcance del Documento",
        "Esta documentación técnica detalla el funcionamiento interno, diseño de contratos Pydantic, "
        "algoritmos de reconocimiento óptico de caracteres (OCR), normalización de cadenas, motor de reglas de "
        "consistencia lógica y especificaciones de los endpoints HTTP. Destinada a desarrolladores backend, auditores "
        "y desarrolladores frontend."
    ))

    story.append(PageBreak())

    # =========================================================================
    # SECCIÓN 1: INTRODUCCIÓN Y ARQUITECTURA
    # =========================================================================
    story.append(Paragraph("1. Arquitectura General y Flujo en Dos Fases", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El microservicio asiste al personal del IPVU (Data Entry y Trabajadoras Sociales) automatizando la transcripción "
        "y validación de declaraciones juradas e informes socio-habitacionales. El flujo opera en <b>dos fases desacopladas</b>:",
        estilo_cuerpo
    ))

    pasos_arq = [
        [
            Paragraph("<b>Fase 1: Lectura y Autocompletado (OCR)</b>", estilo_cuerpo_negrita),
            Paragraph("El usuario sube un PDF de la Declaración Jurada física al frontend. "
                      "La API recibe el archivo binario mediante <code>multipart/form-data</code>, lo procesa íntegramente en memoria RAM a 200 DPI "
                      "con PyMuPDF y Tesseract OCR (español), extrayendo campos mediante expresiones regulares. "
                      "El frontend recibe el JSON y autocompleta los casilleros del formulario en pantalla.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Fase 2: Auditoría Final y Semáforo</b>", estilo_cuerpo_negrita),
            Paragraph("La trabajadora social completa el Informe Social derivado de la visita territorial y presiona 'Guardar'. "
                      "El frontend envía la DDJJ y el Informe en formato JSON a la API. El motor de reglas ejecuta las validaciones lógicas "
                      "y retorna el estado del semáforo: <b>VERDE</b> (sin inconsistencias), <b>AMARILLO</b> (advertencia moderada) o <b>ROJO</b> (inconsistencia crítica o múltiple).", estilo_cuerpo)
        ]
    ]
    t_arq = Table(pasos_arq, colWidths=[150, 354])
    t_arq.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#FFFFFF")),
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_arq)
    story.append(Spacer(1, 10))

    estilo_th = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.white
    )

    story.append(Paragraph("Estructura de Componentes de la Carpeta:", estilo_h2))
    archivos_tabla = [
        [Paragraph("Archivo", estilo_th), Paragraph("Misión y Responsabilidad", estilo_th), Paragraph("Librerías Clave", estilo_th)],
        [Paragraph("<code>schemas.py</code>", estilo_cuerpo), Paragraph("Contratos de datos Pydantic v2, esquemas de entrada y salida", estilo_cuerpo), Paragraph("pydantic, typing", estilo_cuerpo)],
        [Paragraph("<code>procesamiento.py</code>", estilo_cuerpo), Paragraph("Pipeline OCR en RAM a 200 DPI, Regex y motor de reglas de cotejo", estilo_cuerpo), Paragraph("pymupdf, pytesseract, PIL, re", estilo_cuerpo)],
        [Paragraph("<code>main.py</code>", estilo_cuerpo), Paragraph("Servidor FastAPI, CORS, rutas HTTP / y manejo de errores 400/500", estilo_cuerpo), Paragraph("fastapi, starlette, uvicorn", estilo_cuerpo)],
        [Paragraph("<code>test_api.py</code>", estilo_cuerpo), Paragraph("Suite de integración end-to-end con PDFs generados en RAM", estilo_cuerpo), Paragraph("requests, io, pymupdf", estilo_cuerpo)],
    ]
    t_archivos = Table(archivos_tabla, colWidths=[105, 239, 160])
    t_archivos.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F294A")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    for i in range(3):
        t_archivos.setStyle(TableStyle([('TEXTCOLOR', (i, 0), (i, 0), colors.white)]))
    story.append(t_archivos)

    # =========================================================================
    # SECCIÓN 2: SCHEMAS.PY
    # =========================================================================
    story.append(Spacer(1, 10))
    story.append(Paragraph("2. Módulo schemas.py - Modelos Pydantic v2", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "Define los esquemas tipados que validan las peticiones y respuestas HTTP. "
        "Garantiza que la API sea tolerante a fallos frente a documentos con datos faltantes o ilegibles:",
        estilo_cuerpo
    ))

    campos_ddjj = [
        [Paragraph("<b>Modelo</b>", estilo_cuerpo_negrita), Paragraph("<b>Campos Principales</b>", estilo_cuerpo_negrita), Paragraph("<b>Rol en el Negocio</b>", estilo_cuerpo_negrita)],
        [
            Paragraph("<b><code>DatosDDJJ</code></b>", estilo_cuerpo),
            Paragraph("<code>numero_ddjj</code>, <code>nombre</code>, <code>apellido</code>, <code>dni</code>, <code>telefono</code>, <code>domicilio_actual</code>, <code>email</code>, <code>discapacidad</code>, <code>fecha_inscripcion</code>", estilo_cuerpo),
            Paragraph("Todos opcionales (<code>Optional[str] = None</code>). Almacena los datos extraídos de la DDJJ para rellenar la pantalla del frontend.", estilo_cuerpo)
        ],
        [
            Paragraph("<b><code>DatosInformeSocial</code></b>", estilo_cuerpo),
            Paragraph("<code>profesional_actuante</code>, <code>caso_referencia</code>, <code>dj_n</code>, <code>domicilio</code>, <code>grupo_familiar_constituyente</code>, <code>situacion_habitacional</code>, <code>aspecto_economico</code>, <code>situacion_de_salud</code>, <code>nivel_de_estudios</code>, <code>relevamiento_vecinal</code>, <code>observaciones</code>", estilo_cuerpo),
            Paragraph("Información registrada por el asistente social. Los campos <code>dj_n</code>, <code>domicilio</code> y <code>situacion_de_salud</code> son claves de cruce.", estilo_cuerpo)
        ],
        [
            Paragraph("<b><code>Inconsistencia</code></b>", estilo_cuerpo),
            Paragraph("<code>campo</code>, <code>valor_ddjj</code>, <code>valor_informe</code>, <code>descripcion</code>, <code>severidad</code>", estilo_cuerpo),
            Paragraph("Describe individualmente cada alerta detectada, detallando qué decía cada documento y su severidad (ALTA, MEDIA, BAJA).", estilo_cuerpo)
        ],
        [
            Paragraph("<b><code>PeticionSemaforo</code></b>", estilo_cuerpo),
            Paragraph("<code>id_tramite</code> (str), <code>datos_ddjj</code> (DatosDDJJ), <code>datos_informe</code> (DatosInformeSocial)", estilo_cuerpo),
            Paragraph("Payload de entrada para <code>POST /evaluar-semaforo</code> enviado por el frontend.", estilo_cuerpo)
        ],
        [
            Paragraph("<b><code>EvaluacionResponse</code></b>", estilo_cuerpo),
            Paragraph("<code>id_tramite</code>, <code>semaforo</code>, <code>total_inconsistencias</code>, <code>detalles</code> (List[Inconsistencia]), <code>datos_ddjj</code>, <code>datos_informe</code>", estilo_cuerpo),
            Paragraph("Respuesta definitiva con el veredicto del semáforo (VERDE, AMARILLO, ROJO) y el desglose de alertas.", estilo_cuerpo)
        ],
    ]
    t_sch = Table(campos_ddjj, colWidths=[105, 239, 160])
    t_sch.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_sch)

    # =========================================================================
    # SECCIÓN 3: PROCESAMIENTO.PY
    # =========================================================================
    story.append(Spacer(1, 14))
    story.append(Paragraph("3. Módulo procesamiento.py - OCR y Motor de Auditoría", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "Implementa la lógica computacional del microservicio. Se estructura en tres subsistemas: "
        "<b>Pipeline OCR en memoria</b>, <b>Extracción Regex</b> y <b>Motor de Reglas Lógicas</b>.",
        estilo_cuerpo
    ))

    story.append(Paragraph("3.1 Pipeline de OCR en Memoria RAM a 200 DPI", estilo_h2))
    story.append(Paragraph(
        "A diferencia de soluciones que escriben archivos temporales en disco o usan subprocess lentos, "
        "el microservicio procesa los bytes del PDF directamente en la memoria RAM mediante PyMuPDF puro y Pillow:",
        estilo_cuerpo
    ))

    codigo_ocr = (
        "def extraer_texto_ocr_pdf(contenido_bytes: bytes) -> str:\n"
        "    doc = pymupdf.open(stream=contenido_bytes, filetype='pdf')\n"
        "    texto_completo = []\n"
        "    for pagina in doc:\n"
        "        pix = pagina.get_pixmap(dpi=200)  # Renderizado óptimo a 200 DPI\n"
        "        img_bytes = pix.tobytes('png')\n"
        "        imagen = Image.open(io.BytesIO(img_bytes))\n"
        "        texto_ocr = pytesseract.image_to_string(imagen, lang='spa')\n"
        "        texto_completo.append(texto_ocr)\n"
        "    doc.close()\n"
        "    return '\\n'.join(texto_completo)"
    )
    story.append(crear_caja_codigo(codigo_ocr))
    story.append(Spacer(1, 6))

    story.append(Paragraph("• <b>Resolución 200 DPI:</b> Calidad ideal para reconocimiento óptico de formularios y sellos oficiales.", estilo_bullet))
    story.append(Paragraph("• <b>Tesseract Automático:</b> Si Tesseract no está en el PATH, se auto-configura en <code>C:\\Program Files\\Tesseract-OCR\\tesseract.exe</code>.", estilo_bullet))
    story.append(Paragraph("• <b>Español Nativo:</b> Se aplica el modelo <code>lang='spa'</code> para capturar acentos, tildes y caracteres 'ñ'.", estilo_bullet))

    story.append(Spacer(1, 6))
    story.append(Paragraph("3.2 Extracción de Datos de DDJJ con Regex", estilo_h2))
    story.append(Paragraph(
        "La función <code>procesar_pdf_ddjj(contenido_bytes)</code> extrae los campos clave usando expresiones regulares tolerantes a fallos:",
        estilo_cuerpo
    ))
    story.append(Paragraph("• <b>Número de DDJJ:</b> Requiere indicador explícito (<code>N°</code>, <code>Nro</code>, <code>#</code>, <code>:</code>) para no confundirse con títulos como 'DECLARACIÓN JURADA DE INGRESOS'.", estilo_bullet))
    story.append(Paragraph("• <b>Nombre y Apellido:</b> Soporta campos separados ('Nombre:' / 'Apellido:') o combinados ('NOMBRE TITULAR: Carlos Morales'). En caso combinado, desglosa el último término como apellido.", estilo_bullet))
    story.append(Paragraph("• <b>Discapacidad:</b> Captura casilleros directos o examina la fila del 'Titular' en la tabla familiar (detectando 'No', 'Sí' o 'Ninguna').", estilo_bullet))

    story.append(Spacer(1, 6))
    story.append(Paragraph("3.3 Motor Lógico de Reglas y Semáforo", estilo_h2))
    story.append(Paragraph(
        "La función <code>comparar_expediente(ddjj, informe)</code> normaliza previamente los textos "
        "(eliminando tildes, signos tipográficos y mayúsculas) y aplica las 3 reglas de cotejo:",
        estilo_cuerpo
    ))

    reglas_data = [
        [Paragraph("<b>Regla / Severidad</b>", estilo_cuerpo_negrita), Paragraph("<b>Criterio de Evaluación</b>", estilo_cuerpo_negrita), Paragraph("<b>Efecto en el Semáforo</b>", estilo_cuerpo_negrita)],
        [
            Paragraph("<b>Regla 1</b><br/><font color='#991B1B'><b>ALTA</b></font>", estilo_cuerpo),
            Paragraph("<code>normalizar(numero_ddjj) != normalizar(dj_n)</code>.<br/>Los identificadores de expediente no coinciden.", estilo_cuerpo),
            Paragraph("Dispara semáforo <b>ROJO</b> inmediatamente.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Regla 2</b><br/><font color='#854D0E'><b>MEDIA</b></font>", estilo_cuerpo),
            Paragraph("<code>normalizar(domicilio_actual) != normalizar(domicilio)</code>.<br/>El domicilio declarado difiere del constatado.", estilo_cuerpo),
            Paragraph("Semáforo <b>AMARILLO</b> (si es única). Pasa a <b>ROJO</b> si se acumulan >= 2.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Regla 3</b><br/><font color='#854D0E'><b>MEDIA</b></font>", estilo_cuerpo),
            Paragraph("DDJJ declara 'no' o 'ninguna' discapacidad, pero el informe reporta palabras de salud (<i>discapacidad, motriz, cronica, invalidez</i>) <b>sin cláusula de negación</b> (ej. 'no se registran').", estilo_cuerpo),
            Paragraph("Semáforo <b>AMARILLO</b> (si es única). Pasa a <b>ROJO</b> si se acumulan >= 2.", estilo_cuerpo)
        ],
    ]
    t_reglas = Table(reglas_data, colWidths=[95, 274, 135])
    t_reglas.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_reglas)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Algoritmo de Determinación del Semáforo:</b>", estilo_cuerpo_negrita))
    story.append(Paragraph("• <b>ROJO:</b> Total de inconsistencias >= 2, o al menos 1 inconsistencia de severidad ALTA.", estilo_bullet))
    story.append(Paragraph("• <b>AMARILLO:</b> Exactamente 1 inconsistencia de severidad MEDIA.", estilo_bullet))
    story.append(Paragraph("• <b>VERDE:</b> 0 inconsistencias detectadas.", estilo_bullet))
    story.append(Spacer(1, 14))

    # =========================================================================
    # SECCIÓN 4: MAIN.PY
    # =========================================================================
    story.append(Paragraph("4. Módulo main.py - API REST con FastAPI", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "Expone la capa HTTP mediante FastAPI. Incluye configuración CORS total, "
        "validaciones multipart y JSON, y tratamiento exhaustivo de excepciones:",
        estilo_cuerpo
    ))

    story.append(Paragraph("4.1 Endpoints y Especificación de Contrato", estilo_h2))

    endpoints_data = [
        [Paragraph("<b>Método y Ruta</b>", estilo_cuerpo_negrita), Paragraph("<b>Entrada (Input)</b>", estilo_cuerpo_negrita), Paragraph("<b>Salida y Códigos HTTP</b>", estilo_cuerpo_negrita)],
        [
            Paragraph("<b>GET</b><br/><code>/</code>", estilo_cuerpo),
            Paragraph("Ninguna", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> JSON con estado 'online', versión y mensaje de salud del servicio.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>POST</b><br/><code>/autocompletar-ddjj</code>", estilo_cuerpo),
            Paragraph("<code>multipart/form-data</code><br/>Campo: <code>archivo</code> (o alias <code>file</code>). Documento PDF binario.", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> <code>DatosDDJJ</code> (JSON extraído).<br/><b>400 Bad Request:</b> No PDF o archivo vacío.<br/><b>500 Server Error:</b> Error de OCR.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>POST</b><br/><code>/evaluar-semaforo</code>", estilo_cuerpo),
            Paragraph("<code>application/json</code><br/>Cuerpo: <code>PeticionSemaforo</code> (id_tramite, datos_ddjj, datos_informe).", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> <code>EvaluacionResponse</code> (semáforo + lista de inconsistencias).<br/><b>400 Bad Request:</b> id_tramite vacío.<br/><b>500 Server Error:</b> Fallo de auditoría.", estilo_cuerpo)
        ],
    ]
    t_endp = Table(endpoints_data, colWidths=[115, 175, 214])
    t_endp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_endp)
    story.append(Spacer(1, 10))

    story.append(Paragraph("4.2 Política de Manejo de Excepciones", estilo_h2))
    story.append(Paragraph(
        "Todas las rutas están protegidas mediante bloques <code>try / except</code> granulares. "
        "Las validaciones de entrada lanzan <code>HTTPException(status_code=400, detail=...)</code> con descripciones claras. "
        "Cualquier fallo no anticipado se captura a nivel <code>HTTPException(status_code=500, detail=...)</code>, "
        "impidiendo que el proceso de Uvicorn se caiga o quede bloqueado.",
        estilo_cuerpo
    ))

    # =========================================================================
    # SECCIÓN 5: TEST_API.PY Y GUÍA DE EJECUCIÓN
    # =========================================================================
    story.append(Spacer(1, 10))
    story.append(Paragraph("5. Módulo test_api.py y Guía de Despliegue", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El archivo <code>test_api.py</code> realiza pruebas de integración completas sin depender de archivos PDF físicos del disco. "
        "Genera un PDF sintético en memoria mediante PyMuPDF (<code>crear_pdf_ddjj_en_memoria()</code>) y verifica:",
        estilo_cuerpo
    ))
    story.append(Paragraph("1. <b>Prueba de Salud:</b> Conexión exitosa a <code>GET /</code>.", estilo_bullet))
    story.append(Paragraph("2. <b>Prueba OCR (Fase 1):</b> Envío del PDF binario a <code>/autocompletar-ddjj</code> y extracción fiel de campos.", estilo_bullet))
    story.append(Paragraph("3. <b>Auditoría Coincidente (Caso VERDE):</b> Validación de 0 inconsistencias y color VERDE.", estilo_bullet))
    story.append(Paragraph("4. <b>Auditoría con Inconsistencias (Caso ROJO):</b> Inyección de discrepancias en número de DDJJ, domicilio y salud, validando semáforo ROJO y 3 inconsistencias detalladas.", estilo_bullet))

    story.append(Spacer(1, 6))
    story.append(Paragraph("Comandos de Inicio y Operación:", estilo_h2))
    story.append(crear_caja_codigo(
        "# 1. Activar entorno virtual (PowerShell):\n"
        ".\\venv\\Scripts\\Activate.ps1\n\n"
        "# 2. Iniciar servidor FastAPI con recarga en vivo:\n"
        "uvicorn main:app --reload --host 127.0.0.1 --port 8000\n\n"
        "# 3. Ejecutar pruebas automatizadas de integración:\n"
        "python test_api.py"
    ))
    story.append(Spacer(1, 8))

    story.append(crear_callout(
        "Documentación Interactiva Swagger / OpenAPI",
        "Con el servidor encendido, ingresa desde cualquier navegador a:<br/>"
        "• <b>Swagger UI:</b> <font color='#0284C7'>http://127.0.0.1:8000/docs</font><br/>"
        "• <b>ReDoc:</b> <font color='#0284C7'>http://127.0.0.1:8000/redoc</font>",
        color_borde=colors.HexColor("#166534"),
        color_fondo=colors.HexColor("#F0FDF4")
    ))

    # Construcción final del PDF
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Documento generado exitosamente en: {ruta_salida}")

if __name__ == "__main__":
    ruta = "Documentacion_API_IPVU.pdf"
    if len(sys.argv) > 1:
        ruta = sys.argv[1]
    generar_pdf(ruta)
