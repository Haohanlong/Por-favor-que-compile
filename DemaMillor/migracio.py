"""Importación local de la v1. La base original se abre solo para lectura."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from escala import RATINGS, MAX, from_old


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",",":"))


def _migrate_entry(db,r):
    severity = {k:from_old(v) for k,v in json.loads(r["severity"]).items()}
    db.execute("""INSERT INTO entries
        (email,day,sleep,quality,fatigue,stress,activity,symptoms,severity,peak,notes,saved_at,source_max)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,4)""",
        (r["email"],r["day"],r["sleep"],*[from_old(r[k]) for k in RATINGS],
         r["symptoms"],_json(severity),from_old(r["peak"]),r["notes"],r["saved_at"]))


def _migrate_forecast(db,r):
    info, inputs = json.loads(r["result"]),json.loads(r["inputs"])
    if info.get("version")!="dm-1.0":
        raise ValueError("Modelo de origen desconocido. Se ha cancelado la importación.")
    for key in (*RATINGS,"peak","fatigue_7d","peak_7d"):
        inputs[key] = from_old(inputs[key])
    for key in ("scores","base"):
        info[key] = [from_old(v) for v in info[key]]
    info["source_max"] = 4
    info["scale_max"] = MAX
    for item in info.get("scenarios",[]):
        if item[0] in RATINGS:
            item[1:3] = [from_old(v) for v in item[1:3]]
        item[3] = from_old(item[3])
    # La versión y el estado antiguo solo se conservan para trazabilidad.
    db.execute("""INSERT INTO forecasts VALUES(?,?,?,?,?,?,?,?,?,?)""",
               (r["email"],r["issued"],r["target"],r["created_at"],
                from_old(r["fatigue"]),from_old(r["peak"]),r["weather"],
                _json(inputs),_json(info),r["personal"]))


def initialize(db,schema,legacy=None):
    """El llamador mantiene una transacción. O se copia todo o no se copia nada."""
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version==2:
        return
    if version!=0 or db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='entries'").fetchone():
        raise ValueError("Usa una base nueva para la versión 2 y conserva dema.sqlite3 como origen.")
    # executescript haría COMMIT implícito antes de completar la migración.
    for statement in schema.split(";"):
        if statement.strip():
            db.execute(statement)
    if legacy and Path(legacy).is_file():
        with closing(sqlite3.connect(Path(legacy).resolve().as_uri()+"?mode=ro",uri=True)) as src:
            src.row_factory = sqlite3.Row
            src.execute("BEGIN")
            if src.execute("PRAGMA user_version").fetchone()[0]!=0:
                raise ValueError("Formato de origen inesperado")
            cols = "email,salt,digest,lang,ms_type,impact,active,edss_value,place,expenses"
            db.executemany(f"INSERT INTO accounts ({cols}) VALUES (?,?,?,?,?,?,?,?,?,?)",
                           src.execute(f"SELECT {cols} FROM accounts"))
            for entry in src.execute("SELECT * FROM entries"):
                _migrate_entry(db,entry)
            for forecast in src.execute("SELECT * FROM forecasts"):
                _migrate_forecast(db,forecast)
            for table in ("accounts","entries","forecasts"):
                query = f"SELECT COUNT(*) FROM {table}"
                if src.execute(query).fetchone()[0]!=db.execute(query).fetchone()[0]:
                    raise ValueError("Importación incompleta")
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Referencias incompletas")
    db.execute("PRAGMA user_version=2")
