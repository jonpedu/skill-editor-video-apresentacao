"""Edição da fala de um vídeo de apresentação: todo corte cai numa pausa real, nunca no meio da fala (skill `editor-video-apresentacao`).

  py fala.py pausas <voz.wav> [...]
      Mede os silêncios pelo som (não pela transcrição, que erra ~0,1–0,3 s) e grava <voz>.pausas.json.
  py fala.py montar <fala.txt> <pasta> [--vel 1.0] [--pausa 0.30]
      Monta a fala a partir da lista de trechos, encurta as pausas internas, iguala o volume entre as pessoas e grava
      voz.wav + edl.json (o tempo de tudo; lido pelo montar.py). --vel 1.1 acelera a fala sem mudar o tom; a tela fica em tempo real.
      Audita cada emenda e avisa as que não caem em silêncio.

fala.txt, uma frase por linha, na ordem do vídeo (pode colar trechos de momentos e de pessoas diferentes):
  @cam camada/cam.wav            <- apelido da pessoa e o .wav dela (caminho relativo ao fala.txt)
  @colega camada/colega.wav
  ola   | cam | 39.4 | 47.6 | 0.35     id | pessoa | início | fim | respiro depois da frase (s)
  bip   | -   | 0    | 1.9  | 0        silêncio de 1,9 s (para abertura, som real, demonstração)
Início e fim: qualquer ponto DENTRO da pausa em volta da frase; o script acha a borda da fala sozinho.
"""
import argparse, json, subprocess, sys, wave
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace"); SR = 48000
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-7) if len(x) else -140


def le(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).copy()


def pausas(p, a=None, grava=False):
    a = le(p) if a is None else a; n = SR // 100
    e = 20 * np.log10(np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-7); e = np.convolve(e, np.ones(3) / 3, "same")
    chao, voz = np.percentile(e, 10), np.percentile(e, 85)
    lim = min(max(chao, voz - 55) + 9, voz - 12)   # o ruído tirado por IA deixa silêncio digital (-140 dB): o limite se apoia na voz
    P, i, s = [], 0, e < lim
    while i < len(s):
        j = i
        while j < len(s) and s[j]: j += 1
        if j - i >= 12: P.append((i / 100, j / 100))
        i = j + 1 if j == i else j
    if grava: json.dump(P, open(Path(p).with_suffix(".pausas.json"), "w"))
    fala = np.concatenate([a[int(x * SR):int(y * SR)] for (_, x), (y, _) in zip(P, P[1:])]) if len(P) > 1 else a
    print(f"{Path(p).name}: {len(P)} pausas; chão {chao:.0f} dB, fala {db(fala):.0f} dB, limite {lim:.0f} dB"); return P, db(fala), lim


def montar(arq, saida, vel, maxp):
    arq = Path(arq); saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); F, L = {}, []
    for l in arq.read_text(encoding="utf-8-sig").splitlines():
        l = l.split("#")[0].strip()
        if l.startswith("@"): k, p = l[1:].split(None, 1); F[k] = arq.parent / p
        elif l: c = [x.strip() for x in l.split("|")]; L.append((c[0], c[1], float(c[2]), float(c[3]), float(c[4]) if len(c) > 4 else 0.3))
    if len({x[0] for x in L}) != len(L): sys.exit("há frases com o mesmo id no fala.txt")
    D = {}
    for k, p in F.items():
        a = le(p); P, nv, lim = pausas(p, a); m = max(P, key=lambda q: q[1] - q[0]); c = sum(m) / 2; r = min(.45, (m[1] - m[0]) / 2 - .02)
        D[k] = dict(a=a * 10 ** ((-20 - nv) / 20), P=P, lim=lim - 20 - nv, tom=a[int((c - r) * SR):int((c + r) * SR)] * 10 ** ((-20 - nv) / 20))
    aud, tr, fr, t = [], [], [], 0.0; f = int(.012 * SR); rampa = np.linspace(0, 1, f)

    def poe(x, pid, quem, s0):
        nonlocal t
        x = x.copy()
        if len(x) > 2 * f: x[:f] *= rampa; x[-f:] *= rampa[::-1]
        aud.append(x); tr.append(dict(id=pid, quem=quem, o0=t, o1=t + len(x) / SR, s0=s0)); t += len(x) / SR
    tom = lambda q, d: np.tile(D[q]["tom"], int(d * SR) // len(D[q]["tom"]) + 1)[:int(d * SR)]   # ruído de sala real, não silêncio digital
    ult = next((x[1] for x in L if x[1] != "-"), None)
    for pid, q, s, e, gap in L:
        t0 = t
        if q == "-":
            poe(tom(ult, e) if ult else np.zeros(int(e * SR)), pid, "-", 0); fr.append(dict(id=pid, o0=t0, o1=t)); continue
        if q not in D: sys.exit(f"{pid}: pessoa '{q}' não declarada com @")
        ult = q; P = D[q]["P"]; a = D[q]["a"]; B, cur = [], s
        for p0, p1 in P:
            if p1 <= s or p0 >= e: continue
            if p0 > cur: B.append([cur, p0])
            cur = p1
        if cur < e: B.append([cur, e])
        M = []
        for b in B:
            if M and b[0] - M[-1][1] <= maxp: M[-1][1] = b[1]
            else: M.append(b)
        M = [b for b in M if b[1] - b[0] > .1]   # estalo isolado fora
        if not M: sys.exit(f"{pid}: nenhuma fala entre {s} e {e}")
        for k, (x, y) in enumerate(M):
            fim = k == len(M) - 1; cauda = gap if fim else .16   # final de frase com folga: cortar rente prejudica o entendimento
            lo = max([p0 for p0, p1 in P if p0 - .02 <= x <= p1 + .02] or [x - .03]); hi = min([p1 for p0, p1 in P if p0 - .02 <= y <= p1 + .02] or [y + .1])
            c1 = min(y + cauda, max(hi - .03, y + .05)); c0 = max(x - .07, lo, 0); poe(a[int(c0 * SR):int(c1 * SR)], pid, q, c0)
            if fim and cauda - (c1 - y) > .03: poe(tom(q, cauda - (c1 - y)), pid, q, c1)
        fr.append(dict(id=pid, o0=t0, o1=t))
    ruins = 0; n = int(.04 * SR)
    for i, (x, y) in enumerate(zip(tr, tr[1:])):
        if "-" in (x["quem"], y["quem"]): continue
        n1, n2 = db(aud[i][-f - n:-f]), db(aud[i + 1][f:f + n]); lim = max(D[x["quem"]]["lim"], D[y["quem"]]["lim"]) + 6
        if n1 > lim or (n2 > lim and x["id"] == y["id"]): ruins += 1; print(f"  CONFERIR emenda em {x['o1'] / vel:.2f} s ({x['id']} → {y['id']}): {n1:.0f}/{n2:.0f} dB, câmera {x['s0'] + x['o1'] - x['o0']:.2f} | {y['s0']:.2f}")
    bruto = saida / "voz_bruta.wav"; y = np.concatenate(aud)
    with wave.open(str(bruto), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -.99, .99) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-af", (f"atempo={vel}," if vel != 1 else "") +
                    "highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-15:TP=-1.8:LRA=9", "-ar", str(SR), "-ac", "1", str(saida / "voz.wav")], check=True)
    for x in tr + fr: x["o0"] = round(x["o0"] / vel, 4); x["o1"] = round(x["o1"] / vel, 4)
    json.dump(dict(vel=vel, total=round(t / vel, 3), frases=fr, trechos=tr), open(saida / "edl.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("\n".join(f"{int(x['o0'] // 60)}:{x['o0'] % 60:05.2f}  {x['id']}" for x in fr)); print(f"TOTAL {t / vel / 60:.2f} min ({t / vel:.1f} s), {len(tr)} trechos, {ruins} emendas a conferir")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="c", required=True)
p = sub.add_parser("pausas"); p.add_argument("wav", nargs="+")
p = sub.add_parser("montar"); p.add_argument("fala"); p.add_argument("pasta"); p.add_argument("--vel", type=float, default=1.0); p.add_argument("--pausa", type=float, default=.30)
if __name__ == "__main__":
    a = ap.parse_args()
    if a.c == "pausas": [pausas(x, grava=True) for x in a.wav]
    else: montar(a.fala, a.pasta, a.vel, a.pausa)
