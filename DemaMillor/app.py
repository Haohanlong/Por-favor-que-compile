"""Demà, millor · BitsxLaMarató 2026. Entrada única de la aplicación."""
from pathlib import Path
import streamlit as st
st.set_page_config(page_title="Demà, millor", page_icon="🌿", layout="centered",
                   initial_sidebar_state="collapsed", menu_items={})
import registre
import pantalla_despeses
import prediccio
import dades
from textos import tr

registre.iniciar_estado()
registre.aplicar_estilos()
ss = st.session_state
st.markdown("<style>"+Path(__file__).with_name("estil.css").read_text(encoding="utf-8")+"</style>",
            unsafe_allow_html=True)

if ss.user:
    if ss.page=="home":
        registre.page_log()
    else:
        i = registre.NAV_PAGES.index(ss.page)
        registre.topbar()
        title = registre.T[ss.lang]["nav"][i]
        sub = (tr("forecast_sub") if i==1 else tr("history_sub") if i==2
               else pantalla_despeses.subtitulo(ss.lang))
        st.markdown(f'<div class="title">{title}</div><div class="sub">{sub}</div>',unsafe_allow_html=True)
        if i==1:
            prediccio.mostrar()
        elif i==2:
            dades.mostrar()
        else:
            pantalla_despeses.mostrar(usuario=ss.user,mostrar_titulo=False,idioma=ss.lang)
        registre.bottom_nav(active=i)
elif ss.page=="lang":
    registre.page_lang()
else:
    registre.page_auth("register" if ss.page=="register" else "login")
