# DaVinci Resolve: quando e como usar

O MCP do DaVinci Resolve é **recomendado, não obrigatório**. Se ele estiver conectado, você decide, ajuste por ajuste, qual ferramenta dá o melhor resultado, sem pedir que a pessoa escolha. Sem ele, siga com os scripts da skill e não trave o trabalho.

## 1. Identificar

1. Procure ferramentas do DaVinci Resolve entre as conectadas.
2. Se existirem, consulte o estado do programa. Se estiver fechado, abra pela própria ferramenta.
3. Veja a versão e consulte a documentação de script que o MCP oferece antes de usar uma função. Os recursos mudam entre versões e entre a edição gratuita e a Studio.
4. Se não abrir ou não responder, siga com os scripts e diga isso no resumo.

## 2. Escolher a ferramenta

Decida pelo defeito. Estes são pontos de partida, não regras fixas:

| Situação | Tende a ser melhor | Por quê |
|---|---|---|
| Área que se deforma ou gira, como cabelo, mão ou tecido | DaVinci: Magic Mask, ou máscara no Fusion | A máscara segue a forma; a `trilha` dos scripts é só uma elipse |
| Cor de uma área isolada por máscara | DaVinci | Controle fino, com a máscara acompanhando o objeto |
| Cor de um tom bem distinto, em área simples | Scripts: `cor` com `so_cor` | Mais rápido e fácil de repetir |
| Imagem tremida | DaVinci: estabilização | Os scripts não estabilizam |
| Borrão de movimento | DaVinci: remoção de borrão | Os scripts não corrigem. Exige bastante memória de vídeo: teste em poucos quadros |
| Voz com ruído de fundo | DaVinci: isolamento de voz | Os scripts só trocam a faixa de som |
| Composição com várias camadas | DaVinci: Fusion | Feito para isso |
| Trazer a textura da gravação | Scripts: `detalhe` | Alinha pedaço por pedaço e só age onde as duas imagens combinam |
| Apagar um defeito pequeno | Scripts: `clonar`; Fusion se o fundo se move muito | Rápido e medido |
| Encaixar partes numa imagem | Scripts: `imagem.py montar` | Garante que o resto e as áreas protegidas fiquem idênticos |

Na dúvida, teste os dois caminhos em três quadros, compare ampliado com a referência e fique com o melhor. Os dois podem se combinar no mesmo vídeo.

O DaVinci não substitui o Seedream 5.5 no retoque de imagem: ele ajusta o que existe, mas não refaz um objeto.

## 3. Cuidados

- **Nunca altere um projeto da pessoa.** Crie um projeto novo com o nome da rodada, por exemplo `cena01_retoque_v1`. Se houver um projeto aberto com trabalho não salvo, pergunte antes de trocar.
- Salve toda exportação na pasta da rodada, com nome novo.
- Antes de colocar o vídeo na linha do tempo, configure o projeto com a mesma largura, altura e quadros por segundo da entrada, em Rec.709, sem escala nem ajuste automático de cor.
- Teste em poucos quadros antes do vídeo inteiro.
- Renderizações longas: inicie, saia do script e consulte o andamento depois. Um script que fica esperando pode estourar o tempo.
- Se o programa travar ou faltar memória, não insista mais de uma vez no mesmo efeito. Siga com os scripts, registre a pendência e avise a pessoa se o DaVinci precisar ser fechado.
- Não apague projetos nem mídias. Diga à pessoa o nome do projeto criado, para ela apagar se quiser.

## 4. Juntar com os scripts

**Vídeo**

1. Faça primeiro os ajustes do DaVinci e exporte um arquivo intermediário de alta qualidade (ProRes ou DNxHR), sem cortar quadros e com a mesma profundidade de cor da entrada, para `assets/davinci_v1.mov`.
2. No `plano.json`, use esse arquivo em `video`. Em `som`, mantenha `gravacao` ou informe o caminho da entrada (`assets/entrada.mp4`), para não depender do som exportado. Se o ajuste foi justamente no som, use `original`.
3. Rode os ajustes restantes com `video.py`. Mesmo sem nenhum, ele monta o MP4 final.
4. Confira contra a **entrada verdadeira**: copie o plano para `plano_conferir.json`, troque `video` por `assets/entrada.mp4` e rode `python S/video.py conferir plano_conferir.json`.
5. Se tiver usado estabilização, olhe as bordas: ela pode aproximar a imagem. A `trilha` deve ser marcada sobre o arquivo já estabilizado.

**Imagem**

Exporte o quadro no tamanho original em PNG, recorte a `caixa` da parte e use o recorte em `escolhida`. Assim o `montar` ainda protege o rosto e o resto da imagem.

Na página de antes e depois, `antes` é sempre a entrada original, nunca o arquivo intermediário.

## 5. Registrar

No `relatorio.md`, anote para cada ajuste se foi feito no DaVinci ou nos scripts, os valores usados e o nome do projeto. No resumo para a pessoa, uma linha basta: o que o DaVinci fez.
