"""Cuenta efímera con un calendario propio. No se toca el archivo de cuentas."""
from datetime import timedelta
import secrets
from diari import Diary
from generar import simulate
from model import SYMPTOMS

USER = "demo@exemple.invalid"


def dummy_weather(item, day):
    return dict(source="demo", place="Barcelona", day=day.isoformat(),
                target=(day+timedelta(days=1)).isoformat(), today_max=item["today_max"],
                forecast_max=item["forecast_max"], delta=item["delta"], humidity=item["humidity"],
                forecast_min=round(item["forecast_max"]-7,1), rain=None,
                collected=day.isoformat()+"T18:00:00")


def record(item):
    levels = {k:item["sev_"+k] for k in SYMPTOMS if item["sev_"+k]>0}
    return dict(sleep=item["sleep"],quality=item["quality"],fatigue=item["fatigue"],
                stress=item["stress"],activity=item["activity"],symptoms=list(levels) or ["none"],
                symptom_severity=levels,notes="")


def start(today,lang):
    db = Diary(":memory:")
    db.register(USER,secrets.token_hex(18),lang,dict(type="rrms",impact="moderate",active="unknown"))
    first = today-timedelta(days=21)
    series = simulate("DEMO","demo",4357,"rrms",n=21,first=first)
    for i,item in enumerate(series[:-1]):
        d = first+timedelta(days=i)
        db.save(USER,d,record(item),dummy_weather(item,d),stamp=d.isoformat()+"T18:00:00")
    return db
