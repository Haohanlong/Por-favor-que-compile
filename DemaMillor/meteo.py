"""La API solo recibe la localidad consultada o coordenadas municipales."""
from datetime import datetime, timedelta
from functools import lru_cache
import math
import os
import time
from zoneinfo import ZoneInfo
import requests

ZONE = "Europe/Madrid"
CITIES = {
    "Barcelona":(41.39,2.17), "Badalona":(41.45,2.25), "Girona":(41.98,2.82),
    "L’Hospitalet de Llobregat":(41.36,2.10), "Lleida":(41.62,.62),
    "Manresa":(41.73,1.83), "Mataró":(41.54,2.44), "Sabadell":(41.55,2.11),
    "Sant Cugat del Vallès":(41.47,2.08), "Tarragona":(41.12,1.25),
    "Terrassa":(41.56,2.01), "Vic":(41.93,2.25), "Madrid":(40.42,-3.70),
    "València":(39.47,-.38), "Palma":(39.57,2.65), "Sevilla":(37.39,-5.99)
}
FORECAST = "https://api.open-meteo.com/v1/forecast"
GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"


def now():
    return datetime.now(ZoneInfo(ZONE))


def city(name="Barcelona"):
    lat,lon = CITIES[name]
    return {"name":name, "lat":lat, "lon":lon}


def get(url, params):
    if os.getenv("DEMA_OFFLINE") == "1":
        raise requests.ConnectionError("offline")
    response = requests.get(url, params=params, timeout=(2.0,3.0))
    response.raise_for_status()
    return response.json()


def search(name, lang):
    name = name.strip()[:80]
    if len(name) < 2:
        return []
    payload = get(GEOCODE, dict(name=name, language=lang, count=8, format="json"))
    places = []
    for r in payload.get("results", []):
        label = ", ".join(dict.fromkeys(str(r[k]) for k in ("name","admin1","country") if r.get(k)))
        lat,lon = round(float(r["latitude"]),2),round(float(r["longitude"]),2)
        if label and -90 <= lat <= 90 and -180 <= lon <= 180:
            places.append({"name":label[:140], "lat":lat, "lon":lon})
    return places


def valid(value, low, high):
    return (isinstance(value,(int,float)) and not isinstance(value,bool)
            and math.isfinite(value) and low <= value <= high)


def parse(payload, today, place):
    """Empareja fechas locales explícitas, también si un día tiene 23 o 25 horas."""
    daily = payload["daily"]
    d0, d1 = today.isoformat(), (today + timedelta(days=1)).isoformat()
    i,j = daily["time"].index(d0),daily["time"].index(d1)
    t0,t1 = (daily["temperature_2m_max"][idx] for idx in (i,j))
    low = daily["temperature_2m_min"][j]
    if not all(valid(t,-90,65) for t in (t0,t1,low)) or low>t1:
        raise ValueError("Temperatura incompleta")
    rain_list = daily.get("precipitation_probability_max") or []
    rain = rain_list[j] if j<len(rain_list) else None
    hourly = payload.get("hourly") or {}
    values = [h for stamp,h in zip(hourly.get("time",[]) or [],hourly.get("relative_humidity_2m",[]) or [])
              if str(stamp)[:10]==d1 and valid(h,0,100)]
    return dict(source="open-meteo", place=place["name"], day=d0, target=d1,
                collected=now().isoformat(timespec="seconds"), today_max=t0, forecast_max=t1,
                forecast_min=low, delta=round(t1-t0,1), humidity=round(sum(values)/len(values)) if values else None,
                rain=round(rain) if valid(rain,0,100) else None)


@lru_cache(maxsize=256)
def _load(name,lat,lon,today,block):
    data = get(FORECAST, dict(latitude=lat, longitude=lon, timezone=ZONE, forecast_days=2,
                              daily="temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                              hourly="relative_humidity_2m", temperature_unit="celsius"))
    return parse(data,today,dict(name=name))


ERRORS = (requests.RequestException, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError)


def forecast(place,today):
    # Caché de 30 minutos solo para respuestas válidas, sin identidad ni datos sanitarios.
    try:
        return _load(place["name"],place["lat"],place["lon"],today,int(time.time()//1800)).copy()
    except ERRORS:
        return dict(source="offline",place=place["name"],day=today.isoformat(),
                    target=(today+timedelta(days=1)).isoformat(), collected=now().isoformat(timespec="seconds"))
