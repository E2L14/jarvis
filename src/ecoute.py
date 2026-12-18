# -*- coding: utf-8 -*-
"""Reconnaissance vocale : écoute jusqu'au silence (VAD) puis transcrit (Whisper)."""
import collections, re, subprocess, time
import numpy as np, webrtcvad
from faster_whisper import WhisperModel
import config as cfg

_model = None
CAPTURE = ["parec", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=30",
           "-d", "@DEFAULT_SOURCE@"]
# la parole commence quand DEPART trames sur les FENETRE dernières contiennent de la voix
FENETRE, DEPART = 15, 8

class MicroIndisponible(Exception):
    """Le micro ne renvoie aucun son."""

# phrases parasites que Whisper invente sur du silence/bruit -> à ignorer
PARASITES = ["amara.org","sous-titre","sous-titrage","merci d'avoir regardé","abonnez",
             "♪","st'501","st 501","sttr","générique","musique","bruit de","[","..."]

def charger_modele():
    global _model
    if _model is None:
        print("⏳ Chargement du modèle vocal (" + cfg.MODELE_WHISPER + ")...")
        _model = WhisperModel(cfg.MODELE_WHISPER, device="cpu", compute_type="int8")
    return _model


def purger(duree=0.4):
    """Vide le tampon micro un court instant (évite que JARVIS s'entende lui-même)."""
    p = subprocess.Popen(CAPTURE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(duree); p.terminate(); p.wait()

def ecouter(timeout_depart=8, silence_fin=1.3, duree_max=20):
    """Enregistre tant que tu parles, s'arrête après `silence_fin` s de silence.
    Retourne un tableau float32 (audio 16kHz) ou None si rien capté."""
    vad = webrtcvad.Vad(2)            # 0 = laxiste, 3 = agressif
    rate, frame_ms = 16000, 30
    frame_bytes = int(rate * frame_ms / 1000) * 2   # 16-bit mono

    proc = subprocess.Popen(CAPTURE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # les dernières trames avant le départ sont gardées pour ne pas couper le premier mot
    attente = collections.deque(maxlen=FENETRE)
    frames, parle, silence_ms, depart_ms = [], False, 0, 0
    try:
        while True:
            chunk = proc.stdout.read(frame_bytes)
            if len(chunk) < frame_bytes:
                raise MicroIndisponible("Micro indisponible : parec ne renvoie aucun son "
                                        "(vérifiez « pactl list short sources »).")
            actif = vad.is_speech(chunk, rate)
            if not parle:
                attente.append((chunk, actif))
                depart_ms += frame_ms
                if sum(a for _, a in attente) >= DEPART:
                    parle = True
                    frames = [c for c, _ in attente]
                elif depart_ms >= timeout_depart * 1000:
                    break   # personne n'a parlé
            else:
                frames.append(chunk)
                silence_ms = 0 if actif else silence_ms + frame_ms
                if silence_ms >= silence_fin * 1000 or len(frames) * frame_ms >= duree_max * 1000:
                    break
    finally:
        proc.terminate()
        proc.wait()

    if not parle or not frames:
        return None
    raw = b"".join(frames)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

def transcrire(audio):
    if audio is None or len(audio) < 4000:
        return ""
    model = charger_modele()
    segments, _ = model.transcribe(
        audio, language="fr", beam_size=cfg.BEAM_WHISPER,
        temperature=0,                     # sinon jusqu'à 6 passes sur un son ambigu
        vad_filter=True,                   # écarte le bruit avant la transcription
        condition_on_previous_text=False, hotwords="Jarvis VM Kali")
    texte = " ".join(s.text for s in segments).strip()
    bas = texte.lower().strip()
    if any(p in bas for p in PARASITES):
        return ""
    # rejette si trop court ou sans lettre (bruit)
    if len(bas) < 3 or not re.search(r"[a-zàâéèêîôûç]", bas):
        return ""
    return texte
