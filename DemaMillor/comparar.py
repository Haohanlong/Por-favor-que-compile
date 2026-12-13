"""Misma población y objetivos, con dos resoluciones en las entradas.
Este experimento solo compara la resolución en los datos ficticios.
"""
import json
import numpy as np
import pandas as pd
from escala import RATINGS, MAX
from generar import DATA
from entrenar import fit
import model


def main():
    df = pd.read_csv(DATA)
    train = df.split.eq("train").to_numpy()
    val = df.split.eq("val").to_numpy()
    types = df.ms_type.to_numpy()
    y = df[["next_fatigue","next_peak"]].to_numpy()
    x,z = model.features(df)
    pred11 = model.base_scores(x[val],z[val],types[val],*model.load())
    # Misma persona e idéntico día, se redondean solo las respuestas disponibles.
    step = MAX / 4
    for key in (*RATINGS,"peak"):
        df[key] = (df[key]/step).round()*step
    for key in model.TARGETS:
        df[key+"_7d"] = df.groupby("user_id")[key].transform(
            lambda v:v.rolling(7,min_periods=1).mean().round(3))
    x,z = model.features(df)
    pred5 = model.base_scores(x[val],z[val],types[val],*fit(x,z,y,train,types))
    def mae(pred):
        return np.mean(np.abs(pred-y[val]),axis=0).round(4).tolist()
    result = dict(dataset="synthetic",split="val",profiles=int(df.user_id[val].nunique()),
                  rows=int(val.sum()),targets=model.TARGETS,scale_max=MAX,
                  mae_5_input_levels=mae(pred5),mae_11_input_levels=mae(pred11))
    DATA.with_name("comparacio.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)


if __name__=="__main__":
    main()
