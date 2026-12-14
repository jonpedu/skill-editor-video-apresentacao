"""Confere o que a skill precisa nesta máquina (não instala nada).   py preparar.py"""
import importlib.util, os, shutil, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
falta = []


def linha(ok, nome, como):
    print(("ok     " if ok else "FALTA  ") + nome + ("" if ok else f"  ->  {como}"))
    if not ok:
        falta.append(nome)


linha(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]} (3.9 ou mais novo)", "python.org")
for p in ("ffmpeg", "ffprobe"):
    linha(shutil.which(p), p, "Windows: winget install Gyan.FFmpeg | macOS: brew install ffmpeg | Linux: apt install ffmpeg")
for mod, pac in (("numpy", "numpy"), ("cv2", "opencv-python"), ("PIL", "Pillow"), ("faster_whisper", "faster-whisper")):
    linha(importlib.util.find_spec(mod), pac, f"{Path(sys.executable).name} -m pip install {pac}")
if {"numpy", "opencv-python", "Pillow"} & set(falta):
    print("\nInstale o que falta e rode de novo.")
    sys.exit(1)
import montar
tem = (montar.BIB / "elementos").is_dir()
print(("ok     biblioteca em " if tem else "opcional  sem biblioteca de efeitos; para instalar: baixar_biblioteca.py  ") + (str(montar.BIB) if tem else ""))
g = Path(os.path.expanduser("~/.claude/apresentacao/meus-gostos.md"))
print("ok     gostos em " + str(g) if g.exists() else "opcional  sem gostos da pessoa ainda (gostos.md diz como criar)")
print("\nTudo pronto." if not falta else "\nFalta: " + ", ".join(falta))
sys.exit(bool(falta))
