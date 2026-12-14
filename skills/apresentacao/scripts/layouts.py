"""Folha com 3 exemplos numerados de layout, feitos com as gravações da própria pessoa, para ela escolher antes de editar (briefing.md).

  py layouts.py <camera> <tela> <saida.jpg> [--t-camera 5] [--t-tela 20] [--rosto 0.5,0.4]
      [--titulo "Nome do trabalho"] [--secao Circuito] [--girar 90]

Serve com os originais: só lê um quadro de cada. --rosto = centro do rosto, em fração da largura e da altura da câmera.
  1 Painel: tela grande à esquerda, câmera no alto à direita, tópicos embaixo dela        estilo("gravacao"), layout painel
  2 Tela cheia: como no OBS, a câmera pequena num canto                                  estilo("gravacao"), layout cheia
  3 Profissional: capítulos, fundo animado, trilha                                        estilo("profissional"), layout painel
"""
import argparse, copy, subprocess, sys, tempfile
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw
import montar as m

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("camera"), ap.add_argument("tela"), ap.add_argument("saida")
ap.add_argument("--t-camera", type=float, default=5)
ap.add_argument("--t-tela", type=float, default=20)
ap.add_argument("--rosto", default="0.5,0.4")
ap.add_argument("--titulo", default="Título do trabalho")
ap.add_argument("--secao", default="Circuito")
ap.add_argument("--girar", type=int, default=0, choices=(0, 90, 180, 270))
a = ap.parse_args()
VAZIO, ESTILO = copy.deepcopy(m.S), copy.deepcopy(m.ESTILO)
tmp = Path(tempfile.mkdtemp())


def parado(arq, t, nome, giro=0):
    """Um quadro da gravação vira um clipe curto: o ffmpeg já respeita a rotação do celular."""
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq], capture_output=True, text=True).stdout or 0)
    if not d:
        sys.exit(f"não abriu: {arq}")
    gira = {0: "", 90: "transpose=1,", 180: "hflip,vflip,", 270: "transpose=2,"}[giro]
    q = tmp / f"{nome}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(min(t, d * .8)), "-i", arq, "-frames:v", "1", "-an", "-vf",
                    gira + "scale='min(1920,iw)':-2,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=89", "-r", "30", "-c:v", "libx264", "-crf", "14", str(q)], check=True)
    return q


cam, tela = parado(a.camera, a.t_camera, "cam", a.girar), parado(a.tela, a.t_tela, "tela")
c = cv2.VideoCapture(str(cam))
rosto = tuple(float(v) * c.get(p) for v, p in zip(a.rosto.split(","), (3, 4)))


def exemplo(estilo, quadros):
    """quadros = função que monta e devolve os tempos; cada exemplo começa do zero."""
    for k, v in copy.deepcopy(VAZIO).items():
        m.S[k] = v
    for k, v in copy.deepcopy(ESTILO).items():
        m.ESTILO[k] = v
    m._C.clear(), m._F.clear()
    m.S["edl"] = dict(vel=1.0, total=30.0, frases=[dict(id="x", o0=0.0, o1=30.0)], trechos=[dict(id="x", quem="cam", o0=0.0, o1=30.0, s0=0.0)])
    m.estilo(estilo)
    m.fonte("cam", cam, rosto=rosto), m.fonte("tela", tela)
    m.tela(0, "tela", 0, .1)
    return [m.quadro(t) for t in quadros()]


def comum():
    m.secao(0, "01", a.secao), m.secao(20, "02", "Código"), m.secao(25, "03", "Resultado")
    m.cartao(0, "Tópico", "o que está sendo explicado agora")


def painel():
    comum()
    m.layout(0, "painel"), m.layout(10, "dupla")
    r = m.leitor("tela")
    m.destaque(4, 8, (r.w * .3, r.h * .3, r.w * .55, r.h * .6), "Peça citada")
    return 2, 6, 12


def cheia():
    m.layout(0, "cheia"), m.layout(10, "cheia", canto="sd"), m.layout(20, "dupla")
    return 2, 12, 22


def profissional():
    comum()
    m.abertura(2.6, a.titulo, "contexto e equipe")
    m.layout(0, "painel")
    m.capitulo(10, 1.6, "01", a.secao, "uma linha sobre o assunto")
    return 1.6, 11.3, 6


N = (("1", "Painel", "tela grande, câmera no alto e tópicos ao lado", exemplo("gravacao", painel)),
     ("2", "Tela cheia", "como no OBS: a tela ocupa tudo, câmera no canto", exemplo("gravacao", cheia)),
     ("3", "Profissional", "abertura, capítulos e fundo animado", exemplo("profissional", profissional)))
w, h, g, topo = 620, 349, 14, 64
im = Image.new("RGB", (w * 3 + g * 4, (h + topo + g) * 3 + g), (24, 26, 32))
d = ImageDraw.Draw(im)
for i, (n, nome, sub, Q) in enumerate(N):
    y = g + i * (h + topo + g)
    d.rounded_rectangle([g, y + 6, g + 48, y + 54], 10, fill=m.CIANO)
    d.text((g + 24, y + 30), n, font=m.letra("b", 34), fill=(10, 16, 28), anchor="mm")
    d.text((g + 64, y + 30), nome, font=m.letra("b", 30), fill=(255, 255, 255), anchor="lm")
    d.text((g + 80 + m.letra("b", 30).getlength(nome), y + 31), sub, font=m.letra("r", 24), fill=(170, 180, 196), anchor="lm")
    for j, q in enumerate(Q):
        im.paste(Image.fromarray(q).resize((w, h), Image.LANCZOS), (g + j * (w + g), y + topo))
im.save(a.saida, quality=90)
print("ok", Path(a.saida).resolve())
