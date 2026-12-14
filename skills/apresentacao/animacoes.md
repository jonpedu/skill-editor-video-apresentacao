# Animação que explica o projeto

O recurso que mais ajuda quem assiste: em vez de falar por cima de um quadro parado, **mostrar o mecanismo acontecendo**. Vale para qualquer tema: circuito, algoritmo, processo, estrutura, experimento, fluxo de dados.

## Onde usar

| Momento | O que a animação faz | Duração |
| --- | --- | --- |
| Abertura | mostra o que o projeto faz enquanto a pessoa se apresenta | 10 a 25 s |
| Trecho confuso | troca a tela por uma explicação visual | 8 a 15 s |
| Caminho que não se vê na tela (corrente, sinal, dado) | o fio se desenha e o resto escurece | 3 a 6 s |
| Detalhe pequeno (monitor, motor, medidor) | o pedaço do vídeo aparece ampliado, **rodando** | enquanto for assunto |
| Final | os pontos principais, cada um com a sua cena | 8 a 15 s |

Não anime o que a gravação já mostra bem. Simulação funcionando vale mais que desenho dela.

## Como pensar, antes do código

1. **Uma frase:** "o que precisa ficar claro é que ___". Se não couber numa frase, são duas animações.
2. **Um objeto central**, desenhado com formas planas, parecido com o do projeto (a placa, o tanque, a fila, a viga). Nada de ícone genérico.
3. **O mecanismo como função do tempo.** Escreva `nivel(t)`, `posicao(t)` ou `estado(t)` e desenhe tudo a partir dela. É isso que faz os números, as cores e o movimento concordarem.
4. **Os estados** (andando, parou, virou) com os nomes e os valores reais do trabalho, tirados do código ou do relatório. Nunca inventados.
5. **As palavras que disparam cada coisa.** Liste: palavra → o que acontece. O nome de uma parte aparece quando ela é citada.

## Peças prontas (`montar.py`)

| Peça | Para quê |
| --- | --- |
| `@animacao(ini, ate)` | liga uma função `(cv, t, a)` só naquele trecho |
| `Palco(w, h, cor)` | superfície de desenho: `caixa`, `circulo`, `arco`, `linha`, `poli`, `seta`, `escreve`, `grade` |
| `palco.poe(objeto, x, y, ang, esc)` | objeto (um `Palco` sem cor de fundo) que anda, gira e cresce, com sombra |
| `palco.grade(passo, dx, dy, cor)` | chão que anda: o objeto fica no centro do quadro e parece se deslocar |
| `caminho(cv, pontos, k, cor, gravacao="tela")` | fio ou sinal se desenhando, com o resto escurecido |
| `chamada(cv, t, ini, ate, titulo, sub, peca, rotulo, cor)` | fio da peça até o nome dela |
| `estados(cv, nomes, atual, x, y, larg)` | barra com as etapas; a atual acende |
| `recorte("tela", t, caixa, w, h)` + `moldura(…)` | pedaço ampliado do vídeo, rodando |
| `popup(…, escurece=.45, pos=(x, y))` | o mesmo, como lupa sobre a tela |
| `vai(t, ini, ate)`, `sua`, `freia`, `mola` | entrada, saída e curvas |
| `escreve(cv, texto, x, y, tam, cor)` | texto solto, número vivo |

As animações ficam num `cenas.py` ao lado do `montagem.py` (é lido sozinho). Comece por `modelo-cenas.py`: um reservatório que enche, com sensor e válvula. Aproveite a estrutura e **troque o objeto pelo do projeto**.

```python
@animacao(T("gnd"), T("gnd", "fim"))
def retorno(cv, t, a):
    caminho(cv, [(1122, 637), (1098, 1006), (786, 1006)], freia((t - T("gnd", "retorno")) / 1.0), VERDE, a, gravacao="tela")
```

## Acabamento

- Entradas de 0,3 a 0,6 s com desaceleração; objeto que anda acelera e freia. Nada dispara nem para seco.
- Uma cor por significado, a mesma do resto do vídeo. No máximo três cores vivas por cena.
- Sempre um **número vivo** quando houver medida (distância, nível, tempo): é o que liga o desenho ao projeto.
- O quadro 0 já tem movimento. A última posição fica parada 0,5 s antes de sair.
- Layout `camera` (pessoa à direita, animação em x 60–1060) na abertura; `painel` para caminho sobre a tela.
- Confira em **resolução cheia**, nos instantes em que cada palavra cai: `quadros folha.jpg 3.2,5.8,7.1`.

**Passou do ponto:** partículas soltas, brilho neon, tudo pulsando, objeto genérico, cinco cartões iguais, texto que repete a fala inteira.
