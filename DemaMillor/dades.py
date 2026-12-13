"""Historial con comparaciones por fecha objetivo y exportación de una sola cuenta."""
import base64
import csv
from datetime import date,timedelta
from html import escape
import io
import streamlit as st
import registre
from escala import MAX
from textos import tr
from components_ui import html, num, date_label, weather_card, comparison, summary, go_button

ss = st.session_state


def difference(record, key):
    a,b = record[key],record["predicted_"+key]
    return round(a-b,2) if a is not None and b is not None else None


def metric(rows,key):
    diffs = [abs(diff) for row in rows if (diff:=difference(row,key)) is not None]
    return len(diffs), round(sum(diffs)/len(diffs),2) if diffs else None


def safe_cell(value):
    # No ejecutar como fórmulas las notas al abrir un CSV en una hoja de cálculo.
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
        return "'"+value
    return value


def export(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out,lineterminator="\r\n")
    writer.writerow(["date","sleep","quality","fatigue","stress","activity","symptoms",
                     *["severity_"+s for s in registre.SYMPTOM_KEYS[:-1]],"peak","notes","saved_at",
                     "forecast_issued","forecast_created","predicted_fatigue","fatigue_minus_forecast",
                     "predicted_peak","peak_minus_forecast","weather_source","municipality",
                     "prev_max_c","forecast_max_c","change_c","forecast_min_c","mean_humidity_pct",
                     "rain_probability_pct","model_version","ms_type_at_forecast",
                     "scale_max","original_entry_max","original_forecast_max"])
    for row in reversed(rows):
        w,s = row["weather"] or {},row["symptom_severity"] or {}
        writer.writerow([row[k] for k in ("day","sleep","quality","fatigue","stress","activity")]
                        + ["|".join(row["symptoms"] or [])]
                        + [s.get(k) for k in registre.SYMPTOM_KEYS[:-1]]
                        + [row["peak"],safe_cell(row["notes"]),row["saved_at"],row["issued"],row["created_at"],
                           row["predicted_fatigue"],difference(row,"fatigue"),
                           row["predicted_peak"],difference(row,"peak"),w.get("source"),safe_cell(w.get("place")),
                           w.get("today_max"),w.get("forecast_max"),w.get("delta"),w.get("forecast_min"),
                           w.get("humidity"),w.get("rain"),(row["result"] or {}).get("version"),
                           (row["inputs"] or {}).get("ms_type"),MAX,row["source_max"],
                           row["result"].get("source_max",MAX) if row["result"] else None])
    return out.getvalue().encode("utf-8-sig")


def chart(rows,key):
    # El eje X usa días naturales. Se interrumpe la línea si falta un registro.
    pairs = [(date.fromisoformat(r["day"]),r) for r in reversed(rows)]
    start,end = pairs[0][0],pairs[-1][0]
    span = (end-start).days
    def x(d):
        return 234 if span==0 else 30+406*(d-start).days/span
    def y(v):
        return round(171-152*v/MAX,2)
    svg = ['<svg viewBox="0 0 464 210" xmlns="http://www.w3.org/2000/svg" font-family="Arial,sans-serif" font-size="13" fill="#62766f">']
    for i in range(0,MAX+1,2):
        svg += [f'<path d="M30 {y(i)}H436" stroke="#e1e9e4" stroke-dasharray="3 4"/>',
                f'<text x="7" y="{y(i)+4}">{i}</text>']
    ticks = min(5,span+1)
    for i in range(ticks):
        d = start + timedelta(days=round(span*i/max(1,ticks-1)))
        svg.append(f'<text x="{x(d):.1f}" y="198" text-anchor="middle">{d:%d/%m}</text>')
    for field,c,dash,fill in (("predicted_"+key,"#b9602a",'stroke-dasharray="5 5"',"#fff"),
                              (key,"#12614f","", "#12614f")):
        prev = None
        markers = []
        for d,r in pairs:
            value = r[field]
            if value is None:
                prev = None
                continue
            if prev and (d-prev[0]).days==1:
                svg.append(f'<path d="M{x(prev[0]):.1f} {y(prev[1]):.1f}L{x(d):.1f} {y(value):.1f}" '
                           f'{dash} stroke="{c}" stroke-width="2.8" stroke-linecap="round" fill="none"/>')
            size = 4 if span<=12 else 3 if span<=35 else 1.4
            markers.append(f'<circle cx="{x(d):.1f}" cy="{y(value):.1f}" r="{size}" stroke="{c}" stroke-width="2" fill="{fill}"/>')
            prev = (d,value)
        svg.extend(markers)
    svg.append("</svg>")
    img = base64.b64encode("".join(svg).encode()).decode()
    count,err = metric(rows,key)
    observed = [r[key] for r in rows if r[key] is not None]
    avg = num(sum(observed)/len(observed)) if observed else "—"
    short = tr("none_yet") if not count else tr("mae_hint")
    html(f'<section class="dm-card dm-chart"><div class="dm-legend"><span><i class="legend-real"></i>{tr("actual")}</span>'
         f'<span><i class="legend-estimate"></i>{tr("forecast")}</span></div>'
         f'<img width="100%" alt="{tr("trend")} · {tr(key)}" src="data:image/svg+xml;base64,{img}">'
         f'<div class="dm-stats"><div><span>{tr("matches")}</span><b>{count}</b></div>'
         f'<div><span>{tr("mae")}</span><b>{num(err)}</b></div>'
         f'<div><span>{tr("period_avg")}</span><b>{avg}<small> / {MAX}</small></b></div></div>' 
         f'<div class="dm-help">{short}</div></section>')


def status(r, today, key):
    if r["saved_at"] is None:
        return tr("pending" if r["day"]>=today.isoformat() else "skipped")
    if not r["issued"]:
        return tr("first")
    return tr(key)+" "+num(r[key])+" · "+tr("forecast")+" "+num(r["predicted_"+key])


def detail(row, today):
    t = registre.T[ss.lang]
    pre = [row["predicted_fatigue"],row["predicted_peak"]]
    obs = [row["fatigue"],row["peak"]]
    stamp = tr("issued",day=date_label(row["issued"],True)) if row["issued"] else tr("first")
    if not row["saved_at"]:
        stamp += " · "+status(row,today,'fatigue')
    html(f'<div class="dm-card"><div class="dm-cap">{stamp}</div>'
         +comparison((tr("forecast"),tr("actual")),pre,obs,True)+f'<div class="dm-help">{tr("signed")}</div></div>')
    if row["source_max"]==4 or (row["result"] or {}).get("source_max")==4:
        st.caption(tr("scale_old"))
    if row["saved_at"]:
        items = [(tr("sleep"),t["sleep_opts"][registre.SLEEP_KEYS.index(row["sleep"])])]
        items += [(tr(k),num(row[k])+f" / {MAX}") for k in ("quality","stress","activity")]
        labels = dict(zip(registre.SYMPTOM_KEYS,t["symptom_opts"]))
        symptoms = [labels[k]+(" · "+num(row["symptom_severity"][k])+f"/{MAX}" if k!="none" else "")
                    for k in row["symptoms"]]
        note = ('<div class="dm-cap">'+tr("notes")+'</div><div class="dm-note">'+escape(row["notes"])+'</div>'
                if row["notes"] else "")
        html(f'<div class="dm-card"><div class="dm-cap">{tr("detail")} · {date_label(row["day"],True)}</div>'
             +summary(items)+f'<div class="dm-cap">{tr("symptoms")}</div>'
             +'<div class="dm-note">'+escape("  ·  ".join(symptoms) or tr("unknown"))+'</div>'+note+'</div>')
    if row["weather"]:
        weather_card(row["weather"],historical=True)


def period_table(rows,key):
    with st.expander(tr("view_list")+" · "+tr(key)):
        headers = [tr("date"),tr("forecast"),tr("actual"),tr("diff")]
        body = []
        for r in rows:
            vals = (date_label(r["day"],True),num(r["predicted_"+key]),
                    num(r[key]),num(difference(r,key),True))
            body.append("<tr>"+"".join(f"<td>{v}</td>" for v in vals)+"</tr>")
        html('<div class="history-list"><table class="dm-table"><thead><tr>'
             +"".join(f"<th>{h}</th>" for h in headers)+"</tr></thead><tbody>"
             +"".join(body)+"</tbody></table></div>")
        st.caption(tr("signed"))


def mostrar():
    today = registre.today()
    rows = ss.db.history(ss.user)
    if not rows:
        st.info(tr("empty"))
        go_button("data_start","home","cta",True)
        return
    if not ss.db.entry(ss.user,today):
        go_button("data_log","home","cta",True)
    elif ss.is_demo:
        st.button(tr("demo_next")+"  →",key="next_data",on_click=registre.step_day,width="stretch")
    names = {k:tr(k) for k in ("week","month","all","fatigue","peak")}
    period = st.segmented_control(tr("window"),["week","month","all"],default="week",format_func=names.get,
                                  required=True,key="period",label_visibility="collapsed",width="stretch") or "week"
    lower = {"week":today-timedelta(days=6),"month":today-timedelta(days=29),"all":date.min}[period]
    filtered = [r for r in rows if lower.isoformat()<=r["day"]<=today.isoformat()]
    key = st.segmented_control(tr("trend"),["fatigue","peak"],default="fatigue",format_func=names.get,
                               label_visibility="collapsed",required=True,key="graph_target",width="stretch") or "fatigue"
    if filtered:
        chart(filtered,key)
        period_table(filtered,key)
        if key=="peak":
            st.caption(tr("peak_note"))
    else:
        st.info(tr("skipped"))
    # Todas las fechas, incluida mañana, siguen accesibles aunque el gráfico muestre 7 días.
    html('<div class="dm-section">'+tr("daily")+'</div>')
    options = {r["day"]:r for r in rows}
    initial = next((i for i,r in enumerate(rows) if r["saved_at"]),0)
    labels = {d:date_label(d,True)+"  ·  "+status(r,today,key) for d,r in options.items()}
    which = st.selectbox(tr("select"),list(options),index=initial,format_func=labels.get,
                         key="history_"+today.isoformat(),label_visibility="collapsed")
    detail(options[which],today)
    st.download_button(tr("export"),data=export(rows),file_name=f"dema_{today}.csv",
                       mime="text/csv",width="stretch",icon=":material/download:",on_click="ignore")
    st.caption(tr("export_note"))
    st.caption(tr("medical"))
