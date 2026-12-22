# Problemas e soluções

## Imagem

| Aviso ou sintoma | O que fazer |
|---|---|
| Poucos pontos para alinhar | Aumente a caixa para incluir mais área sem mudança |
| Deslocamento grande | O modelo mudou o enquadramento: use a outra opção ou gere de novo |
| Quase tudo mudou | Contorno mais justo, ou opção com cor mais próxima |
| Emenda visível | Leve o contorno até uma borda natural do objeto |
| Objeto antigo aparecendo atrás do novo | Amplie o contorno para cobrir o objeto antigo inteiro |
| Mudança sutil não entrou | Baixe o `limiar` para 8 a 10 |

Se após três tentativas o modelo não acertar um detalhe, pare e registre como pendência.

## Vídeo

| Sintoma | O que fazer |
|---|---|
| Mancha ou borrão no lugar do objeto apagado | Copie de outro lado (`de`), com textura parecida com a que cerca o defeito |
| O defeito escapa da área | Mais pontos na `trilha` ou `raio` maior |
| O clone cobriu também um objeto da frente | Use `so_cor` com a cor do defeito, ou diminua o `raio` |
| Halo claro ou escuro no contorno do objeto | Em `nitidez`, use `so_cor` com a cor do objeto e baixe a `forca` |
| Cabelo ou roupa muda de cor junto com a pele | `tolerancia` menor, `raio` menor |
| Textura dobrada | `desloc_inicial` errado, ou a cena difere da gravação ali: limite com `trilha` ou `quadros` |
| Textura sumiu por completo | `nitidez` não cria o que não existe. Registre como pendência |

## Scripts e ambiente

| Mensagem ou sintoma | O que fazer |
|---|---|
| Falta numpy, ffmpeg ou um codificador | Rode `verificar.py` e siga a dica de cada linha com FALTA |
| Caixa fora da imagem ou menor que 120 px | Coordenadas são da imagem original, não de uma prévia reduzida. Corrija ou aumente a caixa |
| Antes e depois têm tamanhos diferentes | A página só aceita arquivos do mesmo tamanho. Use o resultado em resolução cheia |
| Vídeo HDR | Converta para SDR (Rec.709) antes de começar |
| Espaço insuficiente | Aponte `temporario` no plano para outro disco |
| Computador lento ou sem memória | Rode com menos `--processos` |
| O processo parou no meio | Rode o mesmo comando: ele continua de onde parou |
| Nenhuma ferramenta conectada tem o Seedream 5.5 | O retoque de imagem não pode seguir. Peça à pessoa para conectar um CLI ou MCP com esse modelo |
| O DaVinci travou, não responde ou ficou sem memória | Não repita o mesmo efeito mais de uma vez. Siga com os scripts e registre a pendência, como explica [davinci.md](davinci.md) |
| O gerador recusa o arquivo de entrada | Converta para PNG, ou para H.264 de 8 bits no caso de vídeo |
