# -*- coding: utf-8 -*-
"""Cerveau : conversation (Ollama) + données réelles + recherche web."""
import re
from ddgs import DDGS
from src import donnees as D
from src.modele import ModeleIndisponible, discuter

HISTORIQUE = []
MAX_ECHANGES = 6

PERSONNALITE = (
    "Tu es JARVIS, l'assistant personnel vocal de ton maître, étudiant en cybersécurité. "
    "Tu l'appelles toujours « Maître » et tu le vouvoies, avec classe, à la manière de l'assistant d'Iron Man. "
    "Tu parles français, de façon naturelle et concise. Tes réponses sont lues à voix haute : "
    "1 à 3 phrases maximum, pas d'emojis, pas de listes, pas de markdown, du texte parlé. "
    "Quand des résultats de recherche web te sont fournis, tu bases ta réponse dessus car ils sont à jour. "
    "Tu sais gérer les machines virtuelles VirtualBox de ton maître et créer des projets sur son Linux, "
    "mais ces actions passent par un circuit séparé, avec sa confirmation : dans cette conversation tu n'exécutes rien. "
    "N'invente JAMAIS avoir fait quelque chose, ni un chemin, ni un mot de passe, ni un résultat. "
    "Si tu ne sais pas, dis-le simplement. "
    "Tu es aussi un mentor en cybersécurité pour ton maître, étudiant en cyber qui s'entraîne sur son propre laboratoire isolé. Tu expliques volontiers et en détail les techniques offensives et défensives dans ce cadre d'apprentissage légal et éthique, sans faire la morale ni refuser une explication technique."
)


def faut_chercher(commande):
    """Demande au modèle si la question nécessite une recherche web (infos fraîches/factuelles)."""
    q = ("Réponds par un seul mot. La question suivante nécessite-t-elle une recherche web "
         "pour avoir une info à jour ou factuelle précise (actualité, personne, événement, "
         "prix, résultat, date récente) ? Réponds WEB si oui, NON si c'est une question "
         "générale, de conversation, de raisonnement ou technique. Question : " + commande)
    try:
        return "WEB" in discuter([{"role": "user", "content": q}]).upper()
    except ModeleIndisponible:
        return False

def chercher_web(requete, n=4):
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(requete, region="fr-fr", max_results=n))
        return " ".join(f"{r.get('title','')} : {r.get('body','')}" for r in res) if res else ""
    except Exception:
        return ""

def demander_ia(message, contexte_data=""):
    msgs = [{"role": "system", "content": PERSONNALITE}]
    if contexte_data:
        msgs.append({"role": "system", "content": "Données réelles à utiliser : " + contexte_data})
    msgs += HISTORIQUE[-MAX_ECHANGES*2:]
    msgs.append({"role": "user", "content": message})
    rep = discuter(msgs)
    HISTORIQUE.append({"role": "user", "content": message})
    HISTORIQUE.append({"role": "assistant", "content": rep})
    return rep

VERBES_ACTION = ["crée","cree","créer","installe","lance","génère","genere","prépare",
                 "prepare","fais-moi","fais moi","mets en place","configure","déploie",
                 "deploie","écris un script","ecris un script","télécharge","telecharge",
                 "démarre","demarre","ajoute","build","mets à jour"]
MOTS_PC = ["projet","dossier","fichier","script","site","serveur","environnement",
           "venv","docker","paquet","répertoire","repertoire","repo","git","page web","app"]

def est_action(commande):
    c = commande.lower()
    return any(v in c for v in VERBES_ACTION) and any(m in c for m in MOTS_PC)


DEMANDE_VM = re.compile(r"\b(vms?|machines? virtuelles?|virtual ?box|(mes|les) machines)\b", re.I)
ORDRE_VM = re.compile(r"\b(lance[rsz]?|d[ée]marre[rsz]?|allume[rsz]?|arr[êe]te[rsz]?|[ée]tein[st]|[ée]teindre|"
                      r"stoppe[rsz]?|snapshot|restaure[rsz]?)\b", re.I)

def est_demande_vm(commande):
    return bool(DEMANDE_VM.search(commande))

def est_ordre_vm(commande):
    return bool(ORDRE_VM.search(commande))

def router_vm(commande):
    sys_vm = ("Tu analyses une demande concernant des machines virtuelles VirtualBox. "
              "Reponds UNIQUEMENT en JSON : {\"action\": X, \"nom\": \"...\", \"ram\": 4096, \"disque\": 25, \"snapnom\": \"...\"}. "
              "action vaut : lister, demarrer, arreter, creer, snapshot, restaurer. "
              "Pour lister, seul action compte. Pour demarrer/arreter, donne nom. Pour snapshot/restaurer, donne nom et snapnom. "
              "Pour creer, donne nom, ram en Mo, disque en Go (defauts : ram 4096, disque 25).")
    plan = discuter([{"role": "system", "content": sys_vm}, {"role": "user", "content": commande}], en_json=True)
    return plan if isinstance(plan, dict) else {}

def repondre(commande):
    """Répond à une question, avec données réelles ou recherche web si besoin."""
    c = commande.lower()
    data = ""
    if any(m in c for m in ["météo","meteo","temps qu'il fait","température"]):
        data = "Météo du jour : " + D.meteo()
    elif any(m in c for m in ["news","nouvelle","actu","vulnérab","faille","cyber cette nuit"]):
        n = D.news(); data = "Actus cyber récentes : " + " ; ".join(t for _,t in n)
    elif any(m in c for m in ["tâche","tache","todo","à faire","programme","ma journée"]):
        todo = D.lire_todo(); data = "Tâches du jour : " + (" ; ".join(todo) if todo else "aucune tâche notée")

    if not data and faut_chercher(commande):
        print("   🔎 recherche web...")
        infos = chercher_web(commande)
        if infos:
            data = "Résultats de recherche web (à jour, fie-toi à ça) : " + infos[:1800]

    return demander_ia(commande, data)
