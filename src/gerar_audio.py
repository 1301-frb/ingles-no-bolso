"""Gera os áudios que faltam: normal (-n) e lento (-l), a partir das listas em texto.

Voz: Kokoro v0.19 (licença Apache 2.0). Cada áudio é ouvido por um reconhecedor de voz
(Whisper base.en); se ele não entende, outras velocidades são testadas e fica a melhor.
Arquivos que já existem são mantidos: apague um para refazê-lo.

    pip install cmudict numpy sherpa-onnx==1.12.40     (e ffmpeg)
    python src/gerar_audio.py <kokoro-en-v0_19> <sherpa-onnx-whisper-base.en> [parte/total]

Modelos: https://github.com/k2-fsa/sherpa-onnx/releases (tts-models, asr-models)
"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import sherpa_onnx

import montar

VOZ, VOZ_OUTRA = 1, 6  # af_bella; am_michael é a outra pessoa nas conversas
TAXA = 24000
# O que a voz precisa ler de outro jeito.
TROCA = [("São Paulo", "Sao Paulo"), ("I read my emails and wrote", "I red my emails and wrote"), ("911.", "Nine one one."),
         ("Room 305", "Room three oh five"), ("A, N, A.", "A. N. A.")]
ALGARISMOS = dict(zip("0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 20 30 40 50 60 100 1000 1000000 1st 2nd 3rd".split(),
                      ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                       "twenty thirty forty fifty sixty onehundred onethousand onemillion first second third").split()))


def corta(a):
    """Tira o silêncio das pontas e deixa uma folga curta."""
    e = np.array([np.sqrt((a[i:i + 240] ** 2).mean()) for i in range(0, max(1, len(a) - 240), 240)])
    voz = np.flatnonzero(e > max(e.max() * 0.012, 1e-4))
    a = a[max(0, voz[0] - 3) * 240:(voz[-1] + 6) * 240].copy()
    a[:120] *= np.linspace(0, 1, 120)
    a[-360:] *= np.linspace(1, 0, 360)
    return np.pad(a / np.abs(a).max() * 0.89, (1200, 2400)).astype(np.float32)


def simples(t):
    t = " ".join(ALGARISMOS.get(w, w) for w in re.findall(r"[a-z0-9']+", t.lower().replace(",", "")))
    return re.sub(r"[^a-z]", "", t)


def main():
    k, w = sys.argv[1], sys.argv[2]
    parte, total = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
    tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=f"{k}/model.onnx", voices=f"{k}/voices.bin",
                                                       tokens=f"{k}/tokens.txt", data_dir=f"{k}/espeak-ng-data"),
        num_threads=1)))
    rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f"{w}/base.en-encoder.int8.onnx",
                                                     decoder=f"{w}/base.en-decoder.int8.onnx",
                                                     tokens=f"{w}/base.en-tokens.txt", num_threads=1)
    d, palavras = montar.dados()
    itens = [(f["id"], f["t"]) for f in d["falas"]] + list(palavras.items())
    destino = montar.AQUI.parent / "audio"
    destino.mkdir(exist_ok=True)

    def nota(a, texto):
        b = np.interp(np.arange(0, len(a), 1.5), np.arange(len(a)), a)
        s = rec.create_stream()
        s.accept_waveform(16000, np.pad(b, 4800).astype(np.float32))
        rec.decode_stream(s)
        return difflib.SequenceMatcher(None, simples(texto), simples(s.result.text)).ratio(), s.result.text

    for nome, texto in itens[parte::total]:
        for modo in "n" if nome[0] in montar.SEM_LENTO else "nl":
            arq = destino / f"{nome}-{modo}.mp3"
            if arq.exists():
                continue
            fala = texto
            for x, y in TROCA:
                fala = fala.replace(x, y)
            if fala[-1] not in ".?!":
                fala += "."
            melhor = None
            for v in ((0.9, 0.82, 1.0) if modo == "n" else (0.66, 0.72, 0.6)):
                g = tts.generate(fala, sid=VOZ_OUTRA if nome[0] == "a" else VOZ, speed=v)
                a = corta(np.array(g.samples, np.float32))
                p, lido = nota(a, texto)
                if melhor is None or p > melhor[0]:
                    melhor = (p, lido, a)
                if p > 0.97:
                    break
            if melhor[0] < 0.9:
                print(f"{nome}-{modo} | {texto} | ouvido como {melhor[1].strip()!r}", flush=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(TAXA), "-ac", "1", "-i", "-",
                            "-b:a", "24k", str(arq)], input=melhor[2].tobytes(), check=True)


if __name__ == "__main__":
    main()
