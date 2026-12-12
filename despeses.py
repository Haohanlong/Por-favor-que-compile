"""
despeses.py — La lógica de la previsión de gastos (sin interfaz).

Aquí no hay nada de Streamlit: solo funciones de Python que reciben datos
y devuelven resultados. Así se pueden probar por separado y la app (app.py)
solo se encarga de mostrar las cosas.

Los meses se representan como texto "AAAA-MM", por ejemplo "2027-01".
"""

from datetime import date, timedelta
import calendar

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

CATEGORIAS = {
    "transport": "Transport",
    "medicaments": "Medicaments",
    "terapies": "Teràpies",
    "material": "Material i ortopèdia",
    "adaptacions": "Adaptacions (casa i cotxe)",
    "cures": "Cures",
    "altres": "Altres",
}

# Cada cuántos meses se repite un gasto fijo. "semanal" se trata aparte.
FRECUENCIAS = {
    "semanal": None,
    "mensual": 1,
    "trimestral": 3,
    "semestral": 6,
    "anual": 12,
}

NOMBRES_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
               "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Meses que se usan para calcular la media de imprevistos
MESES_PARA_MEDIA = 3


# ---------------------------------------------------------------------------
# Ayudas para trabajar con meses
# ---------------------------------------------------------------------------

def mes_de(fecha):
    """date(2027, 1, 14) -> "2027-01" """
    return f"{fecha.year}-{fecha.month:02d}"


def sumar_meses(mes, n):
    """sumar_meses("2026-12", 1) -> "2027-01" """
    anio, m = map(int, mes.split("-"))
    total = anio * 12 + (m - 1) + n
    return f"{total // 12}-{total % 12 + 1:02d}"


def diferencia_meses(desde, hasta):
    """Cuántos meses hay de 'desde' a 'hasta'. ("2026-12", "2027-03") -> 3"""
    a1, m1 = map(int, desde.split("-"))
    a2, m2 = map(int, hasta.split("-"))
    return (a2 - a1) * 12 + (m2 - m1)


def primer_dia(mes):
    anio, m = map(int, mes.split("-"))
    return date(anio, m, 1)


def ultimo_dia(mes):
    anio, m = map(int, mes.split("-"))
    return date(anio, m, calendar.monthrange(anio, m)[1])


def nombre_mes(mes):
    """"2027-01" -> "enero 2027" """
    anio, m = map(int, mes.split("-"))
    return f"{NOMBRES_MES[m - 1]} {anio}"


def nombre_mes_corto(mes):
    """"2027-01" -> "ene 27" """
    anio, m = map(int, mes.split("-"))
    return f"{NOMBRES_MES[m - 1][:3]} {str(anio)[2:]}"


# ---------------------------------------------------------------------------
# Gastos fijos: cuántas veces cae un gasto en un mes
# ---------------------------------------------------------------------------

def ocurrencias(fijo, mes):
    """
    Cuántas veces se paga un gasto fijo dentro de un mes.

    - Semanal: se cuenta cuántas veces cae, de 7 en 7 días, desde su primera
      fecha (un mes puede tener 4 o 5).
    - Resto: cae 1 vez si han pasado 0, 1×paso, 2×paso... meses desde el primero.
    """
    inicio = fijo["inicio"]
    paso = FRECUENCIAS[fijo["frecuencia"]]

    if paso is None:  # semanal
        desde, hasta = primer_dia(mes), ultimo_dia(mes)
        if inicio > hasta:
            return 0
        dia = inicio
        if dia < desde:
            # saltamos de golpe a la primera semana dentro del mes
            semanas = -(-(desde - dia).days // 7)  # división redondeando hacia arriba
            dia = dia + timedelta(days=7 * semanas)
        veces = 0
        while dia <= hasta:
            veces += 1
            dia += timedelta(days=7)
        return veces

    meses = diferencia_meses(mes_de(inicio), mes)
    return 1 if meses >= 0 and meses % paso == 0 else 0


# ---------------------------------------------------------------------------
# Imprevistos: media de los últimos meses
# ---------------------------------------------------------------------------

def media_imprevistos(imprevistos, mes_actual):
    """
    Media mensual de imprevistos por categoría, usando los últimos
    MESES_PARA_MEDIA meses completos (sin contar el mes actual).
    Los gastos marcados como excepcionales NO cuentan: son sustos puntuales
    (una ambulancia, una avería grande) que inflarían la previsión.
    Devuelve un diccionario {categoría: media}.
    """
    meses = [sumar_meses(mes_actual, -i) for i in range(1, MESES_PARA_MEDIA + 1)]
    totales = {}
    for g in imprevistos:
        if mes_de(g["fecha"]) in meses and not g.get("excepcional"):
            totales[g["categoria"]] = totales.get(g["categoria"], 0) + g["importe"]
    return {cat: total / MESES_PARA_MEDIA for cat, total in totales.items()}


# ---------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------

def ayuda_activa(ayuda, mes):
    """Una ayuda cuenta en un mes si su periodo se cruza con ese mes."""
    if ayuda["desde"] > ultimo_dia(mes):
        return False
    if ayuda["hasta"] is not None and ayuda["hasta"] < primer_dia(mes):
        return False
    return True


# ---------------------------------------------------------------------------
# El cálculo principal: un mes
# ---------------------------------------------------------------------------

def calcular_mes(mes, datos, mes_actual):
    """
    Calcula todo lo de un mes y lo devuelve en un diccionario:
      lineas   -> lista de gastos del mes (tipo, concepto, categoría, importe)
      por_cat  -> total por categoría
      total    -> suma de todo
      ayudas   -> lista de (nombre de la ayuda, cuánto cubre)
      cubierto -> suma de lo que cubren las ayudas
      familia  -> lo que paga la familia (total - cubierto)

    previsión = fijos del mes + grandes previstos del mes
                + imprevistos (reales si el mes ya ha llegado, media si es futuro)
                - lo que cubren las ayudas
    """
    lineas = []

    # 1. Gastos fijos
    for f in datos["fijos"]:
        veces = ocurrencias(f, mes)
        if veces:
            concepto = f["nombre"] + (f" (×{veces})" if veces > 1 else "")
            lineas.append(("Fijo", concepto, f["categoria"], veces * f["importe"]))

    # 2. Gastos grandes previstos para este mes
    for g in datos["grandes"]:
        if g["mes"] == mes:
            lineas.append(("Grande previsto", g["nombre"], g["categoria"], g["importe"]))

    # 3. Imprevistos: reales si el mes ya ha llegado, estimados si es futuro
    if mes <= mes_actual:
        for g in datos["imprevistos"]:
            if mes_de(g["fecha"]) == mes:
                tipo = "Imprevisto (excepcional)" if g.get("excepcional") else "Imprevisto"
                lineas.append((tipo, g["descripcion"], g["categoria"], g["importe"]))
    else:
        for cat, media in media_imprevistos(datos["imprevistos"], mes_actual).items():
            lineas.append(("Imprevistos (media)", "Estimación según los últimos meses", cat, media))

    # Total por categoría
    por_cat = {}
    for _, _, cat, importe in lineas:
        por_cat[cat] = por_cat.get(cat, 0) + importe
    total = sum(por_cat.values())

    # 4. Ayudas. Lo que ya cubre una ayuda no lo vuelve a cubrir otra.
    restante = dict(por_cat)
    ayudas = []
    for a in datos["ayudas"]:
        if not ayuda_activa(a, mes):
            continue
        base = sum(restante.get(c, 0) for c in a["categorias"])
        if base <= 0:
            continue
        cubre = base * a["porcentaje"] / 100
        if a["maximo"]:  # máximo por mes (None o 0 = sin máximo)
            cubre = min(cubre, a["maximo"])
        for c in a["categorias"]:
            if c in restante:
                restante[c] -= restante[c] * cubre / base
        ayudas.append((a["nombre"], cubre))

    cubierto = sum(c for _, c in ayudas)
    return {
        "mes": mes,
        "lineas": lineas,
        "por_cat": por_cat,
        "restante": restante,
        "total": total,
        "ayudas": ayudas,
        "cubierto": cubierto,
        "familia": total - cubierto,
    }


def prevision(datos, mes_actual, n=6):
    """El mes actual y los n siguientes."""
    return [calcular_mes(sumar_meses(mes_actual, i), datos, mes_actual) for i in range(n + 1)]


# ---------------------------------------------------------------------------
# Avisos (la parte de "prevenir")
# ---------------------------------------------------------------------------

def avisos(datos, hoy, presupuesto):
    """Devuelve una lista de (tipo, texto). tipo es "alerta" o "consejo"."""
    mes_actual = mes_de(hoy)
    meses = prevision(datos, mes_actual)
    actual, futuros = meses[0], meses[1:]
    lista = []

    # 1. Meses en los que se supera el presupuesto
    if presupuesto:
        pasados = [m for m in futuros if m["familia"] > presupuesto]
        if pasados:
            texto = ", ".join(f"{nombre_mes(m['mes'])} ({m['familia']:.0f} €)" for m in pasados)
            lista.append(("alerta", f"Superarás tu presupuesto de {presupuesto:.0f} € en: {texto}."))

    # 2. Meses caros: mucho más que la media. Consejo de cuánto apartar.
    media = sum(m["familia"] for m in futuros) / len(futuros)
    for m in futuros:
        exceso = m["familia"] - media
        if m["familia"] > media * 1.4 and exceso > 100:
            meses_hasta = diferencia_meses(mes_actual, m["mes"])
            apartar = exceso / meses_hasta
            lista.append(("alerta",
                f"{nombre_mes(m['mes']).capitalize()} será un mes caro: {m['familia']:.0f} € "
                f"(la media es {media:.0f} €). Si apartas {apartar:.0f} € al mes desde ahora, "
                f"llegarás con el dinero preparado."))

    # 3. Imprevistos de este mes por encima de lo normal (sin contar los excepcionales)
    media_imp = sum(media_imprevistos(datos["imprevistos"], mes_actual).values())
    imp_mes = sum(g["importe"] for g in datos["imprevistos"]
                  if mes_de(g["fecha"]) == mes_actual and not g.get("excepcional"))
    if media_imp > 0 and imp_mes > media_imp * 1.3:
        mas = (imp_mes / media_imp - 1) * 100
        lista.append(("alerta",
            f"Este mes llevas {imp_mes:.0f} € en imprevistos, un {mas:.0f} % más que tu media "
            f"({media_imp:.0f} €)."))

    # 4. Categorías con mucho gasto y sin ninguna ayuda
    for cat, nombre in CATEGORIAS.items():
        sin_ayuda = 0
        for m in futuros:
            cubierta = any(cat in a["categorias"] and ayuda_activa(a, m["mes"]) for a in datos["ayudas"])
            if not cubierta:
                sin_ayuda += m["por_cat"].get(cat, 0)
        if sin_ayuda / len(futuros) > 40:
            lista.append(("consejo",
                f"Gastas unos {sin_ayuda / len(futuros):.0f} € al mes en {nombre} y no tienes ninguna "
                f"ayuda que lo cubra. Pregunta a la trabajadora social si hay alguna."))

    # 5. Ayudas que terminan pronto
    for a in datos["ayudas"]:
        if a["hasta"] is not None and 0 <= (a["hasta"] - hoy).days <= 60:
            lista.append(("consejo",
                f"La ayuda «{a['nombre']}» termina el {a['hasta'].strftime('%d/%m/%Y')}. "
                f"Mira si puedes renovarla."))

    return lista
