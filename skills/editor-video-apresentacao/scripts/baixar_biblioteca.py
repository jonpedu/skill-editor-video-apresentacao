"""Baixa a biblioteca de efeitos da skill `editor-video-apresentacao` do Google Drive público e instala no lugar certo.

  py baixar_biblioteca.py               biblioteca livre (58 MB): ícones, fontes, sons sintetizados, trilhas
  py baixar_biblioteca.py --efeitos     também os efeitos do pack (637 MB): transições, luzes, fundos, texturas, sons reais.
                                                                 Licença NÃO verificada: avise a pessoa antes
  --pasta D:/apresentacao-biblioteca                             outro lugar (a skill lembra dele)

Retoma download interrompido e apaga o .zip no fim. Não precisa de conta do Google.
"""
import argparse, re, shutil, sys, time, urllib.request, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DRIVE = "18mAfBLsbgr5WmI9e_f0PxcBQLELY131q"
LINK = f"https://drive.google.com/drive/folders/{DRIVE}"
MARCA = Path.home() / ".claude/apresentacao/biblioteca.txt"      # lida pelo montar.py
RAIZ_ZIP = "apresentacao-biblioteca/"


def manual(motivo):
    sys.exit(f"{motivo}\nBaixe à mão em {LINK} e descompacte de modo que exista apresentacao-biblioteca/elementos")


def abre(url, desde=0):
    q = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **({"Range": f"bytes={desde}-"} if desde else {})})
    return urllib.request.urlopen(q, timeout=60)


def lista():
    """Nome → id dos arquivos da pasta: trocar um .zip no Drive não exige mudar a skill."""
    try:
        h = abre(f"https://drive.google.com/embeddedfolderview?id={DRIVE}#list").read().decode("utf-8", "replace")
    except OSError as e:
        manual(f"não consegui abrir a pasta do Drive ({e}).")
    return {n: i for i, n in re.findall(r'file/d/([\w-]+).*?flip-entry-title">([^<]+)<', h, re.S)}


def baixa(i, nome, dest):
    p = dest / (nome + ".parcial")
    url, tot, falhas = f"https://drive.usercontent.google.com/download?id={i}&export=download&confirm=t", None, 0
    while tot is None or p.stat().st_size < tot:
        tem = p.stat().st_size if p.exists() else 0
        try:
            with abre(url, tem) as r:
                if "text/html" in r.headers.get("Content-Type", ""):
                    manual("o Drive não entregou o arquivo (limite de downloads do dia ou acesso fechado).")
                if tem and r.status != 206:
                    tem = 0
                tot = tem + int(r.headers["Content-Length"])
                livre = shutil.disk_usage(dest).free
                if livre < (tot - tem) + tot * 1.1:              # o .zip e o conteúdo convivem até o fim
                    sys.exit(f"pouco espaço em {dest}: precisa de {((tot - tem) + tot * 1.1) / 1e9:.1f} GB livres, há {livre / 1e9:.1f}. Use --pasta em outro disco.")
                passo = 0
                with open(p, "ab" if tem else "wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
                        if f.tell() * 10 // tot > passo:
                            passo = f.tell() * 10 // tot
                            print(f"  {nome}: {passo * 10}%", flush=True)
        except OSError as e:
            falhas += 1
            if falhas > 5:
                manual(f"a conexão caiu várias vezes ({e}). O que já baixou fica guardado: rode de novo para continuar.")
            time.sleep(2 * falhas)
        if not p.exists():
            p.touch()
    return p


def instala(z, pasta):
    try:
        with zipfile.ZipFile(z) as f:
            n = 0
            for m in f.infolist():
                rel = m.filename.removeprefix(RAIZ_ZIP)
                alvo = (pasta / rel).resolve()
                if m.is_dir() or not rel or pasta.resolve() not in alvo.parents:
                    continue
                alvo.parent.mkdir(parents=True, exist_ok=True)
                with f.open(m) as a, open(alvo, "wb") as b:
                    shutil.copyfileobj(a, b, 1 << 20)            # confere o CRC ao ler
                n += 1
    except zipfile.BadZipFile:
        z.unlink()
        manual("o arquivo veio corrompido; apaguei. Rode de novo.")
    z.unlink()
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--efeitos", action="store_true")
    ap.add_argument("--pasta", default=str(Path.home() / "apresentacao-biblioteca"))
    a = ap.parse_args()
    pasta = Path(a.pasta).expanduser().resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    tem = lista()
    for nome in ["biblioteca-livre.zip"] + ["efeitos-do-pack.zip"] * a.efeitos:
        if nome not in tem:
            manual(f"{nome} não está na pasta do Drive.")
        print(f"ok {nome}: {instala(baixa(tem[nome], nome, pasta), pasta)} arquivos em {pasta}")
    MARCA.parent.mkdir(parents=True, exist_ok=True)
    MARCA.write_text(str(pasta), encoding="utf-8")
    print("Pronto. Licenças no LEIA-ME.md da pasta; as trilhas de Kevin MacLeod pedem crédito na descrição.")
