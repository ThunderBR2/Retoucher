"""Monta a pagina interativa de antes e depois, com o mesmo design para imagem e video.

  python pagina.py pagina.json

O formato esta em references/pagina.md. O resultado e uma pasta com index.html e as midias, pronta para abrir ou publicar.
"""

import html
import json
import os
import subprocess as sp
import sys

from base import caminho, cubica, ler_json, np, roda, tamanho, trilha

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    arq = sys.argv[1]
    p = ler_json(arq)
    C = lambda x: caminho(arq, x)
    A, B = C(p["antes"]), C(p["depois"])
    D = C(p.get("pasta", "antes_e_depois"))
    os.makedirs(D, exist_ok=True)
    tipo = p["tipo"]
    W, H = tamanho(A)
    e = html.escape
    if tamanho(B) != (W, H):
        sys.exit(f"Antes e depois tem tamanhos diferentes: {W}x{H} e {tamanho(B)}")
    aj = p["ajustes"]
    js = []
    if not aj:
        sys.exit("Inclua ao menos um ajuste")
    if tipo == "imagem":
        for f, o in ((A, "antes.jpg"), (B, "depois.jpg")):
            roda(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    f,
                    "-vf",
                    "format=yuvj444p",
                    "-qmin",
                    "1",
                    "-q:v",
                    "1",
                    "-frames:v",
                    "1",
                    "-update",
                    "1",
                    os.path.join(D, o),
                ]
            )
        for a in aj:
            x, y, w = a["caixa"][:3]
            h = w * H / W
            if x < 0 or y < 0 or x + w > W or y + h > H:
                sys.exit(f"{a['nome']}: a caixa passa da imagem. Ela tem {w}x{h:.0f}, na proporcao da imagem")
            js.append(dict(n=e(a["nome"]), t=e(a["texto"]), b=[x, y, w], p=a.get("ponto", [x + w / 2, y + h / 2])))
    elif tipo == "video":
        from video import dados

        d = dados(A)
        N = d["n"]
        k = min(1, (1440 * 1080 / (W * H)) ** 0.5, 1900 / H)
        gw, gh = round(W * k / 2) * 2, round(H * k / 2) * 2
        cor = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        esc = f"scale={gw}:{gh}:flags=lanczos:in_color_matrix={d['mat']}:out_color_matrix=bt709"
        x264 = [
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "24",
            *cor,
            "-movflags",
            "+faststart",
        ]
        roda(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                A,
                "-i",
                B,
                "-filter_complex",
                f"[0:v]{esc}[a];[1:v]{esc}[b];[a][b]vstack",
                "-an",
                "-crf",
                "19",
                *x264,
                os.path.join(D, "geral.mp4"),
            ]
        )
        js.append(dict(f="geral", n="Vídeo inteiro", t=e(p.get("texto_geral", "Todos os ajustes juntos."))))
        cw = 960 if W >= H else 720
        ch = round(cw * H / W / 2) * 2
        abre = lambda q: sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                q,
                "-vf",
                f"scale=in_color_matrix={d['mat']}:flags=lanczos+accurate_rnd,format=rgb24",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-",
            ],
            stdout=sp.PIPE,
            bufsize=1 << 24,
        )
        G = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)
        G /= G.sum()
        L = []
        for i, a in enumerate(aj):
            q0, q1 = a.get("quadros", [0, N - 1])
            q1 = min(q1, N - 1)
            w = min(float(a["largura"]), W - 10, (H - 10) * W / H)
            pts = np.array([trilha(a["trilha"], n)[:2] for n in range(-12, N + 12)]).T
            pts = [np.convolve(v, G, "valid") for v in pts]
            f = f"ajuste{i + 1}"
            js.append(dict(f=f, n=e(a["nome"]), t=e(a["texto"])))
            L.append(
                (
                    q0,
                    q1,
                    w,
                    pts,
                    sp.Popen(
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
                            f"{cw}x{ch * 2}",
                            "-r",
                            str(d["fps"]),
                            "-i",
                            "-",
                            "-vf",
                            "scale=out_color_matrix=bt709,format=yuv420p",
                            "-crf",
                            "18",
                            *x264,
                            os.path.join(D, f + ".mp4"),
                        ],
                        stdin=sp.PIPE,
                    ),
                )
            )
        ab = [abre(A), abre(B)]
        for n in range(N):
            fr = [np.frombuffer(q.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3) for q in ab]
            for q0, q1, w, pts, pr in L:
                if not q0 <= n <= q1:
                    continue
                h = w * H / W
                cx = min(max(pts[0][n], w / 2 + 4), W - w / 2 - 4)
                cy = min(max(pts[1][n], h / 2 + 4), H - h / 2 - 4)
                x0, y0 = max(0, int(cx - w / 2) - 3), max(0, int(cy - h / 2) - 3)
                x1, y1 = min(W, int(cx + w / 2) + 5), min(H, int(cy + h / 2) + 5)
                Y, X = np.mgrid[0:ch, 0:cw].astype(np.float32)
                X = (X + 0.5) / cw * w + cx - w / 2 - 0.5 - x0
                Y = (Y + 0.5) / ch * h + cy - h / 2 - 0.5 - y0
                pr.stdin.write(
                    np.clip(
                        np.concatenate([cubica(q[y0:y1, x0:x1].astype(np.float32), X, Y) for q in fr], 0) + 0.5, 0, 255
                    )
                    .astype(np.uint8)
                    .tobytes()
                )
        for *_, pr in L:
            pr.stdin.close()
            if pr.wait():
                sys.exit("Falhou ao gravar um dos recortes")
        for q in ab:
            q.stdout.close()
            q.wait()
        from video import dados_som

        som = p.get("som", True) and dados_som(A) and dados_som(B)
        if som:
            for f, o in ((A, "som_antes.mp3"), (B, "som_depois.mp3")):
                roda(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-y",
                        "-i",
                        f,
                        "-vn",
                        "-c:a",
                        "libmp3lame",
                        "-b:a",
                        "192k",
                        os.path.join(D, o),
                    ]
                )
    else:
        sys.exit("tipo precisa ser imagem ou video")
    with open(os.path.join(AQUI, "..", "assets", f"modelo_{tipo}.html"), encoding="utf8") as f:
        t = f.read()
    resto = p.get("continua_igual", [])
    bloco = (
        '<h2>O que continua igual</h2>\n<ul id="resto">' + "".join(f"<li>{e(x)}</li>" for x in resto) + "</ul>"
        if resto
        else ""
    )
    val = dict(
        TITULO=e(p["titulo"]),
        SUBTITULO=e(p["subtitulo"]),
        BUSCA=e(
            p.get(
                "busca",
                f"Comparador interativo de antes e depois de {'uma imagem' if tipo == 'imagem' else 'um vídeo'} com retoque: visão geral e cada ajuste de perto, com divisória de arrastar.",
            ),
            quote=True,
        ),
        GERAL=json.dumps(e(p.get("texto_geral", "Todos os ajustes juntos.")), ensure_ascii=False),
        W=str(W),
        H=str(H),
        RESTO=bloco,
        DADOS=json.dumps(js, ensure_ascii=False).replace("</", "<\\/"),
        RETRATO=f"#g{{max-width:calc(82vh*{W}/{H});margin-inline:auto}}" if H > W else "",
    )
    if tipo == "video":
        val.update(FPS=f"{float(d['fps']):.6f}", SOM="" if som else "hidden", TEMSOM="true" if som else "false")
    for k, v in val.items():
        t = t.replace(f"[[{k}]]", v)
    if "[[" in t.split("<script>")[0]:
        sys.exit("Sobrou marcador sem preencher no modelo")
    with open(os.path.join(D, "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(t)
    for f in sorted(os.listdir(D)):
        print(f"{os.path.getsize(os.path.join(D, f)) / 1e6:6.1f} MB  {os.path.join(D, f)}")


if __name__ == "__main__":
    main()
