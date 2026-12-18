# -*- coding: utf-8 -*-
"""
JARVIS — assistant vocal local.
Lance : uv run assistant.py
Parle après « je t'écoute » ; l'écoute s'arrête quand tu te tais.
Dis « au revoir » pour quitter.
"""
import config as cfg
from src import ecoute, cerveau, voix, actions

def repondre(texte):
    print(f"🤖 {texte}\n")
    voix.parler(texte)

def gerer_action(demande):
    explication, commandes = actions.generer(demande)
    if not commandes:
        repondre(explication or "Je ne peux pas faire ça, Maître.")
        return
    ok, raison = actions.valider(commandes)
    if not ok:
        repondre("Je refuse pour raison de sécurité. " + raison)
        return
    # Montre le plan
    print("\n\033[93m── Plan d'action ──\033[0m")
    print(explication)
    for c in commandes:
        print(f"  $ {c}")
    print(f"🤖 {explication}")
    voix.parler("J'ai préparé le plan, Maître. Dois-je exécuter ?")
    # Validation vocale
    audio = ecoute.ecouter()
    rep = ecoute.transcrire(audio).lower()
    print(f"📝 « {rep} »")
    OUI = ["oui","vas-y","vas y","exécute","execute","fais","ok","okay","d'accord","go","yes","yep","ouais","c'est bon","confirme","allez"]
    if any(m in rep for m in OUI):
        print("\033[92m⚙️  Exécution...\033[0m")
        sortie = actions.executer(commandes)
        print("\033[90m"+sortie[:800]+"\033[0m")
        repondre("C'est fait, Maître. Vous trouverez le résultat dans vos projets.")
    else:
        repondre("Très bien, j'annule.")

def main():
    ecoute.charger_modele()
    repondre(f"Bonjour {cfg.NOM}, je vous écoute.")
    actif = True
    while actif:
        print("🎤 Parlez...")
        audio = ecoute.ecouter()
        commande = ecoute.transcrire(audio)
        if not commande:
            print("   (rien entendu)")
            continue
        print(f"📝 « {commande} »")
        if cerveau.est_action(commande):
            gerer_action(commande)
        else:
            reponse, actif = cerveau.router(commande)
            repondre(reponse)
        ecoute.purger(0.5)

if __name__ == "__main__":
    main()
