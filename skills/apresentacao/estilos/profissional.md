# Estilo "profissional"

A mesma tela real, com embalagem de produção. No `montagem.py`: `estilo("profissional")`. Layouts e doses são os de `gravacao-de-tela.md`; aqui está só o que muda.

> **O acabamento entra nas bordas, não na explicação:** abertura, troca de capítulo, fundo atrás da janela, encerramento. Enquanto a pessoa explica, o vídeo é tão limpo quanto no outro estilo.

| Elemento | Como fica | Função |
| --- | --- | --- |
| Abertura | cartela de 2,6–3,5 s com fundo animado, título, contexto e equipe | `abertura(…)` |
| Capítulos | cartela de 1,5 s com número grande, num respiro da fala | `capitulo(…)` |
| Fundo | textura da biblioteca recolorida para a paleta | automático |
| Seção | barra de progresso por capítulos | `secao(…)` |
| Letra | Inter (vem com a skill) | automático |
| Trilha | sempre, baixa, com ducking | `trilha(…)` |
| Terço inferior | nome e função na primeira aparição, 3–4 s | `texto(…)` |

**Capítulos:** 3 a 5, e só acima de 3 min. A cartela precisa de silêncio: reserve `cap1 | - | 0 | 1.8 | 0` no `fala.txt`.

## Paletas testadas

```python
estilo("profissional")                                              # azul: tecnologia, engenharia
estilo("profissional", destaque=(255, 138, 76),                     # grafite e laranja: hardware, portfólio
       base=(17, 18, 21), luz=(96, 100, 112))
estilo("profissional", destaque=(45, 212, 191),                     # petróleo: saúde, ambiente, dados
       base=(6, 20, 24), luz=(40, 130, 130))
```

Uma cor de destaque por vídeo. `video=` e `cartela=` trocam os fundos por outro clipe (`BIB / "elementos/fundos-animados/…"`).

## Da biblioteca, o que combina

| Para | Use |
| --- | --- |
| Fundo da janela | `fundos-animados/grade/` 14 (padrão), 3, 15; `topografico/` 34 |
| Cartelas | `fundos-animados/tecnologia/` 31 (padrão); `gradiente-e-espaco/` 17, 32, 36 |
| Máscara de capítulo (`mascara=`) | 10 diagonais (padrão), 17 onda, 8 blocos; também 7, 9, 16, 18 |
| Vazamento de luz | no máximo um, na abertura (`acabamento.py luz`) |
| Som de capítulo | par de transição, −16 a −20 dB, com o `som` no meio da máscara (0,35 s depois do início) |

**Não combina:** setas coloridas, balões, "inscreva-se", glitch, partícula colorida e qualquer overlay **por cima da gravação de tela**.

**Passou do ponto** se você lembra da transição e não do conteúdo, se as cartelas somam mais de 5% do vídeo, ou se a tela ficou menor para caber enfeite.
