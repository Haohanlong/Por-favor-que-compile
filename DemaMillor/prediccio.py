"""Predicción del día siguiente y simulador independiente del historial."""
from datetime import timedelta
import streamlit as st
import registre
import model
import meteo
from escala import MAX, rating
from textos import tr
from components_ui import html, num, date_label, weather_card, comparison, go_button

ss = st.session_state


def meter(value):
    return '<div class="dm-meter"><div style="width:'+str(round(value*100/MAX,2))+'%"></div></div>'


def outcome(forecast,label):
    f,s = forecast["fatigue"],forecast["peak"]
    html(f'<section class="dm-hero"><div class="hero-meta"><span>{label} · {date_label(forecast["target"],True)}</span>'
         f'<span>{tr("issued",day=date_label(forecast["issued"]))}</span></div>'
         f'<div class="hero-label">{tr("fatigue")}</div><div class="hero-score">{num(f)}<small> / {MAX}</small></div>'
         f'{meter(f)}<div class="hero-row"><span>{tr("peak")}</span><b>{num(s)} / {MAX}</b></div>'
         f'{meter(s)}</section>')


def explanation(forecast):
    r = forecast["result"]
    with st.expander(tr("adapt")):
        kind = forecast["inputs"]["ms_type"]
        name = kind.upper() if kind in model.TYPES[:3] else tr("pooled")
        st.caption(tr("model")+" · "+name)
        st.write(tr("learning"))
        html(comparison((tr("base"),tr("final")),r["base"],r["scores"]))
        st.caption(tr("matches")+" · "+tr("fatigue")+" "+str(r["n"][0])+
                   " · "+tr("peak")+" "+str(r["n"][1]))
        st.caption(tr("peak_note"))


def reasons(forecast):
    """Efectos hipotéticos, como en la pantalla original, calculados al emitir."""
    info = forecast["result"].get("scenarios",[])
    if not info:
        return
    with st.expander(tr("reason")):
        st.caption(tr("explain"))
        for item in info:
            key,old,new,delta = item
            unit = " °C" if key=="forecast_max" else ""
            label = tr("max") if key=="forecast_max" else tr(key)
            st.write(f"**{label}** · {num(old)}{unit} → {num(new)}{unit}  ·  **{num(delta,True)}**")


def simulator(forecast):
    with st.expander(tr("try")):
        st.caption(tr("try_info"))
        row = forecast["inputs"].copy()
        original = row.copy()
        t = registre.T[ss.lang]
        with st.form("scenario"):
            row["sleep"] = st.selectbox(tr("sleep"),model.SLEEP,
                                      index=model.SLEEP.index(row["sleep"]),
                                      format_func=lambda k:t["sleep_opts"][model.SLEEP.index(k)])
            for key in ("quality","stress","activity","fatigue","peak"):
                row[key] = st.slider(tr(key),0,MAX,rating(row[key]),key="try_"+key)
            # Mantener el promedio coherente si se modifica la puntuación del día.
            for k in ("peak","fatigue"):
                row[k+"_7d"] += (row[k]-original[k])/max(1,row["days_7d"])
            if row["peak"] != original["peak"]:
                if row["peak"] == 0:
                    row["n_symptoms"] = 0
                elif row["n_symptoms"] == 0:
                    row["n_symptoms"] = 1
            row["forecast_max"] = st.slider(tr("max")+" · °C",-10.0,48.0,
                                      min(48.,max(-10.,float(row["forecast_max"]))),.5)
            row["humidity"] = st.slider(tr("humidity")+" · %",0,100,int(row["humidity"]))
            row["delta"] = row["forecast_max"] - forecast["weather"].get("today_max",20)
            row["weather_ok"] = True
            if st.form_submit_button(tr("try")):
                new = model.predict(row,forecast["personal"])
                html(comparison((tr("forecast"),tr("try")),forecast["result"]["scores"],new["scores"]))


def mostrar():
    if ss.pop("just_saved",False):
        st.toast(registre.T[ss.lang]["saved_msg"],icon="✅")
    day = registre.today()
    tomorrow = ss.db.prediction(ss.user,day+timedelta(days=1))
    current = ss.db.prediction(ss.user,day)
    if not tomorrow:
        if current:
            outcome(current,tr("today"))
            st.caption(tr("needtoday"))
        else:
            st.info(tr("empty"))
        go_button("log_now","home","cta",True)
        if current and current["result"].get("source_max")==4:
            st.caption(tr("scale_old"))
        st.caption(tr("medical"))
        return
    outcome(tomorrow,tr("tomorrow"))
    st.caption(tr("medical"))
    if ss.is_demo:
        st.button(tr("demo_next")+"  →",key="next_day",type="primary",width="stretch",on_click=registre.step_day)
    if current:
        entry = ss.db.entry(ss.user,day)
        if current["result"].get("source_max")==4:
            st.caption(tr("scale_old"))
        html(f'<div class="dm-card"><div class="dm-cap">{tr("today")} · {day:%d/%m}</div>'
             +comparison((tr("forecast"),tr("actual")),[current["fatigue"],current["peak"]],
                         [entry["fatigue"],entry["peak"]],True)+'</div>')
        go_button("to_data","dades","open_history")
    w = tomorrow["weather"]
    weather_card(w)
    if tomorrow["result"].get("source_max")==4:
        st.info(tr("scale_old")+" "+tr("confirm_old"))
        go_button("edit_entry","home","edit",True)
        return
    if ss.is_demo and w["source"]=="demo" and day==meteo.now().date():
        if st.button(tr("live"),key="demo_live",width="stretch"):
            fresh = meteo.forecast(meteo.city(),day)
            if fresh["source"]=="offline":
                st.warning(tr("apierror"))
            else:
                ss.db.save(ss.user,day,ss.db.entry(ss.user,day),fresh)
                st.rerun()
    if not ss.is_demo and (w["source"]=="offline" or w["place"]!=ss.db.profile(ss.user)["place"]["name"]):
        if st.button(tr("retry"),key="weather_retry",width="stretch"):
            fresh = registre.weather_for(day)
            if fresh["source"]=="offline" or day!=registre.today():
                st.warning(tr("apierror"))
            else:
                ss.db.save(ss.user,day,ss.db.entry(ss.user,day),fresh)
                st.rerun()
    reasons(tomorrow)
    explanation(tomorrow)
    simulator(tomorrow)
    go_button("edit_entry","home","edit")
