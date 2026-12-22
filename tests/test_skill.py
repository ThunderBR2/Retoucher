"""Testes de ponta a ponta com midias sinteticas. Nao usam rede nem creditos."""

import json
import re
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "skills" / "retoque-fiel-ao-original"
S = SKILL / "scripts"
sys.path.insert(0, str(S))

import numpy as np  # noqa: E402

from base import blur, gravar, ler, tamanho  # noqa: E402


def script(nome, *args, erro=False):
    r = sp.run(
        [sys.executable, str(S / f"{nome}.py"), *map(str, args)], capture_output=True, text=True, encoding="utf8"
    )
    if (r.returncode != 0) != erro:
        raise AssertionError(f"{nome} {args}: codigo {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def ffmpeg(*args):
    sp.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def textura(h, w, semente=0):
    r = np.random.default_rng(semente)
    a = blur(r.uniform(0, 255, (h, w, 3)).astype(np.float32), 2)
    return np.clip((a - 127) * 4 + 127, 30, 225)


def le_quadros(p, w=160, h=120):
    b = sp.run(
        ["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w).astype(np.float32)


def escreve(p, dados):
    Path(p).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf8")


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)


class Imagem(Base):
    def test_troca_so_o_que_mudou(self):
        o = textura(600, 900)
        gravar(str(self.d / "o.png"), o)
        # recorte "gerado": objeto novo, 2 px deslocado e com a cor alterada
        cena = o.copy()
        cena[250:350, 400:500] = (200, 40, 40)
        gravar(str(self.d / "g.png"), np.roll(cena, 2, axis=1)[150:450, 250:650] + 6)
        plano = {
            "original": "o.png",
            "referencia": "o.png",
            "saida": "f.png",
            "recortes": "r",
            "protegidos": [{"nome": "rosto", "caixa": [480, 230, 60, 60]}],
            "partes": [
                {
                    "id": "p",
                    "caixa": [250, 150, 400, 300],
                    "caixa_ref": [250, 150, 400, 300],
                    "contorno": [[380, 230], [520, 230], [520, 370], [380, 370]],
                    "escolhida": "g.png",
                }
            ],
        }
        escreve(self.d / "plano.json", plano)
        script("imagem", "comparar", self.d / "plano.json")
        script("imagem", "recortar", self.d / "plano.json")
        script("imagem", "escolher", self.d / "plano.json", "--parte", "p", "--opcoes", "g.png")
        self.assertEqual(tamanho(str(self.d / "r" / "p_v1_entrada.png")), (1600, 1200))
        self.assertIn("rosto: intacta", script("imagem", "montar", self.d / "plano.json"))
        f, a = ler(str(self.d / "f.png")), ler(str(self.d / "o.png"))
        self.assertEqual(f.shape, a.shape)
        fora = np.ones(f.shape[:2], bool)
        fora[230:371, 380:521] = False
        self.assertEqual(np.abs(f - a)[fora].max(), 0)
        self.assertEqual(np.abs(f - a)[230:290, 480:540].max(), 0)
        self.assertLess(np.abs(f[300:340, 410:470].mean((0, 1)) - (200, 40, 40)).max(), 5)
        self.assertLess(np.abs(f[300, 396] - a[300, 396]).max(), 40)

        escreve(
            self.d / "pagina.json",
            {
                "tipo": "imagem",
                "antes": "o.png",
                "depois": "f.png",
                "titulo": "Teste",
                "subtitulo": "Sub",
                "ajustes": [{"nome": "Objeto <1>", "texto": "Trocado", "caixa": [300, 200, 300]}],
            },
        )
        script("pagina", self.d / "pagina.json")
        html = (self.d / "antes_e_depois" / "index.html").read_text(encoding="utf8")
        self.assertNotRegex(html, r"\[\[[A-Z]+\]\]")
        self.assertIn("&lt;1&gt;", html)

    def test_caixa_fora_da_imagem(self):
        gravar(str(self.d / "o.png"), textura(300, 300))
        escreve(
            self.d / "p.json",
            {"original": "o.png", "saida": "f.png", "partes": [{"id": "x", "caixa": [200, 200, 200, 200]}]},
        )
        self.assertIn("fora da imagem", script("imagem", "recortar", self.d / "p.json", erro=True))


class Video(Base):
    def test_todos_os_ajustes(self):
        n, W, H = 12, 640, 480
        r = textura(H, W + 40, 3)
        for nome, desfoque in (("rec", 0), ("v", 2)):
            quadros = [r[:, i * 2 : i * 2 + W] for i in range(n)]
            quadros = [blur(q, desfoque) if desfoque else q for q in quadros]
            bruto = np.stack(quadros).round().astype(np.uint8).tobytes()
            sp.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{W}x{H}",
                    "-r",
                    "24",
                    "-i",
                    "-",
                ]
                + [
                    "-f",
                    "lavfi",
                    "-t",
                    "0.5",
                    "-i",
                    f"sine={440 if desfoque else 880}:r=48000",
                    "-vf",
                    "scale=out_color_matrix=bt709",
                ]
                + [
                    "-colorspace",
                    "bt709",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "8",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    str(self.d / f"{nome}.mp4"),
                ],
                input=bruto,
                check=True,
            )
        plano = {
            "video": "v.mp4",
            "gravacao": "rec.mp4",
            "saida": "f.mp4",
            "som": "gravacao",
            "ajustes": [
                {"tipo": "detalhe"},
                {
                    "tipo": "clonar",
                    "quadros": [0, 6],
                    "trilha": [[0, 100, 100], [6, 112, 100]],
                    "raio": [30, 30],
                    "de": [70, 0],
                },
                {"tipo": "cor", "trilha": [[0, 300, 200, 80]], "ganho": [1.2, 1, 1]},
                {"tipo": "nitidez", "trilha": [[0, 500, 300, 60]], "direcao": "vertical"},
            ],
        }
        p = self.d / "plano.json"
        escreve(p, plano)
        script("video", "olhar", p, "--quadros", "0,6")
        script("video", "medir", p, "--quadro", "3", "--caixa", "250,150,100,100")
        script("video", "testar", p, "--quadros", "0,11")
        script("video", "rodar", p, "--processos", "2")
        saida = script("video", "conferir", p)
        self.assertNotIn("congelado", saida)
        # cada quadro do resultado corresponde ao mesmo quadro da entrada, na ordem
        ve, vf = le_quadros(self.d / "v.mp4"), le_quadros(self.d / "f.mp4")
        self.assertEqual(len(ve), len(vf))
        for i, q in enumerate(vf):
            self.assertEqual(int(np.abs(ve - q).mean((1, 2)).argmin()), i)
        self.assertIn("igual ao original", saida)
        self.assertNotIn("fora de sincronia", saida)
        a, f = ler(str(self.d / "v.mp4")), ler(str(self.d / "f.mp4"))
        ganho = f[170:230, 270:330].mean((0, 1)) / a[170:230, 270:330].mean((0, 1))
        self.assertGreater(ganho[0], 1.1)
        self.assertAlmostEqual(ganho[2], 1, delta=0.05)
        fino = lambda q: float(np.abs(q - blur(q, 2))[380:460, 100:400].mean())
        self.assertGreater(fino(f), fino(a) * 1.1)

        escreve(
            self.d / "pagina.json",
            {
                "tipo": "video",
                "antes": "v.mp4",
                "depois": "f.mp4",
                "titulo": "Teste",
                "subtitulo": "Sub",
                "ajustes": [{"nome": "Cor", "texto": "Mais quente", "trilha": [[0, 300, 200]], "largura": 240}],
            },
        )
        script("pagina", self.d / "pagina.json")
        feitos = {x.name for x in (self.d / "antes_e_depois").iterdir()}
        self.assertEqual(feitos, {"index.html", "geral.mp4", "ajuste1.mp4", "som_antes.mp3", "som_depois.mp3"})

    def test_video_de_celular_com_rotacao(self):
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=640x360:d=0.2:r=25",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-colorspace",
            "bt709",
            "-pix_fmt",
            "yuv420p",
            self.d / "a.mp4",
        )
        ffmpeg("-display_rotation", "90", "-i", self.d / "a.mp4", "-c", "copy", self.d / "v.mp4")
        self.assertEqual(tamanho(str(self.d / "v.mp4")), (360, 640))
        p = self.d / "plano.json"
        escreve(p, {"video": "v.mp4", "saida": "f.mp4", "ajustes": []})
        script("video", "rodar", p, "--processos", "1")
        self.assertIn("360x640", script("video", "conferir", p))
        self.assertLess(np.abs(ler(str(self.d / "v.mp4")) - ler(str(self.d / "f.mp4"))).mean(), 3)


class Estrutura(Base):
    def test_iniciar(self):
        gravar(str(self.d / "minha foto.png"), textura(200, 200))
        for tipo in ("imagem", "video"):
            script("iniciar", tipo, "--entrada", self.d / "minha foto.png", "--nome", tipo, "--em", self.d)
            pasta = next(self.d.glob(f"{tipo}_retoque_v1_*"))
            for f in ("plano.json", "pagina.json"):
                self.assertNotIn("{{", json.dumps(json.loads((pasta / f).read_text(encoding="utf8"))))
            self.assertTrue((pasta / "assets" / "entrada.png").exists())
            self.assertNotIn("{{", (pasta / "relatorio.md").read_text(encoding="utf8"))

    def test_verificar(self):
        self.assertNotIn("FALTA", script("verificar"))

    def test_links_e_manifesto(self):
        for md in [RAIZ / "README.md", *SKILL.rglob("*.md")]:
            for alvo in re.findall(r"\]\(([^)#]+)", md.read_text(encoding="utf8")):
                if not alvo.startswith("http"):
                    self.assertTrue((md.parent / alvo).exists(), f"{md}: {alvo}")
        topo = (SKILL / "SKILL.md").read_text(encoding="utf8").split("---")[1]
        self.assertIn(f"name: {SKILL.name}", topo)
        self.assertLessEqual(len(re.search(r"description: (.+)", topo).group(1)), 1024)
        for f in (RAIZ / ".claude-plugin").glob("*.json"):
            json.loads(f.read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()
