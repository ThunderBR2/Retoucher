"""Opcional: gera as opcoes de cada parte com o Dreamina (programa dreamina-canvas, ja conectado a conta da pessoa).

  python dreamina.py plano.json --parte ID --projeto ID_DO_PROJETO --teto 300 [--versao v1] [--opcoes 2] [--so-orcar]

Usa <recortes>/<ID>_<versao>_entrada.png, <ID>_<versao>_ref.png (se houver) e o texto em "prompt" da parte.
No texto, escreva @Image 1 para o recorte a editar e @Image 2 para a referencia.
Gasta creditos da conta. Para se o custo passar do --teto.
"""

import argparse
import json
import os
import shutil
import subprocess as sp
import sys
import time

from base import caminho, ler_json, np, tamanho


def d(*x, vezes=1):
    for i in range(vezes):
        r = sp.run(
            [shutil.which("dreamina-canvas") or "dreamina-canvas", *x, "--format", "json", "--non-interactive"],
            capture_output=True,
            text=True,
            encoding="utf8",
            errors="replace",
        )
        if r.returncode == 0:
            return json.loads(r.stdout[r.stdout.find("{") :])["data"]
        time.sleep(2)
    raise RuntimeError(f"{x[:2]} falhou ({r.returncode}): {(r.stdout + r.stderr)[:900]}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("plano")
    a.add_argument("--parte", required=True)
    a.add_argument("--projeto", required=True)
    a.add_argument("--teto", type=int, required=True)
    a.add_argument("--versao", default="v1")
    a.add_argument("--opcoes", type=int, default=2)
    a.add_argument("--modelo", default="seedream_5.5")
    a.add_argument("--resolucao", default="2K")
    a.add_argument("--so-orcar", action="store_true")
    a = a.parse_args()
    p = ler_json(a.plano)
    q = next((x for x in p["partes"] if x["id"] == a.parte), None)
    if not q:
        sys.exit(f"Parte {a.parte} nao existe no plano")
    if not shutil.which("dreamina-canvas"):
        sys.exit(
            "O programa dreamina-canvas nao esta instalado. Use outro CLI ou MCP com o Seedream 5.5 (veja references/imagem.md)"
        )
    pasta = caminho(a.plano, p.get("recortes", "assets/recortes"))
    base = os.path.join(pasta, f"{a.parte}_{a.versao}")
    P = ["--project-id", a.projeto]
    with open(caminho(a.plano, q["prompt"]), encoding="utf-8-sig") as f:
        txt = f.read().strip()
    ims = [base + "_entrada.png"] + ([base + "_ref.png"] if os.path.exists(base + "_ref.png") else [])
    if "@Image 2" in txt and len(ims) < 2:
        sys.exit("O prompt cita @Image 2, mas nao ha recorte de referencia")
    w, h = tamanho(ims[0])
    prop = min(
        ("1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16"),
        key=lambda r: abs(np.log(w / h * int(r.split(":")[1]) / int(r.split(":")[0]))),
    )
    ids = [
        d("resource", "upload", *P, "--file", f, "--name", os.path.basename(f)[:-4], vezes=3)["resourceId"] for f in ims
    ]
    t = txt
    for i, r in enumerate(ids, 1):
        t = t.replace(f"@Image {i}", "{{res:%s}}" % r)
    no = d(
        "node",
        "create",
        "image",
        *P,
        "--model",
        a.modelo,
        "--mode",
        "i2i",
        "--ratio",
        prop,
        "--resolution",
        a.resolucao,
        "--count",
        str(a.opcoes),
        *sum([["--ref", "res:" + r] for r in ids], []),
        "--prompt",
        t,
        "--title",
        f"Retoque {a.parte} {a.versao}",
    )["node"]["nodeId"]
    N = ["--node-id", no]
    custo = d("node", "quote", *P, *N)["totalMaxCredits"]
    print(f"No {no}, proporcao {prop}, custo maximo {custo} creditos", flush=True)
    if custo > a.teto:
        sys.exit(f"Passou do teto de {a.teto}. Nada foi gerado")
    if a.so_orcar:
        return
    tk = d("node", "confirm", *P, *N, "--credit-ceiling", str(custo), "--yes")["creditConfirmationToken"]
    x = d("node", "run", *P, *N, "--credit-token", tk, "--wait", "--timeout", "8m")
    ok = [r["resourceId"] for r in x["items"][0]["resources"] if r["state"] == "succeeded"]
    for i, r in enumerate(ok, 1):
        f = f"{base}_opcao{i}.png"
        d("resource", "download", r, *P, "-o", f, vezes=4)
        print(f)
    if not ok:
        sys.exit("Nenhuma opcao foi gerada")


if __name__ == "__main__":
    main()
