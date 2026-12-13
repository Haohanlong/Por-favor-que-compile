"""Pruebas offline con cuentas efímeras. Ejecutar python -m unittest -v."""
import csv
import sqlite3
import json
from escala import LEVELS, MAX
from datetime import date,timedelta
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from diari import Diary
from dades import metric,export
import meteo
import model
import demo

DAY = date(2026,12,31)
ONE = timedelta(days=1)
EMAIL = "test@example.invalid"
PROFILE = dict(type="rrms",impact="moderate",edss_value=None,active="unknown")
ENTRY = dict(sleep="6_7",quality=2,fatigue=3,stress=1,activity=2,
             symptoms=["pain","dizzy"],symptom_severity={"pain":3,"dizzy":1},notes="=1+1")


def w(day):
    return dict(day=day.isoformat(),target=(day+ONE).isoformat(),place="Barcelona",
                source="demo",forecast_max=33,today_max=29,delta=4,humidity=74)


def payload():
    return {"daily":{"time":["2026-12-31","2027-01-01"],
                     "temperature_2m_max":[21.,25.5],"temperature_2m_min":[11,15],
                     "precipitation_probability_max":[5,8]},
            "hourly":{"time":["2026-12-31T23:00","2027-01-01T00:00","2027-01-01T01:00"],
                      "relative_humidity_2m":[93,50,60]}}


class Launch(unittest.TestCase):
    def test_wait_for_server(self):
        import iniciar
        with patch("iniciar.http.client.HTTPConnection") as client, patch("iniciar.webbrowser.open_new_tab") as op:
            conn = client.return_value
            conn.request.side_effect = [ConnectionRefusedError, None]
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = b"ok"
            iniciar.open_when_ready(8531)
            self.assertEqual(conn.close.call_count,2)
            op.assert_called_once_with("http://127.0.0.1:8531")


class Weather(unittest.TestCase):
    def setUp(self):
        meteo._load.cache_clear()

    def tearDown(self):
        meteo._load.cache_clear()

    def test_api_forecast_and_cache(self):
        with patch("meteo.get",return_value=payload()) as get:
            r = meteo.forecast(meteo.city(),DAY)
            self.assertEqual((r["delta"],r["humidity"],r["forecast_min"],r["rain"]),(4.5,55,15,8))
            self.assertEqual(r,meteo.forecast(meteo.city(),DAY))
            self.assertEqual(get.call_count,1)
            _,args = get.call_args.args
            self.assertEqual(set(args),{"latitude","longitude","forecast_days","timezone","temperature_unit","daily","hourly"})

    def test_incomplete(self):
        for bad in [{},None,{"daily":{}},payload()]:
            with patch("meteo.get",return_value=bad):
                self.assertEqual(meteo.forecast(meteo.city(),DAY+ONE)["source"],"offline")
        with patch.dict(os.environ,DEMA_OFFLINE="1"):
            self.assertEqual(meteo.forecast(meteo.city(),DAY)["source"],"offline")

    def test_barcelona_response(self):
        # Extracto de Open-Meteo para Barcelona, consultado el 12 de diciembre de 2026.
        hours = [83,82,82,82,82,81,80,81,81,80,72,66,63,60,61,63,65,70,77,80,86,85,79,79,
                 81,81,83,85,83,79,77,77,77,75,69,63,58,55,54,54,58,65,73,78,81,78,76,77]
        days = ["2026-12-12","2026-12-13"]
        data = {"daily":{"time":days,"temperature_2m_max":[14.9,15.6],"temperature_2m_min":[8.6,9.1],
                         "precipitation_probability_max":[0,0]},
                "hourly":{"time":[d+f"T{h:02d}:00" for d in days for h in range(24)],
                          "relative_humidity_2m":hours}}
        d = date.fromisoformat(days[0])
        r = meteo.parse(data,d,meteo.city())
        self.assertEqual((r["forecast_max"],r["delta"],r["humidity"],r["rain"]),(15.6,0.7,72,0))
        db = Diary(":memory:")
        self.addCleanup(db.close)
        db.register(EMAIL,"notreal","ca",PROFILE)
        db.save(EMAIL,d,ENTRY,r)
        stored = db.prediction(EMAIL,d+ONE)
        self.assertTrue(stored["inputs"]["weather_ok"])
        self.assertEqual(stored["inputs"]["delta"],.7)
        self.assertEqual(stored["weather"]["target"],days[1])

    def test_geocoding(self):
        with patch("meteo.get",return_value={"results":[dict(name="Reus",country="Espanya",latitude=41.15,longitude=1.11)]}):
            self.assertEqual(meteo.search("Reus","ca")[0]["name"],"Reus, Espanya")


class Calendar(unittest.TestCase):
    def setUp(self):
        self.db = Diary(":memory:")
        self.db.register(EMAIL,"notreal","ca",PROFILE)

    def tearDown(self):
        self.db.close()

    def test_types(self):
        result = []
        for k in model.TYPES:
            self.db.register(k,"example","ca",dict(PROFILE,type=k))
            a = self.db.save(k,DAY,ENTRY,w(DAY))
            self.assertEqual(self.db.prediction(k,DAY+ONE)["inputs"]["ms_type"],k)
            result.append(tuple(a["base"]))
        self.assertEqual(len(set(result[:3])),3)
        self.assertEqual(result[3],result[4])

    def test_learning_and_edits(self):
        db = self.db
        first = db.save(EMAIL,DAY,ENTRY,w(DAY))
        old = db.prediction(EMAIL,DAY+ONE)
        self.assertEqual(first["n"],[0,0])
        b = dict(ENTRY,fatigue=0,symptoms=["none"],symptom_severity={})
        second = db.save(EMAIL,DAY+ONE,b,w(DAY+ONE))
        self.assertEqual(second["n"],[1,1])
        self.assertLess(second["scores"][0],second["base"][0])
        self.assertEqual(db.save(EMAIL,DAY+ONE,b,w(DAY+ONE)),second)
        edit = db.save(EMAIL,DAY+ONE,dict(b,fatigue=10),w(DAY+ONE))
        self.assertEqual(edit["n"],[1,1])
        self.assertGreater(edit["scores"][0],edit["base"][0])
        self.assertEqual(old,db.prediction(EMAIL,DAY+ONE))
        self.assertEqual(len(db.history(EMAIL)),3)
        self.assertEqual(metric(db.history(EMAIL),"fatigue"),(1,round(abs(first["scores"][0]-10),2)))
        self.assertRaises(ValueError,db.save,EMAIL,DAY,ENTRY,w(DAY))

    def test_gaps_and_optional(self):
        self.db.save(EMAIL,DAY,ENTRY,w(DAY))
        skip = dict(ENTRY,symptoms=[],symptom_severity={})
        b = self.db.save(EMAIL,DAY+ONE,skip,w(DAY+ONE))
        self.assertEqual(b["n"],[1,0])
        c = self.db.save(EMAIL,DAY+ONE*3,ENTRY,w(DAY+ONE*3))
        self.assertEqual(c["n"],[1,0])
        self.assertEqual(metric(self.db.history(EMAIL),"peak"),(0,None))

    def test_all_scores_storage_and_validation(self):
        for v in LEVELS:
            entry = dict(ENTRY,quality=v,fatigue=v,stress=v,activity=v,
                         symptoms=["pain"],symptom_severity={"pain":v})
            d = DAY+v*ONE
            outcome = self.db.save(EMAIL,d,entry,w(d))
            r = self.db.entry(EMAIL,d)
            self.assertEqual([r[k] for k in ("quality","fatigue","stress","activity","peak")],[v]*5)
            self.assertTrue(all(0<=p<=MAX for p in outcome["scores"]))
            self.assertEqual(outcome["n"],[v,v])
        for bad in (-1,11,True,3.5,None):
            for k in ("quality","fatigue","stress","activity"):
                self.assertRaises(ValueError,self.db.save,EMAIL,d,{**entry,k:bad},w(d))
            self.assertRaises(ValueError,self.db.save,EMAIL,d,dict(entry,symptom_severity={"pain":bad}),w(d))
        self.assertRaises(sqlite3.IntegrityError,self.db.conn.execute,"UPDATE entries SET fatigue=11")

    def test_import_v1_preserves_account_and_forecast(self):
        with tempfile.TemporaryDirectory() as folder:
            old = Path(folder)/"dema.sqlite3"
            new = Path(folder)/"dema_v2.sqlite3"
            self.db.put_expenses(EMAIL,{"test":25})
            self.db.save(EMAIL,DAY,ENTRY,w(DAY))
            src = sqlite3.connect(old)
            self.db.conn.backup(src)
            src.execute("PRAGMA user_version=0")
            src.execute("CREATE TABLE old_entries AS SELECT email, day, sleep, quality, fatigue, stress, activity, symptoms, severity, peak, notes, saved_at FROM entries")
            src.execute("DROP TABLE entries")
            src.execute("ALTER TABLE old_entries RENAME TO entries")
            info = {"base":[2.4,1.4],"scores":[2.3,1.25],"scenarios":[["forecast_max",33,20,-.5],["stress",1,2,.1]],
                    "version":"dm-1.0","n":[0,0],"x":[1,0,0,0,0]}
            src.execute("UPDATE forecasts SET result=?,fatigue=2.3,peak=1.25",(json.dumps(info),))
            src.commit()
            src.close()
            original = old.read_bytes()
            db = Diary(new,legacy=old)
            try:
                self.assertEqual(db.login(EMAIL,"notreal"),"ca")
                self.assertEqual(db.expenses(EMAIL),{"test":25})
                self.assertEqual(db.entry(EMAIL,DAY)["fatigue"],7.5)
                self.assertEqual(db.entry(EMAIL,DAY)["symptom_severity"]["pain"],7.5)
                issued = db.prediction(EMAIL,DAY+ONE)
                self.assertEqual(issued["fatigue"],5.75)
                self.assertEqual(issued["peak"],3.125)
                self.assertEqual(issued["inputs"]["forecast_max"],33)
                self.assertEqual(issued["result"]["scenarios"][0],["forecast_max",33,20,-1.25])
                self.assertEqual(issued["result"]["scenarios"][1],["stress",2.5,5,.25])
                self.assertEqual(db.save(EMAIL,DAY+ONE,dict(ENTRY,fatigue=10),w(DAY+ONE))["n"],[1,1])
                self.assertEqual(db.prediction(EMAIL,DAY+ONE),issued)
                self.assertEqual(db.conn.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            finally:
                db.close()
            db = Diary(new,legacy=old)
            self.assertEqual(len(db.history(EMAIL)),3)
            db.close()
            self.assertEqual(old.read_bytes(),original)

    def test_isolation_csv_and_rollback(self):
        db = self.db
        db.save(EMAIL,DAY,ENTRY,w(DAY))
        db.register("b","aaaaaa","es",PROFILE)
        db.put_expenses(EMAIL,{"test":2})
        self.assertEqual(db.expenses("b"),{})
        self.assertEqual(db.history("b"),[])
        self.assertIsNone(db.login(EMAIL,"bad"))
        with patch("model.predict",side_effect=ValueError("test")):
            self.assertRaises(ValueError,db.save,EMAIL,DAY+ONE,ENTRY,w(DAY+ONE))
        self.assertIsNone(db.entry(EMAIL,DAY+ONE))
        data = list(csv.DictReader(io.StringIO(export(db.history(EMAIL)).decode("utf-8-sig"))))
        self.assertEqual(data[0]["notes"],"'=1+1")
        self.assertEqual(data[1]["date"],"2027-01-01")
        self.assertEqual(data[1]["severity_pain"],"")
        self.assertEqual(data[0]["severity_pain"],"3")
        self.assertNotIn("email",data[0])
        self.assertNotIn(None,data[0])

    def test_weather_changes_prediction(self):
        a = self.db.save(EMAIL,DAY,ENTRY,w(DAY))
        b = self.db.save(EMAIL,DAY,ENTRY,dict(w(DAY),forecast_max=17,delta=-12))
        self.assertNotEqual(a["scores"],b["scores"])
        self.assertRaises(ValueError,self.db.save,EMAIL,DAY,ENTRY,w(DAY+ONE))


class Screens(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ,DEMA_DB=str(Path(tmp.name)/"test.db"),DEMA_OFFLINE="1")
        env.start()
        self.addCleanup(env.stop)
        self.a = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=30).run()
        self.addCleanup(self.close_db)

    def close_db(self):
        if "db" in self.a.session_state:
            self.a.session_state["db"].close()

    def click(self,key):
        self.a.button(key=key).click().run()
        self.assertFalse(self.a.exception, str(self.a.exception))

    def group(self,key):
        return next(v for v in self.a.get("button_group") if v.key==key)

    def enter(self,level=3):
        a = self.a
        a.get("button_group")[0].select("7_8")
        self.a.select_slider(key="fatigue").set_value(level)
        self.a.select_slider(key="quality").set_value(10)
        self.a.select_slider(key="activity").set_value(5)
        self.a.select_slider(key="stress").set_value(0)
        self.group("symptoms").select("pain").run()
        self.a.select_slider(key="sev_pain").set_value(2)
        a.text_area(key="notes").input("Prova <b> & 2")
        self.click("btn_save")
        self.assertEqual(a.session_state["page"],"prediccio")

    def test_demo_cycle(self):
        a = self.a
        self.click("demo")
        db = a.session_state["db"]
        day = a.session_state["demo_day"]
        self.assertEqual(len(db.history(demo.USER)),22)
        self.click("data_log")
        self.enter()
        first = db.prediction(demo.USER,day+ONE)
        self.click("edit_entry")
        self.assertEqual(a.text_area(key="notes").value,"Prova <b> & 2")
        self.assertEqual(self.a.select_slider(key="sev_pain").value,2)
        self.assertEqual(a.get("button_group")[0].value,"7_8")
        self.click("btn_save")
        self.click("next_day")
        self.assertIsNone(a.get("button_group")[0].value)
        self.enter(1)
        self.click("to_data")
        self.assertEqual(db.prediction(demo.USER,day+ONE),first)
        self.assertEqual(db.prediction(demo.USER,day+ONE*2)["result"]["n"],[22,22])
        a.get("button_group")[0].select("all")
        a.get("button_group")[1].select("peak").run()
        self.assertFalse(a.exception)
        self.click("nav_3")
        a.number_input(key="dsp_presupuesto_input").set_value(500.0).run()
        self.assertEqual(db.expenses(demo.USER)["presupuesto"],500.0)
        self.click("nav_2")
        self.click("logout")
        self.assertIsNone(a.session_state["user"])

    def test_unsaved_entry_between_tabs(self):
        a = self.a
        self.click("demo")
        self.click("data_log")
        a.get("button_group")[0].select("5_6")
        self.a.select_slider(key="fatigue").set_value(4)
        a.text_area(key="notes").input("Borrador").run()
        self.click("nav_2")
        self.click("nav_0")
        self.assertEqual(self.a.select_slider(key="fatigue").value,4)
        self.assertEqual(a.text_area(key="notes").value,"Borrador")
        self.assertEqual(a.get("button_group")[0].value,"5_6")
        self.assertIsNone(a.session_state["db"].entry(demo.USER,a.session_state["demo_day"]))

    def test_slider_zero_not_missing_and_symptom_exclusivity(self):
        self.click("demo")
        self.click("data_log")
        self.group("sleep").select("6_7")
        for key in ("quality","fatigue","stress","activity"):
            scale = self.a.select_slider(key=key)
            self.assertIsNone(scale.value)
            self.assertEqual(scale.options,["—",*[str(v) for v in LEVELS]])
            if key!="activity":
                scale.set_value(0)
        self.click("btn_save")
        self.assertTrue(self.a.warning)
        self.a.select_slider(key="activity").set_value(10)
        self.group("symptoms").select("none").run()
        self.group("symptoms").select("pain").run()
        self.assertEqual(self.group("symptoms").value,["pain"])
        self.click("btn_save")
        self.assertTrue(self.a.warning)
        self.group("symptoms").select("none").run()
        self.assertEqual(self.group("symptoms").value,["none"])
        self.group("symptoms").select("fatigue").run()
        self.group("symptoms").select("pain").run()
        self.a.select_slider(key="sev_pain").set_value(10)
        self.click("btn_save")
        self.assertEqual(self.a.session_state["page"],"prediccio")
        h = self.a.session_state["db"].history(demo.USER)
        self.assertEqual(h[1]["symptom_severity"],{"fatigue":0,"pain":10})
        self.assertEqual(h[1]["fatigue"],0)
        self.assertEqual(h[1]["peak"],10)
        self.assertEqual(h[0]["inputs"]["activity"],10)
        self.assertEqual(h[0]["inputs"]["quality"],0)
        self.click("edit_entry")
        self.assertEqual(self.a.select_slider(key="fatigue").value,0)
        self.assertEqual(self.a.select_slider(key="sev_pain").value,10)
        self.click("nav_2")
        self.assertTrue(any("10/10" in m.value for m in self.a.markdown))
        rows=list(csv.DictReader(io.StringIO(export(h).decode("utf-8-sig"))))
        self.assertEqual(rows[-2]["scale_max"],"10")
        self.assertEqual(rows[-2]["activity"],"10")
        self.assertEqual(rows[-2]["fatigue"],"0")

    def test_drag_every_level(self):
        self.click("demo")
        self.click("data_log")
        self.group("symptoms").select("pain").run()
        keys = ("quality","fatigue","stress","activity","sev_pain")
        self.assertEqual(len(self.a.select_slider),len(keys))
        self.assertTrue(all(self.a.select_slider(key=k).value is None for k in keys))
        for value in LEVELS:
            for k in keys:
                self.a.select_slider(key=k).set_value(value)
            self.a.run()
            self.assertFalse(self.a.exception)
            self.assertTrue(all(self.a.session_state[k]==value for k in keys))

    def test_weather_from_demo(self):
        a = self.a
        self.click("demo")
        self.click("data_log")
        self.enter()
        day = a.session_state["demo_day"]
        data = payload()
        data["daily"]["time"] = [day.isoformat(),(day+ONE).isoformat()]
        meteo._load.cache_clear()
        self.addCleanup(meteo._load.cache_clear)
        with patch("meteo.get",return_value=data):
            self.click("demo_live")
        forecast = a.session_state["db"].prediction(demo.USER,day+ONE)
        self.assertEqual(forecast["weather"]["source"],"open-meteo")
        self.assertEqual(forecast["inputs"]["delta"],4.5)
        self.assertEqual(forecast["result"]["n"],[21,21])

    def test_signup_login_and_return(self):
        a = self.a
        a.radio(key="language").set_value("es").run()
        self.click("btn_continue")
        self.click("btn_to_register")
        a.text_input(key="register_email").input(EMAIL)
        a.text_input(key="register_pwd").input("example")
        a.text_input(key="register_pwd2").input("example")
        for key,value in dict(ms_type="ppms",ms_impact="mild",ms_edss="yes",ms_active="active").items():
            a.radio(key=key).set_value(value)
        a.run()
        a.slider(key="ms_edss_val").set_value(2.5)
        a.selectbox(key="initial_city").select("Girona")
        self.click("btn_register")
        self.assertEqual(a.session_state["db"].profile(EMAIL)["place"]["name"],"Girona")
        self.assertEqual(a.session_state["db"].profile(EMAIL)["edss_value"],2.5)
        self.click("nav_2")
        self.click("data_start")
        self.click("btn_save")
        self.assertTrue(a.warning)
        self.enter()
        self.click("nav_2")
        self.click("logout")
        a.text_input(key="login_email").input(EMAIL)
        a.text_input(key="login_pwd").input("example")
        self.click("btn_login")
        self.assertEqual(self.a.select_slider(key="fatigue").value,3)
        self.assertEqual(a.session_state["lang"],"es")
        self.click("nav_1")
        self.assertTrue(any("Sin previsión meteorológica" in m.value for m in a.markdown))
        self.click("logout")

    def test_other_languages(self):
        for language in ("en","zh"):
            self.a.radio(key="language").set_value(language).run()
            self.click("demo")
            self.click("nav_3")
            self.click("nav_1")
            self.click("nav_2")
            self.click("logout")
            self.click("back_lang")


if __name__=="__main__":
    unittest.main()
