"""Gera dist/retoque-fiel-ao-original.skill, o arquivo para enviar na area de skills do Claude.

python ferramentas/empacotar.py
"""

import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "skills" / "retoque-fiel-ao-original"


def main():
    saida = RAIZ / "dist" / f"{SKILL.name}.skill"
    saida.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SKILL.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f.relative_to(SKILL.parent).as_posix())
    print(saida)


if __name__ == "__main__":
    main()
