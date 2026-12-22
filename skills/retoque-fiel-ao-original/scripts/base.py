"""Funcoes comuns: ler e gravar imagem com ffmpeg, desfoque rapido, alinhamento e reamostragem. So depende de numpy."""

import json
import os
import shutil
import subprocess as sp
import sys

try:
    import numpy as np
except ImportError:
    sys.exit("Falta a biblioteca numpy. Instale com: python -m pip install numpy")

for _p in ("ffmpeg", "ffprobe"):
    if not shutil.which(_p):
        sys.exit(f"Falta o programa {_p}. Instale o ffmpeg e deixe-o no PATH.")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def ler_json(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def caminho(base, p):
    """Caminho relativo ao arquivo do plano."""
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(base)), p))


def roda(cmd, **k):
    r = sp.run(cmd, capture_output=True, **k)
    if r.returncode:
        e = r.stderr if isinstance(r.stderr, str) else r.stderr.decode("utf8", "replace")
        raise RuntimeError(f"{cmd[0]} falhou: {e[-800:]}")
    return r.stdout


def _primeiro_quadro(p, vf):
    """Primeiro quadro em PPM. O tamanho vem do proprio quadro, ja com a rotacao de foto ou video de celular aplicada."""
    b = roda(["ffmpeg", "-v", "error", "-i", p, "-vf", vf, "-frames:v", "1", "-f", "image2pipe", "-c:v", "ppm", "-"])
    if b[:2] != b"P6":
        raise RuntimeError(f"Nao consegui ler a imagem de {p}")
    _, wh, _, px = b.split(b"\n", 3)
    w, h = map(int, wh.split())
    return np.frombuffer(px, np.uint8).reshape(h, w, 3)


def tamanho(p):
    """Largura e altura como a pessoa ve."""
    h, w = _primeiro_quadro(p, "format=rgb24").shape[:2]
    return w, h


def ler(p, w=None, h=None):
    """Imagem -> float32 RGB 0..255. Com w e h, redimensiona."""
    escala = "" if w is None else f"scale={w}:{h}:flags=area+accurate_rnd,"
    return _primeiro_quadro(p, escala + "format=rgb24").astype(np.float32)


def gravar(p, a):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    a = np.clip(np.rint(a), 0, 255).astype(np.uint8)
    roda(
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
            f"{a.shape[1]}x{a.shape[0]}",
            "-i",
            "-",
            "-frames:v",
            "1",
            "-update",
            "1",
            p,
        ],
        input=a.tobytes(),
    )


def media_eixo(a, r, ax):
    r = int(r)
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[ax] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=ax, dtype=np.float64)
    n = a.shape[ax]
    return ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)).astype(
        np.float32
    )


def box(a, r):
    return media_eixo(media_eixo(a, r, 0), r, 1)


def blur(a, r):
    return box(box(a, r), r)


def suave(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def bilinear(im, X, Y):
    h, w = im.shape[:2]
    X = np.clip(X, 0, w - 1.001)
    Y = np.clip(Y, 0, h - 1.001)
    x0 = X.astype(np.int32)
    y0 = Y.astype(np.int32)
    fx = X - x0
    fy = Y - y0
    if im.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    i = y0 * w + x0
    f = im.reshape(-1, *im.shape[2:])
    return ((f[i] * (1 - fx) + f[i + 1] * fx) * (1 - fy) + (f[i + w] * (1 - fx) + f[i + w + 1] * fx) * fy).astype(
        np.float32
    )


def cubica(im, X, Y):
    h, w = im.shape[:2]
    X = np.clip(X, 1, w - 3.001)
    Y = np.clip(Y, 1, h - 3.001)
    x0 = X.astype(np.int32)
    y0 = Y.astype(np.int32)
    tx = (X - x0)[..., None]
    ty = (Y - y0)[..., None]
    k = lambda t: (
        -0.5 * t + t * t - 0.5 * t**3,
        1 - 2.5 * t * t + 1.5 * t**3,
        0.5 * t + 2 * t * t - 1.5 * t**3,
        -0.5 * t * t + 0.5 * t**3,
    )
    kx, ky = k(tx), k(ty)
    f = im.reshape(-1, im.shape[2])
    out = 0
    for j in range(4):
        i = (y0 + j - 1) * w + x0
        out = out + ky[j] * (kx[0] * f[i - 1] + kx[1] * f[i] + kx[2] * f[i + 1] + kx[3] * f[i + 2])
    return out.astype(np.float32)


def trilha(K, n):
    """Interpola pontos [quadro, x, y, ...] no quadro n."""
    a = np.array(K, float)
    return [float(np.interp(n, a[:, 0], a[:, i])) for i in range(1, a.shape[1])]


def lado_a_lado(ims, alt=700):
    out = []
    for a in ims:
        h, w = a.shape[:2]
        W = max(1, round(w * alt / h))
        Y, X = np.mgrid[0:alt, 0:W].astype(np.float32)
        r = int(h / alt / 2)
        q = blur(a, r) if r else a
        out.append(bilinear(q, (X + 0.5) * w / W - 0.5, (Y + 0.5) * h / alt - 0.5))
        out.append(np.full((alt, 8, 3), 255, np.float32))
    return np.concatenate(out[:-1], 1)
