# Montagem do vídeo: copie para a pasta de trabalho (renderizando/_claude/) como montagem.py e troque tudo.
# Quem executa é o montar.py; as funções estão documentadas lá (def estilo … def trilha).
# Coordenadas de zoom, destaque e popup são em px da GRAVAÇÃO (cópia do decupar.py), não do vídeo final.

estilo("gravacao")                     # ou "profissional" (cores: estilos/profissional.md)
fala("fala")                           # pasta com edl.json, voz.wav e palavras.json
fonte("cam", "trabalho/camera.mp4", rosto=(360, 520))
fonte("colega", "trabalho/colega.mp4", rosto=(640, 300))
fonte("tela", "trabalho/tela.mp4")

# 1. ABERTURA: título e equipe, já em movimento no quadro 0
abertura(2.6, "Nome do trabalho", "Disciplina · avaliação", ["Nome Completo", "Nome Completo"])

# 2. TELA: o que a gravação mostra enquanto cada coisa é dita. Corre em tempo real e PAUSA em `ate`
tela(0, "tela", 13.0, 20.0)
tela(T("fonte"), "tela", 18.0, 21.5)
tela(T("demo"), "tela", 240.0)                          # demonstração: corre sem pausa
tela(T("setup"), "tela", 174.5, 177.0)

# 3. LAYOUT: a tela grande é a base; a câmera nunca some por muito tempo
layout(0, "cheia")
layout(T("fonte"), "painel")
layout(T("demo"), "cheia")
layout(T("setup"), "painel")
secao(T("fonte"), "01", "Circuito")
secao(T("setup"), "02", "Código")
capitulo(T("cap1"), 1.5, "01", "Circuito")
capitulo(T("cap2"), 1.5, "02", "Código")

# 4. DESTAQUES E CARTÕES: entram na palavra. Um recurso por vez: destaque OU zoom, nunca os dois
cartao(T("fonte"), "Fonte", "bateria de 9 V e regulador de 5 V", AMBAR)
destaque(T("fonte", "bateria"), T("fonte", "regulador"), (340, 365, 598, 895), "Bateria 9 V", cor=AMBAR)
destaque(T("fonte", "regulador"), T("fonte", "fim"), (686, 328, 762, 420), "Regulador", "5 V", cor=AMBAR)
cartao(T("setup"), "setup()", "configura as saídas", mono=True)
zoom(T("setup", mais=.6), T("setup", "fim", -1.2), 1180, 520, 1060)      # curto, e sempre volta
popup(T("setup", "saída"), T("setup", "fim"), "tela", 251.0, (700, 300, 1400, 760), "NA SIMULAÇÃO")

# 5. SOM: clique suave em cada botão apertado na tela, som real da demonstração e trilha baixa
clique(T("demo", mais=2.1))
som_tela(T("demo", mais=3), T("demo", "fim"), "trabalho/tela.wav", 243.0, db=-10)
trilha("trilha/nome.mp3", db=-14)


# 6. FINAL CRIATIVO (nada de fade): exemplo de animação própria por cima de tudo
def final_(q, t):
    k = (t - T("fim", "fim", -.5)) / .5
    if k > 0:                                            # a imagem "desliga" como um monitor
        h = max(2, int(H * (1 - freia(k))))
        q[:(H - h) // 2] = 0
        q[(H + h) // 2:] = 0


extra(final_)
