# Começo: 3 layouts e poucas perguntas

Faça isto em **todo vídeo novo**, antes de decupar. A pessoa escolhe vendo, clica nas respostas, e a edição já nasce perto do gosto dela. Em ajuste de um vídeo que já existe, pule.

## 1. Antes de perguntar

Leia o pedido, o enunciado, os gostos já registrados (`gostos.md`) e confira as gravações. **Não pergunte o que já está respondido:** tire a pergunta, ou ponha a resposta conhecida como primeira opção, com "(o que você usou da última vez)".

## 2. Mostrar os 3 layouts, com a gravação da pessoa

```
py <scripts>/layouts.py "<camera>" "<tela>" "layouts.jpg" --t-camera 8 --t-tela 40 --titulo "<nome do trabalho>" --secao "<1º assunto>"
```

- Escolha tempos em que a pessoa está de olhos abertos e a tela mostra o projeto. Olhe a imagem antes de mostrar: rosto cortado se corrige com `--rosto x,y` (fração da câmera); vídeo deitado, com `--girar 90`.
- Confira se nada sensível aparece na tela.
- **Mostre a imagem na conversa** (envie o arquivo, se o aplicativo permitir; senão, dê o link). Só depois pergunte.
- Só há câmera, ou só há tela? Pule a imagem e a pergunta 1.

| Nº | Layout | Combina com |
| --- | --- | --- |
| **1** | **Painel:** tela grande à esquerda, câmera no alto, tópicos embaixo dela | explicar circuito, código, esquemático, planilha |
| **2** | **Tela cheia:** como no OBS, câmera pequena num canto | demonstrar programa, tutorial, simulação |
| **3** | **Profissional:** abertura, capítulos, fundo animado, trilha | banca, congresso, portfólio, cliente |

## 3. Perguntar com opções de clicar

Use a ferramenta de perguntas com opções (no Claude Code, `AskUserQuestion`: até 4 perguntas por vez, de 2 a 4 opções, e a pessoa sempre pode escrever outra resposta). Ponha a recomendada primeiro, com o motivo na descrição. Cada pergunta precisa se entender sozinha. **No máximo duas rodadas**; a segunda só com o que ainda fizer diferença.

Sem essa ferramenta (outro agente de IA), mande as perguntas numeradas numa mensagem só, com opções a, b, c, e aceite resposta curta como "1, 2b, 3a".

**Rodada 1**

| Pergunta (título curto) | Opções |
| --- | --- |
| Qual dos 3 layouts da imagem você prefere? (Layout) | 1 Painel · 2 Tela cheia · 3 Profissional · Misturar 1 e 2 |
| Para que é o vídeo? (Destino) | Trabalho de faculdade · Banca ou congresso · Tutorial ou aula · Portfólio ou cliente |
| Quanto tempo ele pode ter? (Duração) | Até 3 min · 3 a 5 min · 5 a 8 min · O que o conteúdo pedir |
| Quer animações que expliquem o projeto? (Animações) | Na abertura e no trecho mais difícil · Só na abertura · Só no trecho difícil · Sem animação |

**Rodada 2** (só o que ainda não se sabe)

| Pergunta | Opções |
| --- | --- |
| Como o vídeo começa? (Abertura) | Animação do projeto · Título e equipe · Direto no resultado funcionando |
| Quanto cortar da fala? (Ritmo) | Enxuto: só o essencial · Equilibrado · Quase tudo: só erros e silêncios |
| E o som? (Trilha) | Sem trilha · Trilha bem baixa · Trilha presente |
| Qual paleta? (Cores) | Azul · Grafite e laranja · Petróleo |

Não há pergunta para o que é regra da skill (tela legível, frase completa, nada inventado) nem detalhe técnico (formato, volume, taxa de quadros). Nomes da equipe e enunciado que faltarem, peça junto, em texto.

## 4. O que cada resposta muda

| Resposta | Na edição |
| --- | --- |
| Layout 1 | `estilo("gravacao")`; `painel` em 60–70% do tempo, `cheia` na demonstração |
| Layout 2 | `estilo("gravacao")`; `cheia` em 70–80%, `painel` só para código ou esquemático |
| Misturar 1 e 2 | `painel` ao explicar, `cheia` ao demonstrar, meio a meio |
| Layout 3 | `estilo("profissional")`; `painel` e `cheia` como no 1, mais `abertura` e `capitulo` |
| Faculdade | cobrir os itens do enunciado na ordem dele; nomes no início |
| Banca, congresso | ritmo calmo, 1,0–1,05×; objetivo no começo e conclusão no fim |
| Tutorial | passos numerados nas seções; cliques visíveis; não acelerar a demonstração |
| Portfólio, cliente | resultado funcionando nos primeiros 10 s; menos código, mais efeito prático |
| Duração | corte conteúdo até caber; nunca passe de 1,15× para caber |
| Animações | quais momentos animar (`animacoes.md`) |
| Abertura | animação no `cenas.py` · `abertura(…)` · trecho do resultado com `texto(…)` |
| Ritmo enxuto | uma ideia, uma frase; `--vel` 1,08–1,12 |
| Quase tudo | só erro, gaguejo e silêncio; `--vel` 1,0–1,05 |
| Trilha | nenhuma · `db=-16` · `db=-12`, sempre com ducking |
| Paleta | `estilos/profissional.md`; nos layouts 1 e 2, só a cor de `destaque=` |

## 5. Fechar

Repita em **duas linhas** o que entendeu ("Painel com demonstração em tela cheia, até 5 min, animação na abertura, sem trilha") e comece, sem pedir outra confirmação. Anote no `00-estado.md` e, o que parecer gosto permanente, junto dos gostos da pessoa.

Se ela responder "tanto faz" ou não responder: layout 1 para faculdade, 2 para tutorial, 3 para banca, portfólio e cliente; animação na abertura e no trecho difícil; sem trilha nos layouts 1 e 2.
