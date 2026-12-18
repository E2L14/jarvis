# -*- coding: utf-8 -*-
"""
JARVIS : point d'entrée.
  uv run assistant.py          mode vocal (dire « JARVIS » pour le réveiller)
  uv run assistant.py --text   mode texte
Dire ou taper « au revoir » pour quitter.
"""
import argparse

def main():
    options = argparse.ArgumentParser(description="JARVIS")
    options.add_argument("--text", action="store_true", help="dialoguer au clavier, sans voix")
    # imports tardifs : le mode texte n'a pas besoin de charger Whisper
    if options.parse_args().text:
        from src.texte import lancer
    else:
        from src.vocal import lancer
    try:
        lancer()
    except KeyboardInterrupt:
        print("\nÀ bientôt, Maître.")

if __name__ == "__main__":
    main()
