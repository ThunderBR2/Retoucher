"""Confere se o computador tem o que a skill precisa. Nao gasta creditos.

python verificar.py
"""

import importlib.util
import shutil
import subprocess as sp
import sys


def codificadores():
    r = sp.run(
        ["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, encoding="utf8", errors="replace"
    )
    return {linha.split()[1] for linha in r.stdout.splitlines() if len(linha.split()) > 1}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    itens = [
        ("Python 3.9 ou mais novo", sys.version_info >= (3, 9), "instale em python.org"),
        ("numpy", importlib.util.find_spec("numpy") is not None, "python -m pip install numpy"),
        ("ffmpeg", bool(shutil.which("ffmpeg")), "instale o ffmpeg e deixe-o no PATH"),
        ("ffprobe", bool(shutil.which("ffprobe")), "vem junto com o ffmpeg"),
    ]
    if shutil.which("ffmpeg"):
        tem = codificadores()
        for nome in ("libx264", "ffv1", "aac", "libmp3lame"):
            itens.append((f"ffmpeg com {nome}", nome in tem, "use uma versao completa (full) do ffmpeg"))
    for nome, ok, ajuda in itens:
        print(f"{'ok   ' if ok else 'FALTA'} {nome}" + ("" if ok else f" -> {ajuda}"))
    if shutil.which("dreamina-canvas"):
        print("ok    Dreamina (CLI)")
    print("ATENCAO para imagem: e preciso um CLI ou MCP conectado com o modelo Seedream 5.5 (Dreamina ou outro).")
    print("        Este script nao enxerga MCPs: confira a lista de modelos da ferramenta. Video nao precisa.")
    print("Recomendado: MCP do DaVinci Resolve conectado, para mascaras, cor, estabilizacao e som.")
    if not all(ok for _, ok, _ in itens):
        sys.exit(1)


if __name__ == "__main__":
    main()
