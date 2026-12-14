---
name: editor-video-apresentacao
description: Edita vídeos de apresentação — a câmera da pessoa falando junto com a gravação de tela (OBS, simulador, código, esquemático, planilha, software), em 16:9 para YouTube. Serve para trabalho de faculdade, projeto técnico, tutorial, portfólio ou demonstração para cliente. Use quando o usuário pedir para editar, cortar, sincronizar ou ajustar um vídeo com a própria câmera e a tela do PC, ou pedir animações que expliquem o projeto dele, mesmo que diga só "edita meu vídeo do trabalho". Tem duas vertentes, gravação de tela (padrão) e profissional.
---

# Apresentação: câmera + gravação de tela

> **A regra que resume as outras:** tem de parecer que a pessoa está **falando enquanto usa o computador**, como numa gravação do OBS. Não é slide nem colagem de fotos e recortes. Efeito que quebre essa sensação sai, por mais bonito que seja.

Scripts em `${CLAUDE_SKILL_DIR}/scripts/`. Nos comandos desta skill, `S` é essa pasta e `py` é o Python da máquina (`python3` no macOS e no Linux).

## Arquivos (leia só o que a etapa pede)

| Arquivo | Quando ler |
| --- | --- |
| `gostos.md` | **sempre, antes de montar**: preferências padrão e onde ficam as da pessoa |
| `briefing.md` | **no começo de todo vídeo novo**: mostrar os 3 layouts e fazer as perguntas de clicar |
| `montagem.md` | decupar, cortar a fala, sincronizar e renderizar |
| `animacoes.md` | criar animação que explica o projeto (abertura, mecanismo, final) |
| `estilos/gravacao-de-tela.md` | vertente padrão: layouts, medidas, doses |
| `estilos/profissional.md` | abertura, capítulos, fundos, trilha |
| `biblioteca.md` | onde fica a biblioteca de efeitos e a licença de cada grupo |
| `entrega.md` | exportação, YouTube, capa, limpeza |

## Primeira vez nesta máquina

Rode `py S/preparar.py`. Ele confere Python, ffmpeg, pacotes e a biblioteca, e diz o que falta. Instale só com o ok da pessoa. Sem a biblioteca a skill funciona, mas fica sem fundos animados, máscaras, sons e trilhas: **ofereça baixar** (`biblioteca.md`), dizendo o tamanho, e só baixe com o ok.

## Escolher a vertente

| | **Gravação de tela** (padrão) | **Profissional** |
| --- | --- | --- |
| Sensação | "estou no OBS te mostrando" | "produção de estúdio sobre uma tela real" |
| Use em | avaliação de disciplina, entrega rápida, tutorial | banca, congresso, portfólio, processo seletivo, cliente |
| Abertura | animação do projeto, título curto ou direto na tela | cartela com título e equipe, ou animação do projeto |
| Entre assuntos | corte ou troca de layout | cartela de capítulo por máscara |
| Trilha | opcional, bem baixa | sim, com ducking |
| **A tela** | **grande, inteira e viva** | **grande, inteira e viva: isto não muda** |

Quem escolhe é a pessoa, entre os 3 layouts numerados do `briefing.md`: 1 e 2 são "gravação de tela", 3 é "profissional".

## Regras de ouro

1. **Tela inteira é a base:** a gravação aparece grande e completa em pelo menos 70% do tempo de tela.
2. **Um recurso por vez:** destaque **ou** zoom. O zoom é pontual e sempre volta para a tela inteira.
3. **A tela mostra o que está sendo dito**, na palavra em que é dito. Se a gravação ainda vai chegar lá, use outro trecho ou **pause** no quadro certo. Cursor e seleção contam.
4. **Demonstração roda de verdade.** Pausa é para explicação; clique e resultado aparecem acontecendo.
5. **A frase termina.** Corte só em silêncio, com folga, nunca com a ideia pela metade.
6. **Decupe tudo antes de montar** e escolha a melhor tomada, não a primeira que servir.
7. **Fala direta.** Saem silêncio, erro, gaguejo e repetição. Trecho confuso vira câmera + animação curta.
8. **Promessa cumprida.** Se a pessoa diz "isso aparece na simulação", aparece; senão a frase sai.
9. **Começo em movimento e final com ideia.** Sem fade de abertura ou de encerramento.
10. **Texto mínimo.** Sem legenda completa, sem texto por cima da simulação.
11. **Não inventar.** Nomes, disciplina, instituição e valores técnicos só do que foi dito ou está nos arquivos.
12. **O que a pessoa diz no áudio para o editor é instrução** ("corta essa parte"): obedeça e tire a fala do vídeo.

## Fluxo

1. **Conferir o pacote:** câmera, gravação de tela, clipes, enunciado (tempo e itens obrigatórios), nomes da equipe. Procure **dados sensíveis na tela**: senha, e-mail, conversa, pasta pessoal.
2. **Briefing** (`briefing.md`): mostre a folha com os layouts 1, 2 e 3, feita com a gravação da pessoa, e faça as perguntas de clicar. **Não comece a montar sem isso.**
3. **Preparar e transcrever** (`montagem.md`, 1 e 2).
4. **Decupar a tela e a fala:** o que existe, em que tempo, qual a melhor tomada.
5. **Montar a fala primeiro**; só então casar a tela com ela.
6. **Escolher o que merece animação** (`animacoes.md`): quase sempre a abertura, e o ponto mais difícil de entender.
7. **Montar a tela, os layouts e os destaques**; rodar `conferir` e a folha `quadros`.
8. **Mostrar a folha de quadros** no primeiro vídeo de cada pessoa, antes do render completo.
9. **Renderizar, mixar e conferir o arquivo final.**
10. **Entregar** (`entrega.md`). Devolutiva: refazer **só o trecho** tocado e anotar o gosto novo (`gostos.md`).

Mantenha um `00-estado.md` na pasta de trabalho (versão, decisões, próximo passo): o vídeo leva mais de uma conversa.

## Checagem final

- [ ] Nenhuma frase cortada, repetida ou incompleta (leia a transcrição da voz **editada**)
- [ ] Folha `quadros`: em cada quadro a tela mostra o assunto da legenda, com o cursor no lugar certo
- [ ] Todo componente, função ou botão citado aparece quando é citado, e a caixa contorna o certo (veja em resolução cheia)
- [ ] `conferir` sem aviso, ou aviso com motivo
- [ ] Dá para ver a pessoa usando o PC: clicando, rolando, rodando
- [ ] Primeiros 3 s com movimento e assunto; final sem fade
- [ ] Nomes, acentos e unidades conferidos; nenhum dado sensível visível
- [ ] −14 LUFS, pico até −1 dBTP; imagem e som com a mesma duração; duração dentro do pedido
