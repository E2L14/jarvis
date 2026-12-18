# -*- coding: utf-8 -*-
"""Briefing matinal : météo + news + todo + résumé IA. Lance : uv run brief.py"""
import textwrap
import config as cfg
from src import donnees as D, cerveau, voix
from src.modele import ModeleIndisponible

def section(t): print(f"\n\033[96m{t}\033[0m\n{'─'*len(t)}")

def main():
    date_txt = D.date_du_jour()
    print(f"\n\033[1m🤖 Bonjour {cfg.NOM}, nous sommes {date_txt}.\033[0m")
    m = D.meteo(); section("🌤️  Météo"); print(textwrap.fill(m,70))
    n = D.news(); section("📰 News cyber")
    for s,t in n: print(f"• [{s}] {t}")
    todo = D.lire_todo(); section("✅ Tâches du jour")
    print("\n".join(f"• {t}" for t in todo) if todo else "(aucune — édite todo.txt)")
    section("🧠 Briefing")
    contexte = f"Météo : {m}. News : {' ; '.join(t for _,t in n)}. Tâches : {' ; '.join(todo) or 'aucune'}."
    try:
        r = cerveau.demander_ia("Fais-moi un briefing matinal court et motivant pour aujourd'hui, "+date_txt, contexte)
    except ModeleIndisponible as e:
        r = f"Pas de briefing, {e}."
    print(textwrap.fill(r,70)); voix.parler(r); print()

if __name__ == "__main__":
    main()
