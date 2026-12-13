"""Componentes de las pantallas de predicción e historial."""
from datetime import date
from html import escape
import streamlit as st
from textos import tr
from escala import MAX

ss = st.session_state


def html(content):
    st.markdown(content, unsafe_allow_html=True)


def date_label(day,year=False):
    return date.fromisoformat(day).strftime("%d/%m/%Y" if year else "%d/%m")


def num(n,signed=False):
    if n is None:
        return "—"
    if abs(n)<.005:
        n = 0.0
    text = (f"{n:+.2f}" if signed and n else f"{n:.2f}").rstrip("0").rstrip(".")
    return text.replace(".",",") if ss.lang in ("ca","es") else text


def temp(v,signed=False):
    return num(v,signed)+"°" if v is not None else "—"


def summary(items):
    return '<div class="dm-grid">'+''.join(
        f'<div><span>{escape(str(title))}</span><b>{escape(str(value))}</b></div>'
        for title,value in items)+'</div>'


def comparison(title, a, b, delta=False):
    rows = ""
    for i,k in enumerate(("fatigue","peak")):
        diff = b[i]-a[i] if a[i] is not None and b[i] is not None else None
        rows += (f'<tr><th scope="row">{tr(k)}</th><td>{num(a[i])}</td><td><b>{num(b[i])}</b></td>'
                 + (f'<td>{num(diff,True)}</td>' if delta else "")+'</tr>')
    head = (f'<tr><th>0–{MAX}</th><th>{title[0]}</th><th>{title[1]}</th>'
            + (f'<th>{tr("diff")}</th>' if delta else "")+'</tr>')
    return f'<table class="dm-table"><thead>{head}</thead><tbody>{rows}</tbody></table>'


def weather_card(weather, historical=False):
    source = weather["source"]
    title = tr("for_day") if historical else tr("weather")
    name = escape(weather["place"])
    if source=="offline":
        html(f'<div class="dm-card"><div class="dm-cap">{title} · {name}</div>'
             f'<div class="dm-help">{tr("offline")}</div></div>')
        return
    items = [(tr("today")+" · "+tr("max") if not historical else "−1 d · "+tr("max"),temp(weather["today_max"])),
             (tr("change"),temp(weather["delta"],True)),(tr("min"),temp(weather.get("forecast_min"))),
             (tr("humidity"),str(weather["humidity"])+" %" if weather.get("humidity") is not None else "—")]
    if weather.get("rain") is not None:
        items.append((tr("rain"),str(weather["rain"])+" %"))
    label = ('<a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo</a>'
             if source=="open-meteo" else tr("demo_weather"))
    html(f'<div class="dm-card dm-weather"><div class="dm-cap">{title} · {date_label(weather["target"])}</div>'
         f'<div class="dm-place"><span>{name}</span><b>{temp(weather["forecast_max"])}C</b></div>'
         +summary(items)+f'<div class="dm-attr">{tr("max")} · {label}</div></div>')


def go_button(key, page, label,primary=False):
    from registre import set_page
    st.button(tr(label)+"  →",key=key,on_click=set_page,args=(page,),width="stretch",
              type="primary" if primary else "secondary")
