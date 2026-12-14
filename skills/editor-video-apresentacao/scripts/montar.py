"""Monta o vídeo de apresentação: gravação de tela + câmera + cartões, guiado pelas palavras da fala (skill `editor-video-apresentacao`).

  py montar.py <montagem.py> conferir               regras da skill medidas na montagem (zoom, cortes, pausas…)
  py montar.py <montagem.py> quadros <folha.jpg> [t1,t2,…]   dois quadros por frase (ou nos tempos dados): folha de sincronia
  py montar.py <montagem.py> render [--de 312 --ate 340] [--processos 3]
      Grava em partes de 10 s (pasta partes/). Com --de/--ate refaz SÓ as partes tocadas: é assim que se aplica um ajuste.
      --continuar retoma um render interrompido (só as partes que faltam). Mudou a duração da fala? Render completo.
  py montar.py <montagem.py> final <saida.mp4>      junta as partes e mixa com o mixar.py (−14 LUFS)

O montagem.py é só uma lista de chamadas das funções documentadas abaixo; modelo em modelo-montagem.py. Caminhos relativos a ele.
Tempos: em segundos, ou T("frase", "palavra", +0.1) = o instante em que a palavra é dita na fala já editada.
"""
import argparse, bisect, json, math, os, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
AQUI = Path(__file__).resolve().parent


def acha_biblioteca():
    """$APRESENTACAO_BIBLIOTECA, a biblioteca/ do projeto atual (ou de uma pasta acima) a que o baixar_biblioteca.py instalou ou ~/apresentacao-biblioteca."""
    c = [Path(os.environ["APRESENTACAO_BIBLIOTECA"])] if os.environ.get("APRESENTACAO_BIBLIOTECA") else []
    c += [d / "biblioteca" for d in (Path.cwd(), *Path.cwd().parents, *AQUI.parents)]
    marca = Path.home() / ".claude/apresentacao/biblioteca.txt"
    c += ([Path(marca.read_text(encoding="utf-8").strip())] if marca.exists() else []) + [Path.home() / "apresentacao-biblioteca"]
    return next((d for d in c if (d / "elementos").is_dir()), c[-1])


BIB = acha_biblioteca()


def item(*nomes):
    """Primeiro item da biblioteca que existir, entre caminhos relativos a ela (o acervo muda de uma máquina para outra)."""
    return next((BIB / n for n in nomes if (BIB / n).exists()), BIB / nomes[-1])


def ferramenta(nome):
    """mixar.py e transcrever.py: ao lado deste arquivo (skill instalada) ou na pasta de cima (projeto)."""
    return next((d / nome for d in (AQUI, AQUI.parent) if (d / nome).exists()), AQUI / nome)


W, H, FPS, PARTE = 1920, 1080, 30, 10
CIANO, AMBAR, VERDE, VERMELHO = (56, 189, 248), (251, 191, 36), (52, 211, 153), (248, 113, 113)
BRANCO, CINZA = (255, 255, 255), (168, 180, 200)
S = dict(estilo="gravacao", fontes={}, tela=[], zoom=[], dest=[], cart=[], sec=[], lay=[], pop=[], txt=[], cap=[], extra=[], som=[],
         trilha=None, edl=None, pal=None, acc=CIANO)
ESTILO = {
    # "gravacao" é marinho com brilhos e pontinhos
    "gravacao": dict(base=(11, 18, 32), video=None, letra="segoeui{}.ttf", pesos=dict(b="b", r="", m="sb"), raio=18),
    # "profissional" usa a biblioteca: base = fundo, luz = cor da textura
    "profissional": dict(base=(9, 14, 26), luz=(70, 120, 210), forca=.9,
                         video=BIB / "elementos/fundos-animados/grade/grade-14.mp4",
                         cartela=BIB / "elementos/fundos-animados/tecnologia/tecnologia-31.mp4",
                         letra="Inter_24pt-{}.ttf",
                         pesos=dict(b="Bold", r="Regular", m="SemiBold"), raio=14),
}


# ================================================================ linguagem da montagem (o que o montagem.py chama)
def estilo(nome, destaque=None, **ajuste):
    """"gravacao" ou "profissional". ajuste troca base, luz, forca, video, cartela do profissional."""
    S["estilo"] = nome
    S["acc"] = destaque or CIANO
    ESTILO[nome].update(ajuste)


def fala(pasta):
    """Pasta do fala.py (edl.json, voz.wav) e, para usar palavras no T(), o palavras.json do transcrever.py sobre a voz.wav."""
    p = Path(pasta)
    S["edl"] = json.load(open(p / "edl.json", encoding="utf-8"))
    S["voz"] = p / "voz.wav"
    if (p / "palavras.json").exists():
        S["pal"] = json.load(open(p / "palavras.json", encoding="utf-8"))


def fonte(nome, arq, rosto=None, fechado=1.0):
    """Gravação (cópia do `decupar.py preparar`). Câmera: nome = apelido do fala.txt, rosto = (x, y) do centro do rosto em px da cópia."""
    S["fontes"][nome] = dict(arq=str(arq), rosto=rosto, fechado=fechado)


def frase(i):
    for f in S["edl"]["frases"]:
        if f["id"] == i:
            return f
    sys.exit(f"frase '{i}' não existe no edl.json")


def _limpo(s):
    return "".join(c for c in s.lower() if c.isalnum())


def T(i, palavra=None, mais=0.0, vez=1):
    """Início da frase, ou o instante em que a palavra é dita (vez=2: segunda vez). T("ola", "fim") = fim da frase."""
    f = frase(i)
    if palavra is None:
        return f["o0"] + mais
    if palavra == "fim":
        return f["o1"] + mais
    if not S["pal"]:
        sys.exit("sem palavras.json: rode o transcrever.py sobre a voz.wav")
    L = [w for w in S["pal"] if f["o0"] - .15 <= w["ini"] < f["o1"]]
    A = [w for w in L if _limpo(w["p"]) == _limpo(palavra)] or [w for w in L if _limpo(palavra) in _limpo(w["p"])]
    if len(A) < vez:
        sys.exit(f"'{palavra}' não foi dita na frase '{i}': {' '.join(w['p'] for w in L)}")
    return A[vez - 1]["ini"] + mais


def tela(t, nome, ini, ate=None, vel=1.0, troca="suave"):
    """A partir de t mostra a gravação desde `ini`, em tempo real; ao chegar em `ate` ela PAUSA ali até a próxima chamada.
    troca "suave" (0,22 s) só vale dentro da mesma gravação; entre gravações diferentes é sempre corte seco (a fusão deixa fantasma)."""
    S["tela"].append(dict(t=t, nome=nome, ini=ini, ate=ate if ate is not None else 1e9, vel=vel, troca=troca))


def zoom(t, ate, cx, cy, larg):
    """Zoom pontual: entra em t e SEMPRE volta para a tela inteira em `ate`. (cx, cy) = centro, larg = largura visível, em px da gravação."""
    S["zoom"].append(dict(t=t, ate=ate, v=(cx, cy, larg)))


def destaque(t, ate, caixa, titulo="", sub="", cor=None, lado="cima", escurece=.45):
    """Peça clara com o resto levemente escuro (escurece=0: só o contorno) + etiqueta. caixa = (x0, y0, x1, y1) ou lista delas, em px da gravação. lado: cima, baixo, direita."""
    S["dest"].append(dict(t=t, ate=ate, cx=caixa if isinstance(caixa, list) else [caixa], titulo=titulo, sub=sub, cor=cor or S["acc"], lado=lado, escurece=escurece))


def cartao(t, titulo, sub="", cor=None, mono=False):
    """Cartão curto embaixo da câmera (layout painel); fica até o próximo. mono=True para nome de função ou código."""
    S["cart"].append(dict(t=t, titulo=titulo, sub=sub, cor=cor or S["acc"], mono=mono))


def secao(t, num, nome):
    S["sec"].append(dict(t=t, num=num, nome=nome))


def layout(t, nome, canto="id", dur=.55):
    """painel, cheia (câmera num canto: id, sd, ie, se), so_tela, dupla, camera, vazio (só fundo, para extra/texto)."""
    S["lay"].append(dict(t=t, nome=nome, canto=canto, dur=dur))


def popup(t, ate, nome, ini, recorte, titulo="", pausa=None, canto="id", larg=730, pos=None, escurece=0):
    """Janela com um trecho real da gravação por cima da tela (a demonstração na hora da fala). recorte = (x0, y0, x1, y1).
    Também é a lupa: o mesmo trecho da tela, ampliado (monitor serial, terminal), com escurece=.45 e pos=(x, y) na janela da tela."""
    S["pop"].append(dict(pos=pos, escurece=escurece, t=t, ate=ate, nome=nome, ini=ini, r=recorte, titulo=titulo, pausa=pausa or 1e9, canto=canto, larg=larg))


def texto(t, ate, s, x, y, tam=60, cor=BRANCO, peso="b"):
    S["txt"].append(dict(t=t, ate=ate, s=s, x=x, y=y, tam=tam, cor=cor, peso=peso))


def equipe(t, ate, nomes, x=92, y=640, tam=36, passo=.12):
    for i, n in enumerate(nomes):
        texto(t + i * passo, ate, n, x, y + i * int(tam * 1.45), tam, BRANCO, "m")


def capitulo(t, dur, num, nome, sub="", mascara=10):
    """Cartela de capítulo: entra e sai por máscara da biblioteca (no "gravacao", corte seco). Ponha num respiro da fala (linha '-' do fala.txt)."""
    S["cap"].append(dict(t=t, dur=dur, num=num, nome=nome, sub=sub, m=mascara, nomes=[]))


def abertura(dur, titulo, sub="", nomes=(), mascara=10):
    """Cartela de título do vídeo, a partir do quadro 0 (já em movimento, sem fade), com a equipe embaixo."""
    S["cap"].append(dict(t=0.0, dur=dur, num="", nome=titulo, sub=sub, m=mascara, nomes=list(nomes)))


def extra(fn):
    """fn(quadro float32 HxWx3, t) desenha por cima de tudo: abertura e final criativos, animação explicativa."""
    S["extra"].append(fn)


def som(t, arq, db=-14, ancora="chegada", **k):
    S["som"].append(dict(arq=str(arq), em=t, db=db, ancora=ancora, **k))


def clique(t, db=-20):
    """Clique de mouse suave, no instante em que o botão é apertado na gravação."""
    arq = item("sfx/gravados/objetos-e-interface/mouse-click.mp3", "sfx/sintetizados/tique.wav")
    if arq.exists():
        som(t, arq, db, dur=.15)
    else:
        print("AVISO: clique sem som (a biblioteca não foi encontrada)")


def som_tela(t, ate, wav, ini, db=-8):
    """Som real da gravação (buzzer, sirene, motor) durante a demonstração."""
    S["som"].append(dict(arq=str(wav), em=t, db=db, ancora="inicio", _ini=ini, _dur=ate - t))


def trilha(arq, db=-12, **k):
    S["trilha"] = dict(arq=str(Path(arq).resolve()), db=db, fade_in=.4, fade_out=1.5, ducking=dict(reducao_db=6, soltura_ms=600)) | k


# ================================================================ utilidades de imagem
def sua(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def freia(x):
    return 1 - (1 - min(1.0, max(0.0, x))) ** 3


def mola(x):
    return 1.0 if x >= 1 else 0.0 if x <= 0 else 1 - math.exp(-6.5 * x) * math.cos(8.5 * x)


class Leitor:
    """Lê em sequência e só busca quando precisa; a fonte tem de ser a cópia de taxa constante."""

    def __init__(s, arq):
        s.c = cv2.VideoCapture(str(arq))
        if not s.c.isOpened():
            sys.exit(f"não abriu: {arq}" + ("\nÉ um item da biblioteca: confira a pasta dela" if str(BIB) in str(arq) else ""))
        s.n, s.q, s.fps = -1, None, s.c.get(cv2.CAP_PROP_FPS) or 30
        s.tot, s.w, s.h = (int(s.c.get(p)) for p in (cv2.CAP_PROP_FRAME_COUNT, cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
        s.dur = s.tot / s.fps

    def le(s, t):
        n = min(max(0, int(t * s.fps + .5)), s.tot - 1)
        if n < s.n or n > s.n + 60:
            s.c.set(cv2.CAP_PROP_POS_FRAMES, n)
            s.n = n - 1
        while s.n < n:
            ok, f = s.c.read()
            s.n += 1
            if ok:
                s.q = f
            elif s.q is None:
                sys.exit("quadro ilegível")
        return s.q


_L, _C, _F = {}, {}, {}


def leitor(k, arq=None):
    if k not in _L:
        _L[k] = Leitor(arq or S["fontes"][k]["arq"])
    return _L[k]


def guarda(k, f):
    if k not in _C:
        if k[0] in "msb":       # máscaras e sombras são grandes e mudam a cada quadro de uma troca de layout: guarda só as últimas
            V = [x for x in _C if x[0] in "msb"]
            for x in V[:max(0, len(V) - 11)]:
                del _C[x]
        _C[k] = f()
    return _C[k]


def acha_letra(nomes):
    """Arquivo da fonte na skill, na biblioteca ou no sistema (Windows, macOS, Linux)."""
    pastas = [AQUI / "fontes", BIB / "marca/fontes/Inter/static", BIB / "fontes/Inter", Path("C:/Windows/Fonts"), Path("/System/Library/Fonts"),
              Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"), Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/share/fonts/TTF")]
    return next((str(d / n) for n in nomes for d in pastas if (d / n).exists()), None)


def letra(peso, tam, mono=False):
    e = ESTILO[S["estilo"]]
    inter = "Inter_24pt-" + dict(b="Bold", r="Regular", m="SemiBold")[peso] + ".ttf"
    nomes = ["consolab.ttf", "Menlo.ttc", "DejaVuSansMono-Bold.ttf"] if mono else [e["letra"].format(e["pesos"][peso]), inter, "DejaVuSans-Bold.ttf"]
    p = guarda(("fp", *nomes), lambda: acha_letra(nomes) or sys.exit(f"nenhuma destas fontes encontrada: {nomes}"))
    return guarda(("f", p, tam), lambda: ImageFont.truetype(p, tam))


def larg_txt(s, f):
    return f.getlength(s)


def rgba(im):
    return np.asarray(im).astype(np.float32)


def cor_lisa(h, w, cor):
    return np.zeros((int(h), int(w), 3), np.float32) + np.array(cor, np.float32)


def mascara(w, h, r):
    def f():
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
        return (np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255)[..., None]
    return guarda(("m", w, h, r), f)


def cola(cv, img, x, y, a=1.0, m=None):
    """img RGB (com máscara m) ou RGBA, em qualquer posição, inclusive saindo do quadro."""
    h, w = img.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if a <= 0 or x1 <= x0 or y1 <= y0:
        return
    corte = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
    s = img[corte]
    k = s[..., 3:4] / 255 if img.shape[2] == 4 else m[corte] if m is not None else 1.0
    cv[y0:y1, x0:x1] += (s[..., :3] - cv[y0:y1, x0:x1]) * (k * a)


def moldura(cv, img, x, y, r, a=1.0, fio=.16):
    """Janela com canto arredondado, sombra e fio claro na borda."""
    h, w = img.shape[:2]
    if w >= W and h >= H:
        return cola(cv, img, x, y, a)
    if w >= W:      # tela cheia fora do 16:9: encosta nas laterais, sem canto arredondado
        r = 0

    def sombra():
        m = np.zeros((h + 120, w + 120), np.float32)
        m[74:74 + h, 60:60 + w] = .55
        return 1 - cv2.GaussianBlur(m, (0, 0), 20)[..., None]
    X0, Y0, X1, Y1 = max(0, x - 60), max(0, y - 60), min(W, x + w + 60), min(H, y + h + 60)
    if X1 > X0 and Y1 > Y0:
        s = guarda(("s", w, h), sombra)[Y0 - y + 60:Y1 - y + 60, X0 - x + 60:X1 - x + 60]
        cv[Y0:Y1, X0:X1] *= s if a > .999 else 1 - (1 - s) * a
    m = mascara(w, h, r)
    b = guarda(("b", w, h, r), lambda: m - np.pad(mascara(w - 4, h - 4, max(1, r - 2)), ((2, 2), (2, 2), (0, 0))))
    if a > .999 and x >= 0 and y >= 0 and x + w <= W and y + h <= H and min(w, h) > 2 * r:
        # rápido: o miolo é cópia direta; só as faixas da borda passam pela máscara
        z = cv[y:y + h, x:x + w]
        z[r:h - r, r:w - r] = img[r:h - r, r:w - r]
        for c in ((slice(0, r), slice(None)), (slice(h - r, h), slice(None)), (slice(r, h - r), slice(0, r)), (slice(r, h - r), slice(w - r, w))):
            z[c] += (img[c] - z[c]) * m[c]
            z[c] += (255 - z[c]) * (b[c] * fio)
        return
    cola(cv, img, x, y, a, m)
    cola(cv, cor_lisa(h, w, BRANCO), x, y, a, b * fio)


def quebra(s, f, larg):
    o = []
    for p in s.split("\n"):
        l = ""
        for w in p.split(" "):
            if l and larg_txt(l + " " + w, f) > larg:
                o.append(l)
                l = w
            else:
                l = (l + " " + w).strip()
        o.append(l)
    return o


def atual(L, t):
    i = bisect.bisect_right([x["t"] for x in L], t) - 1
    return (i, L[i]) if i >= 0 else (-1, None)


# ================================================================ fundo, layouts e câmera
def fundo(t, qual="video", forca=None):
    e = ESTILO[S["estilo"]]
    if not e["video"] or not Path(e[qual]).exists():      # sem a biblioteca, o fundo desenhado serve às duas vertentes
        def f():
            y, x = np.mgrid[0:H, 0:W].astype(np.float32)
            b = cor_lisa(H, W, e["base"])
            b += np.exp(-((x / 900) ** 2 + (y / 700) ** 2))[..., None] * np.array([44, 8, 14], np.float32)
            b += np.exp(-(((x - W) / 1000) ** 2 + ((y - H) / 800) ** 2))[..., None] * np.array([6, 38, 46], np.float32)
            b[18::36, 18::36] += 14
            return b
        return guarda(("fundo",), f).copy()
    # textura recolorida em meia resolução e a 15 qps (é lenta e desfocada: não se nota, e o render cai à metade)
    n = int(t * 15)
    if _F.get(qual, (None,))[0] != n:
        r = leitor("bg_" + qual, e[qual])
        q = cv2.resize(cv2.cvtColor(r.le(n / 15 % (r.dur - .05)), cv2.COLOR_BGR2GRAY), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        base, luz = (np.array(e[k], np.float32) for k in ("base", "luz"))

        def vinheta():
            y, x = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32) * 2
            return np.clip(1.15 - ((x - W * .42) / 1500) ** 2 - ((y - H * .4) / 900) ** 2, .45, 1.15)[..., None]
        lut = base * 1.25 + np.arange(256, dtype=np.float32)[:, None] / 255 * (luz - base) * (forca or e["forca"])
        _F[qual] = n, cv2.resize(lut[q] * guarda(("vin",), vinheta), (W, H), interpolation=cv2.INTER_LINEAR)
    return _F[qual][1].copy()


# nome: (tela: x e largura | None, câmera: x, y, w, h | None = canto, opacidade da câmera)
LAY = dict(painel=((30, 1500), (1556, 122, 334, 418), 1.0), cheia=((0, W), None, 1.0), so_tela=((0, W), None, 0.0),
           dupla=((60, 1180), (1280, 90, 580, 900), 1.0), camera=(None, (1110, 90, 720, 900), 1.0), vazio=(None, (1300, 190, 560, 700), 0.0))


def rets(L, ar):
    s, c, a = LAY[L["nome"]]
    cw, ch, m = 290, 362, 34
    c = c or {"id": (W - cw - m, H - ch - m, cw, ch), "sd": (W - cw - m, m, cw, ch), "ie": (m, H - ch - m, cw, ch), "se": (m, m, cw, ch)}[L["canto"]]
    if s:    # a gravação nunca é cortada: a altura segue a proporção dela
        w = min(s[1], (H if s[1] == W else 900) * ar)
        sr = (s[0] + (s[1] - w) / 2, 540 - w / ar / 2, w, w / ar, 1.0)
    else:
        sr = (-1100, 540 - 500 / ar, 1000, 1000 / ar, 0.0)
    return sr, (*c, a)


def disposicao(t, ar):
    cur = None
    for L in S["lay"]:
        if cur and t < L["t"]:
            break
        novo = rets(L, ar)
        k = freia((t - L["t"]) / L["dur"]) if cur else 1
        cur = novo if cur is None else tuple(tuple(x + (y - x) * k for x, y in zip(p, q)) for p, q in zip(cur, novo))
    return cur


def camera(t, w, h):
    E = S["edl"]["trechos"]
    i = max(0, bisect.bisect_right([e["o0"] for e in E], t) - 1)
    j = i
    while j >= 0 and E[j]["quem"] == "-":      # silêncio: a câmera segue correndo depois da última fala
        j -= 1
    if j < 0:                                  # silêncio antes da primeira fala: a câmera chega já em movimento
        e = next((x for x in E if x["quem"] != "-"), None)
    else:
        e = E[j]
    if not e or e["quem"] not in S["fontes"]:
        return None
    f = S["fontes"][e["quem"]]
    r = leitor(e["quem"])
    q = r.le(max(0, e["s0"] + (t - e["o0"]) * S["edl"]["vel"]))
    k = [x["id"] for x in S["edl"]["frases"]].index(E[i]["id"])
    z = f["fechado"] * (1 + .07 * (k % 2)) * (1.12 if w > 450 else 1)     # reenquadra só entre ideias, nunca no meio de uma
    cw = min(r.w, r.h * w / h) / z
    ch = cw * h / w
    cx, cy = f["rosto"] or (r.w / 2, r.h * .42)
    cy += ch * .10
    x, y = min(max(cx - cw / 2, 0), r.w - cw), min(max(cy - ch / 2, 0), r.h - ch)
    M = np.float32([[w / cw, 0, -x * w / cw], [0, h / ch, -y * h / ch]])
    q = cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_AREA if w < cw else cv2.INTER_CUBIC)
    return cv2.cvtColor(q, cv2.COLOR_BGR2RGB).astype(np.float32)


# ================================================================ tela, destaque e pop-up
def visao(t, r):
    """Câmera virtual: tela inteira por padrão; o zoom entra e sai em 0,75 s."""
    v = (r.w / 2, r.h / 2, float(r.w))
    for z in S["zoom"]:
        if z["t"] <= t <= z["ate"] + .75:
            k = sua((t - z["t"]) / .75) * (1 - sua((t - z["ate"]) / .75))
            v = tuple(a + (b - a) * k for a, b in zip(v, z["v"]))
    return v


def quadro_tela(i, t, w, h):
    c = S["tela"][i]
    r = leitor(c["nome"])
    q = r.le(min(c["ini"] + (t - c["t"]) * c["vel"], c["ate"]))
    cx, cy, vw = visao(t, r)
    vw = min(vw, r.w)
    vh = vw * h / w
    cx = min(max(cx, vw / 2), r.w - vw / 2)
    cy = min(max(cy, vh / 2), max(vh / 2, r.h - vh / 2))
    k = w / vw
    M = np.float32([[k, 0, w / 2 - cx * k], [0, k, h / 2 - cy * k]])
    q = cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_AREA if k < .8 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return cv2.cvtColor(q, cv2.COLOR_BGR2RGB).astype(np.float32), (cx, cy, k)


def etiqueta(e):
    def f():
        a, b = letra("b", 27), letra("r", 23)
        w1, w2 = larg_txt(e["titulo"], a), larg_txt(e["sub"], b) if e["sub"] else 0
        w = int(58 + w1 + (w2 + 14 if w2 else 0))
        im = Image.new("RGBA", (w + 4, 54), (12, 19, 34, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([1, 1, w, 51], 13, fill=(12, 19, 34, 238), outline=e["cor"] + (150,), width=1)
        d.ellipse([17, 21, 27, 31], fill=e["cor"] + (255,))
        d.text((38, 26), e["titulo"], font=a, fill=BRANCO + (255,), anchor="lm")
        if w2:
            d.text((52 + w1, 27), e["sub"], font=b, fill=CINZA + (255,), anchor="lm")
        return rgba(im)
    return guarda(("e", e["titulo"], e["sub"], e["cor"]), f)


def contorno(img, e, a, v):
    """Marcação: a peça fica clara, com um fio na borda, e o resto escurece um pouco. Devolve a caixa (px da janela) para a etiqueta."""
    h, w = img.shape[:2]
    cx, cy, k = v
    B = [((q[0] - cx) * k + w / 2 - 6, (q[1] - cy) * k + h / 2 - 6, (q[2] - cx) * k + w / 2 + 6, (q[3] - cy) * k + h / 2 + 6) for q in e["cx"]]
    u = (min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B))
    if u[2] <= 0 or u[3] <= 0 or u[0] >= w or u[1] >= h:
        return None
    L, F = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    dl, df = ImageDraw.Draw(L), ImageDraw.Draw(F)
    for b in B:
        r = max(2, min(12, (b[2] - b[0]) / 3, (b[3] - b[1]) / 3))
        dl.rounded_rectangle(b, r, fill=255)
        df.rounded_rectangle(b, r, outline=255, width=3)
    luz = cv2.GaussianBlur(np.asarray(L).astype(np.float32) / 255, (0, 0), 2)[..., None]
    img *= 1 - e["escurece"] * a * (1 - luz)
    img += (np.array(e["cor"], np.float32) - img) * (np.asarray(F).astype(np.float32) / 255 * a)[..., None]
    return u


def desenha_popup(cv, p, t, x, y, w, h, al):
    a = min(sua((t - p["t"]) / .2), 1 - sua((t - p["ate"]) / .25))
    if a <= 0:
        return
    r = leitor("pop_" + p["nome"], S["fontes"][p["nome"]]["arq"])
    x0, y0, x1, y1 = p["r"]
    q = cv2.cvtColor(r.le(min(p["ini"] + t - p["t"], p["pausa"]))[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
    pw = int(p["larg"] * (.86 + .14 * mola((t - p["t"]) / .6)))
    ph = int(pw * (y1 - y0) / (x1 - x0))
    cab = 48 if p["titulo"] else 10
    cx = cor_lisa(ph + cab + 10, pw + 20, (12, 19, 34))
    cx[cab:cab + ph, 10:10 + pw] = cv2.resize(q, (pw, ph), interpolation=cv2.INTER_AREA if pw < x1 - x0 else cv2.INTER_CUBIC)
    ch, cw = cx.shape[:2]
    if p["escurece"]:
        cv[max(0, y):y + h, max(0, x):x + w] *= 1 - p["escurece"] * a * al
    px = x + (w - cw - 26 if p["canto"][1] == "d" else 26)
    py = y + (h - ch - 26 if p["canto"][0] == "i" else 26)
    if p["pos"]:
        px = min(max(x + p["pos"][0], x + 8), x + w - cx.shape[1] - 8)       # a lupa nunca sai da janela da tela
        py = min(max(y + p["pos"][1], y + 8), y + h - cx.shape[0] - 8)
    moldura(cv, cx, int(px), int(py), 16, a * al, .3)
    if p["titulo"]:
        cola(cv, linha(p["titulo"], "m", 23, BRANCO), px + 18, py + 8, a * al)


def desenha_tela(cv, t, x, y, w, h, al):
    i, c = atual(S["tela"], t)
    if c is None or al < .01:
        return
    img, v = quadro_tela(i, t, w, h)
    d = t - c["t"]
    if i > 0 and c["troca"] == "suave" and d < .22 and S["tela"][i - 1]["nome"] == c["nome"]:
        k = sua(d / .22)
        img = quadro_tela(i - 1, t, w, h)[0] * (1 - k) + img * k
    R = []
    for e in S["dest"]:
        a = min(sua((t - e["t"]) / .3), 1 - sua((t - e["ate"]) / .25))
        if a > 0 and (u := contorno(img, e, a, v)) and e["titulo"]:
            R.append((e, a, u))
    moldura(cv, np.clip(img, 0, 255), x, y, ESTILO[S["estilo"]]["raio"], al)
    for e, a, u in R:
        L = etiqueta(e)
        lh, lw = L.shape[:2]
        s = (1 - a) * 14
        px, py = (u[0] + u[2]) / 2 - lw / 2, u[1] - lh - 6 - s
        if e["lado"] == "direita":
            px, py = u[2] + 8 + s, (u[1] + u[3]) / 2 - lh / 2
        elif e["lado"] == "baixo" or py < 4:
            py = u[3] + 8 + s
        cola(cv, L, x + min(max(px, 8), w - lw - 8), y + min(max(py, 8), h - lh - 8), a * al)
    for p in S["pop"]:
        desenha_popup(cv, p, t, x, y, w, h, al)


# ================================================================ textos, coluna do painel e cartela
def linha(s, peso, tam, cor, mono=False):
    def f():
        l = letra(peso, tam, mono)
        im = Image.new("RGBA", (int(larg_txt(s, l)) + 10, int(tam * 1.35)), cor + (0,))
        ImageDraw.Draw(im).text((2, 0), s, font=l, fill=cor + (255,))
        return rgba(im)
    return guarda(("l", s, peso, tam, cor, mono, S["estilo"]), f)


def sobe(cv, el, x, y, t, t0, t1, a=1.0):
    """A linha sobe de trás de uma borda invisível, sem esmaecer devagar: acabamento de After Effects."""
    h = el.shape[0]
    s = int((1 - freia((t - t0) / .5)) * h)
    if t < t0 or s >= h:
        return
    cola(cv, el[:h - s], x, y + s, a * (1 - sua((t - t1) / .2)))


def desenho_cartao(c, lw, prof):
    a, b = letra("b", 30 if c["mono"] else 34, c["mono"]), letra("r", 25)
    A, B = quebra(c["titulo"], a, lw - 40), quebra(c["sub"], b, lw - 40) if c["sub"] else []
    h = 40 + len(A) * 42 + (8 + len(B) * 34 if B else 0)
    fundo_c = tuple(int(v * 1.5 + 4) for v in ESTILO[S["estilo"]]["base"])     # cartão segue a cor do fundo
    im = Image.new("RGBA", (lw, h), (15, 23, 42, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, lw - 1, h - 1], 16, fill=(fundo_c if prof else (15, 23, 42)) + (225,), outline=(255, 255, 255, 34 if prof else 28), width=1)
    if not prof:
        d.rounded_rectangle([0, 14, 5, h - 14], 3, fill=c["cor"] + (255,))
    y = 18
    for l in A:
        d.text((22, y), l, font=a, fill=(c["cor"] if prof else BRANCO) + (255,))
        y += 42
    y += 6
    for l in B:
        d.text((22, y), l, font=b, fill=(208, 217, 230, 255))
        y += 34
    return rgba(im)


def coluna(cv, t, al):
    x, lw, y, prof = 1556, 334, 570, S["estilo"] == "profissional"
    i, s = atual(S["sec"], t)
    if s:
        tam = 50
        while larg_txt(s["nome"], letra("b", tam)) > lw - larg_txt(s["num"], letra("b", tam + 8)) - 22:
            tam -= 2
        n = linha(s["num"], "b", tam + 8, S["acc"])
        sobe(cv, n, x, y - 5, t, s["t"] + .1, 1e9, al)
        sobe(cv, linha(s["nome"], "b", tam, BRANCO), x + n.shape[1] + 6, y + 4, t, s["t"] + .18, 1e9, al)
        if prof:     # progresso por capítulos no lugar do sublinhado
            g, N = 8, len(S["sec"])
            u = (lw - g * (N - 1)) / N
            fim = S["sec"][i + 1]["t"] if i + 1 < N else S["edl"]["total"]
            for j in range(N):
                k = 1 if j < i else min(1, (t - s["t"]) / max(.1, fim - s["t"])) if j == i else 0
                X = int(x + j * (u + g))
                cola(cv, cor_lisa(5, u, BRANCO), X, y + 84, al * .16)
                if k * u >= 1:
                    cola(cv, cor_lisa(5, k * u, S["acc"]), X, y + 84, al)
        else:
            cola(cv, cor_lisa(5, 88, S["acc"]), x + 2, y + 80, al * sua((t - s["t"] - .3) / .3))
    _, c = atual(S["cart"], t)
    if c and (not s or c["t"] >= s["t"] - .6):
        el = guarda(("c", c["t"], S["estilo"]), lambda: desenho_cartao(c, lw, prof))
        cola(cv, el, x, 682 + (1 - freia((t - c["t"]) / .4)) * 16, al * sua((t - c["t"]) / .25))


def cartela(t, c):
    prof = S["estilo"] == "profissional"
    cv = fundo(t, "cartela", .62) if prof else fundo(t)
    ini = c["t"] - (.35 if c["t"] == 0 else 0)      # na abertura o texto já nasce em movimento: nunca tela vazia no quadro 0
    u, X, Y = t - ini, 150, 340 if c["nomes"] else 440
    if c["num"]:
        n = linha(c["num"], "b", 210, S["acc"])
        cola(cv, n, X, Y - 40 + (1 - freia((u - .15) / .6)) * 50, sua((u - .15) / .25))
        X += n.shape[1] + 46
    tam = 104
    while tam > 66 and larg_txt(c["nome"], letra("b", tam)) > W - X - 150:
        tam -= 2
    for i, l in enumerate(quebra(c["nome"], letra("b", tam), W - X - 150)):
        sobe(cv, linha(l, "b", tam, BRANCO), X, Y, t, ini + .28 + i * .08, 1e9)
        Y += int(tam * 1.18)
    if c["sub"]:
        sobe(cv, linha(c["sub"], "r", 38, CINZA), X + 4, Y + 10, t, ini + .45, 1e9)
    if c["nomes"]:
        Y += 120
        k = freia((u - .5) / .7)
        if k > .01:
            cola(cv, cor_lisa(3, 120 * k, S["acc"]), X + 4, Y)
        for i, nome in enumerate(c["nomes"]):       # duas colunas a partir de 4 pessoas
            col = i % 2 if len(c["nomes"]) > 3 else 0
            lin = i // 2 if len(c["nomes"]) > 3 else i
            sobe(cv, linha(nome, "m", 36, BRANCO), X + 4 + col * 560, Y + 32 + lin * 58, t, ini + .6 + i * .07, 1e9)
    return cv


def cena(t):
    _, c = atual(S["tela"], t)
    r = leitor(c["nome"]) if c else None
    s, k = disposicao(t, r.w / r.h if r else 16 / 9)
    _, L = atual(S["lay"], t)
    L = L or S["lay"][0]
    I = lambda q: [int(round(v)) for v in q[:4]]
    cheio = s[2] >= W - .5 and s[3] >= H - .5 and s[4] > .999 and c
    cv = np.zeros((H, W, 3), np.float32) if cheio else fundo(t)
    desenha_tela(cv, t, *I(s), s[4])
    if L["nome"] == "painel":
        coluna(cv, t, 1 if L is S["lay"][0] else sua((t - L["t"]) / .35 - .5))
    if k[4] > .01:
        x, y, w, h = I(k)
        q = camera(t, w, h)
        if q is not None:
            moldura(cv, q, x, y, 22, k[4], .22)
    for e in S["txt"]:
        if e["t"] <= t < e["ate"] + .25:
            sobe(cv, linha(e["s"], e["peso"], e["tam"], e["cor"]), e["x"], e["y"], t, e["t"], e["ate"])
    return cv


def quadro(t):
    cv = None
    for c in S["cap"]:
        prof = S["estilo"] == "profissional"
        arq = BIB / f"elementos/transicoes/mascara-matte/matte-transition-{c['m']}.mp4"
        r = leitor(f"mt_{c['m']}", arq) if prof and arq.exists() else None
        d = min(.8, r.dur) if r else .6 if prof else 0

        def m(u):    # branco da máscara = cena nova; sem a biblioteca, uma varredura diagonal
            if not r:
                y, x = np.ogrid[0:H, 0:W]
                return np.clip((sua(u / d) * 1.1 - (x + y * .6) / (W + H * .6)) * 24, 0, 1).astype(np.float32)[..., None]
            return cv2.resize(r.le(u / d * r.dur)[..., 0], (W, H)).astype(np.float32)[..., None] / 255
        if not c["t"] <= t < c["t"] + c["dur"] + d:
            continue
        if t >= c["t"] + c["dur"]:
            k = m(t - c["t"] - c["dur"])
            cv = cartela(t, c) * (1 - k) + cena(t) * k
        elif t < c["t"] + d and c["t"] > 0:
            k = m(t - c["t"])
            cv = cena(t) * (1 - k) + cartela(t, c) * k
        else:
            cv = cartela(t, c)
    cv = cena(t) if cv is None else cv
    for f in S["extra"]:
        q = f(cv, t)
        cv = cv if q is None else q
    return np.clip(cv, 0, 255).astype(np.uint8)


# ================================================================ animação explicativa (guia: animacoes.md; exemplo: modelo-cenas.py)
def vai(t, ini, ate=1e9, entra=.3, sai=.25):
    """0 → 1 → 0: força de um elemento que aparece em `ini` e some em `ate`."""
    return min(sua((t - ini) / entra), 1 - sua((t - ate + sai) / sai))


def animacao(ini, ate=1e9):
    """Decorador: @animacao(T("projeto"), T("circuito")) sobre def minha(cv, t, a). Só é chamada nesse trecho; a = opacidade geral."""
    def d(fn):
        extra(lambda cv, t: fn(cv, t, 1.0 if t < ate - .25 else 1 - sua((t - ate + .25) / .25)) if ini <= t < ate else None)
        return fn
    return d


def escreve(cv, s, x, y, tam, cor=BRANCO, peso="b", a=1.0, meio=False, mono=False):
    el = linha(s, peso, tam, cor, mono)
    cola(cv, el, x - el.shape[1] / 2 if meio else x, y, a)


def recorte(nome, t, caixa, w, h):
    """Pedaço ampliado de uma gravação, rodando: em vez de imagem parada, o vídeo da ação. Use com moldura()."""
    q = leitor("x_" + nome, S["fontes"][nome]["arq"]).le(t)
    x0, y0, x1, y1 = caixa
    return cv2.cvtColor(cv2.resize(q[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_CUBIC if w > x1 - x0 else cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32)


class Palco:
    """Desenho vetorial em px normais (feito em dobro e reduzido: borda lisa). Sem cor de fundo é transparente: serve de objeto,
    que outro palco recebe com poe(), girado e em escala. Cores: (r, g, b) ou (r, g, b, a)."""

    def __init__(s, w, h, fundo=None):
        s.w, s.h = w, h
        s.im = Image.new("RGBA", (w * 2, h * 2), (*fundo, 255) if fundo else (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def caixa(s, x0, y0, x1, y1, r=0, cor=None, borda=None, esp=2):
        if x1 > x0 and y1 > y0:
            s.d.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], min(r, (x1 - x0) / 2, (y1 - y0) / 2) * 2, fill=cor, outline=borda, width=int(esp * 2))

    def circulo(s, x, y, r, cor=None, borda=None, esp=2):
        s.d.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], fill=cor, outline=borda, width=int(esp * 2))

    def arco(s, x, y, r, a0, a1, cor, esp=4):
        """Graus, 0 = direita, sentido horário (ondas de sensor, ponteiro, progresso)."""
        s.d.arc([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], a0, a1, fill=cor, width=int(esp * 2))

    def linha(s, pontos, cor, esp=3):
        s.d.line([(x * 2, y * 2) for x, y in pontos], fill=cor, width=int(esp * 2), joint="curve")

    def poli(s, pontos, cor):
        s.d.polygon([(x * 2, y * 2) for x, y in pontos], fill=cor)

    def seta(s, de, para, cor, esp=10):
        a = math.atan2(para[1] - de[1], para[0] - de[0])
        c, n, q = math.cos(a), math.sin(a), esp * 2.6
        s.linha([de, (para[0] - c * q * .8, para[1] - n * q * .8)], cor, esp)
        s.poli([para, (para[0] - c * q - n * q * .7, para[1] - n * q + c * q * .7), (para[0] - c * q + n * q * .7, para[1] - n * q - c * q * .7)], cor)

    def escreve(s, txt, x, y, tam, cor=BRANCO, peso="m", ancora="mm"):
        s.d.text((x * 2, y * 2), txt, font=letra(peso, tam * 2), fill=cor, anchor=ancora)

    def grade(s, passo, dx, dy, cor):
        """Chão quadriculado: some dx, dy com a posição e o objeto parece andar sem sair do quadro."""
        for i in range(-1, s.w // passo + 2):
            s.linha([(i * passo + dx % passo, 0), (i * passo + dx % passo, s.h)], cor, 1)
        for i in range(-1, s.h // passo + 2):
            s.linha([(0, i * passo + dy % passo), (s.w, i * passo + dy % passo)], cor, 1)

    def poe(s, o, x, y, ang=0, esc=1.0, sombra=True):
        """Põe outro Palco centrado em (x, y), girado em graus (horário)."""
        q = o.im if esc == 1 else o.im.resize((max(1, int(o.w * 2 * esc)), max(1, int(o.h * 2 * esc))), Image.LANCZOS)
        q = q.rotate(-ang, Image.BICUBIC, expand=True) if ang else q
        X, Y = int(x * 2 - q.width / 2), int(y * 2 - q.height / 2)
        if sombra:
            m = Image.new("L", (q.width + 80, q.height + 80), 0)
            m.paste(q.getchannel("A").point(lambda v: v * .45), (40, 40))
            s.im.paste((0, 0, 0, 255), (X - 40, Y - 22), Image.fromarray(cv2.GaussianBlur(np.asarray(m), (0, 0), 14)))
        s.im.paste(q, (X, Y), q)

    def img(s):
        """Para o quadro: moldura(cv, palco.img(), x, y, 18, a) com fundo; cola(cv, palco.img(), x, y, a) sem fundo."""
        q = rgba(s.im.resize((s.w, s.h), Image.LANCZOS))
        return q if s.im.getpixel((0, 0))[3] < 255 else q[..., :3]


def caminho(cv, pontos, k, cor, a=1.0, esp=6, escurece=.5, area=None, gravacao=None):
    """Fio, sinal ou fluxo que se desenha (k de 0 a 1) com o resto da área escurecido.
    pontos em px do quadro; com gravacao="tela", em px daquela gravação no layout painel."""
    if gravacao:
        r = leitor(gravacao)
        q = 1500 / r.w
        alt = r.h * q
        area = area or (30, (H - alt) / 2, 1530, (H + alt) / 2)
        pontos = [(30 + x * q, (H - alt) / 2 + y * q) for x, y in pontos]
    D = [math.dist(u, v) for u, v in zip(pontos, pontos[1:])]
    falta, o = sum(D) * min(1, max(0, k)), [pontos[0]]
    for u, v, d in zip(pontos, pontos[1:], D):
        if falta <= 0:
            break
        f = min(1, falta / max(d, 1e-6))
        o.append((u[0] + (v[0] - u[0]) * f, u[1] + (v[1] - u[1]) * f))
        falta -= d
    luz, fio = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
    P = np.array([[x * 4, y * 4] for x, y in o], np.int32)
    for m, e in ((luz, esp * 4), (fio, esp)):
        if k > 0:
            cv2.polylines(m, [P], False, 255, int(e), cv2.LINE_AA, 2)
            cv2.circle(m, [int(v) for v in P[0]], int(e * 2.6), 255, -1, cv2.LINE_AA, 2)
    x0, y0, x1, y1 = (int(v) for v in (area or (0, 0, W, H)))
    z = (slice(max(0, y0), y1), slice(max(0, x0), x1))
    cv[z] *= 1 - escurece * a * (1 - luz[z][..., None].astype(np.float32) / 255)
    cv[z] += (np.array(cor, np.float32) - cv[z]) * (fio[z][..., None].astype(np.float32) / 255 * a)


def chamada(cv, t, ini, ate, titulo, sub="", peca=(0, 0), rotulo=(0, 0), cor=CIANO, a=1.0):
    """Nome de uma parte: sai um fio da peça até o rótulo, na palavra. Posições em px do quadro."""
    b = vai(t, ini, ate) * a
    if b <= 0:
        return
    e = etiqueta(dict(titulo=titulo, sub=sub, cor=cor))
    k, alvo = freia((t - ini) / .4), (min(max(peca[0], rotulo[0] + 14), rotulo[0] + e.shape[1] - 18), min(max(peca[1], rotulo[1] + 2), rotulo[1] + 50))
    m = np.zeros((H, W), np.uint8)
    p = [int(v * 4) for v in peca]
    cv2.line(m, p, [int((peca[i] + (alvo[i] - peca[i]) * k) * 4) for i in (0, 1)], 255, 3, cv2.LINE_AA, 2)
    cv2.circle(m, p, 26, 255, -1, cv2.LINE_AA, 2)
    ys, xs = np.nonzero(m)
    if len(ys):
        z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        cv[z] += (np.array(cor, np.float32) - cv[z]) * (m[z][..., None].astype(np.float32) / 255 * b)
    cola(cv, e, rotulo[0], rotulo[1], b)


def estados(cv, nomes, atual_, x, y, larg, a=1.0):
    """Barra com os estados ou etapas do projeto; o atual acende. nomes = [("Enchendo", CIANO), …]"""
    u = larg / len(nomes)
    for j, (n, cor) in enumerate(nomes):
        on = j == atual_
        cola(cv, cor_lisa(5, u - 12, cor if on else (51, 65, 85)), x + j * u, y, a)
        escreve(cv, n, x + j * u + 2, y + 14, 32, BRANCO if on else (100, 116, 139), "m", a)


# ================================================================ comandos
def carrega(p):
    p = Path(p).resolve()
    os.chdir(p.parent)
    sys.path.insert(0, str(p.parent))
    for q in (p, p.with_name("cenas.py")):       # cenas.py, se existir, traz as animações próprias do vídeo
        if q.exists() and not (q != p and "cenas.py" in p.read_text(encoding="utf-8")):
            exec(compile(q.read_text(encoding="utf-8"), str(q), "exec"), globals())
    for k in ("tela", "zoom", "dest", "cart", "sec", "lay", "cap"):
        S[k].sort(key=lambda x: x["t"])
    if not S["edl"]:
        sys.exit("o montagem.py precisa chamar fala(...)")
    if not S["lay"]:
        layout(0, "painel")
    return p


def conferir():
    TT = S["edl"]["total"]
    N = np.arange(0, TT, .1)
    com_tela = np.array([LAY[(atual(S["lay"], t)[1] or S["lay"][0])["nome"]][0] is not None and atual(S["tela"], t)[1] is not None for t in N])
    zz, dd, av = np.zeros(len(N), bool), np.zeros(len(N), bool), []
    for z in S["zoom"]:
        zz |= (N > z["t"] + .3) & (N < z["ate"] + .4)
    for d in S["dest"]:
        dd |= (N > d["t"]) & (N < d["ate"])
    inteira = 100 * (com_tela & ~zz).sum() / max(1, com_tela.sum())
    print(f"Duração {int(TT // 60)}:{TT % 60:04.1f} | tela inteira visível em {inteira:.0f}% do tempo com tela | "
          f"{len(S['zoom'])} zooms | {len(S['tela'])} trechos de tela | {len(S['dest'])} destaques")
    if inteira < 70:
        av.append(f"tela inteira só em {inteira:.0f}% do tempo (meta 70%): está perdendo a sensação de gravação de tela")
    ini = None
    for t, b in zip(N, zz & dd):
        if b and ini is None:
            ini = t
        if not b and ini is not None:
            if t - ini > .4:
                av.append(f"{ini:.1f}–{t:.1f} s: zoom e destaque ao mesmo tempo (um recurso por vez)")
            ini = None
    for z in S["zoom"]:
        if z["ate"] - z["t"] > 8:
            av.append(f"{z['t']:.1f} s: zoom de {z['ate'] - z['t']:.0f} s (volte antes para a tela inteira)")
        _, c = atual(S["tela"], z["t"])
        if c and leitor(c["nome"]).w / z["v"][2] > 1.85:
            av.append(f"{z['t']:.1f} s: zoom de {leitor(c['nome']).w / z['v'][2]:.1f}x (até 1,8x, para não perder a tela)")
    if len(S["zoom"]) > TT / 60 + 1:
        av.append(f"{len(S['zoom'])} zooms em {TT / 60:.1f} min (dose: 1 por minuto)")
    for i, c in enumerate(S["tela"]):
        fim = S["tela"][i + 1]["t"] if i + 1 < len(S["tela"]) else TT
        corre = (c["ate"] - c["ini"]) / c["vel"]
        if fim - c["t"] < 1.5:
            av.append(f"{c['t']:.1f} s: trecho de tela de só {fim - c['t']:.1f} s (corte picado)")
        if fim - c["t"] - corre > 12:
            av.append(f"{c['t']:.1f} s: tela pausada por {fim - c['t'] - corre:.0f} s (há um trecho real dessa ação?)")
        if c["ini"] + min(fim - c["t"], corre) * c["vel"] > leitor(c["nome"]).dur + .1:
            av.append(f"{c['t']:.1f} s: passa do fim da gravação '{c['nome']}'")
    for c in S["cart"]:
        if len((c["titulo"] + " " + c["sub"]).split()) > 14:
            av.append(f"cartão '{c['titulo']}' com texto demais")
    print("\n".join("  AVISO " + a for a in av) or "  nenhum aviso")


def quadros(saida, tempos):
    if tempos:
        L = [(float(x), "") for x in tempos.split(",")]
    else:
        L = [(f["o0"] + (f["o1"] - f["o0"]) * k, f["id"]) for f in S["edl"]["frases"] for k in (.3, .75)]
    I, fo = [], ImageFont.truetype(acha_letra(["segoeui.ttf", "Inter_24pt-Regular.ttf", "DejaVuSans.ttf"]), 15)
    for t, i in L:
        q = Image.fromarray(quadro(t)).resize((640, 360), Image.LANCZOS)
        d = ImageDraw.Draw(q)
        dita = " ".join(w["p"] for w in S["pal"] or [] if t - 1.2 <= w["ini"] <= t + .6)
        d.rectangle([0, 338, 640, 360], fill=(0, 0, 0))
        d.text((6, 339), f"{int(t // 60)}:{t % 60:04.1f} {i} | {dita}"[:84], font=fo, fill=(255, 230, 0))
        I.append(q)
    for k in range(0, len(I), 18):
        P = I[k:k + 18]
        f = Image.new("RGB", (1920, 360 * -(-len(P) // 3)))
        for j, q in enumerate(P):
            f.paste(q, (j % 3 * 640, j // 3 * 360))
        n = Path(saida)
        n = n if len(I) <= 18 else n.with_name(f"{n.stem}_{k // 18 + 1:02d}{n.suffix}")
        f.save(n, quality=88)
        print(n)


def grava(i):
    n0, n1 = i * PARTE * FPS, min((i + 1) * PARTE * FPS, round(S["edl"]["total"] * FPS))
    tmp = f"partes/p{i:03d}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", "60",
                          "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", tmp], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(quadro(n / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit(f"ffmpeg falhou na parte {i}")
    os.replace(tmp, f"partes/p{i:03d}.mp4")
    print(f"parte {i} ok", flush=True)


def render(proj, a):
    Path("partes").mkdir(exist_ok=True)
    n = math.ceil(round(S["edl"]["total"] * FPS) / (PARTE * FPS))
    falta = [i for i in range(n) if not Path(f"partes/p{i:03d}.mp4").exists()]
    toca = range(n) if a.de is None else range(int(a.de // PARTE), min(n - 1, int((a.ate or a.de) // PARTE)) + 1)
    F = falta if a.continuar else sorted(set(toca) | set(falta))
    print(f"{len(F)} de {n} partes")
    P = [subprocess.Popen([sys.executable, __file__, str(proj), "_partes", ",".join(map(str, F[k::a.processos]))])
         for k in range(a.processos) if F[k::a.processos]]
    if any([p.wait() for p in P]):
        sys.exit("alguma parte falhou: rode de novo com --continuar (faz só as que faltam; com falta de memória, --processos 2)")
    for x in Path("partes").glob("p*.mp4"):
        if int(x.stem[1:4]) >= n:
            x.unlink()       # sobra de uma versão mais longa
    Path("partes/lista.txt").write_text("".join(f"file 'p{i:03d}.mp4'\n" for i in range(n)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "partes/lista.txt", "-c", "copy", "sem_som.mp4"], check=True)
    print("sem_som.mp4")


def final(saida):
    D = round(S["edl"]["total"] * FPS) / FPS
    v = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", "sem_som.mp4"],
                             capture_output=True, text=True).stdout)
    if abs(v - D) > .1:
        sys.exit(f"imagem com {v:.2f} s e som com {D:.2f} s: rode o render completo antes")
    Path("sons").mkdir(exist_ok=True)
    fx = []
    for i, s in enumerate(sorted(S["som"], key=lambda x: x["em"])):
        s = dict(s)
        d, o = s.pop("_dur", None), s.pop("_ini", 0)
        arq = f"sons/{i:03d}_{Path(s['arq']).stem}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(o), "-i", s["arq"], *(["-t", str(d)] if d else []), "-vn", "-ar", "48000", arq], check=True)
        fx.append(s | dict(arq=arq))
    P = dict(video="sem_som.mp4", saida=str(Path(saida)), dur=D, narracao=dict(arq=str(S["voz"]), ini=0, db=0), sfx=fx)
    if S["trilha"]:
        P["trilha"] = S["trilha"]
    Path("mix.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run([sys.executable, str(ferramenta("mixar.py")), "mix.json"], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("montagem")
    ap.add_argument("c", choices=["conferir", "quadros", "render", "final", "_partes"])
    ap.add_argument("x", nargs="*")
    ap.add_argument("--de", type=float)
    ap.add_argument("--ate", type=float)
    ap.add_argument("--processos", type=int, default=3)
    ap.add_argument("--continuar", action="store_true")
    a = ap.parse_args()
    if a.c in ("quadros", "final") and not a.x:
        sys.exit(f"{a.c}: falta o arquivo de saída")
    if a.c in ("quadros", "final"):
        a.x[0] = str(Path(a.x[0]).resolve())     # relativo a quem chamou, não ao montagem.py
    proj = carrega(a.montagem)
    if a.c == "conferir":
        conferir()
    elif a.c == "quadros":
        quadros(a.x[0], a.x[1] if len(a.x) > 1 else None)
    elif a.c == "render":
        render(proj, a)
    elif a.c == "final":
        final(a.x[0])
    else:
        for i in a.x[0].split(","):
            grava(int(i))
