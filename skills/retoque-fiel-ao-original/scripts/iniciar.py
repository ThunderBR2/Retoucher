"""Cria a pasta de uma nova rodada, com copia dos arquivos, plano, pagina e relatorio para preencher.

  python iniciar.py imagem --entrada foto.png  --referencia original.png [--nome cena01] [--versao v1] [--em PASTA]
  python iniciar.py video  --entrada cena.mp4  --referencia gravacao.mp4 [--nome cena01] [--versao v1] [--em PASTA]

Sem --em, a pasta nasce ao lado do arquivo de entrada. Os arquivos da pessoa nunca sao alterados.
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime

MODELOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "modelos")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("tipo", choices=["imagem", "video"])
    a.add_argument("--entrada", required=True)
    a.add_argument("--referencia")
    a.add_argument("--nome")
    a.add_argument("--versao", default="v1")
    a.add_argument("--em")
    a = a.parse_args()
    for f in filter(None, (a.entrada, a.referencia)):
        if not os.path.isfile(f):
            sys.exit(f"Arquivo nao encontrado: {f}")
    nome = a.nome or os.path.splitext(os.path.basename(a.entrada))[0]
    agora = datetime.now()
    pasta = os.path.join(
        a.em or os.path.dirname(os.path.abspath(a.entrada)), f"{nome}_retoque_{a.versao}_{agora:%Y-%m-%d_%Hh%M}"
    )
    if os.path.exists(pasta):
        sys.exit(f"A pasta ja existe: {pasta}")
    os.makedirs(os.path.join(pasta, "assets", "prompts"))
    entrada = "assets/entrada" + os.path.splitext(a.entrada)[1].lower()
    shutil.copy2(a.entrada, os.path.join(pasta, entrada))
    referencia = ""
    if a.referencia:
        referencia = "assets/referencia" + os.path.splitext(a.referencia)[1].lower()
        shutil.copy2(a.referencia, os.path.join(pasta, referencia))
    saida = f"{nome}_retoque_{a.versao}" + (".png" if a.tipo == "imagem" else ".mp4")
    troca = {
        "{{ENTRADA}}": entrada,
        "{{REFERENCIA}}": referencia,
        "{{SAIDA}}": saida,
        "{{NOME}}": nome,
        "{{VERSAO}}": a.versao,
        "{{DATA}}": f"{agora:%d/%m/%Y %H:%M}",
    }
    for modelo, destino in (
        (f"plano_{a.tipo}.json", "plano.json"),
        (f"pagina_{a.tipo}.json", "pagina.json"),
        ("relatorio.md", "relatorio.md"),
    ):
        with open(os.path.join(MODELOS, modelo), encoding="utf8") as f:
            texto = f.read()
        for k, v in troca.items():
            texto = texto.replace(k, json.dumps(v, ensure_ascii=False)[1:-1] if destino.endswith(".json") else v)
        with open(os.path.join(pasta, destino), "w", encoding="utf8", newline="\n") as f:
            f.write(texto)
    print(pasta)


if __name__ == "__main__":
    main()
