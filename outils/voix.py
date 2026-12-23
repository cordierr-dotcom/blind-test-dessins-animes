"""Enregistre les phrases de l'animateur (repliques.js, catalogue.js) dans voix/*.mp3.

Voix de synthèse Qwen3-TTS (licence Apache 2.0) : outils/animateur.wav sert de modèle de voix, elle a été
inventée par le même logiciel et n'imite personne. Seules les phrases sans fichier sont enregistrées.
Chaque prise est réécoutée par une reconnaissance vocale ; la meilleure des ESSAIS prises est gardée.

  pip install torch torchaudio qwen-tts faster-whisper    (et node, ffmpeg)
  python outils/voix.py [--modele DOSSIER] [--ecoute DOSSIER] [--lot 8] [--refaire fiche1,fiche2]
"""
import argparse, difflib, json, re, subprocess, sys, tempfile, time, unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
REF_TEXTE = "Alors, tu es prêt ? Allez, on écoute la chanson suivante !"
ESSAIS = 4
# Écriture phonétique pour les mots que la voix lirait mal.
DIRE = {"Anton ": "Antonne ", "Pat' Patrouille": "Pat Patrouille", "KPop Demon Hunters": "Ké-Pop Dimone Hunteurs", "Toy Story": "Toï Storie",
        "Cars": "Carz", "Mulan": "Moulane", "Vaiana": "Vaïana", "Pocahontas": "Pocaontasse", "Hourra": "Houra"}

p = argparse.ArgumentParser()
p.add_argument("--modele", default="Qwen/Qwen3-TTS-12Hz-1.7B-Base")
p.add_argument("--ecoute", default="small")
p.add_argument("--lot", type=int, default=8)
p.add_argument("--refaire", default="")
p.add_argument("--verifie", action="store_true", help="réécoute les fichiers existants (ou ceux de --refaire) et liste les prises douteuses")
a = p.parse_args()

JS = """const fs=require('fs'),r=process.argv[1]+'/';
const [T,f,F]=new Function(fs.readFileSync(r+'catalogue.js','utf8')+fs.readFileSync(r+'repliques.js','utf8')+';return [TRACKS,toutesLesPhrases,fiche]')();
console.log(JSON.stringify(f(T).map(t=>[F(t),t])))"""
phrases = json.loads(subprocess.check_output(["node", "-e", JS, str(RACINE)], text=True))
sortie = RACINE / "voix"
sortie.mkdir(exist_ok=True)
refaire = set(filter(None, a.refaire.split(",")))
todo = [(f, t) for f, t in phrases if f in refaire or not (sortie / f"{f}.mp3").exists()]
print(len(phrases), "phrases,", len(todo), "à enregistrer", flush=True)
if not todo and not a.verifie:
    sys.exit()

import numpy as np, soundfile as sf, torch
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel

oreille = WhisperModel(a.ecoute, device="cpu", compute_type="int8")


def charge():
    tts = Qwen3TTSModel.from_pretrained(a.modele, device_map="cpu", dtype=torch.bfloat16)
    # Calcul en float32, bien plus rapide sur processeur ; la conversion pièce par pièce évite de charger deux fois le modèle.
    for m in [*tts.model.modules(), *tts.model.speech_tokenizer.model.modules()]:
        for x in list(m.parameters(recurse=False)) + list(m.buffers(recurse=False)):
            if x.is_floating_point():
                x.data = x.data.float()
    tts.model.config.torch_dtype = torch.float32
    modele = tts.create_voice_clone_prompt(ref_audio=str(RACINE / "outils/animateur.wav"), ref_text=REF_TEXTE)
    return tts, modele


# Titres trop courts pour être bien dits tout seuls.
ENTIER = {"Cars ?": "Le film Cars ?", "Ou Cars ?": "Ou le film Cars ?", "Coco ?": "Le film Coco ?", "Ou Coco ?": "Ou le film Coco ?"}
NOMBRES = {"1": "une", "2": "deux", "3": "trois", "4": "quatre", "5": "cinq", "6": "six", "7": "sept", "8": "huit", "9": "neuf", "10": "dix", "15": "quinze", "20": "vingt",
           "25": "vingt-cinq", "30": "trente", "35": "trente-cinq", "40": "quarante", "45": "quarante-cinq", "50": "cinquante"}


def dire(t):
    t = ENTIER.get(t, t)
    t = re.sub(r"\d+", lambda m: NOMBRES[m[0]], t)
    t = t[0].upper() + t[1:]
    for k, v in DIRE.items():
        t = t.replace(k, v)
    return t


def simple(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s.replace("œ", "oe"))


def coupe(w, sr):
    """Enlève les silences du début et de la fin."""
    n = sr // 100
    e = np.array([np.sqrt(np.mean(w[i:i + n] ** 2)) for i in range(0, len(w) - n, n)])
    fort = np.where(e > max(e.max() * 0.02, 1e-4))[0]
    return w[max(0, fort[0] * n - sr // 25): min(len(w), (fort[-1] + 1) * n + sr // 8)] if len(fort) else w


def note(w, sr, t):
    """Ressemblance entre la phrase voulue et la phrase entendue, avec une pénalité si la durée est anormale."""
    x = np.interp(np.arange(0, len(w), sr / 16000), np.arange(len(w)), w).astype(np.float32)
    x = np.concatenate([np.zeros(4800, np.float32), x, np.zeros(8000, np.float32)])
    seg, _ = oreille.transcribe(x, language="fr", beam_size=3, condition_on_previous_text=False)
    lu = " ".join(s.text for s in seg).strip()
    duree, attendu = len(w) / sr, 0.35 + len(t) * 0.075
    r = max(difflib.SequenceMatcher(None, simple(x), simple(lu)).ratio() for x in (t, dire(t)))
    return r - max(0, duree / attendu - 1.8) * 0.4 - max(0, 0.5 - duree / attendu), lu, duree


def ecrit(w, sr, f):
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        sf.write(tmp.name, w, sr)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp.name, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11,afade=t=in:d=0.01",
                        "-ar", "24000", "-ac", "1", "-b:a", "64k", str(sortie / f"{f}.mp3")], check=True)


if a.verifie:
    mauvais = []
    for f, t in phrases:
        if (sortie / f"{f}.mp3").exists() and (not refaire or f in refaire):
            w, sr = sf.read(sortie / f"{f}.mp3", dtype="float32")
            n, lu, d = note(w, sr, t)
            if n < 0.93:
                mauvais.append(f)
                print(f"{n:.2f} {d:.1f}s  {t}  =>  {lu}", flush=True)
    print("--refaire", ",".join(mauvais))
    sys.exit()

tts, modele = charge()
best = {}
for essai in range(ESSAIS):
    reste = [(f, t) for f, t in todo if best.get(f, (-9,))[0] < 0.93]
    reste.sort(key=lambda x: len(x[1]))  # des phrases de même longueur dans chaque lot
    for i in range(0, len(reste), a.lot):
        lot, t0 = reste[i: i + a.lot], time.time()
        torch.manual_seed(1000 * essai + i)
        ws, sr = tts.generate_voice_clone(text=[dire(t) for _, t in lot], language=["French"] * len(lot), voice_clone_prompt=modele, max_new_tokens=int(12.5 * (1.5 + 0.13 * max(len(t) for _, t in lot))))
        for (f, t), w in zip(lot, ws):
            w = coupe(np.asarray(w, dtype=np.float32), sr)
            n, lu, d = note(w, sr, t)
            if n > best.get(f, (-9,))[0]:
                best[f] = (n, lu, d)
                ecrit(w, sr, f)
        print(f"prise {essai + 1}, {i + len(lot)}/{len(reste)}, {time.time() - t0:.0f} s", flush=True)
print("\nÀ réécouter :")
textes = dict(phrases)
for f, (n, lu, d) in sorted(best.items(), key=lambda x: x[1][0]):
    if n < 0.93:
        print(f"{n:.2f} {d:.1f}s  {textes[f]}  =>  {lu}")
