# -*- coding: utf-8 -*-
import requests
from ddgs import DDGS
import config as cfg
import jarvis as J

HISTORIQUE = []
MAX_ECHANGES = 6
OLLAMA_URL = "http://localhost:11434/api/chat"

PERSONNALITE = (
    "Tu es JARVIS, l'assistant personnel vocal de son maître, étudiant en cybersécurité. "
    "Tu parles français, de façon naturelle, concise et un peu classe, comme l'assistant d'Iron Man. "
    "Tes réponses sont lues à voix haute : 1 à 3 phrases max, pas d'emojis, pas de listes, pas de markdown. "
    "Tu appelles toujours l_utilisateur « Maître » et tu le vouvoies, avec classe."
)


def chercher_web(requete, n=4):
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(requete, region="fr-fr", max_results=n))
        if not res:
            return ""
        return " ".join(f"{r.get('title','')} : {r.get('body','')}" for r in res)
    except Exception:
        return ""

def demander_ia(message, contexte_data=""):
    msgs = [{"role": "system", "content": PERSONNALITE}]
    if contexte_data:
        msgs.append({"role": "system", "content": "Données réelles à utiliser pour répondre : " + contexte_data})
    msgs += HISTORIQUE[-MAX_ECHANGES*2:]
    msgs.append({"role": "user", "content": message})
    try:
        r = requests.post(OLLAMA_URL, json={"model": cfg.MODELE_IA, "messages": msgs, "stream": False}, timeout=120)
        rep = r.json()["message"]["content"].strip()
    except Exception:
        return "Désolé, je n'arrive pas à réfléchir là, tout de suite."
    HISTORIQUE.append({"role": "user", "content": message})
    HISTORIQUE.append({"role": "assistant", "content": rep})
    return rep

def router(commande):
    c = commande.lower()
    if any(m in c for m in ["au revoir", "stop", "quitte", "éteins-toi", "bonne nuit"]):
        return ("À bientôt Elliot.", False)
    data = ""
    if any(m in c for m in ["météo", "meteo", "temps qu'il fait", "température"]):
        data = "Météo du jour : " + J.meteo()
    elif any(m in c for m in ["news", "nouvelle", "actu", "vulnérab", "faille", "quoi de neuf", "cette nuit"]):
        n = J.news(); data = "Actus cyber récentes : " + " ; ".join(t for _, t in n)
    elif any(m in c for m in ["tâche", "tache", "todo", "à faire", "programme", "journée"]):
        todo = J.lire_todo(); data = "Tâches du jour : " + (" ; ".join(todo) if todo else "aucune tâche notée")

    MOTS_WEB = ["aujourd'hui", "actuel", "récent", "dernier", "2025", "2026", "qui a gagné",
                "qui est", "résultat", "news", "nouvelle", "actu", "prix", "cours de",
                "qui a remporté", "en ce moment", "cette semaine", "ce soir", "hier",
                "demain", "combien", "où ", "quand", "ballon d'or", "élection"]
    if not data and any(m in c for m in MOTS_WEB):
        infos = chercher_web(commande)
        if infos:
            data = "Résultats de recherche web (information à jour, fie-toi à ça) : " + infos[:1500]

    return (demander_ia(commande, data), True)
