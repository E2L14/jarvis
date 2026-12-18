# -*- coding: utf-8 -*-
"""Sources de données réelles : météo, news cyber, todo."""
import os, datetime, requests, feedparser
import config as cfg

JOURS = ["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"]
MOIS = ["","janvier","février","mars","avril","mai","juin","juillet","août",
        "septembre","octobre","novembre","décembre"]

def date_du_jour():
    n = datetime.datetime.now()
    return f"{JOURS[n.weekday()]} {n.day} {MOIS[n.month]}"

def meteo():
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={cfg.LATITUDE}&longitude={cfg.LONGITUDE}"
           "&current=temperature_2m,weather_code"
           "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Europe/Paris&forecast_days=1")
    codes = {0:"ciel dégagé",1:"plutôt dégagé",2:"partiellement nuageux",3:"couvert",
             45:"brouillard",48:"brouillard givrant",51:"bruine légère",53:"bruine",
             55:"bruine dense",61:"pluie faible",63:"pluie",65:"forte pluie",
             71:"neige faible",73:"neige",75:"forte neige",80:"averses",81:"averses",
             82:"fortes averses",95:"orage",96:"orage avec grêle"}
    try:
        d = requests.get(url, timeout=10).json()
        c = d["current"]; j = d["daily"]
        desc = codes.get(c["weather_code"], "temps variable")
        return (f"{desc}, actuellement {round(c['temperature_2m'])} degrés. "
                f"Aujourd'hui de {round(j['temperature_2m_min'][0])} "
                f"à {round(j['temperature_2m_max'][0])} degrés, "
                f"pluie {j['precipitation_probability_max'][0]} pour cent.")
    except Exception:
        return "météo indisponible pour le moment."

def news():
    titres = []
    for flux in cfg.FLUX_CYBER:
        try:
            f = feedparser.parse(flux)
            src = f.feed.get("title","source")[:25]
            for e in f.entries[:2]:
                titres.append((src, e.title.strip()))
        except Exception:
            continue
    return titres[:cfg.NB_NEWS]

def lire_todo():
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "todo.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return [l.strip() for l in f if l.strip() and not l.startswith("#")]
    return []
