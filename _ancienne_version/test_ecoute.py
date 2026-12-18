# -*- coding: utf-8 -*-
import subprocess, numpy as np
from faster_whisper import WhisperModel

DUREE = 4

print("🎤 Parle maintenant (4 secondes)...")
# Enregistre du PCM brut 16kHz mono directement en mémoire
try:
    p = subprocess.run(["parec","--format=s16le","--rate=16000","--channels=1",
                        "-d","@DEFAULT_SOURCE@"],
                       timeout=DUREE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    raw = p.stdout
except subprocess.TimeoutExpired as e:
    raw = e.stdout or b""

# Convertit en float32 normalisé (ce que Whisper attend)
audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

print(f"⏳ Transcription ({len(audio)/16000:.1f}s d'audio)...")
model = WhisperModel("medium", device="cpu", compute_type="int8")
segments, info = model.transcribe(audio, language="fr")
texte = " ".join(s.text for s in segments).strip()
print(f"\n📝 Tu as dit : « {texte} »")
