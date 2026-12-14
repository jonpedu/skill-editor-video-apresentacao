# Estilo "gravação de tela" (padrão)

Parece que a pessoa abriu o OBS e foi explicando. O acabamento existe, mas não chama atenção. No `montagem.py`: `estilo("gravacao")`.

## Layouts

| Nome | O que é | Quando |
| --- | --- | --- |
| `cheia` | tela em 1920×1080 e câmera 290×362 num canto | abrir programa, navegar, demonstrar, simular |
| `painel` | tela 1500 px à esquerda, câmera 334×418 no alto à direita, seção e cartão embaixo dela | explicar circuito, código, esquemático |
| `dupla` | tela 1180 px e câmera 580×900 | apresentar-se, concluir |
| `camera` | câmera grande à direita, esquerda livre | animação que explica (`animacoes.md`) |
| `so_tela` | só a gravação | quando a câmera cobriria algo importante; poucos segundos |

A gravação aparece **inteira**, na proporção em que foi feita. Ritmo sugerido: 50–60% `painel`, 30–40% `cheia`, o resto `dupla` ou `camera`. Troque de layout quando o assunto muda de natureza, não para movimentar; duas trocas em menos de 5 s é demais. No `cheia`, escolha um canto livre (`canto="id"`, `"sd"`, `"ie"`, `"se"`) e mantenha o mesmo no vídeo inteiro.

## Recursos e dose

| Recurso | Dose |
| --- | --- |
| Destaque (parte clara, resto escurecido, etiqueta) | livre na explicação, um por vez; **nenhum durante a simulação** |
| Zoom | até 1 por minuto, 3 a 6 s, mostrando pelo menos 55% da gravação |
| Cartão | título de 1 a 3 palavras e apoio de até 8 |
| Pop-up e lupa | 1 a 3 no vídeo: resultado junto do código, monitor serial ampliado |
| Seção | 3 a 5 |
| Clique | em cada botão apertado, −20 dB |
| Trilha | opcional; −14 dB em relação à voz |

## Visual

Fundo marinho `#0B1220` com brilhos discretos. Segoe UI (no Windows) ou Inter; letra monoespaçada no cartão de código (`mono=True`). Ciano é o destaque; âmbar para alimentação, verde para resultado certo, vermelho para alerta. A cor de um componente é a mesma do começo ao fim.

## Abertura e final

**Abertura**, da mais simples para a mais autoral, sempre com movimento no quadro 0:
1. `abertura(2.6, título, contexto, [equipe])`, com a primeira frase entrando ainda sobre ela;
2. direto no resultado funcionando, com o título por cima;
3. animação do que o projeto faz, enquanto a pessoa se apresenta (`animacoes.md`).

**Final:** a imagem se resolve com algo do trabalho (o LED apaga, a janela fecha, a tela desliga como um monitor) ou com os pontos principais, cada um com a sua cena. Última frase completa, 0,5 a 1 s de respiro, fim.
