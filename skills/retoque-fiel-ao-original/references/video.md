# Pós de vídeo quadro a quadro

O vídeo é corrigido com pixels dele mesmo e da gravação original. Nada é gerado por IA: refazer quadros um a um com IA faz a imagem tremer, porque cada quadro sai diferente do vizinho.

Os comandos usam `S` como a pasta `scripts` desta skill.

> **Com o MCP do DaVinci Resolve conectado**, decida em cada ajuste se ele resolve melhor que os scripts. Veja [davinci.md](davinci.md).

## 1. Preparar

- Vídeo em SDR (Rec.709), um plano contínuo. Se houver cortes, separe por plano e faça um plano JSON para cada.
- A gravação precisa mostrar a mesma cena, no mesmo tempo. Se ela começa antes, informe `gravacao_inicio` em segundos.
- Espaço livre: cerca de 23 MB por quadro em 4K (uns 4,5 GB para 8 segundos). Os quadros temporários podem ser apagados no fim.

## 2. Analisar

O `plano.json` criado pelo `iniciar.py` já vem sem ajustes. Olhe os quadros lado a lado com a gravação:

```
python S/video.py olhar plano.json --quadros 0,24,48,72,96
python S/video.py olhar plano.json --quadros 40,50,60 --caixa 2300,1100,500,375
```

Percorra o vídeo inteiro com quadros espaçados e depois amplie: rosto, mãos, objetos em primeiro plano, texturas, fundo. Procure objeto que se solta ou aparece do nada, textura lavada, cor de pele diferente, borrão, som recomprimido. Anote o primeiro e o último quadro de cada defeito e confira na gravação se é defeito mesmo.

Informe o quadro e o segundo ao falar com a pessoa: segundo = quadro ÷ quadros por segundo.

## 3. Escrever o plano

```json
{
  "video": "assets/cena_4K.mp4",
  "gravacao": "assets/gravacao.mp4",
  "gravacao_inicio": 0,
  "saida": "cena_4K_pos_v1.mp4",
  "som": "gravacao",
  "temporario": "_quadros",
  "ajustes": [
    {"tipo": "detalhe", "quadros": [0, 170], "desloc_inicial": [-8, 58]},
    {"tipo": "clonar", "quadros": [0, 75], "trilha": [[0, 2478, 1330], [40, 2534, 1276], [75, 2655, 1140]], "raio": [34, 30], "de": [-45, 0]},
    {"tipo": "cor", "trilha": [[0, 2020, 1280, 80], [100, 2180, 930, 190]], "ganho": [1.03, 1.07, 1.05], "so_cor": [190, 125, 90]},
    {"tipo": "nitidez", "trilha": [[0, 2400, 1450, 110], [75, 2580, 1320, 150]], "direcao": "vertical", "raio": 4, "forca": 1.2, "so_cor": [62, 98, 88], "tolerancia": 0.4}
  ]
}
```

**Campos comuns**
- `quadros`: primeiro e último quadro, contando do 0. `transicao` (padrão 4) suaviza a entrada e a saída.
- `trilha`: onde o objeto está, como `[quadro, x, y]`. A posição entre os pontos é calculada. Marque um ponto a cada 10 a 20 quadros, e mais perto quando o movimento muda. Um quarto valor é o raio; um quinto, o raio vertical. Sem trilha, vale para o quadro todo.
- `raio`: `[horizontal, vertical]`, quando o tamanho não muda. `borda` (padrão 0.35) é a suavidade.
- `so_cor`: cor RGB do que deve ser afetado: a pele, o vaso, a mancha a cobrir. `tolerancia` (padrão 0.25). Use sempre que outro objeto passar pela área; sem isso, o ajuste pega também o vizinho. O comando `medir` mostra a cor de um ponto.

**Tipos**

| Tipo | Para quê | Campos próprios |
|---|---|---|
| `detalhe` | Trazer a textura fina da gravação (tecido, trama, costura). Só age onde os dois mostram a mesma coisa. | `desloc_inicial` = quanto a gravação está deslocada, em pixels; `forca` |
| `clonar` | Cobrir um defeito com um pedaço vizinho limpo do mesmo quadro. | `de` = de onde copiar, relativo ao defeito; `igualar_luz` |
| `cor` | Aproximar um tom do original. | `ganho` = multiplicador de R, G, B |
| `nitidez` | Reforçar textura que ainda existe, mas está fraca. | `forca`, `raio`, `direcao` (`vertical` ou `horizontal`, para ranhuras e ripas) |

`som`: `original` mantém o do vídeo, `gravacao` usa o da gravação, ou informe o caminho de um arquivo.

**Descobrir os valores**
- `desloc_inicial`: ache o mesmo ponto nas duas imagens. É a posição na gravação menos a posição no vídeo. O erro pode ser de até uns 100 pixels em 4K; o script refina o resto.
- `ganho`: `python S/video.py medir plano.json --quadro 120 --caixa x,y,w,h --caixa-ref x,y,w,h`. Aplique metade ou menos da diferença se a luz da cena mudou de propósito.

## 4. Testar poucos quadros

```
python S/video.py testar plano.json --quadros 10,60,120 --caixa 2300,1100,500,375
```

Antes à esquerda, depois à direita. Teste início, meio e fim de cada ajuste, um tipo de cada vez. Ajuste até ficar natural.

Se algo ficar estranho, veja [problemas.md](problemas.md#vídeo).

Borrão de movimento forte e formas que se deformam não têm correção confiável por este método. Se o DaVinci estiver conectado, teste nele em poucos quadros. Se não resolver, diga isso em vez de forçar.

## 5. Aplicar em todos os quadros

```
python S/video.py rodar plano.json --processos 4
```

Rode em segundo plano e avise a pessoa do tempo. Em um computador comum, 4K com o ajuste `detalhe` leva perto de 9 segundos por quadro com 5 processos (cerca de meia hora para 8 segundos de vídeo). Em 4K, cada processo usa por volta de 3 GB de memória: com 16 GB use até 4. Se for interrompido, rode o mesmo comando e ele continua. Se o plano mudar, ele refaz tudo.

## 6. Conferir

```
python S/video.py conferir plano.json
```

Informa tamanho, quadros, tremulação antes e depois, volume e sincronia com a gravação. Depois assista ao vídeo e abra quadros ampliados de cada ajuste com `testar` ou extraídos do arquivo final. Verifique a boca com a fala se o som foi trocado.

Só então siga para [pagina.md](pagina.md), usando as mesmas trilhas nos recortes.

## 7. Relatório

Complete o `relatorio.md` com o que foi corrigido (quadros e método), o que ficou de fora, as medidas e o prompt original do vídeo, se houver. Mantenha o plano JSON na pasta.
