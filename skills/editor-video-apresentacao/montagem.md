# Montagem: da gravação bruta ao vídeo

`S` = `${CLAUDE_SKILL_DIR}/scripts`. No macOS e no Linux, troque `py` por `python3`.

| Script | Para quê |
| --- | --- |
| `layouts.py` | folha com os 3 layouts numerados, feita com as gravações da pessoa (`briefing.md`) |
| `decupar.py preparar` | cópia de trabalho com taxa constante + `.wav`; gira (`--girar`) e desespelha (`--espelhar`) |
| `decupar.py folha` | folhas de contato com o tempo em cada quadro; `--so-mudou` pula a tela parada |
| `transcrever.py` | fala em texto, com o tempo de cada palavra |
| `fala.py pausas`, `fala.py montar` | mede silêncios; monta a voz a partir do `fala.txt` e audita as emendas |
| `montar.py conferir`, `quadros` | mede a montagem; folha de sincronia com o que está sendo dito em cada quadro |
| `montar.py render`, `final` | grava em partes de 10 s (`--de/--ate` refaz um trecho; `--continuar` retoma); junta e mixa em −14 LUFS |
| `acabamento.py` | grão, luz e máscara da biblioteca sobre vídeo pronto |
| `modelo-fala.txt`, `modelo-montagem.py`, `modelo-cenas.py` | pontos de partida: copie para a pasta do vídeo e troque |

## Pastas

```
edição de vídeo/
  gravações/        originais (nunca alterar nem apagar)
  trabalho/         cópias, fala.txt, fala/, montagem.py, cenas.py, partes/, 00-estado.md
  <Título> - versão N.mp4
```

Os caminhos dentro de `montagem.py` e `fala.txt` são relativos à pasta em que eles estão.

## 1. Preparar

```
py S/decupar.py preparar "gravações/camera.mp4" "trabalho/camera.mp4"
py S/decupar.py preparar "gravações/tela.mp4"   "trabalho/tela.mp4" --altura 1080
```

- **Nunca monte sobre o original:** celular e gravador de tela usam taxa variável, e buscar um tempo neles devolve o quadro errado.
- Câmera frontal costuma vir espelhada: confira texto de camisa ou cartaz. Para trechos em `camera` ou `dupla`, use `--altura 1920`.
- Compare a duração da imagem com a do som.

## 2. Transcrever

```
py S/transcrever.py "trabalho/camera.wav" "trabalho/transcricao"
```

Na primeira vez baixa o modelo de voz (cerca de 500 MB). Leia **tudo** e marque: instruções ao editor, erros e gaguejos, frases incompletas e as melhores frases. Termo técnico sai errado na transcrição: corrija pelo material do trabalho.

## 3. Decupar a tela

`folha` a cada 2 s na gravação inteira (`--cada 2`), e a cada 0,5 s nos trechos disputados. Monte a tabela antes de escrever código:

| Assunto | Fala (s) | Tela: tomadas (s) | Escolhida e por quê | Cursor |
| --- | --- | --- | --- | --- |
| regulador | 110,2–113,8 | 18,0–18,5 · 92,3–95,0 | 18,0: clica no componente | em cima |

- Ache o segundo exato por sinais da tela: valor que muda, botão que acende, seleção no código.
- Assunto sem imagem: procure nas outras gravações; não havendo, faça uma animação curta ou corte a fala.
- Coordenada de destaque se lê num quadro em **tamanho real**, nunca na miniatura.

## 4. Montar a fala (antes da tela)

Copie `modelo-fala.txt` para `fala.txt`. Uma linha por **ideia completa**, na ordem que conta melhor a história.

```
py S/fala.py montar fala.txt fala --vel 1.08
py S/transcrever.py fala/voz.wav fala
```

- O corte cai sozinho no silêncio medido. "CONFERIR emenda" = o tempo escolhido está no meio de uma fala: ajuste o número.
- Respiro de 0,25–0,40 s entre frases e 0,6 s antes de mudar de assunto. Velocidade entre 1,05× e 1,15×, igual no vídeo todo.
- Leia a nova transcrição de ponta a ponta: cada frase termina? Quem não viu a gravação entende?
- Duas pessoas: uma linha `@` para cada uma; troque em mudança de assunto.

## 5. Montar a tela

Copie `modelo-montagem.py` para `montagem.py`. Os tempos saem da fala: `T("fonte", "regulador")` é o instante em que "regulador" é dito na frase `fonte`, e continua certo se a fala for remontada.

```python
tela(T("fonte"), "tela", 18.0, 21.5)   # corre em tempo real de 18,0 a 21,5 s e fica parada ali
```

- Chegar em movimento e parar no assunto mantém a sensação de uso real. **Pausa** na explicação; **corre** na demonstração.
- Pausa acima de 12 s pede um trecho novo, um destaque que muda ou a volta para a câmera.
- Escolha o `ini` para o cursor **já estar no componente** quando ele é citado.
- `destaque` dura enquanto o componente é o assunto. `popup` mostra a simulação sobre o código; com `escurece=.45` vira lupa.
- Animações próprias no `cenas.py`: `animacoes.md`.

## 6. Conferir

```
py S/montar.py montagem.py conferir
py S/montar.py montagem.py quadros folha.jpg
```

Em cada quadro, leia a legenda e pergunte: a tela mostra isso? O cursor está onde devia? A caixa contorna o componente certo? Depois gere quadros extras (`quadros folha.jpg 3.2,5.8`) nas trocas de layout, nas animações e nos 3 primeiros segundos.

## 7. Renderizar

```
py S/montar.py montagem.py render --processos 3
py S/montar.py montagem.py final "<Título> - versão 1.mp4"
```

- Cerca de 1 a 2 min de máquina por minuto de vídeo. Faltando memória, `--processos 2`.
- **Ajuste pontual:** `render --de 312 --ate 340` e depois `final`. Se a duração da fala mudar, o render é completo.
- No Windows, arquivo aberto no player não pode ser substituído: salve com outro nome.

## Erros comuns

| O que acontece | Como evitar |
| --- | --- |
| Tela mostrando outro assunto | trabalhar na cópia de taxa constante |
| Frase terminando no ar | ler a transcrição da voz **editada** |
| Destaque no lugar errado | conferir rótulo, fala e caixa no mesmo quadro, em tamanho real |
| Nome ou valor inventado | só o que está no material |
| Senha visível na tela | olhar todo quadro com login, configuração ou navegador |
| Som baixo | sempre `final`, que mixa em −14 LUFS |
