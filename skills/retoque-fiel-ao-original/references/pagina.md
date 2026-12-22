# Página de antes e depois

A página é parte fixa da entrega. O script preenche um modelo pronto: cabeçalho amarelo, comparador grande com divisória de arrastar, botões Antes, Meio a meio e Depois, lista de ajustes e um comparador para cada um. Na imagem há também pontos numerados. No vídeo há tocar e pausar, quadro a quadro, câmera lenta e comparação do som. Não altere o design; mude só o conteúdo.

Preencha o `pagina.json` criado pelo `iniciar.py` e rode, com `S` sendo a pasta `scripts` desta skill:

```
python S/pagina.py pagina.json
```

## Imagem

```json
{
  "tipo": "imagem",
  "antes": "assets/entrada.png",
  "depois": "cena01_retoque_v1.png",
  "pasta": "antes_e_depois",
  "titulo": "Antes e depois da cena 01",
  "subtitulo": "Arraste a divisória para comparar. Toque em um número da imagem para aproximar o ajuste.",
  "texto_geral": "Seis pontos foram ajustados a partir da foto original. O rosto ficou igual.",
  "ajustes": [
    {"nome": "Mesa da direita", "texto": "Tampo com duas camadas de trama e pés de borracha no lugar das rodinhas.", "caixa": [2310, 1425, 660], "ponto": [2640, 1590]}
  ],
  "continua_igual": ["A sombra do vaso ainda está um pouco mais escura que na foto."]
}
```

`caixa` é `[x, y, largura]`; a altura segue a proporção da imagem. `ponto` é onde fica o número (padrão: centro da caixa).

## Vídeo

```json
{
  "tipo": "video",
  "antes": "assets/cena_4K.mp4",
  "depois": "cena_4K_pos_v1.mp4",
  "titulo": "Antes e depois da cena 01",
  "subtitulo": "Arraste a divisória com o vídeo rodando.",
  "texto_geral": "Todos os ajustes juntos.",
  "ajustes": [
    {"nome": "Tecidos", "texto": "A trama e as costuras ganharam o detalhe da gravação.", "quadros": [90, 165], "trilha": [[90, 2280, 1370], [165, 2210, 1780]], "largura": 460}
  ],
  "continua_igual": ["As folhas do fundo seguem um pouco borradas perto dos 3 segundos."]
}
```

`trilha` faz o recorte acompanhar o objeto. `largura` é o tamanho do recorte em pixels do vídeo: quanto menor, mais perto. Antes e depois ficam no mesmo arquivo de vídeo, então nunca saem de sincronia.

## Textos

- Um ajuste por item, com o nome do objeto como a pessoa fala.
- Uma ou duas frases: o que estava errado e o que se vê agora. Sem termos técnicos.
- `continua_igual` lista defeitos que restaram. Não esconda.
- Só inclua ajustes que dá para ver no recorte. Se não dá para ver, aproxime mais ou tire.

## Conferir e entregar

Abra o `index.html` e confira: arrastar, botões, cada item da lista e a tela estreita de celular. No vídeo, teste também o quadro a quadro e o som.

Se o ambiente permitir publicar páginas (artifact), publique a pasta inteira, com as mídias, e envie o link. Ela mostra o material da pessoa, então comece privada. Se não permitir, envie a pasta compactada em `.zip` e explique que basta abrir o `index.html`.

A página usa versões leves para carregar rápido. Por isso o arquivo final em tamanho original vai anexado à parte, na mesma resposta.
