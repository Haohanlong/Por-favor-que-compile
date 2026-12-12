"""
pantalla_despeses.py — Pantalla "Despeses" (previsión de gastos de la familia).
Reto "Demà, millor" (Hospital del Mar) · BitsxLaMarató 2026

Esta pantalla NO es una app suelta: es una pieza para la app del equipo.
Se usa llamando a la función mostrar(). La lógica de cálculo está en despeses.py.

Reglas para que encaje con las pantallas de los demás:
  - No llama a st.set_page_config ni usa la barra lateral (eso es de la app principal).
  - Todo lo que guarda en st.session_state empieza por "dsp_".
  - Los datos están en st.session_state["dsp_datos"] por si otra pantalla los necesita.
"""

from datetime import date

import pandas as pd
import streamlit as st

from despeses import (
    CATEGORIAS, FRECUENCIAS, avisos, calcular_mes,
    mes_de, nombre_mes, prevision,
)

LISTAS = ("fijos", "imprevistos", "grandes", "ayudas")


# ---------------------------------------------------------------------------
# Ayudas para mostrar cosas
# ---------------------------------------------------------------------------

def eur(x):
    """1234.5 -> '1.234,50 €' (formato español)"""
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def nombre_cat(c):
    return CATEGORIAS.get(c, c)


def datos_vacios():
    return {lista: [] for lista in LISTAS}


# ---------------------------------------------------------------------------
# Estado (todo con el prefijo dsp_)
# ---------------------------------------------------------------------------

def _iniciar_estado():
    st.session_state.setdefault("dsp_datos", datos_vacios())
    st.session_state.setdefault("dsp_presupuesto", 400.0)
    st.session_state.setdefault("dsp_borrar", None)        # (lista, posición) pendiente de confirmar
    st.session_state.setdefault("dsp_confirmar_reset", False)


def _boton_borrar(lista, i, texto):
    """Botón Borrar con confirmación (para no borrar por accidente)."""
    datos = st.session_state.dsp_datos
    if st.session_state.dsp_borrar == (lista, i):
        st.warning(f"¿Seguro que quieres borrar «{texto}»?")
        c1, c2 = st.columns(2)
        if c1.button("Sí, borrar", key=f"dsp_si_{lista}_{i}", type="primary"):
            datos[lista].pop(i)
            st.session_state.dsp_borrar = None
            st.rerun()
        if c2.button("Cancelar", key=f"dsp_no_{lista}_{i}"):
            st.session_state.dsp_borrar = None
            st.rerun()
    elif st.button("Borrar", key=f"dsp_del_{lista}_{i}"):
        st.session_state.dsp_borrar = (lista, i)
        st.rerun()


# ---------------------------------------------------------------------------
# Partes de la pantalla
# ---------------------------------------------------------------------------

def _ajustes():
    with st.expander("Ajustes"):
        st.number_input("Presupuesto mensual de la familia (€)", min_value=0.0, step=50.0,
                        key="dsp_presupuesto",
                        help="Lo máximo que la familia puede gastar al mes en la enfermedad.")
        if not st.session_state.dsp_confirmar_reset:
            if st.button("Borrar todos los datos", key="dsp_reset"):
                st.session_state.dsp_confirmar_reset = True
                st.rerun()
        else:
            st.warning("Se borrarán todos los gastos y ayudas. ¿Seguro?")
            c1, c2 = st.columns(2)
            if c1.button("Sí, borrar todo", key="dsp_reset_si", type="primary"):
                st.session_state.dsp_datos = datos_vacios()
                st.session_state.dsp_confirmar_reset = False
                st.rerun()
            if c2.button("Cancelar", key="dsp_reset_no"):
                st.session_state.dsp_confirmar_reset = False
                st.rerun()


def _resumen(actual, siguiente, mes_actual):
    st.subheader(f"Resumen de {nombre_mes(mes_actual)}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gastado este mes", eur(actual["total"]))
    c2.metric("Cubren las ayudas", eur(actual["cubierto"]))
    c3.metric("Paga la familia", eur(actual["familia"]))
    c4.metric(f"Previsto en {nombre_mes(siguiente['mes'])}", eur(siguiente["familia"]),
              delta=eur(siguiente["familia"] - actual["familia"]), delta_color="inverse")


def _avisos(datos, hoy, presupuesto):
    st.subheader("Avisos")
    lista = avisos(datos, hoy, presupuesto)
    if not lista:
        st.success("Todo en orden: no hay meses por encima del presupuesto ni gastos raros.")
    for tipo, texto in lista:
        (st.warning if tipo == "alerta" else st.info)(texto)


def _prevision(datos, meses, mes_actual, presupuesto):
    st.subheader("Previsión de los próximos 6 meses")
    tabla = pd.DataFrame(
        {
            "Paga la familia": [m["familia"] for m in meses],
            "Cubren las ayudas": [m["cubierto"] for m in meses],
        },
        # El índice empieza por AAAA-MM para que los meses salgan en orden
        index=[m["mes"] + " · " + nombre_mes(m["mes"])[:3] for m in meses],
    )
    st.bar_chart(tabla)
    st.caption(f"Presupuesto mensual: {eur(presupuesto)}. El primer mes es el actual "
               "(con los imprevistos reales); los demás usan la media de imprevistos de los últimos 3 meses.")

    st.markdown("**Desglose de un mes**")
    elegido = st.selectbox("Mes", [m["mes"] for m in meses], index=1,
                           format_func=nombre_mes, key="dsp_mes_desglose")
    m = calcular_mes(elegido, datos, mes_actual)
    if not m["lineas"]:
        st.info("Este mes no tiene gastos.")
        return
    st.dataframe(
        pd.DataFrame(
            [(t, c, nombre_cat(cat), eur(imp)) for t, c, cat, imp in m["lineas"]],
            columns=["Tipo", "Concepto", "Categoría", "Importe"],
        ),
        hide_index=True, use_container_width=True,
    )
    texto = f"**Total de gastos:** {eur(m['total'])}  \n"
    for nombre, cubre in m["ayudas"]:
        texto += f"− {nombre}: {eur(cubre)}  \n"
    texto += f"**= Paga la familia: {eur(m['familia'])}**"
    st.markdown(texto)


def _tab_fijos(datos, hoy, lista_cats):
    st.caption("Gastos que se repiten. Se apuntan una vez y la app los cuenta cada mes que toca.")
    with st.form("dsp_form_fijo", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        nombre = c1.text_input("Nombre", placeholder="Fisioterapia", key="dsp_fijo_nombre")
        importe = c2.number_input("Importe (€)", min_value=0.0, step=1.0, key="dsp_fijo_importe")
        categoria = c3.selectbox("Categoría", lista_cats, format_func=nombre_cat, key="dsp_fijo_cat")
        c4, c5 = st.columns(2)
        frecuencia = c4.selectbox("Se repite", list(FRECUENCIAS), index=1, key="dsp_fijo_frec")
        inicio = c5.date_input("Primer pago", value=hoy, key="dsp_fijo_inicio")
        if st.form_submit_button("Añadir gasto fijo"):
            if not nombre.strip() or importe <= 0:
                st.error("Pon un nombre y un importe mayor que 0.")
            else:
                datos["fijos"].append({"nombre": nombre.strip(), "importe": importe,
                                       "categoria": categoria, "frecuencia": frecuencia, "inicio": inicio})
                st.rerun()

    if not datos["fijos"]:
        st.info("Aún no hay gastos fijos.")
    for i, f in enumerate(datos["fijos"]):
        c1, c2, c3 = st.columns([5, 2, 2])
        c1.write(f"**{f['nombre']}** · {nombre_cat(f['categoria'])} · {f['frecuencia']} "
                 f"desde {f['inicio'].strftime('%d/%m/%Y')}")
        c2.write(eur(f["importe"]))
        with c3:
            _boton_borrar("fijos", i, f["nombre"])


def _tab_imprevistos(datos, hoy, lista_cats):
    st.caption("Imprevistos: un taxi porque ese día no podías ir en tren, urgencias, farmacia…")
    with st.form("dsp_form_imp", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        fecha = c1.date_input("Fecha", value=hoy, key="dsp_imp_fecha")
        importe = c2.number_input("Importe (€)", min_value=0.0, step=1.0, key="dsp_imp_importe")
        categoria = c3.selectbox("Categoría", lista_cats, format_func=nombre_cat, key="dsp_imp_cat")
        descripcion = c4.text_input("Descripción", placeholder="Taxi al hospital", key="dsp_imp_desc")
        excepcional = st.checkbox(
            "Es excepcional (no contar en la previsión)", key="dsp_imp_exc",
            help="Márcalo en gastos raros que no se repetirán, como una ambulancia o una avería grande. "
                 "Cuentan en lo gastado ese mes, pero no en la media que se usa para prever los meses siguientes.")
        if st.form_submit_button("Añadir gasto"):
            if not descripcion.strip() or importe <= 0:
                st.error("Pon una descripción y un importe mayor que 0.")
            else:
                datos["imprevistos"].append({"fecha": fecha, "importe": importe,
                                             "categoria": categoria, "descripcion": descripcion.strip(),
                                             "excepcional": excepcional})
                st.rerun()

    if not datos["imprevistos"]:
        st.info("Aún no hay gastos del día a día.")
    orden = sorted(range(len(datos["imprevistos"])),
                   key=lambda i: datos["imprevistos"][i]["fecha"], reverse=True)
    for i in orden:
        g = datos["imprevistos"][i]
        c1, c2, c3 = st.columns([5, 2, 2])
        marca = " · ⚠️ excepcional" if g.get("excepcional") else ""
        c1.write(f"{g['fecha'].strftime('%d/%m/%Y')} · **{g['descripcion']}** · "
                 f"{nombre_cat(g['categoria'])}{marca}")
        c2.write(eur(g["importe"]))
        with c3:
            _boton_borrar("imprevistos", i, g["descripcion"])


def _tab_grandes(datos, hoy, lista_cats):
    st.caption("Cosas que sabes que llegarán, pero no cada mes: una obra, una silla de ruedas…")
    with st.form("dsp_form_grande", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        nombre = c1.text_input("Nombre", placeholder="Adaptar el baño", key="dsp_gr_nombre")
        importe = c2.number_input("Importe (€)", min_value=0.0, step=50.0, key="dsp_gr_importe")
        categoria = c3.selectbox("Categoría", lista_cats, format_func=nombre_cat, key="dsp_gr_cat")
        fecha = c4.date_input("Mes aproximado", value=hoy, key="dsp_gr_fecha",
                              help="Solo cuenta el mes, el día da igual.")
        if st.form_submit_button("Añadir gasto grande"):
            if not nombre.strip() or importe <= 0:
                st.error("Pon un nombre y un importe mayor que 0.")
            else:
                datos["grandes"].append({"nombre": nombre.strip(), "importe": importe,
                                         "categoria": categoria, "mes": mes_de(fecha)})
                st.rerun()

    if not datos["grandes"]:
        st.info("Aún no hay gastos grandes previstos.")
    for i, g in enumerate(datos["grandes"]):
        c1, c2, c3 = st.columns([5, 2, 2])
        c1.write(f"**{g['nombre']}** · {nombre_cat(g['categoria'])} · {nombre_mes(g['mes'])}")
        c2.write(eur(g["importe"]))
        with c3:
            _boton_borrar("grandes", i, g["nombre"])


def _tab_ayudas(datos, hoy, lista_cats):
    st.caption("Las ayudas restan en la previsión. Una ayuda puede cubrir varias categorías.")
    with st.form("dsp_form_ayuda", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", placeholder="Reembolso desplazamientos", key="dsp_ay_nombre")
        categorias = c2.multiselect("Categorías que cubre", lista_cats, format_func=nombre_cat, key="dsp_ay_cats")
        c3, c4 = st.columns(2)
        porcentaje = c3.number_input("Porcentaje que cubre (%)", min_value=1, max_value=100, value=100,
                                     key="dsp_ay_pct")
        maximo = c4.number_input("Máximo al mes (€, 0 = sin máximo)", min_value=0.0, step=10.0, key="dsp_ay_max")
        c5, c6, c7 = st.columns(3)
        desde = c5.date_input("Cubre desde", value=hoy, key="dsp_ay_desde")
        tiene_fin = c6.checkbox("Tiene fecha final", key="dsp_ay_fin")
        hasta = c7.date_input("Cubre hasta", value=hoy, key="dsp_ay_hasta",
                              help="Solo cuenta si marcas «Tiene fecha final».")
        if st.form_submit_button("Añadir ayuda"):
            if not nombre.strip() or not categorias:
                st.error("Pon un nombre y elige al menos una categoría.")
            elif tiene_fin and hasta < desde:
                st.error("La fecha final no puede ser anterior a la inicial.")
            else:
                datos["ayudas"].append({"nombre": nombre.strip(), "categorias": categorias,
                                        "porcentaje": porcentaje, "maximo": maximo or None,
                                        "desde": desde, "hasta": hasta if tiene_fin else None})
                st.rerun()

    if not datos["ayudas"]:
        st.info("Aún no hay ayudas.")
    for i, a in enumerate(datos["ayudas"]):
        c1, c2 = st.columns([7, 2])
        cats = ", ".join(nombre_cat(c) for c in a["categorias"])
        periodo = f"desde {a['desde'].strftime('%d/%m/%Y')}"
        if a["hasta"]:
            periodo += f" hasta {a['hasta'].strftime('%d/%m/%Y')}"
        tope = f" · máx. {eur(a['maximo'])}/mes" if a["maximo"] else ""
        c1.write(f"**{a['nombre']}** · {cats} · {a['porcentaje']} %{tope} · {periodo}")
        with c2:
            _boton_borrar("ayudas", i, a["nombre"])


# ---------------------------------------------------------------------------
# La función que llama la app principal
# ---------------------------------------------------------------------------

def mostrar():
    """Dibuja la pantalla Despeses entera."""
    _iniciar_estado()
    datos = st.session_state.dsp_datos
    presupuesto = st.session_state.dsp_presupuesto
    hoy = date.today()
    mes_actual = mes_de(hoy)

    st.title("Despeses")
    st.caption("Cuánto le cuesta la esclerosis múltiple a la familia y cuánto le costará los próximos meses.")
    _ajustes()

    meses = prevision(datos, mes_actual)   # mes actual + 6 siguientes
    _resumen(meses[0], meses[1], mes_actual)
    _avisos(datos, hoy, presupuesto)
    _prevision(datos, meses, mes_actual, presupuesto)

    st.divider()
    st.subheader("Datos de la familia")
    lista_cats = list(CATEGORIAS)
    t1, t2, t3, t4 = st.tabs(["Gastos fijos", "Gastos del día a día", "Gastos grandes previstos", "Ayudas"])
    with t1:
        _tab_fijos(datos, hoy, lista_cats)
    with t2:
        _tab_imprevistos(datos, hoy, lista_cats)
    with t3:
        _tab_grandes(datos, hoy, lista_cats)
    with t4:
        _tab_ayudas(datos, hoy, lista_cats)
