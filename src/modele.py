# -*- coding: utf-8 -*-
"""Appels au modèle de langage local (Ollama)."""
import json
import requests
import config as cfg

OLLAMA_URL = "http://localhost:11434/api/chat"

class ModeleIndisponible(Exception):
    """Ollama ne répond pas, ou répond par une erreur."""

def discuter(messages, en_json=False):
    """Envoie la conversation et renvoie la réponse (texte, ou données si en_json)."""
    corps = {"model": cfg.MODELE_IA, "messages": messages, "stream": False, "keep_alive": "30m"}
    if en_json:
        corps["format"] = "json"
    try:
        r = requests.post(OLLAMA_URL, json=corps, timeout=cfg.DELAI_MODELE)
        r.raise_for_status()
        texte = r.json()["message"]["content"].strip()
        return json.loads(texte) if en_json else texte
    except requests.Timeout as e:
        raise ModeleIndisponible("le modèle met trop de temps à répondre") from e
    except requests.HTTPError as e:
        raise ModeleIndisponible(f"Ollama renvoie une erreur {e.response.status_code}, "
                                 f"vérifiez que {cfg.MODELE_IA} est installé") from e
    except requests.ConnectionError as e:
        raise ModeleIndisponible("Ollama ne répond pas, lancez « ollama serve »") from e
    except (requests.RequestException, ValueError, KeyError) as e:
        raise ModeleIndisponible("la réponse du modèle est illisible") from e
