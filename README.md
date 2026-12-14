# Editor de vídeo de apresentação: edite seu vídeo de apresentação com o Claude Code

Você grava a câmera e a tela, aponta a pasta e pede *"edita meu vídeo do trabalho"*. A skill ensina o Claude a:

- cortar a fala nos silêncios, tirando erro, gaguejo e enrolação;
- casar a tela com o que está sendo dito, palavra por palavra;
- destacar componentes, ampliar detalhes e abrir a simulação junto do código;
- **criar animações que explicam o seu projeto**;
- montar abertura, capítulos e final, mixar e entregar em 1080p pronto para o YouTube.

Tudo roda no seu computador. Há dois estilos: **gravação de tela** (cara de OBS) e **profissional** (capítulos, fundo animado, trilha).

## Instalar

**Jeito mais simples:** abra o Claude Code e mande:

> Instale a skill deste repositório para mim: https://github.com/jonpedu/editor-video-apresentacao

**Como plugin** (recebe atualizações), no Claude Code:

```
/plugin marketplace add jonpedu/editor-video-apresentacao
/plugin install editor-video-apresentacao@jonpedu
```

**À mão:** copie a pasta `skills/editor-video-apresentacao` para `~/.claude/skills/` (no Windows, `C:\Users\<você>\.claude\skills\`).

Depois abra uma conversa nova.

## O que precisa no computador

| | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Python 3.9+ | `winget install Python.Python.3.12` | `brew install python` | já vem |
| ffmpeg | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `apt install ffmpeg` |
| Pacotes | `py -m pip install -r requirements.txt` | `python3 -m pip install -r requirements.txt` | igual ao macOS |

Se preferir, peça ao Claude: *"prepare a skill editor-video-apresentacao nesta máquina"*. Foi testada no Windows 11; nos outros sistemas, ainda não.

## Biblioteca de efeitos (opcional)

Sons, trilhas com licença livre, ícones e fontes: **[baixar no Google Drive](LINK-DO-DRIVE)**

Descompacte em `~/apresentacao-biblioteca` (no Windows, `C:\Users\<você>\apresentacao-biblioteca`), de modo que exista `apresentacao-biblioteca/elementos`. Para guardar em outro lugar, crie a variável de ambiente `APRESENTACAO_BIBLIOTECA` com o caminho. As licenças estão no `LEIA-ME.md` dela. A skill funciona sem a biblioteca.

## Usar

Deixe numa pasta a gravação da câmera e a da tela (e o enunciado, se houver) e peça:

> Edite meu vídeo de apresentação. As gravações estão em `C:\trabalho\gravações`. O limite é 5 minutos e a equipe é…

Ele começa mostrando **3 layouts montados com a sua própria gravação**, para você escolher 1, 2 ou 3, e faz algumas perguntas de clicar (destino, duração, animações, trilha). Depois edita e mostra uma folha de quadros antes de renderizar. Diga do que gostou e do que não gostou: ele guarda os seus gostos em `~/.claude/apresentacao/meus-gostos.md` e usa no próximo vídeo.

**Dicas de gravação:** fale perto do microfone, faça uma pausa de 1 segundo quando errar e repita a frase inteira, feche abas e notificações pessoais.

## Licença

Código e textos: MIT. Fonte Inter: SIL OFL 1.1. Os itens da biblioteca têm licença própria.
