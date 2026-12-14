# Animações próprias do vídeo: copie para a pasta de trabalho como cenas.py, ao lado do montagem.py (ele é lido sozinho).
# Exemplo neutro: um reservatório que enche, um sensor que mede e uma válvula que fecha. Troque o objeto pelo do SEU projeto;
# o que se aproveita é o jeito: um objeto central, o mecanismo acontecendo, nome de cada parte na palavra e um número vivo.
# Guia: animacoes.md. Peças prontas no montar.py: Palco, animacao, vai, escreve, recorte, caminho, chamada, estados.

AGUA, CHAPA, CHAO = (56, 150, 240), (203, 213, 225), (17, 26, 44)
X0, Y0, LA, AL = 60, 230, 1000, 660                          # onde o palco fica no quadro (câmera à direita: layout "camera")
INI, FIM = T("projeto"), T("projeto", "fim")
t_sensor, t_valv, t_para = T("projeto", "sensor", -.1), T("projeto", "válvula", -.1), T("projeto", "fecha", -.1)


def nivel(t):                                                # o valor do mecanismo é uma função do tempo: tudo é desenhado a partir dele
    return .18 + .62 * sua((min(t, t_para + .3) - INI) / max(.5, t_para + .3 - INI))


def valvula(aberta):                                         # objeto: um Palco sem fundo, que o palco grande recebe girado
    o = Palco(120, 120)
    o.circulo(60, 60, 46, (30, 41, 59), VERDE if aberta > .5 else VERMELHO, 6)
    o.caixa(52, 22, 68, 98, 8, CHAPA)
    return o


@animacao(INI, FIM)
def reservatorio(cv, t, a):
    n, aberta = nivel(t), 1 - sua((t - t_para) / .4)
    escreve(cv, "COMO FUNCIONA", 62, 70, 26, CIANO, "b", a)
    sobe(cv, linha("Controle de nível", "b", 58, BRANCO), 60, 104, t, INI - .3, 1e9, a)
    p = Palco(LA, AL, CHAO)
    p.grade(60, 0, 0, (30, 43, 68))
    p.caixa(40, 92, 420, 116, 6, (71, 85, 105))                                  # cano
    p.caixa(396, 92, 420, 190, 6, (71, 85, 105))
    if aberta > .05:                                                              # jato: some quando a válvula fecha
        topo = 600 - 400 * n
        for j in range(6):
            y = 190 + (j * 70 + t * 520) % max(40, topo - 190)
            p.caixa(402, y, 414, min(topo, y + 46), 6, AGUA + (int(255 * aberta),))
    topo = 600 - 400 * n
    onda = [(300 + i * 10, topo + 5 * math.sin(i * .45 + t * 5) * (.25 + aberta)) for i in range(41)]
    p.poli(onda + [(700, 600), (300, 600)], AGUA)
    p.linha([(296, 180), (296, 604), (704, 604), (704, 180)], CHAPA, 8)
    p.poe(valvula(aberta), 220, 104, ang=90 * (1 - aberta))
    p.caixa(590, 150, 660, 186, 8, (18, 62, 130), CIANO)                          # sensor e as ondas dele
    if t > t_sensor:
        for j in range(3):
            q = (t * 150 + j * (topo - 190) / 3) % max(30, topo - 190)
            p.arco(625, 180, q + 10, 62, 118, CIANO + (int(230 * (1 - q / max(30, topo - 190) * .7)),), 4)
    moldura(cv, p.img(), X0, Y0, 18, a, .2)
    chamada(cv, t, t_sensor, FIM, "Sensor", "mede a distância até a água", (X0 + 625, Y0 + 150), (X0 + 520, Y0 + 40), CIANO, a)
    chamada(cv, t, t_valv, FIM, "Válvula", "", (X0 + 220, Y0 + 150), (X0 + 60, Y0 + 250), AMBAR, a)
    b = vai(t, t_sensor) * a
    cheio = t > t_para
    escreve(cv, "nível", X0 + 760, Y0 + 330, 28, CINZA, "r", b)
    escreve(cv, f"{n * 100:.0f}%", X0 + 756, Y0 + 360, 84, VERMELHO if cheio else VERDE, "b", b)
    estados(cv, [("Enchendo", VERDE), ("Cheio: fecha", VERMELHO)], int(cheio), X0, Y0 + AL + 34, LA, vai(t, t_sensor) * a)
