---
name: retoque-fiel-ao-original
description: Retoca imagens e vídeos para ficarem o mais próximo possível do original (foto, frame ou gravação de referência). Na imagem, divide em partes, refaz cada detalhe isolado e encaixa tudo de volta sem mexer no resto. No vídeo, faz pós quadro a quadro trazendo textura, cor e som da gravação. Entrega sempre o arquivo final no tamanho original e uma página interativa de antes e depois com slider, geral e por ajuste. Use sempre que a pessoa pedir para retocar, corrigir detalhes, deixar fiel ou igual à referência, consertar o que a IA mudou, fazer pós ou limpar defeitos de imagem ou vídeo gerado, upscalado ou em 4K, mesmo que ela não fale em "skill", "partes" ou "slider".
---

# Retoque fiel ao original

O objetivo é aproximar uma imagem ou um vídeo do seu original sem estragar o que já está bom. Três ideias sustentam o processo:

1. **Trabalhar em partes.** Editar a imagem inteira de uma vez muda rostos, luz e objetos que ninguém pediu para mudar. Um recorte por vez dá mais resolução ao detalhe e mantém o erro contido.
2. **Trocar só o que mudou.** Depois de editado, o recorte é alinhado, tem a cor igualada e só os pixels realmente diferentes entram na imagem. O resto continua idêntico ao arquivo de partida.
3. **Conferir com medida e com o olho.** Os scripts medem. Você olha cada resultado ampliado antes de entregar.

## O que a pessoa recebe, sempre

Os três itens abaixo vão **juntos, na mesma resposta final**. Eles são o motivo de a skill existir, então o trabalho só termina com os três:

1. **O resultado em alta resolução, no tamanho original**, anexado na resposta: PNG para imagem, MP4 para vídeo, com os mesmos pixels de largura e altura do arquivo editado (e, no vídeo, os mesmos quadros por segundo e a mesma duração). Uma prévia reduzida não substitui o arquivo.
2. **A página de antes e depois com slider**, feita com `scripts/pagina.py`: comparação geral no topo e um comparador para cada ajuste. O design é fixo; não redesenhe a página.
3. **Um resumo curto**: o que mudou, o que não foi corrigido e onde estão os arquivos.

Se o arquivo final passar do limite de anexo do ambiente, gere uma cópia para anexar com a **mesma largura e altura** e mais compressão, guarde o arquivo mestre na pasta e diga isso em uma linha.

## Antes de começar

**Peça só o que faltar:**
- o arquivo a retocar;
- o original de referência (foto, frame ou gravação);
- se houver, exemplos do que incomoda. Pergunte se um exemplo é só explicação ou se deve ser usado na edição.

Sem referência dá para corrigir defeitos visíveis, mas não dá para prometer fidelidade. Diga isso.

**Confira as ferramentas.** `S` é a pasta `scripts` desta skill (em alguns sistemas o comando é `python3`):

```
python S/verificar.py
```

O script diz o que falta e como instalar.

**Requisito para imagem: Seedream 5.5.** O retoque de imagem só funciona com um CLI ou MCP conectado que ofereça o modelo **Seedream 5.5** com imagem de entrada. Dreamina (CLI) e Higgsfield (MCP) são exemplos, não exigências: vale qualquer CLI ou MCP que tenha o modelo. Antes de analisar ou planejar:

1. Procure o Seedream 5.5 nas ferramentas conectadas: consulte a lista de modelos de cada CLI ou MCP de imagem. Não suponha que ele existe.
2. Se encontrar, use essa ferramenta e diga à pessoa qual é.
3. Se não encontrar, pare e avise: "Para retocar imagens, preciso de um CLI ou MCP com o modelo Seedream 5.5 conectado. Conecte um e me chame de novo." Não troque por outro modelo sem a pessoa pedir.

O retoque de vídeo não precisa disso: não usa IA geradora nem créditos.

**Recomendado: MCP do DaVinci Resolve.** Procure-o entre as ferramentas conectadas. Se estiver lá, leia [references/davinci.md](references/davinci.md) e use-o por conta própria nos ajustes em que ele for melhor que os scripts, como máscara que acompanha o objeto, cor por área, estabilização, borrão de movimento e limpeza de voz. Se não estiver, siga só com os scripts e, se algum defeito ficar pendente por isso, diga no resumo que o DaVinci ajudaria.

**Crie a pasta da rodada:**

```
python S/iniciar.py imagem --entrada foto.png --referencia original.png --nome cena01 --versao v1
```

Use `video` no lugar de `imagem` para vídeo, e `--em PASTA` para escolher onde ela nasce. A pasta recebe nome, versão, dia e hora, e já vem com:

| Item | Para quê |
|---|---|
| `assets/` | Cópias da entrada e da referência, e depois os recortes e prompts |
| `plano.json` | Partes ou ajustes a fazer |
| `pagina.json` | Conteúdo da página de antes e depois |
| `relatorio.md` | Registro do que foi feito |

Uma nova rodada ganha outra pasta. Nunca grave por cima dos arquivos da pessoa. Se ela já tem uma regra própria de pastas e nomes, siga a dela.

**Gastos:** gerar recortes consome créditos da conta da pessoa. Se ela ainda não autorizou gerar, diga quantas partes e opções serão feitas e o custo, e espere o sim. Se ela já disse para gerar direto, gere.

## Qual caminho seguir

| Situação | Leia e siga |
|---|---|
| Imagem ou frame | [references/imagem.md](references/imagem.md) |
| Vídeo | [references/video.md](references/video.md) |
| Página de antes e depois (os dois casos) | [references/pagina.md](references/pagina.md) |
| O MCP do DaVinci Resolve está conectado | [references/davinci.md](references/davinci.md) |
| Algo saiu errado, ou um script parou | [references/problemas.md](references/problemas.md) |

Leia o guia do caso antes de escrever o plano: ele traz o formato do JSON, os comandos e os erros que já aconteceram.

## Visão geral do processo

1. **Analisar.** Coloque retocado e original lado a lado, por região e ampliado. Liste cada diferença com lugar, gravidade e correção. No vídeo, anote também os quadros.
2. **Separar defeito de escolha.** O que é diferente de propósito (cenário novo, cor pedida pela pessoa) não é defeito. O que também existe no original não é defeito, mesmo que pareça estranho. Confira na referência antes de "corrigir".
3. **Planejar.** Escolha a ferramenta de cada ajuste: scripts, ou DaVinci se estiver conectado. Escreva o plano em JSON: uma entrada por parte ou ajuste feito nos scripts. Marque como protegido o que não pode mudar, começando pelos rostos.
4. **Testar pequeno.** Uma parte da imagem, ou três quadros do vídeo, antes do lote todo.
5. **Aplicar tudo** e montar em resolução cheia.
6. **Conferir**, corrigir e repetir só o que falhou.
7. **Montar a página, escrever o relatório e entregar.**

Rostos de pessoas reais: não refaça com IA nem altere traços, corpo ou expressão. No vídeo, ajuste apenas cor e textura, na direção do que a própria gravação mostra.

## Conferência antes de entregar

- A largura e a altura do resultado são iguais às do arquivo de entrada.
- As áreas protegidas aparecem como intactas no relatório do script.
- Cada ajuste foi visto ampliado, comparado com o original: sem emenda, borrão, objeto duplicado ou texto inventado.
- No vídeo: mesmo número de quadros, tremulação sem aumento relevante, som em sincronia, e pelo menos um quadro visto no início, no meio e no fim de cada ajuste.
- A página abre, o slider funciona e cada recorte mostra o ajuste que o texto descreve.
- O que não ficou bom está escrito no resumo. Um defeito admitido custa menos que um defeito descoberto depois.

## Modelo da resposta final

Escreva no idioma da pessoa, em frases simples, sem citar scripts ou parâmetros:

> O retoque está pronto. **[arquivo final anexado, LARGURAxALTURA]**
>
> **Antes e depois:** [link ou arquivo da página]. Arraste a divisória; cada ajuste também aparece de perto.
>
> **O que mudou:** lista curta, um item por ajuste.
>
> **O que não corrigi:** lista curta com o motivo, ou "nada ficou pendente".
>
> **Pasta:** caminho
