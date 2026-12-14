# Biblioteca de efeitos (opcional)

Fundos animados, máscaras, overlays, texturas, ícones, sons e trilhas. Fica no Google Drive, fora do Git, e a skill baixa sozinha:

```
py S/baixar_biblioteca.py                biblioteca livre, 58 MB
py S/baixar_biblioteca.py --efeitos      + efeitos do pack, 637 MB
```

| Parte | O que tem | Licença |
| --- | --- | --- |
| **livre** | ícones, fontes, sons sintetizados, trilhas de Kevin MacLeod | permite usar e repassar; as trilhas pedem crédito |
| **efeitos do pack** | transições por máscara, luzes, grão, partículas, fundos animados, texturas, sons reais | **não verificada**: o pack não diz de quem é cada arquivo |

**Antes de baixar, pergunte** (opções de clicar): só a livre (recomendada), as duas, ou nenhuma. Diga o tamanho e, para os efeitos, que a licença não é conhecida. O estilo profissional aproveita mais os efeitos. Pouco espaço no disco principal: `--pasta D:/apresentacao-biblioteca`; a skill lembra do lugar.

Se o download falhar, a pessoa baixa pelo navegador em https://drive.google.com/drive/folders/18mAfBLsbgr5WmI9e_f0PxcBQLELY131q e descompacta os dois `.zip` no mesmo lugar, de modo que exista `apresentacao-biblioteca/elementos`.

**Onde a skill procura,** nesta ordem: `$APRESENTACAO_BIBLIOTECA` → uma pasta `biblioteca/` no projeto atual ou acima dele → o lugar em que o comando instalou → `~/apresentacao-biblioteca`. Confira com `py S/preparar.py`.

**Sem biblioteca:** tudo funciona. O estilo profissional usa um fundo desenhado e uma varredura diagonal nos capítulos, e `clique()` fica sem som.

## Uso

- Na montagem, `BIB / "caminho"` aponta para ela: `som(T("cap1", mais=.35), BIB / "sfx/…wav", db=-18)`.
- Grão, luz e máscara entre dois vídeos prontos: `py S/acabamento.py` (`luz`, `camada`, `matte`; ajuda no próprio arquivo). Luz e partícula estão sobre preto e entram em `screen`.
- Não edite os originais: copie para a pasta do vídeo o que for modificar.

## Licença

Leia o `LEIA-ME.md` antes de publicar. Música de Kevin MacLeod **exige crédito** na descrição. Item sem licença comprovada: avise a pessoa qual é e deixe a decisão com ela, principalmente em vídeo público ou comercial.
