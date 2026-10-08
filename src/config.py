import os
import platform
from pathlib import Path

# ── 1. Rutas Base del Proyecto ──
# Path(__file__).resolve().parent apunta a 'src'
# .parent apunta a la raíz 'ipvu-detector'
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
HISTORIAL_PATH = DATA_DIR / "historial.json"
LOGO_PATH = ASSETS_DIR / "IPVUMODELO.png"

# Crear la carpeta data/ si aún no existe en el sistema
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ── 2. Configuración Poppler (Portabilidad) ──
# Si estamos en Windows, busca la variable de entorno o usa la ruta local por defecto
if platform.system() == "Windows":
    # ACTUALIZADO CON LA RUTA CORRECTA DE TU DISCO C
    POPPLER_PATH = os.getenv("POPPLER_PATH", r"C:\poppler\poppler-26.07.0\Library\bin")
else:
    POPPLER_PATH = None

# ── 3. Constantes de Estado del Semáforo ──
VERDE = "🟢 VERDE"
AMARILLO = "🟡 AMARILLO"
ROJO = "🔴 ROJO"
SIN_DATO = "⚪ SIN DATO"

# ── 4. Umbrales de Negocio y Auditoría ──
UMBRAL_DENSIDAD_TEXTO = 60          # Cantidad mínima de caracteres para considerar PDF nativo
UMBRAL_FUZZY_ALTO = 85              # % mínimo de similitud léxica para VERDE (nombres/domicilio)
UMBRAL_FUZZY_MEDIO = 65             # % mínimo de similitud léxica para AMARILLO
TOLERANCIA_INGRESOS_VERDE = 0.10    # Margen tolerable de variación patrimonial (10%)
TOLERANCIA_INGRESOS_AMARILLO = 0.25 # Margen moderado de variación patrimonial (25%)

# ── 5. Paleta de Colores Institucional (Hexadecimal) ──
COLOR_VERDE_BG = "#E8F5E9"
COLOR_VERDE_TXT = "#1B5E20"
COLOR_AMARILLO_BG = "#FFF8E1"
COLOR_AMARILLO_TXT = "#856404"
COLOR_ROJO_BG = "#FFEBEE"
COLOR_ROJO_TXT = "#B71C1C"
COLOR_INSTITUCIONAL = "#1B5E20"
COLOR_DORADO = "#C9A84C"