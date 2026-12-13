"""Persistencia local de cada cuenta. Las predicciones se indexan por día objetivo."""
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import hashlib
import json
import os
import secrets
import sqlite3

import meteo
import model
from escala import MAX, MID, RATINGS
from migracio import initialize

ROOT = Path(__file__).resolve().parent
SCHEMA = (ROOT / "dades" / "esquema.sql").read_text(encoding="utf-8")


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",",":"))


def digest(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),salt.encode(),600000).hex()


def severity(record):
    keys = record["symptoms"]
    if not keys:
        return None  # dejar en blanco y marcar que no hubo síntomas son respuestas distintas
    if keys == ["none"]:
        return 0
    return max(record["symptom_severity"][k] for k in keys)


def validate(r):
    s = r["symptoms"]
    if (r["sleep"] not in model.SLEEP or len(s)!=len(set(s)) or
        ("none" in s and len(s)!=1) or set(s)-set(model.SYMPTOMS)-{"none"} or
        set(r["symptom_severity"])!=set(s)-{"none"} or len(r["notes"])>3000):
        raise ValueError("Registro incompleto")
    for value in [r[k] for k in RATINGS]+list(r["symptom_severity"].values()):
        if type(value) is not int or not 0<=value<=MAX:
            raise ValueError("Escala 0–10")


def unpack(row):
    if row is None:
        return None
    obj = dict(row)
    for k in ("symptoms","symptom_severity","inputs","result","personal","weather","place"):
        if k in obj and obj[k] is not None:
            obj[k] = json.loads(obj[k])
    return obj


class Diary:
    def __init__(self,path=None,legacy=None):
        if path is None:
            path = os.environ.get("DEMA_DB") or ROOT/"privat"/"dema_v2.sqlite3"
            if not os.environ.get("DEMA_DB") and legacy is None:
                legacy = ROOT/"privat"/"dema.sqlite3"
        if str(path)!=":memory:":
            Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.conn = sqlite3.connect(path,timeout=8,isolation_level=None,check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        try:
            if self.conn.execute("PRAGMA user_version").fetchone()[0]!=2:
                with self.transaction():
                    initialize(self.conn,SCHEMA,legacy)
        except BaseException:
            self.close()
            raise

    @contextmanager
    def transaction(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def close(self):
        self.conn.close()

    def register(self,email,password,lang,profile,city_name="Barcelona"):
        email = email.strip().lower()
        if not email or len(password)<6 or lang not in ("ca","es","en","zh"):
            raise ValueError("Datos incorrectos")
        edss = profile.get("edss_value")
        if (profile["type"] not in model.TYPES or profile["impact"] not in model.IMPACTS or
            profile["active"] not in ("active","inactive","unknown") or
            (edss is not None and (not 0<=edss<=10 or edss*2!=int(edss*2)))):
            raise ValueError("Perfil incorrecto")
        salt = secrets.token_hex(16)
        cursor = self.conn.execute("""INSERT INTO accounts
           (email,salt,digest,lang,ms_type,impact,active,edss_value,place) VALUES (?,?,?,?,?,?,?,?,?)
           ON CONFLICT(email) DO NOTHING""",
           (email,salt,digest(password,salt),lang,profile["type"],profile["impact"],
            profile["active"],edss,dump(meteo.city(city_name))))
        return cursor.rowcount == 1

    def login(self,email,password):
        row = self.conn.execute("SELECT salt,digest,lang FROM accounts WHERE email=?",
                                (email.strip().lower(),)).fetchone()
        if row and secrets.compare_digest(row["digest"],digest(password,row["salt"])):
            return row["lang"]
        return None

    def profile(self,email):
        return unpack(self.conn.execute("""SELECT ms_type,impact,active,edss_value,lang,place
                                       FROM accounts WHERE email=?""",(email,)).fetchone())

    def settings(self,email,place,lang):
        if not (-90<=place["lat"]<=90 and -180<=place["lon"]<=180 and lang in ("ca","es","en","zh")):
            raise ValueError("Preferencias")
        self.conn.execute("UPDATE accounts SET place=?,lang=? WHERE email=?",(dump(place),lang,email))

    def expenses(self,email):
        row = self.conn.execute("SELECT expenses FROM accounts WHERE email=?",(email,)).fetchone()
        return json.loads(row[0]) if row and row[0] else {}

    def put_expenses(self,email,obj):
        self.conn.execute("UPDATE accounts SET expenses=? WHERE email=?",(dump(obj),email))

    def entry(self,email,day):
        return unpack(self.conn.execute("""SELECT *,severity AS symptom_severity FROM entries
                                         WHERE email=? AND day=?""",(email,day.isoformat())).fetchone())

    def prediction(self,email,target):
        return unpack(self.conn.execute("SELECT * FROM forecasts WHERE email=? AND target=?",
                                        (email,target.isoformat())).fetchone())

    def history(self,email):
        # Incluye días con registro, predicciones pendientes y días omitidos.
        sql = """WITH days(d) AS (SELECT day FROM entries WHERE email=:u UNION
                                  SELECT target FROM forecasts WHERE email=:u)
                 SELECT days.d AS day,e.sleep,e.quality,e.fatigue,e.stress,e.activity,e.symptoms,
                        e.severity AS symptom_severity,e.peak,e.notes,e.saved_at,e.source_max,
                        f.issued,f.created_at,f.fatigue AS predicted_fatigue,f.peak AS predicted_peak,
                        f.weather,f.result,f.inputs
                 FROM days LEFT JOIN entries e ON e.email=:u AND e.day=days.d
                           LEFT JOIN forecasts f ON f.email=:u AND f.target=days.d
                 ORDER BY days.d DESC"""
        return [unpack(r) for r in self.conn.execute(sql,{"u":email})]

    def _learning(self,email,day,record):
        # Volver a guardar hoy parte SIEMPRE del estado anterior al día actual.
        # Si se saltó un día, se conserva lo aprendido sin inventar una etiqueta.
        prev = self.conn.execute("""SELECT target,result,personal FROM forecasts
            WHERE email=? AND target<=? ORDER BY target DESC LIMIT 1""",(email,day.isoformat())).fetchone()
        if not prev:
            return model.initial()
        state = json.loads(prev["personal"])
        result = json.loads(prev["result"])
        if result["version"] != model.VERSION:
            # Al cambiar de modelo, se reconstruye solo el ajuste del usuario.
            # Se utilizan las entradas disponibles al emitir cada previsión.
            # Las predicciones históricas mostradas quedan intactas.
            state = model.initial()
            pairs = self.conn.execute("""SELECT f.inputs,e.fatigue,e.peak
                FROM forecasts f JOIN entries e ON f.email=e.email AND f.target=e.day
                WHERE f.email=? AND f.target<=? ORDER BY f.target""",(email,day.isoformat()))
            for pair in pairs:
                base,x = model.calculate(json.loads(pair["inputs"]))
                state = model.adapt(state,x,base,[pair["fatigue"],pair["peak"]])
            return state
        if prev["target"] == day.isoformat():
            state = model.adapt(state,result["x"],result["base"],[record["fatigue"],severity(record)])
        return state

    def _inputs(self,email,day,record,weather):
        p = self.profile(email)
        stats = self.conn.execute("""SELECT COUNT(*),AVG(fatigue),AVG(peak) FROM entries
              WHERE email=? AND day BETWEEN ? AND ?""",
              (email,(day-timedelta(days=6)).isoformat(),day.isoformat())).fetchone()
        peak = severity(record)
        ok = weather["source"] in ("open-meteo","demo")
        # La imputación es interna. Nunca se muestra como un dato observado.
        return dict(ms_type=p["ms_type"],ms_impact=p["impact"],sleep=record["sleep"],
                    quality=record["quality"],fatigue=record["fatigue"],stress=record["stress"],
                    activity=record["activity"],peak=peak if peak is not None else (stats[2] if stats[2] is not None else MID),
                    n_symptoms=len(record["symptom_severity"]),days_7d=stats[0],fatigue_7d=round(stats[1],3),
                    peak_7d=round(stats[2],3) if stats[2] is not None else MID,weather_ok=ok,
                    forecast_max=weather["forecast_max"] if ok else 20,
                    delta=weather["delta"] if ok else 0,
                    humidity=weather["humidity"] if ok and weather.get("humidity") is not None else 55)

    def save(self,email,day,record,weather,stamp=None):
        validate(record)
        d = day.isoformat()
        target = (day+timedelta(days=1)).isoformat()
        if weather["day"]!=d or weather["target"]!=target:
            raise ValueError("El pronóstico pertenece a otro día")
        when = stamp or meteo.now().isoformat(timespec="seconds")
        with self.transaction():
            if self.conn.execute("SELECT 1 FROM entries WHERE email=? AND day>? LIMIT 1",(email,d)).fetchone():
                raise ValueError("No se pueden cambiar días anteriores")
            self.conn.execute("""INSERT INTO entries
                (email,day,sleep,quality,fatigue,stress,activity,symptoms,severity,peak,notes,saved_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(email,day) DO UPDATE SET sleep=excluded.sleep,quality=excluded.quality,
                fatigue=excluded.fatigue,stress=excluded.stress,activity=excluded.activity,
                symptoms=excluded.symptoms,severity=excluded.severity,peak=excluded.peak,
                notes=excluded.notes,saved_at=excluded.saved_at,source_max=excluded.source_max""",
                (email,d,record["sleep"],record["quality"],record["fatigue"],record["stress"],record["activity"],
                 dump(record["symptoms"]),dump(record["symptom_severity"]),severity(record),record["notes"],when))
            state = self._learning(email,day,record)
            row = self._inputs(email,day,record,weather)
            result = model.predict(row,state)
            self.conn.execute("""INSERT INTO forecasts VALUES(?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(email,target) DO UPDATE SET created_at=excluded.created_at,
                fatigue=excluded.fatigue,peak=excluded.peak,weather=excluded.weather,
                inputs=excluded.inputs,result=excluded.result,personal=excluded.personal""",
                (email,d,target,when,*result["scores"],dump(weather),dump(row),dump(result),dump(state)))
        return result
