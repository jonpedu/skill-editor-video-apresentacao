"""Prepara e decupa as gravações de um vídeo de apresentação (skill `editor-video-apresentacao`, montagem.md).

  py decupar.py preparar <gravacao> <saida.mp4> [--altura 1280] [--girar 90] [--espelhar]
      Cópia de trabalho com taxa constante (30 qps) e quadro-chave a cada 1 s + <saida>.wav (48 kHz mono).
      Obrigatório antes de montar: celular e OBS gravam em taxa variável, e buscar um tempo no original devolve
      o quadro errado. O original nunca é alterado.
  py decupar.py folha <copia.mp4> <pasta> [--cada 2] [--de 0] [--ate fim] [--colunas 5] [--so-mudou]
      Folhas de contato com o tempo escrito em cada quadro, para marcar onde está cada assunto.
      --so-mudou pula os quadros iguais ao anterior (gravação parada) e mostra quanto tempo a tela ficou parada.
"""
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def info(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "default=nw=1:nk=1", str(p)], capture_output=True, text=True).stdout.split()
    return int(r[0]), int(r[1]), float(r[2])


def preparar(a):
    f = {90: "transpose=1,", 180: "hflip,vflip,", 270: "transpose=2,"}.get(a.girar, "")
    f += "hflip," if a.espelhar else ""
    f += f"scale=-2:'min({a.altura},ih)':flags=lanczos,fps=30"
    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-map", "0:v:0", "-vf", f, "-c:v", "libx264", "-crf", "14",
                    "-preset", "veryfast", "-g", "30", "-pix_fmt", "yuv420p", a.saida], check=True)
    tem = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", a.video],
                         capture_output=True, text=True).stdout.strip()
    if tem:  # aresample=async alinha o som ao relógio do vídeo (o celular começa o áudio alguns ms depois)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0", "-ac", "1",
                        "-ar", "48000", str(Path(a.saida).with_suffix(".wav"))], check=True)
    print("ok", a.saida, "%dx%d %.1f s" % info(a.saida), "| com som" if tem else "| sem som")


def letra(tam):
    for n in ("consolab.ttf", "Menlo.ttc", "DejaVuSansMono-Bold.ttf", str(Path(__file__).resolve().parent / "fontes/Inter_24pt-Bold.ttf")):
        try:
            return ImageFont.truetype(n, tam)
        except OSError:
            pass
    return ImageFont.load_default(tam)


def folha(a):
    w, h, dur = info(a.video); ate = min(a.ate or dur, dur); W = 1900 // a.colunas; H = round(W * h / w)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a.de), "-i", a.video, "-t", str(ate - a.de), "-vf",
                          f"fps=1/{a.cada}:round=down:start_time=0,scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fonte = letra(17); Q, ant, n = [], None, 0
    while len(b := p.stdout.read(W * H * 3)) == W * H * 3:
        x = np.frombuffer(b, np.uint8).reshape(H, W, 3); t = a.de + n * a.cada; n += 1
        # maior diferença local: o cursor andando já conta como mudança
        if a.so_mudou and ant is not None and np.abs(x.astype(int) - ant).max() < 60:
            Q[-1][2] = t; continue
        ant = x.astype(int); Q.append([x, t, t])
    out = Path(a.pasta); out.mkdir(parents=True, exist_ok=True); por = a.colunas * max(1, 1500 // H)
    for k in range(0, len(Q), por):
        L = Q[k:k + por]; im = Image.new("RGB", (W * a.colunas, H * -(-len(L) // a.colunas)), (30, 30, 30)); d = ImageDraw.Draw(im)
        for i, (x, t, t2) in enumerate(L):
            X, Y = i % a.colunas * W, i // a.colunas * H; im.paste(Image.fromarray(x), (X, Y))
            s = f"{int(t // 60)}:{t % 60:04.1f} ({t:.1f})" + (f" parada até {t2:.1f}" if t2 > t else "")
            d.rectangle([X, Y, X + d.textlength(s, font=fonte) + 8, Y + 21], fill=(0, 0, 0)); d.text((X + 4, Y + 2), s, font=fonte, fill=(255, 230, 0))
        nome = out / f"{Path(a.video).stem}_{k // por + 1:02d}.jpg"; im.save(nome, quality=86); print(nome, f"{L[0][1]:.1f}–{L[-1][2]:.1f} s")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="c", required=True)
p = sub.add_parser("preparar"); p.add_argument("video"); p.add_argument("saida"); p.add_argument("--altura", type=int, default=1280)
p.add_argument("--girar", type=int, default=0, choices=[0, 90, 180, 270]); p.add_argument("--espelhar", action="store_true")
p = sub.add_parser("folha"); p.add_argument("video"); p.add_argument("pasta"); p.add_argument("--cada", type=float, default=2); p.add_argument("--de", type=float, default=0)
p.add_argument("--ate", type=float); p.add_argument("--colunas", type=int, default=5); p.add_argument("--so-mudou", action="store_true")
if __name__ == "__main__":
    a = ap.parse_args(); {"preparar": preparar, "folha": folha}[a.c](a)
