# -*- coding: utf-8 -*-
"""Configuration de JARVIS. Modifie librement."""

NOM = "Maître"                    # comment l'assistant t'appelle à l'oral d'accueil

# Météo (Châtillon 92 par défaut)
VILLE = "Châtillon"
LATITUDE = 48.80
LONGITUDE = 2.29

# News cyber (flux RSS)
FLUX_CYBER = [
    "https://www.cert.ssi.gouv.fr/feed/",
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
]
NB_NEWS = 4

# Modèles
MODELE_IA = "qwen2.5:7b"        # modèle Ollama (cerveau)
MODELE_WHISPER = "medium"        # small (rapide) / medium (précis) / large-v3 (lent, top)

BEAM_WHISPER = 1                # 1 = rapide, 5 = plus précis mais plus lent
DELAI_MODELE = 180              # secondes avant d'abandonner une réponse d'Ollama

# Voix
VOIX_PIPER = "fr_FR-siwis-medium"
LIRE_A_VOIX_HAUTE = True
