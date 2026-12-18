# -*- coding: utf-8 -*-
"""Mode vocal : veille, mot de réveil, puis écoute active pendant quelques secondes."""
import re, time
from src import ecoute, voix
from src.noyau import Noyau, est_oui

# Whisper transcrit parfois mal le mot de réveil (jarvie, djarvis, jervis, jardis...)
REVEIL = re.compile(r"\b(?:d?j[ae]rvi\w*|jardis\w*|harvis)\b", re.I)
# Secondes pendant lesquelles il reste actif après une réponse, sans redire « JARVIS »
FENETRE_ACTIVE = 12

class InterfaceVocale:
    def dire(self, texte):
        print(f"🤖 {texte}\n")
        voix.parler(texte)

    def afficher(self, texte):
        if texte:
            print(f"\033[93m{texte}\033[0m")

    def confirmer(self, question):
        print(f"🤖 {question}")
        voix.parler(question)
        ecoute.purger(0.4)
        reponse = ecoute.transcrire(ecoute.ecouter())
        print(f"📝 « {reponse} »")
        return est_oui(reponse)

def extraire_apres_reveil(texte):
    """Renvoie ce qui suit le mot de réveil (éventuellement vide), ou None s'il est absent."""
    m = REVEIL.search(texte)
    return texte[m.end():].strip(" ,.!?") if m else None

def lancer():
    ecoute.charger_modele()
    interface = InterfaceVocale()
    noyau = Noyau(interface)
    print("\033[96m🛡️  JARVIS en veille. Dites « JARVIS » pour l'activer.\033[0m")
    voix.parler("Système JARVIS en ligne. Je suis en veille, Maître.")
    try:
        while _cycle(noyau, interface):
            pass
    except ecoute.MicroIndisponible as e:
        print(f"\033[91m🎤 {e}\033[0m")

def _cycle(noyau, interface):
    """Un passage veille -> actif. Renvoie False s'il faut quitter."""
    texte = ecoute.transcrire(ecoute.ecouter())
    demande = extraire_apres_reveil(texte)
    if demande is None:
        return True

    print(f"\033[92m🟢 Réveillé !\033[0m ({texte})")
    if demande:
        print(f"📝 « {demande} »")
        if not noyau.traiter(demande):
            return False
    else:
        interface.dire("Oui Maître ?")

    fin = time.time() + FENETRE_ACTIVE
    while time.time() < fin:
        ecoute.purger(0.4)
        print("🎤 (actif) Parlez...")
        texte = ecoute.transcrire(ecoute.ecouter())
        demande = extraire_apres_reveil(texte)
        if demande is None:
            demande = texte
        if not demande:
            continue
        print(f"📝 « {demande} »")
        if not noyau.traiter(demande):
            return False
        fin = time.time() + FENETRE_ACTIVE
    print("\033[96m😴 Retour en veille. Dites « JARVIS ».\033[0m")
    return True
