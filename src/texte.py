# -*- coding: utf-8 -*-
"""Mode texte : on tape ses demandes au clavier, sans micro ni synthèse vocale."""
import readline  # noqa: F401  (historique et flèches dans input)
from src.noyau import Noyau, est_oui

class InterfaceTexte:
    def dire(self, texte):
        print(f"🤖 {texte}\n")

    def afficher(self, texte):
        if texte:
            print(f"\033[93m{texte}\033[0m")

    def confirmer(self, question):
        try:
            return est_oui(input(f"🤖 {question} (y/n) "))
        except (EOFError, KeyboardInterrupt):
            print()
            return False

def lancer():
    print("\033[96m🛡️  JARVIS, mode texte. « quitter » pour sortir.\033[0m\n")
    noyau = Noyau(InterfaceTexte())
    while True:
        try:
            demande = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        try:
            if demande and not noyau.traiter(demande):
                return
        except KeyboardInterrupt:
            print("\n(interrompu)")
