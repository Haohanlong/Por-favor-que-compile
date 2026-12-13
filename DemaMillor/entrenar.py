"""Entrena solamente con el CSV ficticio. No abre la base de las cuentas."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json
import numpy as np
import pandas as pd
from generar import DATA, generate
import model
from escala import MAX, MAX_CORRECTION, LEVELS, RATINGS
from bosque import Bosque


def ridge(z, residual, strength):
    reg = np.eye(z.shape[1]) * strength
    return np.linalg.solve(z.T @ z + reg, z.T @ residual)


def fit(x,z,y,train,kinds):
    trees = []
    for j in range(2):
        trees.append(Bosque(65,32,10,2612+j).fit(x[train],y[train,j]))
        print("Entrenado", model.TARGETS[j], flush=True)
    residual = y[train] - np.column_stack([t.predict(x[train]) for t in trees])
    weights = {"all":ridge(z[train],residual,100)}
    residual -= z[train] @ weights["all"]
    for k in model.TYPES[:3]:
        mask = kinds[train] == k
        weights[k] = ridge(z[train][mask],residual[mask],325)
    return trees, weights


def main():
    if not DATA.exists():
        generate()
    frame = pd.read_csv(DATA)
    assert frame.groupby("user_id").split.nunique().max() == 1
    assert (pd.to_datetime(frame.target_date) - pd.to_datetime(frame.date)).dt.days.eq(1).all()
    assert frame.groupby("user_id").ms_type.nunique().max() == 1
    for target in model.TARGETS:
        next_day = frame.groupby("user_id")[target].shift(-1)
        assert (next_day.isna() | next_day.eq(frame["next_"+target])).all()
    for key in (*RATINGS,"peak","next_peak","next_fatigue",*["sev_"+k for k in model.SYMPTOMS]):
        assert set(frame[key].unique()) == set(LEVELS), key
    assert (frame.filter(regex="^sev_").max(axis=1)==frame.peak).all()
    assert ((frame.sev_fatigue==0) | (frame.sev_fatigue==frame.fatigue)).all()
    assert frame.filter(regex="^sev_").gt(0).sum(axis=1).eq(frame.n_symptoms).all()
    assert frame.groupby("user_id").size().eq(100).all()
    x,z = model.features(frame)
    y = frame[["next_fatigue","next_peak"]].to_numpy()
    train = (frame.split=="train").to_numpy()
    kinds = frame.ms_type.to_numpy()
    trees, weights = fit(x,z,y,train,kinds)
    contents = dict(scale_max=MAX,version=model.VERSION, features=model.INPUTS, trees=[t.trees for t in trees],
                    adjustments={k:v.tolist() for k,v in weights.items()})
    model.FILE.write_text(json.dumps(contents,separators=(",",":")),encoding="utf-8")
    model.load.cache_clear()
    info = {"synthetic_only":True,"scale_max":MAX,"version":model.VERSION,"targets":model.TARGETS,
            "rows":len(frame),"profiles":frame.user_id.nunique(),
            "by_ms_type":frame.ms_type.value_counts().to_dict(),
            "partitions":frame.groupby("split").user_id.nunique().to_dict()}
    for part in ["val","test"]:
        mask = frame.split.eq(part).to_numpy()
        obs = y[mask]
        pred = model.base_scores(x[mask],z[mask],kinds[mask],*model.load())
        baseline = frame.loc[mask,["fatigue","peak"]].to_numpy()
        # Evaluación secuencial. Solo se puede aprender tras observar cada día.
        online = []
        prev = None
        for uid, d, b, actual in zip(frame.user_id[mask],z[mask],pred,obs):
            if uid != prev:
                state = model.initial()
            prev = uid
            xx = d[[0,1,4,9,10]]
            corr = np.clip([xx @ p["beta"] for p in state],-MAX_CORRECTION,MAX_CORRECTION)
            online.append(np.round((b+corr).clip(0,MAX),2))
            state = model.adapt(state,xx,b,actual)
        info[part] = {key:np.abs(obs-a).mean(axis=0).round(4).tolist()
                      for key,a in [("mae_repeat_today",baseline),("mae_base",pred),("mae_personal",online)]}
    model.FILE.with_name("resultats.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
