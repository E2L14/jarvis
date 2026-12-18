# -*- coding: utf-8 -*-
"""Synthèse vocale (Piper) + nettoyage du texte pour une prononciation naturelle."""
import subprocess, os, re, shutil
import config as cfg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAV = os.path.join(BASE, ".voix_tmp.wav")

def _nettoyer(texte):
    t = texte
    t = t.replace("°C", " degrés").replace("°", " degrés")
    t = re.sub(r"(\d+)\s*%", r"\1 pour cent", t)
    t = t.replace("%", " pour cent")
    t = re.sub(r"\[[^\]]*\]", "", t)          # [CERT-FR], [Màj]...
    t = re.sub(r"\([^)]*\)", "", t)           # (s), (IA)...
    t = re.sub(r"[•\-–—│─*#>«»\"]", " ", t)
    t = t.replace("CVE", "C.V.E.")
    t = re.sub(r"\s+", " ", t).strip()
    return t

def parler(texte):
    if not cfg.LIRE_A_VOIX_HAUTE:
        return
    propre = _nettoyer(texte)
    if not propre:
        return
    try:
        subprocess.run(["piper", "--model", cfg.VOIX_PIPER,
                        "--data-dir", os.path.join(BASE, "voix"),
                        "--output_file", WAV],
                       input=propre, text=True, timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        subprocess.run(["mpv", "--no-terminal", WAV],
                       stderr=subprocess.DEVNULL, timeout=120)
    except Exception:
        if shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-v", "fr", "-s", "150", propre],
                           stderr=subprocess.DEVNULL)
