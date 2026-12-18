# 🤖 JARVIS — Assistant vocal local

Assistant personnel vocal **100 % local**, inspiré de JARVIS (Iron Man).
Il écoute, comprend, cherche sur le web et répond à la voix — sans cloud, sans abonnement.

## Fonctionnalités

- 🎤 **Reconnaissance vocale** locale (Whisper) avec détection de fin de parole (VAD)
- 🧠 **Cerveau conversationnel** via un LLM local (Ollama / Qwen 2.5)
- 🌐 **Recherche web en direct** (DuckDuckGo) pour les questions d'actualité
- 🔊 **Synthèse vocale** naturelle et locale (Piper)
- 🌤️ **Données réelles** : météo, actualités cyber (flux RSS)
- 📋 **Briefing matinal** (`brief.py`)

## Architecture

```
assistant.py      Point d'entrée (vocal, ou texte avec --text)
brief.py          Briefing matinal (affichage + voix)
config.py         Réglages (voix, modèles, météo, flux)
src/
├── noyau.py      Aiguillage des demandes et confirmations (commun voix/texte)
├── vocal.py      Boucle vocale et mot de réveil
├── texte.py      Boucle clavier
├── vm.py         Machines VirtualBox et ISO
├── actions.py    Commandes shell (génération, contrôle, exécution)
├── modele.py     Appels à Ollama
├── ecoute.py     Micro + VAD + transcription Whisper
├── cerveau.py    Ollama + recherche web + personnalité
├── donnees.py    Météo, news, todo
└── voix.py       Synthèse Piper + nettoyage du texte
```

## Stack technique

Python • faster-whisper • Piper TTS • Ollama • webrtcvad • DuckDuckGo Search • feedparser

## Prérequis système

```bash
sudo apt install -y espeak-ng mpv pulseaudio-utils
# + Ollama (https://ollama.com) avec le modèle qwen2.5:7b
```

## Lancement

```bash
uv run assistant.py          # mode vocal
uv run assistant.py --text   # mode texte (clavier)
uv run brief.py              # briefing du matin
```

Dis (ou tape) « au revoir » pour quitter.

Exemples : « lance la VM Windows », « liste mes VM », « éteins Kali ».
Toute action affiche son plan et attend une confirmation avant de s'exécuter.

## Tests

```bash
uv run python -m unittest
```

---

*Projet perso — apprentissage cybersécurité / dev / IA locale.*
