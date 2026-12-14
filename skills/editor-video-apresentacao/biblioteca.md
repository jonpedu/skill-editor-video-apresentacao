# Biblioteca de efeitos (opcional)

Fundos animados, máscaras, overlays, texturas, ícones, sons e trilhas. É grande demais para o Git: baixe pelo link do README do repositório e descompacte.

**Onde a skill procura,** nesta ordem: `$APRESENTACAO_BIBLIOTECA` → uma pasta `biblioteca/` no projeto atual ou acima dele → `~/apresentacao-biblioteca`. Confira com `py S/preparar.py`. O arquivo `LEIA-ME.md` dela lista o conteúdo e as licenças.

**Sem biblioteca:** tudo funciona. O estilo profissional usa um fundo desenhado e uma varredura diagonal nos capítulos, e `clique()` fica sem som.

## Uso

- Na montagem, `BIB / "caminho"` aponta para ela: `som(T("cap1", mais=.35), BIB / "sfx/…wav", db=-18)`.
- Grão, luz e máscara entre dois vídeos prontos: `py S/acabamento.py` (`luz`, `camada`, `matte`; ajuda no próprio arquivo). Luz e partícula estão sobre preto e entram em `screen`.
- Não edite os originais: copie para a pasta do vídeo o que for modificar.

## Licença

Leia o `LEIA-ME.md` antes de publicar. Música de Kevin MacLeod **exige crédito** na descrição. Item sem licença comprovada: avise a pessoa qual é e deixe a decisão com ela, principalmente em vídeo público ou comercial.
