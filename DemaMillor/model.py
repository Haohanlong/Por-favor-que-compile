"""Bosques generales, regresión por grupo y adaptación recursiva por cuenta."""
from functools import lru_cache
import json
from pathlib import Path
import numpy as np
from bosque import Bosque
from escala import MAX, MID, MAX_CORRECTION

TYPES = ("rrms", "spms", "ppms", "unknown", "no_answer")
IMPACTS = ("mild", "moderate", "important", "very", "unsure")
SLEEP = ("lt5", "5_6", "6_7", "7_8", "gt8")
SYMPTOMS = ("fatigue", "dizzy", "pain", "weak", "vision", "walking")
FILE = Path(__file__).parent / "dades" / "model.json"
VERSION = "dm-2.0"
TARGETS = ("fatigue", "peak")
# Todos los valores están disponibles cuando se emite la previsión.
INPUTS = ("sleep", "quality", "fatigue", "stress", "activity", "peak", "n_symptoms",
          "fatigue_7d", "peak_7d", "ms_impact", "forecast_max", "delta", "humidity")


def features(frame):
    """Una ruta idéntica en inferencia y entrenamiento. No usa notas, edad ni identidad."""
    c = {k:np.asarray(frame[k]) for k in INPUTS}
    c["sleep"] = np.array([SLEEP.index(v) for v in c["sleep"]])
    c["ms_impact"] = np.array([{"mild":0,"moderate":1,"important":3,"very":4,"unsure":2}[v]
                               for v in c["ms_impact"]])
    for key in ("forecast_max", "delta", "humidity"):
        c[key] = c[key].astype(float)
    cols = dict(c)
    cols["forecast_max"] = np.digitize(c["forecast_max"], [7,12,16,19,22,25,27,30,33,36])
    cols["delta"] = np.digitize(c["delta"], [-8,-5,-3,-1.5,-.5,.5,1.5,3,5,8])
    cols["humidity"] = np.digitize(c["humidity"], [25,35,42,49,55,61,67,73,80,89])
    forest = np.rint(np.column_stack([cols[k] for k in INPUTS])).clip(0,MAX).astype(int)

    # La capa lineal conserva también las diferencias pequeñas de temperatura.
    heat = np.maximum(0,(c["forecast_max"] - 23)/10)
    detail = np.column_stack([np.ones(len(heat)), (c["fatigue"]-MID)/MID, (c["peak"]-MID)/MID,
                             (c["quality"]-MID)/MID, (c["stress"]-MID)/MID, (c["activity"]-MID)/MID,
                             (c["fatigue_7d"]-MID)/MID, (c["peak_7d"]-MID)/MID,
                             (c["forecast_max"]-20)/15, heat, c["delta"]/6,
                             (c["humidity"]-55)/40, heat*(c["humidity"]-55)/40])
    return forest, detail.clip(-2,2)


def base_scores(forest, detail, kinds, trees, adjustments):
    result = np.column_stack([tree.predict(forest) for tree in trees])
    result += detail @ np.array(adjustments["all"])
    kinds = np.asarray(kinds)
    for k in TYPES[:3]:
        mask = kinds == k
        result[mask] += detail[mask] @ np.array(adjustments[k])
    return result.clip(0,MAX)


@lru_cache(maxsize=1)
def load():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    if data.get("scale_max") != MAX or data["version"] != VERSION or data["features"] != list(INPUTS):
        raise ValueError("Modelo incompatible. Ejecuta entrenar.py")
    trees = []
    for nodes in data["trees"]:
        obj = Bosque()
        obj.trees, obj.num_features = nodes, len(INPUTS)
        trees.append(obj)
    return trees, data["adjustments"]


def calculate(row):
    x,z = features({k:[row[k]] for k in INPUTS})
    raw = base_scores(x,z,[row["ms_type"]],*load())[0]
    # Constante, fatiga, estrés, calor y variación térmica.
    personal_x = z[0,[0,1,4,9,10]].copy()
    if not row.get("weather_ok", True):
        personal_x[-2:] = 0
    return raw, personal_x


def initial():
    return [dict(beta=[0.0]*5, cov=np.diag([.2,.06,.06,.06,.06]).tolist(), n=0)
            for _ in TARGETS]


def adapt(prior, x, base, actual):
    """Mínimos cuadrados recursivos, un ajuste por resultado observado y cuenta.

    Cada paso aprende el residual respecto a la base fija. La innovación equivale
    a observado - (base + ajuste anterior). Se conserva la matriz de covarianza.
    """
    x = np.asarray(x, dtype=float)
    out = []
    for prev, b, y in zip(prior,base,actual):
        if y is None:
            out.append(prev)
            continue
        p = np.array(prev["cov"])
        beta = np.array(prev["beta"])
        gain = p @ x / (1.0 + x @ p @ x)
        beta += gain * (float(y) - float(b) - x @ beta)
        p -= np.outer(gain, x @ p)
        out.append(dict(beta=beta.tolist(), cov=p.tolist(), n=prev["n"]+1))
    return out


def scenarios(row,state,actual):
    """Sustituye una entrada cada vez, sin alterar los pesos personalizados."""
    refs = dict(quality=MID,stress=MID,activity=MID)
    if row["weather_ok"]:
        refs["forecast_max"] = 20
    keys = [k for k in refs if refs[k]!=row[k]]
    if not keys:
        return []
    variants = []
    for k in keys:
        alt = dict(row)
        if k=="forecast_max":
            alt["delta"] += refs[k]-alt[k]
        alt[k] = refs[k]
        variants.append(alt)
    xf,z = features({k:[r[k] for r in variants] for k in INPUTS})
    raw = base_scores(xf,z,[row["ms_type"]]*len(keys),*load())[:,0]
    personal = z[:,[0,1,4,9,10]].copy()
    if not row["weather_ok"]:
        personal[:,3:] = 0
    scores = (raw + np.clip(personal@state[0]["beta"],-MAX_CORRECTION,MAX_CORRECTION)).clip(0,MAX)
    effects = [(k,row[k],refs[k],round(float(value)-actual,2)) for k,value in zip(keys,scores)
               if abs(value-actual)>=.03]
    return sorted(effects,key=lambda item:abs(item[-1]),reverse=True)[:3]


def predict(row, state):
    base,x = calculate(row)
    corrections = np.clip([x @ np.array(p["beta"]) for p in state], -MAX_CORRECTION, MAX_CORRECTION)
    scores = (base + corrections).clip(0,MAX)
    results = [round(float(v),2) for v in scores]
    return dict(scale_max=MAX,base=base.tolist(), x=x.tolist(),scores=results,
                scenarios=scenarios(row,state,results[0]),n=[p["n"] for p in state],version=VERSION)
