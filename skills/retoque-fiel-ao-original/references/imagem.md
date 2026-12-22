# Retoque de imagem por partes

> **Requisito:** um CLI ou MCP conectado com o modelo **Seedream 5.5**. Sem ele, os recortes não podem ser refeitos. Confira antes de começar, como explica o [SKILL.md](../SKILL.md).

Os comandos usam `S` como a pasta `scripts` desta skill. Rode-os de qualquer lugar; os caminhos dentro do plano são relativos ao próprio plano.

## 1. Analisar

Abra as duas imagens inteiras e depois amplie região por região. Procure: peças que sumiram, formato, estampa, material, costura, acabamento, quantidade de objetos, texto e rótulos, cor. Anote cada diferença.

Agrupe diferenças vizinhas em uma mesma parte. Quatro a oito partes costumam bastar. Um objeto por parte é o ideal; cinco ou seis correções por recorte é o limite antes de o modelo começar a esquecer itens.

## 2. Escrever o plano

Preencha o `plano.json` criado pelo `iniciar.py`. Coordenadas em pixels da imagem a que se referem.

```json
{
  "original": "assets/entrada.png",
  "referencia": "assets/referencia.png",
  "saida": "cena01_retoque_v1.png",
  "recortes": "assets/recortes",
  "protegidos": [{"nome": "rosto", "caixa": [2008, 1233, 143, 196]}],
  "partes": [
    {
      "id": "mesa",
      "caixa": [2322, 1066, 580, 872],
      "caixa_ref": [2696, 1392, 599, 898],
      "prompt": "assets/prompts/mesa_v1.txt",
      "contorno": [[2354, 1084], [2748, 1230], [2830, 1902], [2412, 1884]],
      "escolhida": "assets/recortes/mesa_v1_opcao2.png"
    }
  ]
}
```

- `original` é a imagem que será editada. `referencia` é a que manda nos detalhes.
- `caixa` é `[x, y, largura, altura]`. Deixe folga em volta do objeto: a sobra sem mudança é o que permite alinhar e igualar a cor. Use uma proporção que o editor aceite (4:3, 3:2, 2:3, 1:1, 16:9).
- `caixa_ref` mostra o mesmo objeto na referência, com enquadramento parecido.
- `contorno` limita onde a troca pode acontecer. Desenhe justo em volta do objeto e desvie de pessoas e de tudo que não deve mudar.
- `escolhida` só entra depois da geração.
- Opcionais por parte: `limiar` (padrão 14; use 8 a 10 para mudanças sutis), `crescer` (5) e `borda` (3; use 1 em objetos pequenos).
- As partes são aplicadas na ordem do plano.

Veja se as caixas estão certas:

```
python S/imagem.py comparar plano.json
```

## 3. Gerar os recortes

```
python S/imagem.py recortar plano.json
```

Saem `ID_v1_entrada.png` e `ID_v1_ref.png`, já ampliados. Escreva um prompt por parte e gere duas opções de cada, na maior resolução disponível.

**Como escrever o prompt** (em inglês funciona melhor na maioria dos modelos):

```
Edit @Image 1. @Image 2 is the original photograph of the same [objeto] and is the authority for its design.
Rebuild these details in @Image 1 to match @Image 2: (1) [detalhe concreto: forma, material, cor, posição, tamanho];
(2) [...]. [O que fica ao lado e não pode mudar] is untouched.
Everything else in @Image 1 stays exactly as it is, pixel-aligned: same framing, camera, scale, position and
perspective of every object, same background, light, shadows, color and grain.
Do not import the background or lighting of @Image 2. Photoreal, no text, no watermark.
```

- Descreva o que se vê ("low straight cylindrical crown, black ribbon band"), não o nome genérico ("nice hat").
- Diga também o que **remover** e o que aparece no lugar.
- Diga o que não trazer da referência: fundo de estúdio, marcas no chão, objetos de cor trocada.
- Cada imagem deve ter um papel claro. Uma imagem enviada só como exemplo não entra no prompt.

Gere sempre com o **Seedream 5.5**.

**Se a ferramenta for o Dreamina** (programa `dreamina-canvas` já conectado):

```
python S/dreamina.py plano.json --parte mesa --projeto ID_DO_PROJETO --teto 300
```

`--teto` é o máximo de créditos por parte; `--so-orcar` mostra o custo sem gerar (o item fica criado no projeto do Dreamina, sem resultado).

**Se for outro CLI ou MCP com o Seedream 5.5**, escolha esse modelo e envie o recorte de entrada como imagem 1 e o de referência como imagem 2, com o mesmo texto, e salve as opções na pasta de recortes.

## 4. Escolher

```
python S/imagem.py escolher plano.json --parte mesa --opcoes assets/recortes/mesa_v1_opcao1.png assets/recortes/mesa_v1_opcao2.png
```

Abra a folha gerada. Escolha pela fidelidade à referência e pelo enquadramento igual ao original, não pela mais bonita. Preencha `escolhida`.

Se um detalhe pequeno saiu errado, não refaça a parte inteira. Monte o que já está bom, crie uma parte nova e menor sobre o detalhe, e corte dela a partir da montagem:

```
python S/imagem.py recortar plano.json --parte mesa_pe --de cena01_retoque_v1.png --versao v2
```

Peça uma única correção nessa passada. Coloque a parte nova depois da anterior no plano. Se após três tentativas o modelo não acertar, pare e registre como pendência.

## 5. Montar e conferir

```
python S/imagem.py montar plano.json
```

O script encaixa as partes e informa o tamanho final, a porcentagem de pixels idênticos e se as áreas protegidas ficaram intactas. O que fazer com os avisos e sintomas está em [problemas.md](problemas.md#imagem).

Compare de novo com a referência, ampliado, parte por parte. Depois siga para [pagina.md](pagina.md).

## 6. Relatório

Complete o `relatorio.md` com: arquivos usados, modelo, e, para cada parte, o prompt completo e a opção escolhida. Isso permite refazer ou ajustar depois.
