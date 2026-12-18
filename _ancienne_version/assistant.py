# -*- coding: utf-8 -*-
import subprocess, numpy as np, sys, os
from faster_whisper import WhisperModel
import jarvis as J
import config as cfg
import cerveau

DUREE = 5
BASE = os.path.dirname(os.path.abspath(__file__))

def ecouter():
    try:
        p = subprocess.run(["parec","--format=s16le","--rate=16000","--channels=1",
                            "-d","@DEFAULT_SOURCE@"],
                           timeout=DUREE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        raw = p.stdout
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b""
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

def repondre(texte):
    print(f"🤖 {texte}\n")
    J.parler(texte)

def traiter(commande):
    c = commande.lower()
    if any(m in c for m in ["stop","au revoir","quitte","arrête","éteins","eteins"]):
        repondre("À bientôt Elliot."); return False
    if "météo" in c or "meteo" in c or "temps" in c:
        repondre("Voici la météo. " + J.meteo()); return True
    if "news" in c or "nouvelle" in c or "actu" in c or "cyber" in c:
        n = J.news()
        repondre("Voici les actualités cyber. " + ". ".join(t for _,t in n)); return True
    if "tâche" in c or "tache" in c or "todo" in c or "faire" in c:
        todo = J.lire_todo()
        repondre("Tes tâches du jour : " + ". ".join(todo) if todo
                 else "Tu n'as aucune tâche notée pour aujourd'hui."); return True
    if "briefing" in c or "résume" in c or "resume" in c or "point" in c or "journée" in c:
        m = J.meteo(); n = J.news(); todo = J.lire_todo()
        r = J.resume_ia(J.date_du_jour(), m, n, todo)
        repondre(r if r else "Briefing indisponible."); return True
    if "lab" in c or "machine" in c or "vm" in c:
        repondre("Le pilotage du lab se fait depuis PowerShell avec la commande lab up."); return True
    if "heure" in c:
        import datetime
        repondre("Il est " + datetime.datetime.now().strftime("%H heures %M")); return True
    repondre("Je n'ai pas compris. Demande la météo, les news, tes tâches, ou un briefing.")
    return True

def main():
    print("⏳ Chargement du modèle vocal...")
    model = WhisperModel("medium", device="cpu", compute_type="int8")
    repondre(f"Bonjour {cfg.NOM}, je t'écoute.")
    actif = True
    while actif:
        print(f"🎤 Parle ({DUREE}s)...")
        audio = ecouter()
        if len(audio) < 8000:
            continue
        segments, _ = model.transcribe(audio, language="fr")
        commande = " ".join(s.text for s in segments).strip()
        if not commande:
            continue
        print(f"📝 « {commande} »")
        reponse, actif = cerveau.router(commande)
        repondre(reponse)

if __name__ == "__main__":
    main()
