"""Pos de video quadro a quadro, com a gravacao original como referencia. Nao gera nada com IA.

  python video.py olhar    plano.json --quadros 0,40,80 [--caixa x,y,w,h] [--saida folha.png]
  python video.py medir    plano.json --quadro 120 --caixa x,y,w,h [--caixa-ref x,y,w,h]
  python video.py testar   plano.json --quadros 0,40,80 [--caixa x,y,w,h] [--saida folha.png]
  python video.py rodar    plano.json [--processos 4]     processa tudo (retoma de onde parou) e monta o video
  python video.py conferir plano.json                     quadros, tamanho, tremulacao, volume e sincronia

O formato do plano esta em references/video.md. Coordenadas em pixels do video, quadros contados a partir de 0.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import time
from fractions import Fraction

from base import (
    bilinear,
    blur,
    box,
    caminho,
    cubica,
    gravar,
    lado_a_lado,
    ler_json,
    media_eixo,
    np,
    roda,
    suave,
    tamanho,
    trilha,
)


def dados(p):
    j = json.loads(
        roda(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", p])
    )
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    cs = v.get("color_space", "")
    if "2020" in cs or v.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        sys.exit("Video HDR: este processo trabalha em SDR (Rec.709). Converta antes.")
    W, H = tamanho(p)
    return dict(
        W=W,
        H=H,
        fps=Fraction(v["r_frame_rate"]),
        n=int(v["nb_read_packets"]),
        pix=v.get("pix_fmt", "yuv420p"),
        mat="bt601" if cs in ("smpte170m", "bt470bg") else "bt709",
        som=any(s["codec_type"] == "audio" for s in j["streams"]),
        dur=float(j["format"]["duration"]),
    )


class Cena:
    def __init__(s, arq):
        s.p = ler_json(arq)
        s.C = lambda x: caminho(arq, x)
        s.v = s.C(s.p["video"])
        s.r = s.C(s.p["gravacao"]) if s.p.get("gravacao") else None
        s.d = dados(s.v)
        s.dr = dados(s.r) if s.r else None
        s.W, s.H, s.fps, s.n = s.d["W"], s.d["H"], s.d["fps"], s.d["n"]
        s.ini = float(s.p.get("gravacao_inicio", 0))
        s.saida = s.C(s.p["saida"])
        if os.path.abspath(s.saida) in (os.path.abspath(s.v), os.path.abspath(s.r or "")):
            sys.exit("A saida nao pode ser um dos arquivos de entrada")
        s.aj = s.p.get("ajustes", [])
        s.tmp = s.C(s.p.get("temporario", "_quadros"))

    def quadro(s, n, rec=False):
        arq, d = (s.r, s.dr) if rec else (s.v, s.d)
        t = n / float(s.fps) + (s.ini - 0.01 if rec else -0.001)
        vf = (
            f"scale={s.W}:{s.H}:force_original_aspect_ratio=increase:flags=lanczos:in_color_matrix={d['mat']},crop={s.W}:{s.H},"
            if rec
            else f"scale=in_color_matrix={d['mat']},"
        )
        b = roda(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{max(0, t):.5f}",
                "-i",
                arq,
                "-vf",
                vf + "format=rgb48le",
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        if len(b) != s.W * s.H * 6:
            return None  # a gravacao pode acabar antes
        return np.frombuffer(b, np.uint16).reshape(s.H, s.W, 3).astype(np.float32) / 65535


# ---------- alinhar a gravacao ao video ----------
def fase(a, b):
    """Deslocamento entre dois blocos por correlacao de fase."""
    w = np.hanning(a.shape[0])[:, None] * np.hanning(a.shape[1])[None]
    A = np.fft.rfft2((a - a.mean()) * w)
    B = np.fft.rfft2((b - b.mean()) * w)
    R = np.conj(A) * B
    R /= np.abs(R) ** 0.7 + 1e-6
    c = np.fft.irfft2(R, a.shape)
    y, x = np.unravel_index(c.argmax(), c.shape)
    h, l = c.shape
    sub = lambda m, z, q: 0 if m - 2 * z + q == 0 else 0.5 * (m - q) / (m - 2 * z + q)
    sy = sub(c[(y - 1) % h, x], c[y, x], c[(y + 1) % h, x])
    sx = sub(c[y, (x - 1) % l], c[y, x], c[y, (x + 1) % l])
    return (x + sx + l / 2) % l - l / 2, (y + sy + h / 2) % h - h / 2, float(c.max() / (c.std() + 1e-12))


def med3(F):
    P = np.pad(F, 1, mode="edge")
    return np.median(np.stack([P[i : i + F.shape[0], j : j + F.shape[1]] for i in range(3) for j in range(3)]), 0)


def preenche(U, V, Q):
    w = np.clip(Q - 8, 0, 12) ** 2 + 1e-3
    P = lambda a: box(a.astype(np.float32), 2)
    d = P(w)
    u, v = P(U * w) / d, P(V * w) / d
    k = np.where(np.hypot(U - u, V - v) > 10, 0, np.clip((Q - 9) / 4, 0, 1))
    return u * (1 - k) + U * k, v * (1 - k) + V * k


def blocos(dG, dR, U, V, w, s, lim):
    H, W = dG.shape
    Q = np.zeros_like(U)
    for j in range(U.shape[0]):
        for i in range(U.shape[1]):
            y, x = j * s, i * s
            yy = min(max(y + int(round(V[j, i])), 0), H - w)
            xx = min(max(x + int(round(U[j, i])), 0), W - w)
            dx, dy, q = fase(dG[y : y + w, x : x + w], dR[yy : yy + w, xx : xx + w])
            if abs(dx) < lim and abs(dy) < lim:
                U[j, i] = xx - x + dx
                V[j, i] = yy - y + dy
                Q[j, i] = q
    return U, V, Q


def campo(G, R, pre):
    H, W = G.shape
    dG = G - blur(G, 12)
    dR = R - blur(R, 12)
    w = min(384, H // 16 * 8, W // 16 * 8)
    s = w // 2
    n = ((H - w) // s + 1, (W - w) // s + 1)
    U, V, Q = blocos(dG, dR, np.full(n, pre[0], np.float32), np.full(n, pre[1], np.float32), w, s, w * 0.29)
    U, V = preenche(med3(U), med3(V), Q)
    f, g = 128, 64
    ny, nx = (H - f) // g + 1, (W - f) // g + 1
    Y, X = np.mgrid[0:ny, 0:nx] * float(g) + f / 2
    U = bilinear(U.astype(np.float32), (X - w / 2) / s, (Y - w / 2) / s)
    V = bilinear(V.astype(np.float32), (X - w / 2) / s, (Y - w / 2) / s)
    for k in range(2):
        U, V, Q = blocos(dG, dR, U.copy(), V.copy(), f, g, 40)
        U, V = preenche(med3(U) if k == 0 else U, med3(V) if k == 0 else V, Q)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    cresce = lambda F: blur(bilinear(F.astype(np.float32), (X - f / 2) / g, (Y - f / 2) / g), 24)
    return cresce(U), cresce(V)


# ---------- mascaras ----------
def tempo(a, n, N):
    """0..1: dentro do intervalo de quadros, com entrada e saida suaves."""
    q0, q1 = a.get("quadros", [0, N - 1])
    f = a.get("transicao", 4)
    if n < q0 or n > q1:
        return 0.0
    e = 1.0 if q0 <= 0 else (n - q0 + 1) / (f + 1)
    s = 1.0 if q1 >= N - 1 else (q1 - n + 1) / (f + 1)
    return float(suave(np.array(min(1.0, e, s))))


def zona(a, n, H, W):
    """Recorte e mascara eliptica que seguem a trilha. Sem trilha, o quadro todo."""
    if not a.get("trilha"):
        return 0, 0, W, H, np.ones((H, W), np.float32)
    t = trilha(a["trilha"], n)
    cx, cy = t[:2]
    rx, ry = (t[2], t[2] if len(t) < 4 else t[3]) if len(t) > 2 else a["raio"]
    x0, x1 = max(0, int(cx - rx)), min(W, int(cx + rx) + 1)
    y0, y1 = max(0, int(cy - ry)), min(H, int(cy + ry) + 1)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    Y, X = np.mgrid[y0:y1, x0:x1]
    d = np.hypot((X - cx) / rx, (Y - cy) / ry)
    return x0, y0, x1, y1, suave((1 - d) / a.get("borda", 0.35)).astype(np.float32)


def chave(c, cor, tol):
    """Escolhe pixels de cor parecida com `cor` (RGB 0..255), sem depender da claridade."""
    l = blur(c, 3)
    r = lambda v: np.stack(
        [np.log((v[..., 0] + 0.02) / (v[..., 1] + 0.02)), np.log((v[..., 2] + 0.02) / (v[..., 1] + 0.02))], -1
    )
    d = np.sqrt(((r(l) - r(np.array(cor, np.float32) / 255)) ** 2).sum(-1))
    return blur(suave((tol - d) / (tol * 0.5)).astype(np.float32), 4)


# ---------- ajustes ----------
def detalhe(g, rec, a, k, z):
    """Traz a textura fina da gravacao, so onde os dois mostram a mesma coisa."""
    x0, y0, x1, y1, m0 = z
    G = g.mean(2)
    u, v = campo(G, rec.mean(2), a.get("desloc_inicial", [0, 0]))
    H, W = G.shape
    w = np.empty_like(rec)
    for y in range(0, H, 256):
        Y, X = np.mgrid[y : min(H, y + 256), 0:W].astype(np.float32)
        w[y : y + 256] = cubica(rec, X + u[y : y + 256], Y + v[y : y + 256])
    b = w.mean(2)
    a1 = blur(G, 2) - blur(G, 10)
    b1 = blur(b, 2) - blur(b, 10)
    nc = blur(a1 * b1, 12) / np.sqrt(blur(a1 * a1, 12) * blur(b1 * b1, 12) + 1e-9)
    gl, wl = blur(g, 6), blur(w, 6)
    R = lambda q, i: np.log((q[..., i] + 0.02) / (q[..., 1] + 0.02))
    ch = np.maximum(np.abs(R(gl, 0) - R(wl, 0)), np.abs(R(gl, 2) - R(wl, 2)))
    cor = np.clip((0.32 - ch) / 0.12, 0, 1)
    ql = np.log((blur(G, 5) + 0.02) / (blur(b, 5) + 0.02))
    luz = np.clip((0.16 - np.abs(ql - blur(ql, 18))) / 0.06, 0, 1)
    tem = np.clip((np.sqrt(np.maximum(blur(b1 * b1, 12), 0)) - 0.0015) / 0.001, 0, 1)
    m = blur(np.clip((nc - 0.75) / 0.15, 0, 1) * cor * luz * tem, 10)
    D = (b - blur(b, 4)) * np.clip(blur(G, 8) / (blur(b, 8) + 1e-4), 0.5, 1.4) - (G - blur(G, 4))
    D = np.clip(D, -0.12, 0.12) * m * k * a.get("forca", 1.0)
    g[y0:y1, x0:x1] += (D[y0:y1, x0:x1] * m0)[..., None]


def clonar(g, orig, a, k, z):
    """Cobre um defeito com um pedaco vizinho do proprio quadro."""
    x0, y0, x1, y1, m = z
    H, W = g.shape[:2]
    dx, dy = a["de"]
    if x0 + dx < 0 or y0 + dy < 0 or x1 + dx > W or y1 + dy > H:
        return
    t = orig[y0 + dy : y1 + dy, x0 + dx : x1 + dx]
    c = g[y0:y1, x0:x1]
    if a.get("igualar_luz"):  # usa so a borda da area, que nao tem defeito
        e = ((m > 0.02) & (m < 0.5)).astype(np.float32)[..., None]
        t = t * np.clip((c * e).sum() / ((t * e).sum() + 1e-3), 0.7, 1.4)
    if a.get("so_cor"):
        m = m * np.clip(
            blur(chave(c, a["so_cor"], a.get("tolerancia", 0.25)), 3) * 2.4, 0, 1
        )  # cresce um pouco para cobrir a borda do defeito
    m = (m * k)[..., None]
    c[:] = c * (1 - m) + t * m


def cor(g, a, k, z):
    """Multiplica R, G e B na area, so nos pixels da cor escolhida."""
    x0, y0, x1, y1, m = z
    c = g[y0:y1, x0:x1]
    if a.get("so_cor"):
        m = m * chave(c, a["so_cor"], a.get("tolerancia", 0.25))
    c *= 1 + (m * k)[..., None] * (np.array(a["ganho"], np.float32) - 1)


def nitidez(g, a, k, z):
    """Reforca a textura que ja existe. direcao 'vertical' reforca so linhas verticais (ranhuras, ripas)."""
    x0, y0, x1, y1, m = z
    c = g[y0:y1, x0:x1]
    L = c.mean(2)
    r = max(2, int(a.get("raio", 3)))
    d = a.get("direcao")
    if d in ("vertical", "horizontal"):
        ax = 1 if d == "vertical" else 0
        D = media_eixo(L, 1, ax) - media_eixo(media_eixo(L, r, ax), r, ax)
        D = media_eixo(media_eixo(D, 6, 1 - ax), 6, 1 - ax)
    else:
        D = L - blur(L, r)
    if a.get("so_cor"):
        m = m * np.clip(
            (blur(chave(c, a["so_cor"], a.get("tolerancia", 0.25)), 5) - 0.8) / 0.18, 0, 1
        )  # encolhe para nao criar halo no contorno
    c += (np.clip(D * a.get("forca", 0.4), -0.08, 0.08) * m * k)[..., None]


def tratar(s, n):
    orig = s.quadro(n)
    if orig is None:
        raise RuntimeError(f"nao consegui ler o quadro {n}")
    g = orig.copy()
    rec = None
    for a in s.aj:
        k = tempo(a, n, s.n)
        if k <= 0:
            continue
        z = zona(a, n, s.H, s.W)
        if z is None:
            continue
        t = a["tipo"]
        if t == "detalhe":
            if s.r is None:
                sys.exit("O ajuste 'detalhe' precisa da gravacao")
            rec = rec if rec is not None else s.quadro(n, True)
            if rec is not None:
                detalhe(g, rec, a, k, z)
        elif t == "clonar":
            clonar(g, orig, a, k, z)
        elif t == "cor":
            cor(g, a, k, z)
        elif t == "nitidez":
            nitidez(g, a, k, z)
        else:
            sys.exit(f"Tipo de ajuste desconhecido: {t}")
    return orig, np.clip(g, 0, 1)


def assinatura(s):
    """Muda se o video ou os ajustes mudarem, para nunca misturar quadros de planos diferentes."""
    st = lambda f: [f, os.path.getsize(f), int(os.path.getmtime(f))] if f else None
    return hashlib.sha1(json.dumps([s.aj, s.ini, st(s.v), st(s.r)], sort_keys=True).encode()).hexdigest()


def processa(s, i, de):
    for n in range(i, s.n, de):
        f = os.path.join(s.tmp, f"{n:05d}.nut")
        if os.path.exists(f):
            continue
        im = (tratar(s, n)[1] * 65535 + 0.5).astype(np.uint16)
        roda(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb48le",
                "-s",
                f"{s.W}x{s.H}",
                "-r",
                str(s.fps),
                "-i",
                "-",
                "-vf",
                "scale=out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv422p10le",
                "-c:v",
                "ffv1",
                f + ".tmp.nut",
            ],
            input=im.tobytes(),
        )
        os.replace(f + ".tmp.nut", f)


def montar(s):
    lst = os.path.join(s.tmp, "lista.txt")
    os.makedirs(os.path.dirname(s.saida), exist_ok=True)
    with open(lst, "w", encoding="utf8") as f:
        f.writelines(f"file '{n:05d}.nut'\n" for n in range(s.n))
    dur = float(s.n / s.fps)
    pix = "yuv420p10le" if "10" in s.d["pix"] else "yuv420p"
    som = s.p.get("som", "original")
    fonte = s.r if som == "gravacao" else s.v if som == "original" else s.C(som)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-r", str(s.fps), "-i", lst]
    # sem filter_complex nem setpts=N: em algumas versoes do ffmpeg isso congela o video no primeiro quadro
    vf = f"format={pix},setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    if dados_som(fonte):
        ini = s.ini if som == "gravacao" else 0
        cmd += [
            "-i",
            fonte,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            f"atrim={ini}:{ini + dur},asetpts=N/SR/TB,aresample=48000,apad=whole_dur={dur}",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
        ]
    roda(
        cmd
        + [
            "-vf",
            vf,
            "-frames:v",
            str(s.n),
            "-r",
            str(s.fps),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(s.p.get("crf", 11)),
            "-pix_fmt",
            pix,
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_range",
            "tv",
            "-t",
            f"{dur:.5f}",
            "-movflags",
            "+faststart",
            s.saida,
        ]
    )


def dados_som(f):
    return bool(
        roda(
            ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f]
        ).strip()
    )


def rodar(s, a):
    os.makedirs(s.tmp, exist_ok=True)
    sig = os.path.join(s.tmp, "plano.sha")
    novo = assinatura(s)
    if os.path.exists(sig) and open(sig).read() != novo:
        for f in os.listdir(s.tmp):
            if f.endswith(".nut"):
                os.remove(os.path.join(s.tmp, f))
        print("O plano mudou: refazendo todos os quadros")
    open(sig, "w").write(novo)
    livre = shutil.disk_usage(s.tmp).free / 1e9
    pede = s.W * s.H * 2.8 * s.n / 1e9
    if livre < pede * 1.2 + 1:
        sys.exit(f"Espaco insuficiente: precisa de uns {pede:.0f} GB, livres {livre:.0f} GB")
    ps = [
        sp.Popen(
            [
                sys.executable,
                os.path.abspath(__file__),
                "_parte",
                a.plano,
                "--i",
                str(i),
                "--processos",
                str(a.processos),
            ]
        )
        for i in range(a.processos)
    ]
    conta = lambda: sum(f.endswith(".nut") and ".tmp" not in f for f in os.listdir(s.tmp))
    t0 = time.time()
    ult = 0
    while any(q.poll() is None for q in ps):
        time.sleep(2)
        if time.time() - ult > 30:
            ult = time.time()
            print(f"{conta()} de {s.n} quadros, {time.time() - t0:.0f} s", flush=True)
    if any(q.returncode for q in ps) or conta() < s.n:
        sys.exit("Algum quadro falhou. Veja o erro acima e rode de novo: ele continua de onde parou.")
    montar(s)
    print(s.saida)


def volume(f):
    if not dados_som(f):
        return None
    e = sp.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-map", "0:a:0", "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
    ).stderr
    return float(e[e.rfind("I:") + 2 :].split("LUFS")[0])


def conferir(s):
    d = dados(s.saida)
    ok = (d["W"], d["H"], d["n"], d["fps"]) == (s.W, s.H, s.n, s.fps)
    print(
        f"Tamanho {d['W']}x{d['H']}, {d['n']} quadros, {float(d['fps']):.3f} fps: {'igual ao original' if ok else 'DIFERENTE do original'}"
    )
    w = min(960, s.W) // 2 * 2
    h = round(s.H * w / s.W / 2) * 2
    ab = [
        sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                f,
                "-vf",
                f"scale={w}:{h}:flags=area,format=gray16le",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-",
            ],
            stdout=sp.PIPE,
            bufsize=1 << 24,
        )
        for f in (s.v, s.saida)
    ]
    J = [[], []]
    B = [[], []]
    for n in range(min(s.n, d["n"])):
        for i in (0, 1):
            x = np.frombuffer(ab[i].stdout.read(w * h * 2), np.uint16).reshape(h, w).astype(np.float32) / 257
            B[i] = (B[i] + [x])[-3:]
            if len(B[i]) == 3:
                J[i].append(float(np.abs(B[i][1] - (B[i][0] + B[i][2]) / 2).mean()))
    for q in ab:
        q.stdout.close()
        q.wait()
    J = np.array(J) + 1e-3
    r = J[1] / J[0]
    pior = int(r.argmax()) + 1
    print(
        f"Tremulacao entre quadros: antes {J[0].mean():.3f}, depois {J[1].mean():.3f}. Pior quadro: {pior} ({r.max():.2f}x)"
        + ("  ATENCAO: olhe esse trecho" if r.max() > 1.25 or r.mean() > 1.05 else "")
    )
    if J[0].mean() > 0.05 and J[1].mean() < J[0].mean() * 0.3:
        print("ATENCAO: o resultado parece congelado, com quadros repetidos. Nao entregue: rode de novo")
        ok = False
    print(f"Volume: antes {volume(s.v)} LUFS, depois {volume(s.saida)} LUFS")
    if s.p.get("som") == "gravacao" and dados_som(s.saida):
        som = lambda f, i: np.frombuffer(
            roda(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    str(i),
                    "-t",
                    "20",
                    "-i",
                    f,
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "f32le",
                    "-",
                ]
            ),
            np.float32,
        )
        x, y = som(s.saida, 0), som(s.r, s.ini)
        N = 1 << 20
        c = np.fft.irfft(np.fft.rfft(x, N) * np.conj(np.fft.rfft(y, N)))
        k = int(c.argmax())
        k -= N if k > N // 2 else 0
        print(f"Som em relacao a gravacao: {k / 16:.1f} ms" + ("  ATENCAO: fora de sincronia" if abs(k) > 320 else ""))
    if not ok:
        sys.exit(1)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("acao", choices=["olhar", "medir", "testar", "rodar", "conferir", "_parte"])
    a.add_argument("plano")
    a.add_argument("--quadros")
    a.add_argument("--quadro", type=int)
    a.add_argument("--caixa")
    a.add_argument("--caixa-ref")
    a.add_argument("--saida")
    a.add_argument("--processos", type=int, default=4)
    a.add_argument("--i", type=int, default=0)
    a = a.parse_args()
    s = Cena(a.plano)
    cx = lambda t: [int(v) for v in t.split(",")] if t else [0, 0, s.W, s.H]
    b = cx(a.caixa)
    corta = lambda im, b: im[b[1] : b[1] + b[3], b[0] : b[0] + b[2]]
    if a.acao in ("olhar", "testar"):
        if not a.quadros:
            sys.exit("Use --quadros, por exemplo 0,40,80")
        L = []
        for n in map(int, a.quadros.split(",")):
            if a.acao == "olhar":
                ims = [s.quadro(n)] + ([s.quadro(n, True)] if s.r else [])
                ims = [i if i is not None else np.zeros((s.H, s.W, 3), np.float32) for i in ims]
            else:
                ims = tratar(s, n)
            L.append(lado_a_lado([corta(i, b) * 255 for i in ims], 520))
        f = a.saida or caminho(a.plano, f"{a.acao}.png")
        gravar(f, np.concatenate(L, 0))
        print(f, "| cada linha e um quadro:", "video, gravacao" if a.acao == "olhar" else "antes, depois")
    elif a.acao == "medir":
        n = a.quadro or 0
        v = corta(s.quadro(n), b).mean((0, 1))
        print("video     RGB", (v * 255).round(1))
        if s.r:
            r = corta(s.quadro(n, True), cx(a.caixa_ref) if a.caixa_ref else b).mean((0, 1))
            print("gravacao  RGB", (r * 255).round(1))
            print("ganho para chegar na gravacao", (r / (v + 1e-6)).round(3))
    elif a.acao == "_parte":
        processa(s, a.i, a.processos)
    elif a.acao == "rodar":
        rodar(s, a)
    else:
        conferir(s)


if __name__ == "__main__":
    main()
