# -*- coding: utf-8 -*-
"""
Module d'action : JARVIS génère des commandes shell à partir d'une demande,
les montre, et ne les exécute qu'après validation de l'utilisateur.
Garde-fous : bloqué hors du périmètre Linux autorisé, commandes dangereuses refusées.
"""
import os, re, subprocess
from src.modele import discuter

# Périmètre autorisé : home Linux de l'utilisateur uniquement
HOME = os.path.expanduser("~")

# Motifs interdits (sécurité) : destruction massive, sortie du périmètre, Windows
INTERDITS = [
    r"\brm\s+-rf\s+/(?:\s|$)", r"\brm\s+-rf\s+~(?:/\s*)?$", r"\brm\s+-rf\s+\$HOME\b",
    r":\(\)\s*\{", r"\bmkfs\b", r"\bdd\s+if=", r"/dev/sd[a-z]", r"\bshutdown\b",
    r"\breboot\b", r"\bchmod\s+-R\s+777\s+/", r"/mnt/[a-z]\b", r"\.exe\b", r"\bcurl\b.*\|\s*(sudo\s+)?bash",
    r">\s*/etc/", r"\bpasswd\b", r"\buserdel\b", r"\bsudo\s+rm",
]

SYSTEME = (
    "Tu es l'agent d'exécution de JARVIS sur un système Linux (Ubuntu dans WSL). "
    "À partir de la demande de l'utilisateur, tu génères UNIQUEMENT les commandes bash nécessaires. "
    "Règles STRICTES : "
    "1) Tu travailles exclusivement dans le dossier personnel Linux (~). Jamais dans /mnt (Windows), jamais le système. "
    "2) Tu réponds en JSON strict : {\"explication\": \"ce que je vais faire en une phrase\", \"commandes\": [\"cmd1\", \"cmd2\"]}. "
    "3) Pas de commentaire hors du JSON. Pas de sudo sauf installation de paquet explicitement demandée. "
    "4) Crée TOUJOURS les nouveaux projets/dossiers dans ~/projets/ sauf si un autre emplacement est demandé. ""6) Les noms de dossiers et fichiers ne contiennent JAMAIS d'espace : remplace les espaces par des tirets (mon site -> mon-site). ""5) Pour un site web, crée les fichiers HTML/CSS avec leur contenu réel via des here-documents (cat > fichier << EOF). "
    "Si la demande est dangereuse ou hors périmètre, réponds commandes vide et explique dans 'explication'."
)

def _danger(cmd):
    return any(re.search(p, cmd) for p in INTERDITS)

def generer(demande):
    """Demande au modèle de générer un plan de commandes. Retourne (explication, [commandes])."""
    plan = discuter([{"role": "system", "content": SYSTEME}, {"role": "user", "content": demande}], en_json=True)
    if not isinstance(plan, dict):
        return "", []
    commandes = plan.get("commandes") or []
    if isinstance(commandes, str):
        commandes = [commandes]
    return str(plan.get("explication") or ""), [str(c) for c in commandes]

def valider(commandes):
    """Vérifie qu'aucune commande n'est dangereuse. Retourne (ok, raison)."""
    for c in commandes:
        if _danger(c):
            return False, f"Commande bloquée pour raison de sécurité : {c}"
    return True, ""

def executer(commandes):
    """Exécute les commandes dans ~ et s'arrête à la première erreur. Renvoie (réussi, sortie).
    Elles partagent le même shell : un « cd » vaut pour les suivantes."""
    script = "set -e\n" + "\n".join(commandes)
    try:
        r = subprocess.run(["/bin/bash", "-c", script], cwd=HOME, capture_output=True,
                           text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=300)
    except subprocess.TimeoutExpired:
        return False, "(délai de 5 minutes dépassé)"
    return r.returncode == 0, (r.stdout + r.stderr).strip()
