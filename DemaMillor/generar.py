"""Generador reproducible para la hackathon. Todo es ficticio, incluidos los
patrones de cada grupo. No se asigna un orden de gravedad a los tipos de EM.
"""
import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path
from collections import deque
from escala import MAX, MID, rating as score
from model import TYPES, SLEEP, SYMPTOMS

SEED = 2601212
N_USERS = 1000
N_DAYS = 100
DATA = Path(__file__).parent / "dades" / "diari_sintetic.csv"

def clip(x, lo, hi):
    return max(lo, min(hi, x))


def synthetic_weather(rng, start, n):
    """Se genera primero la previsión y después la sorpresa del día siguiente."""
    center = rng.uniform(15, 24)
    swing = rng.uniform(7.5, 14.5)
    damp = rng.uniform(47, 76)
    anomaly = 0.0
    damp_anomaly = 0.0
    expected, actual = [], []
    for i in range(n + 1):
        day = start + timedelta(days=i)
        season = math.cos(2 * math.pi * (day.timetuple().tm_yday - 207) / 365.25)
        # El pronóstico de cada día se emite la víspera.
        front = rng.choice([-1, 1]) * rng.uniform(4, 8) if rng.random() < 0.045 else 0
        estimate = 0.69 * anomaly + rng.gauss(0, 1.65) + front
        moist = 0.58 * damp_anomaly + rng.gauss(0, 6)
        tm = center + swing * season
        hum = damp - 4.5 * season
        expected.append((round(clip(tm + estimate, -6, 44), 1),
                         round(clip(hum + moist - 1.1 * estimate, 18, 99))))
        anomaly = estimate + rng.gauss(0, 1.65)
        damp_anomaly = moist + rng.gauss(0, 5)
        actual.append((round(clip(tm + anomaly, -6, 44), 1),
                       round(clip(hum + damp_anomaly - 1.1 * anomaly, 15, 100))))
    return expected, actual


def simulate(uid, split, seed, kind, n=N_DAYS, first=None):
    r = random.Random(seed)
    normal = r.gauss
    start = first or date(2025, 1, 1) + timedelta(days=r.randrange(265))
    forecast, weather = synthetic_weather(r, start, n + 1)
    # Los perfiles son estables durante todo el seguimiento de cada persona.
    impact = r.choice(["mild", "moderate", "important", "very", "unsure"])
    profile = dict(ms_type=kind, ms_impact=impact, ms_active=r.choice(["active", "inactive", "unknown"]),
                   edss_value=r.randint(0,20)/2 if r.random()<.54 else None)
    profile["edss_known"] = "yes" if profile["edss_value"] is not None else "unknown"
    fatigue_base = r.uniform(1.6, 7.1) + {"mild":-.75, "moderate":-.25, "important":.25, "very":.75}.get(impact,0)
    # Parámetros ilustrativos permutados, para ejercitar las tres ramas del código.
    pattern = kind if kind in TYPES[:3] else r.choice(TYPES[:3])
    memory, response, sleep_weight = {
        "rrms":(.36, 1.25, .75), "spms":(.48, .75, 1), "ppms":(.24, 1, 1.25)
    }[pattern]
    impact_base = clip(0.67 * fatigue_base + normal(0.5, 1.25), 0.6, 7.9)
    rest_base = r.uniform(4.25, 8.6)
    load_base = r.uniform(1.75, 7.1)
    exercise_base = r.uniform(1.9, 7.0)
    sensitive_heat = response * r.uniform(.125, 2.95)
    sensitive_stress = r.uniform(0.09, 0.39)
    sensitive_rest = sleep_weight * r.uniform(0.10, 0.35)
    sensitive_effort = r.uniform(0.03, 0.36)
    heat_start = r.uniform(23, 31)
    f, impact = fatigue_base, impact_base
    load, rest, effort = load_base, rest_base, exercise_base
    residual = 0.0
    prev_temp = weather[0][0]
    days = []
    for i in range(n + 1):
        day = start + timedelta(days=i)
        weekend = int(day.weekday() >= 5)
        t, hum = weather[i]
        t_pred, hum_pred = forecast[i + 1]
        heat = max(0, (t - heat_start) / 8) * (1 + (hum - 55) / 100)
        jump = max(0, (t - prev_temp - 3) / 6)
        # Esta función define una simulación, no parámetros estimados de personas.
        rest_new = score(rest_base + 0.20 * (rest - rest_base) - 0.20 * (load - 4.0)
                         + 0.5 * weekend + normal(0, 2.05))
        load_new = score(load_base + 0.34 * (load - load_base) - 0.65 * weekend
                         + 0.16 * (MID - rest_new) + normal(0, 2.12))
        effort_new = score(exercise_base + 0.4 * weekend - 0.25 * (f - MID)
                           - 0.14 * max(effort - MID, 0) + normal(0, 2.4))
        # Persistencia, perfiles con respuestas distintas y variación no observada.
        shock = r.uniform(1.4, 4.1) if r.random() < 0.05 else 0
        residual = 0.45 * residual + normal(0, 0.725) + shock
        env = sensitive_heat * (heat + 0.32 * jump)
        strain = (sensitive_stress * (0.50 * load + 0.50 * load_new - 4.125)
                  + sensitive_rest * (5.875 - 0.5 * rest - 0.5 * rest_new)
                  + sensitive_effort * (0.7 * max(effort - MID, 0) + 0.3 * max(effort_new - MID, 0)))
        f_new = clip(fatigue_base + memory * (f - fatigue_base) + strain + 0.68 * env
                     + 0.65 * residual + normal(0, 1.4), 0, MAX)
        impact_new = clip(impact_base + 0.31 * (impact - impact_base)
                          + 0.30 * (f_new - fatigue_base) + 0.18 * (f - fatigue_base)
                          + 0.36 * env + 0.37 * strain + 0.45 * residual + normal(0, 1.4), 0, MAX)
        peak = score(impact_new + normal(0, .55))
        fatigue = score(f_new + normal(0, .55))
        severity = {k: 0 for k in SYMPTOMS}
        if peak > 0:
            keys = r.sample(SYMPTOMS, r.randint(1, min((peak+1)//2 + 1, len(SYMPTOMS))))
            for key in keys:
                severity[key] = r.randint(1, peak)
            severity[keys[0]] = peak
            # Al marcar fatiga se reutiliza la respuesta diaria. El máximo no cambia.
            if "fatigue" in keys:
                if fatigue==0 or fatigue>peak or (len(keys)==1 and fatigue!=peak):
                    replacement = next((k for k in SYMPTOMS if k not in keys),keys[1] if len(keys)>1 else None)
                    severity[replacement] = max(severity[replacement],severity["fatigue"])
                    severity["fatigue"] = 0
                else:
                    severity["fatigue"] = fatigue
                    if peak>fatigue and max(severity.values())<peak:
                        severity[next(k for k in keys if k!="fatigue")] = peak
        days.append(dict(user_id=uid, date=day.isoformat(), split=split, **profile,
                         sleep=SLEEP[clip(round(.256*rest_new + 1 + normal(0, .9)),0,len(SLEEP)-1)],
                         quality=rest_new, fatigue=fatigue, stress=load_new, activity=effort_new,
                         **{"sev_"+k:v for k,v in severity.items()}, peak=peak,
                         n_symptoms=sum(v>0 for v in severity.values()),
                         today_max=t, forecast_max=t_pred, delta=round(t_pred - t, 1),
                         humidity=hum_pred))
        f, impact = f_new, impact_new
        load, rest, effort = load_new, rest_new, effort_new
        prev_temp = t
    return days


def rows():
    rng = random.Random(SEED)
    for i in range(N_USERS):
        # 160/20/20 personas por opción, sin que una persona cambie de partición.
        split = "train" if i < 800 else ("val" if i < 900 else "test")
        days = simulate(f"SIM{i+1:04d}", split, rng.getrandbits(64), TYPES[i % len(TYPES)])
        history = deque(maxlen=7)
        for a,b in zip(days,days[1:]):
            history.append(a)
            yield dict(**a, days_7d=len(history),
                       fatigue_7d=round(sum(d["fatigue"] for d in history)/len(history),3),
                       peak_7d=round(sum(d["peak"] for d in history)/len(history),3),
                       target_date=b["date"], next_fatigue=b["fatigue"], next_peak=b["peak"])


def generate(path=DATA):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8", newline="") as out:
        for i,row in enumerate(rows()):
            if i == 0:
                writer = csv.DictWriter(out, list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
    print("Ejemplos sintéticos", N_USERS*N_DAYS, path)


if __name__ == "__main__":
    generate()
