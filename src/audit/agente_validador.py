import re
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein
from src.config import (
    VERDE, AMARILLO, ROJO, SIN_DATO,
    UMBRAL_FUZZY_ALTO, UMBRAL_FUZZY_MEDIO,
    TOLERANCIA_INGRESOS_VERDE, TOLERANCIA_INGRESOS_AMARILLO
)

def normalizar_texto(texto) -> str:
    if texto is None:
        return ""
    return str(texto).strip().lower()

def auditar_expediente(ddjj: dict, informe: dict) -> tuple[list, str, str]:
    resultados = []
    alertas_nl = []

    # 1. DJ N°
    dj_ddjj = ddjj.get("dj_numero")
    dj_inf = informe.get("dj_numero")
    if not dj_ddjj or not dj_inf:
        res_dj = SIN_DATO
        det_dj = "No se pudo constatar el número en uno o ambos legajos."
    elif str(dj_ddjj).strip() == str(dj_inf).strip():
        res_dj = VERDE
        det_dj = "Coincidencia exacta de formulario."
    else:
        res_dj = ROJO
        det_dj = f"Discrepancia: DDJJ indica '{dj_ddjj}' e Informe indica '{dj_inf}'."
        alertas_nl.append("Los números de Declaración Jurada difieren.")

    resultados.append({
        "campo": "DJ N°",
        "ddjj": str(dj_ddjj or "—"),
        "informe": str(dj_inf or "—"),
        "resultado": res_dj,
        "detalle": det_dj
    })

    # 2. DNI Titular con tolerancia OCR
    dni_ddjj = re.sub(r"\D", "", str(ddjj.get("dni_titular") or ""))
    dni_inf = re.sub(r"\D", "", str(informe.get("dni_titular") or ""))

    if not dni_ddjj or not dni_inf:
        res_dni = AMARILLO if (dni_ddjj and not dni_inf) else SIN_DATO
        det_dni = "El informe no consigna casillero de DNI." if res_dni == AMARILLO else "Falta documento de identidad."
    elif dni_ddjj == dni_inf:
        res_dni = VERDE
        det_dni = "Coincidencia plena (100%). Identidad validada."
    else:
        dist = Levenshtein.distance(dni_ddjj, dni_inf)
        if dist == 1 and len(dni_ddjj) == len(dni_inf):
            res_dni = AMARILLO
            det_dni = f"Diferencia de 1 dígito ('{dni_ddjj}' vs '{dni_inf}'). Posible error de lectura OCR."
            alertas_nl.append(f"Verificar DNI manualmente: el sistema detectó una variación de 1 dígito ({dni_ddjj} vs {dni_inf}).")
        else:
            res_dni = ROJO
            det_dni = f"DNI no coincide: '{dni_ddjj}' vs '{dni_inf}'."
            alertas_nl.append(f"Inconsistencia crítica en DNI: DDJJ ({dni_ddjj}) vs Informe ({dni_inf}).")

    resultados.append({
        "campo": "DNI Titular",
        "ddjj": dni_ddjj or "—",
        "informe": dni_inf or "—",
        "resultado": res_dni,
        "detalle": det_dni
    })

    # 3. Nombre y Domicilio (Fuzzy Matching)
    campos_fuzzy = [
        ("Nombre Titular", "nombre_titular"),
        ("Domicilio", "domicilio")
    ]

    for etiqueta, clave in campos_fuzzy:
        val_ddjj = ddjj.get(clave)
        val_inf = informe.get(clave)

        if not val_ddjj or not val_inf:
            resultados.append({
                "campo": etiqueta,
                "ddjj": str(val_ddjj or "—"),
                "informe": str(val_inf or "—"),
                "resultado": SIN_DATO,
                "detalle": "Falta información para comparar."
            })
            continue

        similitud = fuzz.token_sort_ratio(normalizar_texto(val_ddjj), normalizar_texto(val_inf))

        if similitud >= UMBRAL_FUZZY_ALTO:
            res = VERDE
            det = f"Concordancia alta ({similitud:.1f}%)."
        elif similitud >= UMBRAL_FUZZY_MEDIO:
            res = AMARILLO
            det = f"Concordancia moderada ({similitud:.1f}%)."
            alertas_nl.append(f"Variación leve en '{etiqueta}' ({similitud:.1f}%).")
        else:
            res = ROJO
            det = f"Baja similitud ({similitud:.1f}%)."
            alertas_nl.append(f"Discrepancia léxica en '{etiqueta}' ({similitud:.1f}%).")

        resultados.append({
            "campo": etiqueta,
            "ddjj": str(val_ddjj),
            "informe": str(val_inf),
            "resultado": res,
            "detalle": det
        })

    # 4. Cantidad de Integrantes
    integ_ddjj = ddjj.get("cantidad_integrantes", 0)
    integ_inf = informe.get("cantidad_integrantes", 0)

    if integ_ddjj == integ_inf:
        res_integ = VERDE
        det_integ = f"Grupo familiar coincidente ({integ_ddjj} integrantes)."
    else:
        res_integ = ROJO
        det_integ = f"Discrepancia familiar: {integ_ddjj} en DDJJ vs {integ_inf} en Informe."
        alertas_nl.append(f"Variación en grupo familiar: {integ_ddjj} declarados vs {integ_inf} constatados.")

    resultados.append({
        "campo": "Cantidad de Integrantes",
        "ddjj": str(integ_ddjj),
        "informe": str(integ_inf),
        "resultado": res_integ,
        "detalle": det_integ
    })

    # 5. Ingresos Totales
    try:
        ing_ddjj = float(ddjj.get("ingresos_total") or 0.0)
        ing_inf = float(informe.get("ingresos_total") or 0.0)

        if ing_ddjj == 0 and ing_inf == 0:
            pct_dif = 0.0
        elif ing_ddjj == 0:
            pct_dif = 1.0
        else:
            pct_dif = abs(ing_ddjj - ing_inf) / ing_ddjj

        if pct_dif <= TOLERANCIA_INGRESOS_VERDE:
            res_ing = VERDE
            det_ing = f"Diferencia del {pct_dif * 100:.1f}% (dentro de tolerancia)."
        elif pct_dif <= TOLERANCIA_INGRESOS_AMARILLO:
            res_ing = AMARILLO
            det_ing = f"Diferencia del {pct_dif * 100:.1f}%. Desvío moderado."
            alertas_nl.append(f"Ingresos familiares con desvío ({pct_dif * 100:.1f}%).")
        else:
            res_ing = ROJO
            det_ing = f"Diferencia del {pct_dif * 100:.1f}%. Inconsistencia patrimonial."
            alertas_nl.append(f"Inconsistencia de ingresos: difieren un {pct_dif * 100:.1f}%.")

        str_ddjj_ing = f"${ing_ddjj:,.0f}"
        str_inf_ing = f"${ing_inf:,.0f}"
    except Exception:
        res_ing = AMARILLO
        det_ing = "Formato numérico no legible."
        str_ddjj_ing = str(ddjj.get("ingresos_total") or "—")
        str_inf_ing = str(informe.get("ingresos_total") or "—")

    resultados.append({
        "campo": "Ingresos Totales",
        "ddjj": str_ddjj_ing,
        "informe": str_inf_ing,
        "resultado": res_ing,
        "detalle": det_ing
    })

    # 6. Discapacidad / Salud
    disc_ddjj = str(ddjj.get("discapacidad") or "").strip().upper()
    disc_inf = str(informe.get("discapacidad") or "").strip().lower()

    ddjj_no = disc_ddjj in ("NO", "SD", "N", "SIN DISCAPACIDAD")
    inf_no = "sin" in disc_inf or "no" in disc_inf or "ningun" in disc_inf

    if ddjj_no and inf_no:
        res_disc = VERDE
        det_disc = "Ambos documentos consignan ausencia de discapacidad."
    elif not ddjj_no and not inf_no:
        res_disc = AMARILLO
        det_disc = f"Situación especial informada: '{informe.get('discapacidad')}'. Requiere CUD."
        alertas_nl.append("Se registra situación de salud/discapacidad especial; constatar CUD.")
    else:
        res_disc = ROJO
        det_disc = f"Contradicción: DDJJ declara '{ddjj.get('discapacidad')}' e Informe consigna '{informe.get('discapacidad')}'."
        alertas_nl.append("Discrepancia en situación de salud/discapacidad.")

    resultados.append({
        "campo": "Discapacidad",
        "ddjj": ddjj.get("discapacidad") or "—",
        "informe": informe.get("discapacidad") or "—",
        "resultado": res_disc,
        "detalle": det_disc
    })

    jerarquia = {ROJO: 3, AMARILLO: 2, VERDE: 1, SIN_DATO: 0}
    veredicto_global = max(resultados, key=lambda r: jerarquia.get(r["resultado"], 0))["resultado"]

    if veredicto_global == VERDE:
        diagnostico_nl = "Expediente plenamente consistente: no se detectaron irregularidades documentales."
    elif veredicto_global == AMARILLO and not alertas_nl:
        diagnostico_nl = "Expediente con observaciones formales leves sujetas a constatación administrativa."
    else:
        diagnostico_nl = " ".join(alertas_nl)

    return resultados, veredicto_global, diagnostico_nl