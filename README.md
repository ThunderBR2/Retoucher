# Retoucher

Skill para o Claude que retoca imagens e vídeos até ficarem o mais próximo possível do original, sem mexer no que já está bom.

A cada retoque você recebe:

- **o arquivo final no tamanho original**, em PNG ou MP4;
- **uma página de antes e depois com slider**, com a visão geral e cada ajuste de perto;
- **um resumo** do que mudou e do que não foi corrigido.

## Como funciona

| | Imagem | Vídeo |
|---|---|---|
| Método | Divide em partes, refaz cada detalhe isolado e encaixa de volta só os pixels que mudaram | Corrige quadro a quadro com a textura, a cor e o som da gravação |
| Usa IA geradora | Sim. **Exige um CLI ou MCP com o Seedream 5.5** | Não |
| Gasta créditos | Sim, da ferramenta que você conectar | Não |
| Proteção | Áreas marcadas, como o rosto, ficam idênticas | Cada ajuste fica limitado a uma área, a uma cor e a um trecho |

## Instalar

**Claude Code**

```
/plugin marketplace add ThunderBR2/Retoucher
/plugin install retoucher@retoucher
```

**Claude (site e aplicativo)**

Baixe este repositório, rode `python ferramentas/empacotar.py` e envie o arquivo `dist/retoque-fiel-ao-original.skill` na área de skills.

**No computador** é preciso ter Python 3.9 ou mais novo, `numpy` e `ffmpeg`. Para conferir:

```
python skills/retoque-fiel-ao-original/scripts/verificar.py
```

### Requisito para imagens: Seedream 5.5

Para retocar **imagens**, o Claude precisa ter conectado algum **CLI ou MCP que ofereça o modelo Seedream 5.5**. Sem isso, a skill avisa e não faz o retoque.

- Exemplos: Dreamina (CLI, com script pronto nesta skill) e Higgsfield (MCP). Nenhum dos dois é obrigatório.
- Qualquer outro CLI ou MCP com o Seedream 5.5 e imagem de entrada serve, com os mesmos recortes e prompts.
- A geração consome créditos da conta que você conectar.

Para retocar **vídeos**, nada disso é necessário.

### Recomendado: DaVinci Resolve

Conecte também o **MCP do DaVinci Resolve**. Ele não é obrigatório, mas melhora o resultado, principalmente em vídeo.

Quando o Claude identifica o DaVinci, ele mesmo decide em quais ajustes vale usá-lo: máscaras que acompanham o objeto, cor por área, estabilização, borrão de movimento e limpeza de voz. O trabalho é feito em um projeto novo, sem mexer nos seus. Sem o DaVinci, a skill usa só os próprios scripts.

Alguns recursos dependem da versão e da edição do DaVinci (gratuita ou Studio).

## Usar

Envie o arquivo e a referência e peça com suas palavras:

> Deixe esta imagem fiel a esta foto original.

> Corrija os defeitos deste vídeo em 4K usando a gravação como referência.

## Estrutura

```
.claude-plugin/                  instalação pelo Claude Code
skills/retoque-fiel-ao-original/
├── SKILL.md                     o processo e as regras de entrega
├── references/
│   ├── imagem.md                guia do retoque por partes
│   ├── video.md                 guia do retoque quadro a quadro
│   ├── davinci.md               quando e como usar o DaVinci Resolve
│   ├── pagina.md                guia da página de antes e depois
│   └── problemas.md             avisos, sintomas e soluções
├── scripts/
│   ├── verificar.py             confere o que está instalado
│   ├── iniciar.py               cria a pasta da rodada
│   ├── imagem.py                compara, recorta, escolhe e monta
│   ├── video.py                 analisa, testa, aplica e confere
│   ├── pagina.py                monta a página
│   ├── dreamina.py              gera recortes para quem usa o Dreamina (opcional)
│   └── base.py                  funções comuns
└── assets/                      modelos da página, dos planos e do relatório
ferramentas/empacotar.py         gera o arquivo .skill
tests/                           testes automáticos
```

## Testar

```
python -m unittest discover -s tests -v
```

Os testes criam as próprias imagens e vídeos e não gastam créditos.

## Limites

- Sem uma referência, a skill corrige defeitos visíveis, mas não garante fidelidade.
- Rostos de pessoas reais não são refeitos com IA.
- O vídeo precisa ser SDR (Rec.709) e ter um plano contínuo por vez.
- Borrão de movimento forte e formas que se deformam não têm correção confiável pelos scripts; o DaVinci pode ajudar em alguns casos.
- Um vídeo 4K de 8 segundos leva cerca de meia hora em um computador comum.

## Licença

[MIT](LICENSE): qualquer pessoa pode usar, adaptar e distribuir, mantendo o aviso de autoria.
