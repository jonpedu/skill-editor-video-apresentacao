"""Acabamento com os overlays e transições em vídeo da biblioteca (elementos/overlays, elementos/transicoes).

Os arquivos ficam em H.264 sem alfa: o que é luz/partícula/poeira está sobre FUNDO PRETO e entra por
mesclagem (screen some com o preto); o que é máscara (matte) é preto e branco e decide qual cena aparece.

Uso:
  py acabamento.py luz   <video> <overlay> --em 12.3 [--opac 0.9] [--modo screen] -o saida.mp4
      Um clipe curto (flash, vazamento de luz, luz queimada, filme queimado) por cima do corte em --em
      (o meio do clipe cai no tempo dado). Para várias passagens, rode de novo sobre a saída.
  py acabamento.py camada <video> <overlay> [--opac 0.06] [--modo overlay] [--de 0] [--ate fim] -o saida.mp4
      Camada contínua (grão, poeira, partículas, papel), repetida em loop pelo trecho.
  py acabamento.py matte <cenaA> <cenaB> <matte> [--inverter] -o saida.mp4
      Transição por máscara: durante o matte, o branco mostra a cena B. A saída dura A + B − matte.
      O áudio das cenas é emendado com crossfade da mesma duração (normalmente as cenas vão sem som e a
      mixagem vem depois, com mixar.py).

Modos de mesclagem do ffmpeg (blend): screen (luz sobre a cena; o preto some), overlay (grão), multiply
(papel/sujeira clara: o branco some), lighten, softlight. --opac é a força da camada (0–1).
O overlay é escalado para cobrir o quadro (corta as sobras), então serve ao 9:16 e ao 16:9.
Depois de passar por aqui, a mixagem final continua sendo do mixar.py (o vídeo sai com o áudio original).
"""
import argparse, json, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def info(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", p], capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    n, q = v["r_frame_rate"].split("/")
    return {"w": v["width"], "h": v["height"], "fps": float(n) / float(q), "dur": float(d["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def cobrir(w, h, fps):
    return (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps:.3f},"
            "format=gbrp,setsar=1")


SAIDA = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def roda(cmd):
    print(" ".join(cmd[:3]), "...", cmd[-1])
    r = subprocess.run(cmd)
    if r.returncode:
        sys.exit("ffmpeg falhou")


def luz(a):
    v, o = info(a.video), info(a.overlay)
    ini = max(0.0, a.em - o["dur"] / 2)
    # o overlay ganha preto antes e depois (tpad) para ter a duração do vídeo; com enable, fora do trecho a base passa intacta
    f = (f"[0:v]{cobrir(v['w'], v['h'], v['fps'])}[base];"
         f"[1:v]{cobrir(v['w'], v['h'], v['fps'])},tpad=start_duration={ini:.3f}:stop_mode=add:stop_duration={v['dur']:.3f}:color=black[luz];"
         f"[base][luz]blend=all_mode={a.modo}:all_opacity={a.opac}:enable='between(t,{ini:.3f},{ini + o['dur']:.3f})',format=yuv420p[v]")
    roda(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", a.overlay, "-filter_complex", f, "-map", "[v]",
          *(["-map", "0:a", "-c:a", "copy"] if v["audio"] else []), *SAIDA, "-t", f"{v['dur']:.3f}", a.o])


def camada(a):
    v = info(a.video)
    ate = a.ate if a.ate is not None else v["dur"]
    img = a.overlay.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    # PNG com alfa: o transparente vira preto (neutro em screen) antes de mesclar
    pre = "format=rgba,premultiply=inplace=1," if img else ""
    f = (f"[0:v]{cobrir(v['w'], v['h'], v['fps'])}[base];"
         f"[1:v]{pre}{cobrir(v['w'], v['h'], v['fps'])}[cam];"
         f"[base][cam]blend=all_mode={a.modo}:all_opacity={a.opac}:enable='between(t,{a.de},{ate})',format=yuv420p[v]")
    laco = ["-loop", "1"] if img else ["-stream_loop", "-1"]
    roda(["ffmpeg", "-v", "error", "-y", "-i", a.video, *laco, "-i", a.overlay, "-filter_complex", f,
          "-map", "[v]", *(["-map", "0:a", "-c:a", "copy"] if v["audio"] else []), *SAIDA, "-t", f"{v['dur']:.3f}", a.o])


def matte(a):
    A, Bv, M = info(a.cenaA), info(a.cenaB), info(a.matte)
    w, h, fps, d = A["w"], A["h"], A["fps"], M["dur"]
    t0 = A["dur"] - d
    neg = ",negate" if a.inverter else ""
    f = (f"[0:v]{cobrir(w, h, fps)},format=yuv420p,split[a1][a2];[1:v]{cobrir(w, h, fps)},format=yuv420p,split[b1][b2];"
         f"[2:v]{cobrir(w, h, fps)},format=gray{neg}[m];"
         f"[a1]trim=0:{t0:.3f},setpts=PTS-STARTPTS[ant];"
         f"[a2]trim={t0:.3f},setpts=PTS-STARTPTS[afim];"
         f"[b1]trim=0:{d:.3f},setpts=PTS-STARTPTS[bini];"
         f"[b2]trim={d:.3f},setpts=PTS-STARTPTS[dep];"
         f"[afim]format=gbrp[x];[bini]format=gbrp[y];[m]format=gbrp[mm];[x][y][mm]maskedmerge,format=yuv420p[meio];"
         f"[ant][meio][dep]concat=n=3:v=1:a=0[v]")
    aud = []
    if A["audio"] and Bv["audio"]:
        f += f";[0:a][1:a]acrossfade=d={d:.3f}[a]"
        aud = ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    roda(["ffmpeg", "-v", "error", "-y", "-i", a.cenaA, "-i", a.cenaB, "-i", a.matte, "-filter_complex", f,
          "-map", "[v]", *aud, *SAIDA, a.o])


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("luz"); p.add_argument("video"); p.add_argument("overlay"); p.add_argument("--em", type=float, required=True)
p.add_argument("--opac", type=float, default=0.9); p.add_argument("--modo", default="screen"); p.add_argument("-o", required=True)
p = sub.add_parser("camada"); p.add_argument("video"); p.add_argument("overlay"); p.add_argument("--opac", type=float, default=0.06)
p.add_argument("--modo", default="overlay"); p.add_argument("--de", type=float, default=0.0); p.add_argument("--ate", type=float)
p.add_argument("-o", required=True)
p = sub.add_parser("matte"); p.add_argument("cenaA"); p.add_argument("cenaB"); p.add_argument("matte")
p.add_argument("--inverter", action="store_true"); p.add_argument("-o", required=True)
a = ap.parse_args()
{"luz": luz, "camada": camada, "matte": matte}[a.cmd](a)
