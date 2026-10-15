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
    Canvas dinámico que calcula el total real de páginas y renderiza
    encabezados y pies de página corporativos a partir de la página 2.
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
            return  # Portada ejecutiva sin encabezado ni pie de página

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#0F294A"))
        
        # Encabezado institucional
        self.drawString(54, 752, "INSTITUTO PROVINCIAL DE VIVIENDA Y URBANISMO (IPVU)")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#475569"))
        self.drawRightString(558, 752, "Microservicio de Auditoría e Inconsistencias (v2.0.0)")
        
        # Línea divisoria superior
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.75)
        self.line(54, 744, 558, 744)

        # Línea divisoria inferior
        self.line(54, 46, 558, 46)
        
        # Pie de página técnico
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(54, 34, "Manual de Arquitectura y Especificación de Endpoints - FastAPI")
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

    # Paleta de colores institucional
    c_primary = colors.HexColor("#0F294A")      # Azul marino IPVU
    c_secondary = colors.HexColor("#1E5F8A")    # Azul intermedio
    c_accent = colors.HexColor("#0284C7")       # Celeste corporativo
    c_dark = colors.HexColor("#1E293B")         # Texto principal
    c_code_bg = colors.HexColor("#F8FAFC")      # Fondo bloques de código
    c_code_border = colors.HexColor("#E2E8F0")  # Borde código

    # Estilos tipográficos
    estilo_titulo_portada = ParagraphStyle(
        "TituloPortada",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=28,
        textColor=c_primary,
        spaceAfter=8
    )

    estilo_subtitulo_portada = ParagraphStyle(
        "SubtituloPortada",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11.5,
        leading=16,
        textColor=c_secondary,
        spaceAfter=18
    )

    estilo_meta_portada = ParagraphStyle(
        "MetaPortada",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=12,
        textColor=c_accent
    )

    estilo_h1 = ParagraphStyle(
        "Encabezado1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=17,
        textColor=c_primary,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    estilo_h2 = ParagraphStyle(
        "Encabezado2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=c_secondary,
        spaceBefore=9,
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
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True
    )

    estilo_cuerpo = ParagraphStyle(
        "Cuerpo",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.5,
        textColor=c_dark,
        spaceAfter=4.5
    )

    estilo_cuerpo_negrita = ParagraphStyle(
        "CuerpoNegrita",
        parent=estilo_cuerpo,
        fontName="Helvetica-Bold"
    )

    estilo_bullet = ParagraphStyle(
        "Bullet",
        parent=estilo_cuerpo,
        leftIndent=12,
        bulletIndent=4,
        spaceAfter=2.5
    )

    estilo_codigo = ParagraphStyle(
        "BloqueCodigo",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#0F172A")
    )

    estilo_th = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.white
    )

    def crear_caja_codigo(texto_codigo):
        lineas = [Paragraph(l.replace(" ", "&nbsp;").replace("<", "&lt;").replace(">", "&gt;"), estilo_codigo) for l in texto_codigo.strip().split("\n")]
        t = Table([[lineas]], colWidths=[504])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_code_bg),
            ('BOX', (0, 0), (-1, -1), 0.75, c_code_border),
            ('TOPPADDING', (0, 0), (-1, -1), 4.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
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
            ('TOPPADDING', (0, 0), (-1, -1), 4.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # 1. PORTADA INSTITUCIONAL
    # =========================================================================
    story.append(Spacer(1, 25))
    tag_portada = Table([
        [Paragraph("SISTEMA DE FISCALIZACIÓN Y COTEJO DE EXPEDIENTES HABITACIONALES", estilo_meta_portada)]
    ], colWidths=[504])
    tag_portada.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#EFF6FF")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#BFDBFE")),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(tag_portada)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Microservicio de Auditoría e Inconsistencias Sociohabitacionales", estilo_titulo_portada))
    story.append(Paragraph("Manual Técnico de Arquitectura, Pipeline OCR y Motor de Auditoría Lógica en Dos Fases", estilo_subtitulo_portada))

    story.append(HRFlowable(width="100%", thickness=2, color=c_primary, spaceBefore=0, spaceAfter=14))

    info_portada = [
        [Paragraph("<b>Organismo:</b>", estilo_cuerpo), Paragraph("Instituto Provincial de Vivienda y Urbanismo (IPVU)", estilo_cuerpo)],
        [Paragraph("<b>Versión del Software:</b>", estilo_cuerpo), Paragraph("2.0.0 (FastAPI / Producción)", estilo_cuerpo)],
        [Paragraph("<b>Tecnologías Núcleo:</b>", estilo_cuerpo), Paragraph("FastAPI, Pydantic v2, PDFPlumber, EasyOCR, PyMuPDF, pytesseract, Poppler", estilo_cuerpo)],
        [Paragraph("<b>Tipo de Servicio:</b>", estilo_cuerpo), Paragraph("API RESTful desacoplada (Lectura Óptica en RAM + Reglas de Negocio)", estilo_cuerpo)],
        [Paragraph("<b>Autoría Técnica:</b>", estilo_cuerpo), Paragraph("Equipo de Desarrollo Backend e Integración de Sistemas", estilo_cuerpo)],
        [Paragraph("<b>Fecha de Emisión:</b>", estilo_cuerpo), Paragraph("Octubre 2026", estilo_cuerpo)],
        [Paragraph("<b>Repositorio Oficial:</b>", estilo_cuerpo), Paragraph("<code>https://github.com/Danielafz/Microservicio-FastApi.git</code>", estilo_cuerpo)],
    ]
    t_portada = Table(info_portada, colWidths=[130, 374])
    t_portada.setStyle(TableStyle([
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, colors.HexColor("#F1F5F9")),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_portada)

    story.append(Spacer(1, 20))
    story.append(crear_callout(
        "Propósito y Alcance del Manual",
        "Este documento constituye la memoria técnica y guía de integración del microservicio IPVU v2.0.0. "
        "Describe detalladamente el funcionamiento del pipeline óptico en memoria, la arquitectura asistida en dos etapas, "
        "los contratos declarativos de datos (Pydantic v2), la matriz de decisión del semáforo y las directivas de despliegue en entornos de producción."
    ))

    story.append(PageBreak())

    # =========================================================================
    # 2. RESUMEN EJECUTIVO Y ARQUITECTURA
    # =========================================================================
    story.append(Paragraph("2. Resumen Ejecutivo y Arquitectura en Dos Fases", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El microservicio moderniza integralmente la fiscalización de expedientes habitacionales dentro del IPVU. "
        "Tradicionalmente, la transcripción manual de declaraciones juradas físicas acumulaba demoras y errores humanos en números de documento, "
        "direcciones y patologías de salud. El sistema resuelve esta problemática mediante una <b>arquitectura asistida en dos fases desacopladas</b>:",
        estilo_cuerpo
    ))

    fases_arq = [
        [
            Paragraph("<b>Fase 1: Autocompletado de DDJJ (OCR Híbrido)</b>", estilo_cuerpo_negrita),
            Paragraph("El operador sube el archivo de la DDJJ física en formato PDF o imagen (PNG, JPG, JPEG). "
                      "La API recibe el flujo binario en memoria RAM (sin persistir en disco), ejecuta el pipeline óptico adecuado "
                      "(PDFPlumber / PyMuPDF para PDFs y EasyOCR / Pillow para escaneos o fotografías directas) y mapea los datos al esquema <code>DatosDDJJ</code>. "
                      "El frontend recibe este JSON y precarga automáticamente el formulario en pantalla.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Fase 2: Auditoría y Cálculo del Semáforo</b>", estilo_cuerpo_negrita),
            Paragraph("La trabajadora social completa digitalmente el Informe Sociohabitacional luego de la inspección territorial presencial y presiona 'Guardar'. "
                      "El frontend envía ambos objetos (DDJJ + Informe) en un payload <code>PeticionSemaforo</code>. "
                      "El motor de reglas ejecuta el cotejo lógico y emite un veredicto definitivo: <b>VERDE</b>, <b>AMARILLO</b> o <b>ROJO</b>.", estilo_cuerpo)
        ]
    ]
    t_fases = Table(fases_arq, colWidths=[150, 354])
    t_fases.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#FFFFFF")),
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_fases)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Estructura de Módulos del Proyecto:", estilo_h2))
    archivos_tabla = [
        [Paragraph("Archivo / Módulo", estilo_th), Paragraph("Rol Técnico en la Arquitectura", estilo_th), Paragraph("Dependencias Clave", estilo_th)],
        [Paragraph("<code>main.py</code>", estilo_cuerpo), Paragraph("Instancia FastAPI, middleware CORS, enrutamiento HTTP y control de excepciones", estilo_cuerpo), Paragraph("fastapi, starlette, uvicorn", estilo_cuerpo)],
        [Paragraph("<code>procesamiento.py</code>", estilo_cuerpo), Paragraph("Puente con motores ópticos legacy y ejecución de las reglas lógicas del semáforo", estilo_cuerpo), Paragraph("src/extraction, src/audit", estilo_cuerpo)],
        [Paragraph("<code>schemas.py</code>", estilo_cuerpo), Paragraph("Modelos tipados Pydantic v2: DatosDDJJ, DatosInformeSocial, Inconsistencia, etc.", estilo_cuerpo), Paragraph("pydantic (BaseModel, Field)", estilo_cuerpo)],
        [Paragraph("<code>src/config.py</code>", estilo_cuerpo), Paragraph("Constantes de negocio, umbrales de coincidencia fuzzy y ruta binaria de Poppler", estilo_cuerpo), Paragraph("pathlib, os, platform", estilo_cuerpo)],
        [Paragraph("<code>src/extraction/</code>", estilo_cuerpo), Paragraph("Extractor óptico híbrido: lectura vectorial de tablas y OCR neural (EasyOCR)", estilo_cuerpo), Paragraph("pdfplumber, easyocr, pdf2image", estilo_cuerpo)],
        [Paragraph("<code>src/audit/</code>", estilo_cuerpo), Paragraph("Agente de validación, distancias Levenshtein y tolerancia de ingresos", estilo_cuerpo), Paragraph("rapidfuzz, re", estilo_cuerpo)],
        [Paragraph("<code>test_api.py</code>", estilo_cuerpo), Paragraph("Suite de integración end-to-end con generación de PDFs en memoria RAM", estilo_cuerpo), Paragraph("requests, reportlab / pymupdf", estilo_cuerpo)],
    ]
    t_arch = Table(archivos_tabla, colWidths=[105, 244, 155])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t_arch)

    # =========================================================================
    # 3. ESPECIFICACIÓN TÉCNICA DE ENDPOINTS
    # =========================================================================
    story.append(Spacer(1, 8))
    story.append(Paragraph("3. Especificación Técnica de Endpoints", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    endpoints_data = [
        [Paragraph("Endpoint", estilo_th), Paragraph("Protocolo e Input", estilo_th), Paragraph("Output y Códigos de Estado HTTP", estilo_th)],
        [
            Paragraph("<b>GET</b><br/><code>/</code>", estilo_cuerpo),
            Paragraph("Sin parámetros.<br/>Content-Type: N/A", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> JSON con status 'online', versión '2.0.0' y disponibilidad del servicio.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>POST</b><br/><code>/autocompletar-ddjj</code>", estilo_cuerpo),
            Paragraph("<b>multipart/form-data</b><br/>Campo: <code>archivo</code> (o alias <code>file</code>).<br/>Admite archivos: <code>.pdf</code>, <code>.png</code>, <code>.jpg</code>, <code>.jpeg</code>.", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> Modelo <code>DatosDDJJ</code> (JSON extraído y validado).<br/><b>400 Bad Request:</b> Formato no admitido o archivo vacío (0 bytes).<br/><b>500 Internal Error:</b> Fallo de rasterización u OCR.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>POST</b><br/><code>/evaluar-semaforo</code>", estilo_cuerpo),
            Paragraph("<b>application/json</b><br/>Cuerpo: <code>PeticionSemaforo</code><br/>- <code>id_tramite</code> (str)<br/>- <code>datos_ddjj</code> (objeto)<br/>- <code>datos_informe</code> (objeto)", estilo_cuerpo),
            Paragraph("<b>200 OK:</b> Modelo <code>EvaluacionResponse</code> (Semáforo + lista detallada de inconsistencias).<br/><b>400 Bad Request:</b> <code>id_tramite</code> ausente o vacío.<br/><b>500 Internal Error:</b> Error en el motor de reglas.", estilo_cuerpo)
        ],
    ]
    t_end = Table(endpoints_data, colWidths=[110, 160, 234])
    t_end.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_end)

    story.append(Spacer(1, 6))
    story.append(Paragraph("Estructura de Modelos Pydantic v2 (<code>schemas.py</code>):", estilo_h2))
    story.append(Paragraph("• <b><code>DatosDDJJ</code>:</b> Campos opcionales <code>numero_ddjj</code>, <code>nombre</code>, <code>apellido</code>, <code>dni_titular</code>, <code>telefono</code>, <code>domicilio_actual</code>, <code>email</code>, <code>discapacidad</code>, <code>fecha_inscripcion</code>. La tolerancia a nulos previene caídas del servicio ante documentos deteriorados.", estilo_bullet))
    story.append(Paragraph("• <b><code>DatosInformeSocial</code>:</b> Campos <code>profesional_actuante</code>, <code>caso_referencia</code>, <code>dj_n</code>, <code>domicilio</code>, <code>grupo_familiar_constituyente</code>, <code>situacion_habitacional</code>, <code>aspecto_economico</code>, <code>situacion_de_salud</code>, <code>nivel_de_estudios</code>, <code>relevamiento_vecinal</code>, <code>observaciones</code>.", estilo_bullet))
    story.append(Paragraph("• <b><code>Inconsistencia</code>:</b> Atributos <code>campo</code>, <code>valor_ddjj</code>, <code>valor_informe</code>, <code>descripcion</code> y <code>severidad</code> ('ALTA' o 'MEDIA').", estilo_bullet))

    story.append(PageBreak())

    # =========================================================================
    # 4. MATRIZ DE AUDITORÍA Y LÓGICA DEL SEMÁFORO
    # =========================================================================
    story.append(Paragraph("4. Matriz de Auditoría y Lógica del Semáforo", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El motor de reglas en <code>procesamiento.py</code> normaliza previamente las cadenas (convirtiendo a minúsculas, "
        "eliminando diacríticos, signos de puntuación y espacios redundantes). Luego ejecuta el cotejo paramétrico:",
        estilo_cuerpo
    ))

    reglas_data = [
        [Paragraph("Regla / Nivel", estilo_th), Paragraph("Condición Lógica Evaluada", estilo_th), Paragraph("Impacto en Semáforo", estilo_th)],
        [
            Paragraph("<b>Regla 1</b><br/><font color='#B91C1C'><b>ALTA</b></font>", estilo_cuerpo),
            Paragraph("<code>limpiar(numero_ddjj) != limpiar(dj_n)</code>.<br/>Los identificadores de Declaración Jurada difieren entre el documento físico y el informe territorial.", estilo_cuerpo),
            Paragraph("Enciende semáforo <b>ROJO</b> inmediatamente. Discrepancia documental crítica.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Regla 2</b><br/><font color='#A16207'><b>MEDIA</b></font>", estilo_cuerpo),
            Paragraph("<code>limpiar(domicilio_actual) != limpiar(domicilio)</code>.<br/>La dirección jurada no coincide con la constatada in situ por la trabajadora social.", estilo_cuerpo),
            Paragraph("Semáforo <b>AMARILLO</b> si es la única alerta. Si concurre con otra, escala a <b>ROJO</b>.", estilo_cuerpo)
        ],
        [
            Paragraph("<b>Regla 3</b><br/><font color='#A16207'><b>MEDIA</b></font>", estilo_cuerpo),
            Paragraph("DDJJ declara 'no' o 'ninguna' discapacidad, pero el informe consigna patologías (<i>discapacidad, motriz, invalidez, cronica</i>) <b>sin cláusulas de negación</b>.", estilo_cuerpo),
            Paragraph("Semáforo <b>AMARILLO</b> si es la única alerta. Si concurre con otra, escala a <b>ROJO</b>.", estilo_cuerpo)
        ],
    ]
    t_reg = Table(reglas_data, colWidths=[95, 274, 135])
    t_reg.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_reg)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Algoritmo de Decisión Final:", estilo_h2))
    story.append(Paragraph("• 🟢 <b>VERDE (Aprobado):</b> 0 inconsistencias detectadas. El legajo posee concordancia absoluta.", estilo_bullet))
    story.append(Paragraph("• 🟡 <b>AMARILLO (Observado):</b> Exactamente 1 inconsistencia de severidad MEDIA. Requiere validación administrativa menor.", estilo_bullet))
    story.append(Paragraph("• 🔴 <b>ROJO (Alerta Crítica):</b> 1 o más inconsistencias ALTAS, o 2 o más inconsistencias totales. Suspende la adjudicación automática.", estilo_bullet))

    story.append(Spacer(1, 8))
    # =========================================================================
    # 5. ENTORNO Y DEPENDENCIAS DE PRODUCCIÓN
    # =========================================================================
    story.append(Paragraph("5. Entorno y Dependencias de Producción", estilo_h1))
    story.append(HRFlowable(width="100%", thickness=1, color=c_secondary, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El microservicio opera bajo **Python 3.10 o superior** (compatible con 3.11, 3.12 y 3.14). "
        "A continuación se detallan los paquetes consolidados en <code>requirements.txt</code>:",
        estilo_cuerpo
    ))

    deps_data = [
        [Paragraph("Paquete / Librería", estilo_th), Paragraph("Versión Mínima", estilo_th), Paragraph("Propósito Funcional en el Microservicio", estilo_th)],
        [Paragraph("<code>fastapi</code>", estilo_cuerpo), Paragraph(">= 0.110.0", estilo_cuerpo), Paragraph("Framework web asíncrono para creación de endpoints REST", estilo_cuerpo)],
        [Paragraph("<code>uvicorn[standard]</code>", estilo_cuerpo), Paragraph(">= 0.28.0", estilo_cuerpo), Paragraph("Servidor ASGI de producción con soporte de eventos y reload", estilo_cuerpo)],
        [Paragraph("<code>pydantic</code>", estilo_cuerpo), Paragraph(">= 2.0.0", estilo_cuerpo), Paragraph("Validación tipada de datos y serialización JSON de alto rendimiento", estilo_cuerpo)],
        [Paragraph("<code>python-multipart</code>", estilo_cuerpo), Paragraph(">= 0.0.9", estilo_cuerpo), Paragraph("Parser de formularios multipart/form-data para recepción de PDFs", estilo_cuerpo)],
        [Paragraph("<code>pdfplumber</code>", estilo_cuerpo), Paragraph(">= 0.10.0", estilo_cuerpo), Paragraph("Extracción digital de texto embebido y grillas tabulares en PDFs", estilo_cuerpo)],
        [Paragraph("<code>easyocr</code>", estilo_cuerpo), Paragraph(">= 1.7.0", estilo_cuerpo), Paragraph("Motor OCR basado en PyTorch y deep learning para documentos escaneados", estilo_cuerpo)],
        [Paragraph("<code>pdf2image</code>", estilo_cuerpo), Paragraph(">= 1.17.0", estilo_cuerpo), Paragraph("Rasterizado de páginas de PDF a imágenes PIL en memoria RAM", estilo_cuerpo)],
        [Paragraph("<code>Pillow</code>", estilo_cuerpo), Paragraph(">= 10.0.0", estilo_cuerpo), Paragraph("Manipulación y conversión de flujos de imágenes en memoria", estilo_cuerpo)],
        [Paragraph("<code>numpy</code>", estilo_cuerpo), Paragraph(">= 1.24.0", estilo_cuerpo), Paragraph("Estructuras matriciales para procesamiento numérico de imágenes en OCR", estilo_cuerpo)],
        [Paragraph("<code>pymupdf</code>", estilo_cuerpo), Paragraph(">= 1.24.0", estilo_cuerpo), Paragraph("Motor de renderizado ultrarrápido a 200 DPI y soporte de lectura de bytes", estilo_cuerpo)],
        [Paragraph("<code>pytesseract</code>", estilo_cuerpo), Paragraph(">= 0.3.10", estilo_cuerpo), Paragraph("Wrapper de Tesseract OCR con soporte nativo de español (spa)", estilo_cuerpo)],
        [Paragraph("<code>requests</code>", estilo_cuerpo), Paragraph(">= 2.31.0", estilo_cuerpo), Paragraph("Cliente HTTP síncrono para suite de pruebas de integración", estilo_cuerpo)],
        [Paragraph("<code>reportlab</code>", estilo_cuerpo), Paragraph(">= 4.0.0", estilo_cuerpo), Paragraph("Motor gráfico y tipográfico para compilación de documentación PDF", estilo_cuerpo)],
        [Paragraph("<code>python-dotenv</code>", estilo_cuerpo), Paragraph(">= 1.0.0", estilo_cuerpo), Paragraph("Carga de variables de entorno (.env) para configuración desacoplada", estilo_cuerpo)],
    ]
    t_deps = Table(deps_data, colWidths=[115, 80, 309])
    t_deps.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t_deps)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Requisito Externo de Poppler:", estilo_h2))
    story.append(Paragraph(
        "Para que la conversión de PDF a imágenes (<code>pdf2image</code>) funcione correctamente, el sistema requiere los binarios de <b>Poppler</b>. "
        "En entornos Windows, <code>src/config.py</code> busca la variable <code>POPPLER_PATH</code> (por defecto <code>C:\\poppler\\Library\\bin</code>). "
        "En distribuciones Linux (Ubuntu/Debian) se instala vía <code>sudo apt-get install poppler-utils</code>.",
        estilo_cuerpo
    ))

    story.append(Spacer(1, 6))
    story.append(Paragraph("Puesta en Marcha y Verificación:", estilo_h2))
    story.append(crear_caja_codigo(
        "# 1. Instalar dependencias consolidadas:\n"
        "pip install -r requirements.txt\n\n"
        "# 2. Iniciar el servidor Uvicorn en modo desarrollo:\n"
        "uvicorn main:app --reload --host 127.0.0.1 --port 8000\n\n"
        "# 3. Ejecutar pruebas automatizadas end-to-end:\n"
        "python test_api.py"
    ))
    story.append(Spacer(1, 6))

    story.append(crear_callout(
        "Documentación Interactiva Swagger UI y ReDoc",
        "Con el servidor en ejecución, los desarrolladores frontend pueden inspeccionar esquemas JSON y ejecutar llamadas de prueba ingresando a: "
        "<b>http://127.0.0.1:8000/docs</b> (Swagger UI) o a <b>http://127.0.0.1:8000/redoc</b> (ReDoc).",
        color_borde=colors.HexColor("#15803D"),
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
