# -*- coding: utf-8 -*-
import sys, subprocess, datetime, shutil, textwrap, os, random
import requests, feedparser
import config as cfg

JOURS = ["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"]
MOIS = ["","janvier","février","mars","avril","mai","juin","juillet","août",
        "septembre","octobre","novembre","décembre"]

import re
def pour_la_voix(texte):
    """Transforme le texte écrit en texte prononçable proprement."""
    t = texte
    t = t.replace("°C", " degrés").replace("°", " degrés")
    t = re.sub(r"(\d+)\s*%", r"\1 pour cent", t)
    t = t.replace("%", " pour cent")
    t = re.sub(r"[•\-–—│─*#>«»\"]", " ", t)   # puces, tirets, symboles
    t = re.sub(r"\[[^\]]*\]", "", t)            # [CERT-FR], [Màj], etc.
    t = t.replace("CVE", "C.V.E.")
    t = re.sub(r"\([^)]*\)", "", t)               # (s), (IA désactivée)...
    t = re.sub(r"\s+", " ", t).strip()
    return t

def parler(texte):
    if not cfg.LIRE_A_VOIX_HAUTE or "--silencieux" in sys.argv:
        return
    import os
    base = os.path.dirname(os.path.abspath(__file__))
    wav = os.path.join(base, ".jarvis_voix.wav")
    try:
        texte = pour_la_voix(texte)
        subprocess.run(["piper","--model",cfg.VOIX_PIPER,"--data-dir",
                        os.path.join(base,"voix"),"--output_file",wav],
                       input=texte, text=True, timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        subprocess.run(["mpv","--no-terminal",wav], stderr=subprocess.DEVNULL, timeout=120)
    except Exception:
        if shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng","-v","fr","-s","150",texte], stderr=subprocess.DEVNULL)

def section(titre):
    print(f"\n\033[96m{titre}\033[0m\n{'─'*len(titre)}")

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
        desc = codes.get(c["weather_code"],"temps variable")
        return (f"{desc}, actuellement {round(c['temperature_2m'])}°C. "
                f"Aujourd'hui de {round(j['temperature_2m_min'][0])} "
                f"à {round(j['temperature_2m_max'][0])}°C, "
                f"pluie {j['precipitation_probability_max'][0]}%.")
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
    p = os.path.expanduser("~/projets/jarvis/todo.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return [l.strip() for l in f if l.strip() and not l.startswith("#")]
    return []

def resume_ia(date_txt, meteo_txt, news_list, todo):
    if not cfg.UTILISER_IA or "--sans-ia" in sys.argv:
        return None
    if not shutil.which("ollama"):
        return None
    news_txt = " ; ".join(t for _,t in news_list) or "rien"
    todo_txt = " ; ".join(todo) or "rien de noté"
    prompt = (f"Tu es JARVIS, l'assistant personnel de {cfg.NOM}, étudiant en cybersécurité. "
              f"Fais un briefing matinal court (3 phrases max), ton classe et motivant, en français. "
              f"On est {date_txt}. Météo : {meteo_txt} "
              f"News cyber : {news_txt}. Tâches du jour : {todo_txt}. "
              f"Termine par une phrase d'encouragement.")
    try:
        r = subprocess.run(["ollama","run",cfg.MODELE_IA,prompt],
                           capture_output=True, text=True, timeout=120)
        return r.stdout.strip()
    except Exception:
        return None

def projet_du_jour():
    idees = [
        "Automatiser une tâche répétitive avec un script Python.",
        "Écrire une règle de détection Wazuh pour une attaque connue.",
        "Durcir un serveur Debian selon les recommandations de l'ANSSI.",
        "Créer un petit outil CLI qui scanne ton lab et sort un rapport.",
        "Documenter un writeup propre sur GitHub pour ton portfolio.",
        "Tester un playbook Ansible sur une VM du lab.",
        "Analyser des logs avec pandas dans un notebook Jupyter.",
    ]
    return random.choice(idees)

def main():
    date_txt = date_du_jour()
    bonjour = f"Bonjour {cfg.NOM}, nous sommes {date_txt}."
    print(f"\n\033[1m🤖 {bonjour}\033[0m")

    section("🌤️  Météo")
    m = meteo(); print(textwrap.fill(m,70))

    section("📰 News cyber")
    n = news()
    for src,t in n: print(f"• [{src}] {t}")

    section("✅ Tâches du jour")
    todo = lire_todo()
    if todo:
        for t in todo: print(f"• {t}")
    else:
        print("(aucune — crée ~/projets/jarvis/todo.txt, une tâche par ligne)")

    section("💡 Idée projet du jour")
    print(f"• {projet_du_jour()}")

    section("🧠 Briefing JARVIS")
    r = resume_ia(date_txt, m, n, todo)
    if not r:
        nb = len(todo)
        mot = "aucune tâche" if nb==0 else ("une tâche" if nb==1 else f"{nb} tâches")
        r = f"{bonjour} {m} Au programme : {mot}. Bonne journée."
        print("(IA désactivée) " + textwrap.fill(r,70))
    else:
        print(textwrap.fill(r,70))

    parler(r)
    print()

if __name__ == "__main__":
    main()
