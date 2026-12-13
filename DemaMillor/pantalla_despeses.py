"""
pantalla_despeses.py — Pantalla "Despeses" (previsión de gastos de la familia).
Reto "Demà, millor" (Hospital del Mar) · BitsxLaMarató 2026

Esta pantalla NO es una app suelta: es una pieza para la app del equipo.
Se usa llamando a la función mostrar(). La lógica de cálculo está en despeses.py.

    pantalla_despeses.mostrar(usuario="correo@ejemplo.com", mostrar_titulo=False, idioma="ca")

Reglas para que encaje con las pantallas de los demás:
  - No llama a st.set_page_config ni usa la barra lateral (eso es de la app principal).
  - Todo lo que guarda en st.session_state empieza por "dsp_".
  - Está pensada para una columna estrecha (estilo móvil): como mucho 2 columnas.
  - Si se le pasa el usuario, guarda sus datos en SQLite por cuenta.
  - Está en los 4 idiomas de la app ("ca", "es", "en", "zh"). Los textos están en TEXTOS, al final del archivo.
"""

import meteo
from datetime import date

import pandas as pd
import streamlit as st

from despeses import (
    CATEGORIAS, FRECUENCIAS, IDIOMAS, avisos, calcular_mes, mes_de,
    nombre_categoria, nombre_frecuencia, nombre_mes, nombre_mes_corto, prevision,
)

LISTAS = ("fijos", "imprevistos", "grandes", "ayudas")
CAMPOS_FECHA = ("fecha", "inicio", "desde", "hasta")   # se guardan como texto "AAAA-MM-DD"


# ---------------------------------------------------------------------------
# Ayudas para mostrar cosas
# ---------------------------------------------------------------------------

def eur(x):
    """1234.5 -> '1.234,50 €' (formato español)"""
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


# Idioma de la pantalla. Lo pone mostrar() al principio de cada dibujo.



def tr(clave, **valores):
    """Devuelve el texto en el idioma actual. tr("resumen", mes="enero") -> "Resumen de enero" """
    texto = TEXTOS[st.session_state.dsp_idioma][clave]
    return texto.format(**valores) if valores else texto


def nombre_cat(c):
    return nombre_categoria(c, st.session_state.dsp_idioma)


def nombre_frec(f):
    return nombre_frecuencia(f, st.session_state.dsp_idioma)


def mes_txt(mes):
    return nombre_mes(mes, st.session_state.dsp_idioma)


def subtitulo(idioma):
    """El subtítulo de la pantalla, por si la app principal lo pone con su propio estilo."""
    return TEXTOS[idioma if idioma in IDIOMAS else "es"]["sub"]


def datos_vacios():
    return {lista: [] for lista in LISTAS}


# ---------------------------------------------------------------------------
# Persistencia local en SQLite
# JSON no sabe guardar fechas, así que se pasan a texto y al leer se vuelven a convertir.
# ---------------------------------------------------------------------------

def _a_json(datos):
    salida = {}
    for lista in LISTAS:
        salida[lista] = []
        for elem in datos[lista]:
            copia = dict(elem)
            for campo in CAMPOS_FECHA:
                if isinstance(copia.get(campo), date):
                    copia[campo] = copia[campo].isoformat()
            salida[lista].append(copia)
    return salida


def _de_json(guardado):
    datos = datos_vacios()
    for lista in LISTAS:
        for elem in guardado.get(lista, []):
            copia = dict(elem)
            for campo in CAMPOS_FECHA:
                if isinstance(copia.get(campo), str):
                    copia[campo] = date.fromisoformat(copia[campo])
            datos[lista].append(copia)
    return datos


def _guardar():
    usuario = st.session_state.get("dsp_usuario")
    if usuario:
        st.session_state.db.put_expenses(usuario,{
            "datos":_a_json(st.session_state.dsp_datos),
            "presupuesto":st.session_state.dsp_presupuesto_valor,
        })


def _guardar_y_recargar():
    """Después de cambiar los datos: guardar y volver a dibujar la pantalla."""
    _guardar()
    st.rerun()


# ---------------------------------------------------------------------------
# Estado (todo con el prefijo dsp_)
# ---------------------------------------------------------------------------

def _iniciar_estado(usuario):
    # Si cambia el usuario (o es la primera vez), se cargan sus datos del archivo
    if st.session_state.get("dsp_usuario", "sin_cargar") != usuario:
        guardado = st.session_state.db.expenses(usuario) if usuario else {}
        st.session_state.dsp_datos = _de_json(guardado.get("datos", {}))
        # Ojo: el valor va en una clave que NO es de un widget. Streamlit borra las claves
        # de los widgets cuando cambias de página, y el presupuesto se perdería.
        st.session_state.dsp_presupuesto_valor = float(guardado.get("presupuesto", 400.0))
        st.session_state.dsp_usuario = usuario
    st.session_state.setdefault("dsp_borrar", None)        # (lista, posición) pendiente de confirmar
    st.session_state.setdefault("dsp_confirmar_reset", False)


def _boton_borrar(lista, i, texto):
    """Botón Borrar con confirmación (para no borrar por accidente)."""
    datos = st.session_state.dsp_datos
    if st.session_state.dsp_borrar == (lista, i):
        st.warning(tr("borrar_q", x=texto))
        if st.button(tr("si_borrar"), key=f"dsp_si_{lista}_{i}", type="primary"):
            datos[lista].pop(i)
            st.session_state.dsp_borrar = None
            _guardar_y_recargar()
        if st.button(tr("cancelar"), key=f"dsp_no_{lista}_{i}"):
            st.session_state.dsp_borrar = None
            st.rerun()
    elif st.button(tr("borrar"), key=f"dsp_del_{lista}_{i}"):
        st.session_state.dsp_borrar = (lista, i)
        st.rerun()


# ---------------------------------------------------------------------------
# Partes de la pantalla
# ---------------------------------------------------------------------------

def _cambiar_presupuesto():
    st.session_state.dsp_presupuesto_valor = st.session_state.dsp_presupuesto_input
    _guardar()


def _ajustes():
    with st.expander(tr("ajustes")):
        st.number_input(tr("presupuesto"), min_value=0.0, step=50.0,
                        value=st.session_state.dsp_presupuesto_valor,
                        key="dsp_presupuesto_input", on_change=_cambiar_presupuesto,
                        help=tr("presupuesto_help"))
        if not st.session_state.dsp_confirmar_reset:
            if st.button(tr("borrar_todo"), key="dsp_reset"):
                st.session_state.dsp_confirmar_reset = True
                st.rerun()
        else:
            st.warning(tr("borrar_todo_q"))
            if st.button(tr("si_borrar_todo"), key="dsp_reset_si", type="primary"):
                st.session_state.dsp_datos = datos_vacios()
                st.session_state.dsp_confirmar_reset = False
                _guardar_y_recargar()
            if st.button(tr("cancelar"), key="dsp_reset_no"):
                st.session_state.dsp_confirmar_reset = False
                st.rerun()


def _resumen(actual, siguiente, mes_actual):
    st.subheader(tr("resumen", mes=mes_txt(mes_actual)))
    c1, c2 = st.columns(2)
    c1.metric(tr("gastado"), eur(actual["total"]))
    c2.metric(tr("cubren"), eur(actual["cubierto"]))
    c3, c4 = st.columns(2)
    c3.metric(tr("paga"), eur(actual["familia"]))
    c4.metric(tr("previsto", mes=mes_txt(siguiente["mes"])), eur(siguiente["familia"]),
              delta=eur(siguiente["familia"] - actual["familia"]), delta_color="inverse")


def _avisos(datos, hoy, presupuesto):
    st.subheader(tr("avisos"))
    lista = avisos(datos, hoy, presupuesto, st.session_state.dsp_idioma)
    if not lista:
        st.success(tr("todo_ok"))
    for tipo, texto in lista:
        (st.warning if tipo == "alerta" else st.info)(texto)


def _prevision(datos, meses, mes_actual, presupuesto):
    st.subheader(tr("prevision"))
    tabla = pd.DataFrame(
        {
            tr("col_paga"): [m["familia"] for m in meses],
            tr("col_cubren"): [m["cubierto"] for m in meses],
        },
        # El índice empieza por AAAA-MM para que los meses salgan en orden
        index=[m["mes"] + " · " + nombre_mes_corto(m["mes"], st.session_state.dsp_idioma) for m in meses],
    )
    st.bar_chart(tabla)
    st.caption(tr("caption_prev", pres=eur(presupuesto)))

    st.markdown(f"**{tr('desglose')}**")
    elegido = st.selectbox(tr("mes"), [m["mes"] for m in meses], index=1,
                           format_func={m["mes"]:mes_txt(m["mes"]) for m in meses}.get, key="dsp_mes_desglose")
    m = calcular_mes(elegido, datos, mes_actual)
    if not m["lineas"]:
        st.info(tr("mes_vacio"))
        return

    def concepto(tipo, texto):
        if tipo == "media":
            return tr("concepto_media")
        if tipo == "excepcional":
            return f"{texto} ⚠️"
        return texto

    st.dataframe(
        pd.DataFrame(
            [(concepto(t, c), nombre_cat(cat), eur(imp)) for t, c, cat, imp in m["lineas"]],
            columns=[tr("col_concepto"), tr("col_categoria"), tr("col_importe")],
        ),
        hide_index=True, width="stretch",
    )
    texto = f"**{tr('total')}:** {eur(m['total'])}  \n"
    for nombre, cubre in m["ayudas"]:
        texto += f"− {nombre}: {eur(cubre)}  \n"
    texto += f"**= {tr('paga_final')}: {eur(m['familia'])}**"
    st.markdown(texto)


def _fila(texto, lista, i, nombre):
    """Una fila de las listas: texto a la izquierda, botón Borrar a la derecha."""
    c1, c2 = st.columns([3, 1])
    c1.write(texto)
    with c2:
        _boton_borrar(lista, i, nombre)


def _tab_fijos(datos, hoy, lista_cats):
    st.caption(tr("cap_fijos"))
    with st.form("dsp_form_fijo", clear_on_submit=True):
        nombre = st.text_input(tr("nombre"), placeholder=tr("ph_fijo"), key="dsp_fijo_nombre")
        c1, c2 = st.columns(2)
        importe = c1.number_input(tr("importe"), min_value=0.0, step=1.0, key="dsp_fijo_importe")
        categoria = c2.selectbox(tr("categoria"), lista_cats, format_func={k:nombre_cat(k) for k in lista_cats}.get, key="dsp_fijo_cat")
        c3, c4 = st.columns(2)
        frecuencia = c3.selectbox(tr("se_repite"), list(FRECUENCIAS), index=1,
                                  format_func={k:nombre_frec(k) for k in FRECUENCIAS}.get, key="dsp_fijo_frec")
        inicio = c4.date_input(tr("primer_pago"), value=hoy, key="dsp_fijo_inicio")
        if st.form_submit_button(tr("add_fijo")):
            if not nombre.strip() or importe <= 0:
                st.error(tr("err_nombre"))
            else:
                datos["fijos"].append({"nombre": nombre.strip(), "importe": importe,
                                       "categoria": categoria, "frecuencia": frecuencia, "inicio": inicio})
                _guardar_y_recargar()

    if not datos["fijos"]:
        st.info(tr("vacio_fijos"))
    for i, f in enumerate(datos["fijos"]):
        _fila(f"**{f['nombre']}** · {eur(f['importe'])}  \n"
              f"{nombre_cat(f['categoria'])} · {nombre_frec(f['frecuencia'])} "
              f"{tr('desde')} {f['inicio'].strftime('%d/%m/%Y')}",
              "fijos", i, f["nombre"])


def _tab_imprevistos(datos, hoy, lista_cats):
    st.caption(tr("cap_imp"))
    with st.form("dsp_form_imp", clear_on_submit=True):
        descripcion = st.text_input(tr("descripcion"), placeholder=tr("ph_imp"), key="dsp_imp_desc")
        c1, c2 = st.columns(2)
        fecha = c1.date_input(tr("fecha"), value=hoy, key="dsp_imp_fecha")
        importe = c2.number_input(tr("importe"), min_value=0.0, step=1.0, key="dsp_imp_importe")
        categoria = st.selectbox(tr("categoria"), lista_cats, format_func={k:nombre_cat(k) for k in lista_cats}.get, key="dsp_imp_cat")
        excepcional = st.checkbox(tr("excepcional"), key="dsp_imp_exc", help=tr("excepcional_help"))
        if st.form_submit_button(tr("add_imp")):
            if not descripcion.strip() or importe <= 0:
                st.error(tr("err_desc"))
            else:
                datos["imprevistos"].append({"fecha": fecha, "importe": importe,
                                             "categoria": categoria, "descripcion": descripcion.strip(),
                                             "excepcional": excepcional})
                _guardar_y_recargar()

    if not datos["imprevistos"]:
        st.info(tr("vacio_imp"))
    orden = sorted(range(len(datos["imprevistos"])),
                   key=lambda i: datos["imprevistos"][i]["fecha"], reverse=True)
    for i in orden:
        g = datos["imprevistos"][i]
        marca = f" · ⚠️ {tr('marca_exc')}" if g.get("excepcional") else ""
        _fila(f"**{g['descripcion']}** · {eur(g['importe'])}  \n"
              f"{g['fecha'].strftime('%d/%m/%Y')} · {nombre_cat(g['categoria'])}{marca}",
              "imprevistos", i, g["descripcion"])


def _tab_grandes(datos, hoy, lista_cats):
    st.caption(tr("cap_grandes"))
    with st.form("dsp_form_grande", clear_on_submit=True):
        nombre = st.text_input(tr("nombre"), placeholder=tr("ph_grande"), key="dsp_gr_nombre")
        c1, c2 = st.columns(2)
        importe = c1.number_input(tr("importe"), min_value=0.0, step=50.0, key="dsp_gr_importe")
        categoria = c2.selectbox(tr("categoria"), lista_cats, format_func={k:nombre_cat(k) for k in lista_cats}.get, key="dsp_gr_cat")
        fecha = st.date_input(tr("mes_aprox"), value=hoy, key="dsp_gr_fecha", help=tr("mes_aprox_help"))
        if st.form_submit_button(tr("add_grande")):
            if not nombre.strip() or importe <= 0:
                st.error(tr("err_nombre"))
            else:
                datos["grandes"].append({"nombre": nombre.strip(), "importe": importe,
                                         "categoria": categoria, "mes": mes_de(fecha)})
                _guardar_y_recargar()

    if not datos["grandes"]:
        st.info(tr("vacio_grandes"))
    for i, g in enumerate(datos["grandes"]):
        _fila(f"**{g['nombre']}** · {eur(g['importe'])}  \n"
              f"{nombre_cat(g['categoria'])} · {mes_txt(g['mes'])}",
              "grandes", i, g["nombre"])


def _tab_ayudas(datos, hoy, lista_cats):
    st.caption(tr("cap_ayudas"))
    with st.form("dsp_form_ayuda", clear_on_submit=True):
        nombre = st.text_input(tr("nombre"), placeholder=tr("ph_ayuda"), key="dsp_ay_nombre")
        categorias = st.multiselect(tr("cats_cubre"), lista_cats, format_func={k:nombre_cat(k) for k in lista_cats}.get, key="dsp_ay_cats")
        c1, c2 = st.columns(2)
        porcentaje = c1.number_input(tr("cubre_pct"), min_value=1, max_value=100, value=100, key="dsp_ay_pct")
        maximo = c2.number_input(tr("maximo"), min_value=0.0, step=10.0, key="dsp_ay_max",
                                 help=tr("maximo_help"))
        c3, c4 = st.columns(2)
        desde = c3.date_input(tr("cubre_desde"), value=hoy, key="dsp_ay_desde")
        hasta = c4.date_input(tr("cubre_hasta"), value=hoy, key="dsp_ay_hasta", help=tr("cubre_hasta_help"))
        tiene_fin = st.checkbox(tr("tiene_fin"), key="dsp_ay_fin")
        if st.form_submit_button(tr("add_ayuda")):
            if not nombre.strip() or not categorias:
                st.error(tr("err_ayuda"))
            elif tiene_fin and hasta < desde:
                st.error(tr("err_fechas"))
            else:
                datos["ayudas"].append({"nombre": nombre.strip(), "categorias": categorias,
                                        "porcentaje": porcentaje, "maximo": maximo or None,
                                        "desde": desde, "hasta": hasta if tiene_fin else None})
                _guardar_y_recargar()

    if not datos["ayudas"]:
        st.info(tr("vacio_ayudas"))
    for i, a in enumerate(datos["ayudas"]):
        cats = ", ".join(nombre_cat(c) for c in a["categorias"])
        periodo = f"{tr('desde')} {a['desde'].strftime('%d/%m/%Y')}"
        if a["hasta"]:
            periodo += f" {tr('hasta')} {a['hasta'].strftime('%d/%m/%Y')}"
        tope = f" · {tr('max_mes', x=eur(a['maximo']))}" if a["maximo"] else ""
        _fila(f"**{a['nombre']}** · {a['porcentaje']} %{tope}  \n{cats} · {periodo}",
              "ayudas", i, a["nombre"])


# ---------------------------------------------------------------------------
# La función que llama la app principal
# ---------------------------------------------------------------------------

# Los botones de esta pantalla son más bajos que los botones grandes de la app
ESTILO = """
<style>
.st-key-dsp .stButton button { height: auto; min-height: 38px; min-width: 0; width: 100%; padding: 0 12px; font-weight: 600; }
</style>
"""


def mostrar(usuario=None, mostrar_titulo=True, idioma="es"):
    """
    Dibuja la pantalla Despeses entera.
      usuario:        el correo del usuario conectado. Si se da, sus datos se guardan en SQLite.
      mostrar_titulo: False si la app principal ya pone su propio título.
      idioma:         "ca", "es", "en" o "zh" (el que haya elegido el usuario en la app).
    """
    st.session_state.dsp_idioma = idioma if idioma in IDIOMAS else "es"
    _iniciar_estado(usuario)
    datos = st.session_state.dsp_datos
    presupuesto = st.session_state.dsp_presupuesto_valor
    hoy = st.session_state.get("demo_day") or meteo.now().date()
    mes_actual = mes_de(hoy)

    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key="dsp"):
        if mostrar_titulo:
            st.title("Despeses")
            st.caption(tr("sub"))
        _ajustes()

        meses = prevision(datos, mes_actual)   # mes actual + 6 siguientes
        _resumen(meses[0], meses[1], mes_actual)
        _avisos(datos, hoy, presupuesto)
        _prevision(datos, meses, mes_actual, presupuesto)

        st.divider()
        st.subheader(tr("datos"))
        lista_cats = list(CATEGORIAS)
        t1, t2, t3, t4 = st.tabs([tr("tab_fijos"), tr("tab_dia"), tr("tab_grandes"), tr("tab_ayudas")])
        with t1:
            _tab_fijos(datos, hoy, lista_cats)
        with t2:
            _tab_imprevistos(datos, hoy, lista_cats)
        with t3:
            _tab_grandes(datos, hoy, lista_cats)
        with t4:
            _tab_ayudas(datos, hoy, lista_cats)


# ---------------------------------------------------------------------------
# Textos de la pantalla en los 4 idiomas ("ca", "es", "en", "zh").
# Los textos con {…} se rellenan con .format(...). Para cambiar una frase, cámbiala aquí.
# ---------------------------------------------------------------------------

TEXTOS = {
    "ca": {
        "sub": "Quant li costa la malaltia a la família i quant li costarà els propers mesos.",
        # Ajustos
        "ajustes": "Ajustos",
        "presupuesto": "Pressupost mensual de la família (€)",
        "presupuesto_help": "El màxim que la família pot gastar al mes en la malaltia.",
        "borrar_todo": "Esborra totes les dades",
        "borrar_todo_q": "S'esborraran totes les despeses i ajudes. N'estàs segur?",
        "si_borrar_todo": "Sí, esborra-ho tot",
        "cancelar": "Cancel·la",
        # Resum
        "resumen": "Resum de {mes}",
        "gastado": "Gastat aquest mes",
        "cubren": "Cobreixen les ajudes",
        "paga": "Paga la família",
        "previsto": "Previst per a {mes}",
        # Avisos
        "avisos": "Avisos",
        "todo_ok": "Tot en ordre: cap mes per sobre del pressupost ni despeses estranyes.",
        # Previsió
        "prevision": "Previsió dels propers 6 mesos",
        "col_paga": "Paga la família",
        "col_cubren": "Cobreixen les ajudes",
        "caption_prev": "Pressupost mensual: {pres}. El primer mes és l'actual (amb els imprevistos reals); "
                        "els altres fan servir la mitjana d'imprevistos dels últims 3 mesos.",
        "desglose": "Desglossament d'un mes",
        "mes": "Mes",
        "mes_vacio": "Aquest mes no té despeses.",
        "col_concepto": "Concepte",
        "col_categoria": "Categoria",
        "col_importe": "Import",
        "concepto_media": "Imprevistos (mitjana)",
        "total": "Total de despeses",
        "paga_final": "Paga la família",
        # Dades
        "datos": "Dades de la família",
        "tab_fijos": "Fixes", "tab_dia": "Dia a dia", "tab_grandes": "Grans", "tab_ayudas": "Ajudes",
        "nombre": "Nom", "importe": "Import (€)", "categoria": "Categoria", "fecha": "Data",
        "borrar": "Esborra", "borrar_q": "Vols esborrar «{x}»?", "si_borrar": "Sí, esborra",
        "desde": "des del", "hasta": "fins al",
        # Fixes
        "cap_fijos": "Despeses que es repeteixen. S'apunten un cop i l'app les compta cada mes que toca.",
        "ph_fijo": "Fisioteràpia",
        "se_repite": "Es repeteix", "primer_pago": "Primer pagament",
        "add_fijo": "Afegeix despesa fixa",
        "err_nombre": "Posa un nom i un import més gran que 0.",
        "vacio_fijos": "Encara no hi ha despeses fixes.",
        # Dia a dia
        "cap_imp": "Imprevistos: un taxi perquè aquell dia no podies anar en tren, urgències, farmàcia…",
        "descripcion": "Descripció", "ph_imp": "Taxi a l'hospital",
        "excepcional": "És excepcional (no comptar-la a la previsió)",
        "excepcional_help": "Marca-ho en despeses rares que no es repetiran, com una ambulància o una avaria gran. "
                            "Compten en el que s'ha gastat aquell mes, però no a la mitjana per preveure els mesos següents.",
        "add_imp": "Afegeix despesa",
        "err_desc": "Posa una descripció i un import més gran que 0.",
        "vacio_imp": "Encara no hi ha despeses del dia a dia.",
        "marca_exc": "excepcional",
        # Grans
        "cap_grandes": "Coses que saps que arribaran, però no cada mes: una obra, una cadira de rodes…",
        "ph_grande": "Adaptar el bany",
        "mes_aprox": "Mes aproximat", "mes_aprox_help": "Només compta el mes, el dia és igual.",
        "add_grande": "Afegeix despesa gran",
        "vacio_grandes": "Encara no hi ha despeses grans previstes.",
        # Ajudes
        "cap_ayudas": "Apunta només les ajudes ja acceptades: resten a la previsió. "
                      "Una ajuda pot cobrir diverses categories.",
        "ph_ayuda": "Reemborsament de desplaçaments",
        "cats_cubre": "Categories que cobreix",
        "cubre_pct": "Cobreix (%)",
        "maximo": "Màxim al mes (€)", "maximo_help": "0 = sense màxim",
        "cubre_desde": "Cobreix des de", "cubre_hasta": "Cobreix fins a",
        "cubre_hasta_help": "Només compta si marques «Té data final».",
        "tiene_fin": "Té data final",
        "add_ayuda": "Afegeix ajuda",
        "err_ayuda": "Posa un nom i tria almenys una categoria.",
        "err_fechas": "La data final no pot ser anterior a la inicial.",
        "vacio_ayudas": "Encara no hi ha ajudes.",
        "max_mes": "màx. {x}/mes",
    },
    "es": {
        "sub": "Cuánto le cuesta la enfermedad a la familia y cuánto le costará los próximos meses.",
        "ajustes": "Ajustes",
        "presupuesto": "Presupuesto mensual de la familia (€)",
        "presupuesto_help": "Lo máximo que la familia puede gastar al mes en la enfermedad.",
        "borrar_todo": "Borrar todos los datos",
        "borrar_todo_q": "Se borrarán todos los gastos y ayudas. ¿Seguro?",
        "si_borrar_todo": "Sí, borrar todo",
        "cancelar": "Cancelar",
        "resumen": "Resumen de {mes}",
        "gastado": "Gastado este mes",
        "cubren": "Cubren las ayudas",
        "paga": "Paga la familia",
        "previsto": "Previsto en {mes}",
        "avisos": "Avisos",
        "todo_ok": "Todo en orden: no hay meses por encima del presupuesto ni gastos raros.",
        "prevision": "Previsión de los próximos 6 meses",
        "col_paga": "Paga la familia",
        "col_cubren": "Cubren las ayudas",
        "caption_prev": "Presupuesto mensual: {pres}. El primer mes es el actual (con los imprevistos reales); "
                        "los demás usan la media de imprevistos de los últimos 3 meses.",
        "desglose": "Desglose de un mes",
        "mes": "Mes",
        "mes_vacio": "Este mes no tiene gastos.",
        "col_concepto": "Concepto",
        "col_categoria": "Categoría",
        "col_importe": "Importe",
        "concepto_media": "Imprevistos (media)",
        "total": "Total de gastos",
        "paga_final": "Paga la familia",
        "datos": "Datos de la familia",
        "tab_fijos": "Fijos", "tab_dia": "Día a día", "tab_grandes": "Grandes", "tab_ayudas": "Ayudas",
        "nombre": "Nombre", "importe": "Importe (€)", "categoria": "Categoría", "fecha": "Fecha",
        "borrar": "Borrar", "borrar_q": "¿Borrar «{x}»?", "si_borrar": "Sí, borrar",
        "desde": "desde el", "hasta": "hasta el",
        "cap_fijos": "Gastos que se repiten. Se apuntan una vez y la app los cuenta cada mes que toca.",
        "ph_fijo": "Fisioterapia",
        "se_repite": "Se repite", "primer_pago": "Primer pago",
        "add_fijo": "Añadir gasto fijo",
        "err_nombre": "Pon un nombre y un importe mayor que 0.",
        "vacio_fijos": "Aún no hay gastos fijos.",
        "cap_imp": "Imprevistos: un taxi porque ese día no podías ir en tren, urgencias, farmacia…",
        "descripcion": "Descripción", "ph_imp": "Taxi al hospital",
        "excepcional": "Es excepcional (no contar en la previsión)",
        "excepcional_help": "Márcalo en gastos raros que no se repetirán, como una ambulancia o una avería grande. "
                            "Cuentan en lo gastado ese mes, pero no en la media para prever los meses siguientes.",
        "add_imp": "Añadir gasto",
        "err_desc": "Pon una descripción y un importe mayor que 0.",
        "vacio_imp": "Aún no hay gastos del día a día.",
        "marca_exc": "excepcional",
        "cap_grandes": "Cosas que sabes que llegarán, pero no cada mes: una obra, una silla de ruedas…",
        "ph_grande": "Adaptar el baño",
        "mes_aprox": "Mes aproximado", "mes_aprox_help": "Solo cuenta el mes, el día da igual.",
        "add_grande": "Añadir gasto grande",
        "vacio_grandes": "Aún no hay gastos grandes previstos.",
        "cap_ayudas": "Apunta solo las ayudas ya aceptadas: restan en la previsión. "
                      "Una ayuda puede cubrir varias categorías.",
        "ph_ayuda": "Reembolso desplazamientos",
        "cats_cubre": "Categorías que cubre",
        "cubre_pct": "Cubre (%)",
        "maximo": "Máximo al mes (€)", "maximo_help": "0 = sin máximo",
        "cubre_desde": "Cubre desde", "cubre_hasta": "Cubre hasta",
        "cubre_hasta_help": "Solo cuenta si marcas «Tiene fecha final».",
        "tiene_fin": "Tiene fecha final",
        "add_ayuda": "Añadir ayuda",
        "err_ayuda": "Pon un nombre y elige al menos una categoría.",
        "err_fechas": "La fecha final no puede ser anterior a la inicial.",
        "vacio_ayudas": "Aún no hay ayudas.",
        "max_mes": "máx. {x}/mes",
    },
    "en": {
        "sub": "How much the illness costs the family, and how much it will cost in the coming months.",
        "ajustes": "Settings",
        "presupuesto": "Family monthly budget (€)",
        "presupuesto_help": "The most the family can spend per month on the illness.",
        "borrar_todo": "Delete all data",
        "borrar_todo_q": "All expenses and grants will be deleted. Are you sure?",
        "si_borrar_todo": "Yes, delete everything",
        "cancelar": "Cancel",
        "resumen": "Summary for {mes}",
        "gastado": "Spent this month",
        "cubren": "Covered by grants",
        "paga": "Paid by the family",
        "previsto": "Expected in {mes}",
        "avisos": "Alerts",
        "todo_ok": "All good: no month over budget and no unusual expenses.",
        "prevision": "Forecast for the next 6 months",
        "col_paga": "Paid by the family",
        "col_cubren": "Covered by grants",
        "caption_prev": "Monthly budget: {pres}. The first month is the current one (with real unexpected costs); "
                        "the others use the average unexpected costs of the last 3 months.",
        "desglose": "Breakdown of a month",
        "mes": "Month",
        "mes_vacio": "This month has no expenses.",
        "col_concepto": "Item",
        "col_categoria": "Category",
        "col_importe": "Amount",
        "concepto_media": "Unexpected costs (average)",
        "total": "Total expenses",
        "paga_final": "Paid by the family",
        "datos": "Family data",
        "tab_fijos": "Fixed", "tab_dia": "Day to day", "tab_grandes": "Large", "tab_ayudas": "Grants",
        "nombre": "Name", "importe": "Amount (€)", "categoria": "Category", "fecha": "Date",
        "borrar": "Delete", "borrar_q": "Delete “{x}”?", "si_borrar": "Yes, delete",
        "desde": "from", "hasta": "until",
        "cap_fijos": "Expenses that repeat. Enter them once and the app counts them every month they fall.",
        "ph_fijo": "Physiotherapy",
        "se_repite": "Repeats", "primer_pago": "First payment",
        "add_fijo": "Add fixed expense",
        "err_nombre": "Enter a name and an amount greater than 0.",
        "vacio_fijos": "No fixed expenses yet.",
        "cap_imp": "Unexpected costs: a taxi because you couldn't take the train that day, A&E, pharmacy…",
        "descripcion": "Description", "ph_imp": "Taxi to hospital",
        "excepcional": "It's exceptional (don't count it in the forecast)",
        "excepcional_help": "Tick it for rare expenses that won't repeat, like an ambulance or a big repair. "
                            "They count in that month's spending, but not in the average used for the forecast.",
        "add_imp": "Add expense",
        "err_desc": "Enter a description and an amount greater than 0.",
        "vacio_imp": "No day-to-day expenses yet.",
        "marca_exc": "exceptional",
        "cap_grandes": "Things you know will come, but not every month: building work, a wheelchair…",
        "ph_grande": "Adapt the bathroom",
        "mes_aprox": "Approximate month", "mes_aprox_help": "Only the month counts, not the day.",
        "add_grande": "Add large expense",
        "vacio_grandes": "No large expenses planned yet.",
        "cap_ayudas": "Only enter grants that have been approved: they are subtracted in the forecast. "
                      "A grant can cover several categories.",
        "ph_ayuda": "Travel refund",
        "cats_cubre": "Categories it covers",
        "cubre_pct": "Covers (%)",
        "maximo": "Monthly maximum (€)", "maximo_help": "0 = no maximum",
        "cubre_desde": "Covers from", "cubre_hasta": "Covers until",
        "cubre_hasta_help": "Only counts if you tick “Has an end date”.",
        "tiene_fin": "Has an end date",
        "add_ayuda": "Add grant",
        "err_ayuda": "Enter a name and choose at least one category.",
        "err_fechas": "The end date can't be before the start date.",
        "vacio_ayudas": "No grants yet.",
        "max_mes": "max. {x}/month",
    },
    "zh": {
        "sub": "这种疾病给家庭带来多少开支，以及未来几个月还会花多少。",
        "ajustes": "设置",
        "presupuesto": "家庭每月预算（€）",
        "presupuesto_help": "家庭每月最多能在这种疾病上花多少钱。",
        "borrar_todo": "删除所有数据",
        "borrar_todo_q": "所有支出和补助都将被删除。确定吗？",
        "si_borrar_todo": "是的，全部删除",
        "cancelar": "取消",
        "resumen": "{mes}概览",
        "gastado": "本月已花费",
        "cubren": "补助承担",
        "paga": "家庭承担",
        "previsto": "{mes}预计",
        "avisos": "提醒",
        "todo_ok": "一切正常：没有超出预算的月份，也没有异常支出。",
        "prevision": "未来 6 个月预测",
        "col_paga": "家庭承担",
        "col_cubren": "补助承担",
        "caption_prev": "每月预算：{pres}。第一个月是本月（使用真实的意外支出）；"
                        "其余月份使用过去 3 个月意外支出的平均值。",
        "desglose": "某个月的明细",
        "mes": "月份",
        "mes_vacio": "这个月没有支出。",
        "col_concepto": "项目",
        "col_categoria": "类别",
        "col_importe": "金额",
        "concepto_media": "意外支出（平均）",
        "total": "支出合计",
        "paga_final": "家庭承担",
        "datos": "家庭数据",
        "tab_fijos": "固定", "tab_dia": "日常", "tab_grandes": "大额", "tab_ayudas": "补助",
        "nombre": "名称", "importe": "金额（€）", "categoria": "类别", "fecha": "日期",
        "borrar": "删除", "borrar_q": "删除「{x}」？", "si_borrar": "是的，删除",
        "desde": "从", "hasta": "到",
        "cap_fijos": "会重复的支出。只需记录一次，App 会在每个对应的月份自动计算。",
        "ph_fijo": "物理治疗",
        "se_repite": "重复频率", "primer_pago": "第一次付款",
        "add_fijo": "添加固定支出",
        "err_nombre": "请填写名称，金额要大于 0。",
        "vacio_fijos": "还没有固定支出。",
        "cap_imp": "意外支出：比如那天没法坐火车只能打车、急诊、药店……",
        "descripcion": "描述", "ph_imp": "打车去医院",
        "excepcional": "这是特殊支出（不计入预测）",
        "excepcional_help": "用于不会再出现的罕见支出，比如救护车或大修。"
                            "它会计入当月的花费，但不会计入用来预测之后几个月的平均值。",
        "add_imp": "添加支出",
        "err_desc": "请填写描述，金额要大于 0。",
        "vacio_imp": "还没有日常支出。",
        "marca_exc": "特殊",
        "cap_grandes": "你知道会发生、但不是每月都有的支出：装修、轮椅……",
        "ph_grande": "改造浴室",
        "mes_aprox": "大概月份", "mes_aprox_help": "只看月份，日期无所谓。",
        "add_grande": "添加大额支出",
        "vacio_grandes": "还没有计划中的大额支出。",
        "cap_ayudas": "只记录已经批准的补助：它们会在预测中扣除。一项补助可以覆盖多个类别。",
        "ph_ayuda": "交通费报销",
        "cats_cubre": "覆盖的类别",
        "cubre_pct": "覆盖比例（%）",
        "maximo": "每月上限（€）", "maximo_help": "0 = 没有上限",
        "cubre_desde": "开始日期", "cubre_hasta": "结束日期",
        "cubre_hasta_help": "只有勾选「有结束日期」时才生效。",
        "tiene_fin": "有结束日期",
        "add_ayuda": "添加补助",
        "err_ayuda": "请填写名称，并至少选择一个类别。",
        "err_fechas": "结束日期不能早于开始日期。",
        "vacio_ayudas": "还没有补助。",
        "max_mes": "每月上限 {x}",
    },
}
