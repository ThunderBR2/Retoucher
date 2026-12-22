"""Retoque de imagem por partes.

  python imagem.py comparar plano.json [--parte ID]   original e referencia lado a lado, por parte
  python imagem.py recortar plano.json [--parte ID] [--de montagem.png] [--versao v1]
  python imagem.py escolher plano.json --parte ID --opcoes a.png b.png    entrada | referencia | opcoes
  python imagem.py montar   plano.json                encaixa as partes escolhidas e confere o resultado

O formato do plano esta em references/imagem.md. Todas as coordenadas sao pixels da imagem original.
"""

import argparse
import os
import sys

from base import bilinear, box, caminho, cubica, gravar, lado_a_lado, ler, ler_json, np


def alinhar(c, g, rad=9, b=20):
    """Pontos em que o recorte gerado bate com o original, e o ajuste afim entre eles."""
    A = c.mean(2)
    B = g.mean(2)
    h, w = A.shape
    P = []
    st = max(12, int((h * w / 2500) ** 0.5))
    for y in range(b + rad, h - b - rad, st):
        for x in range(b + rad, w - b - rad, st):
            t = A[y - b : y + b, x - b : x + b]
            t = t - t.mean()
            s = (t * t).sum()
            if s < 2 * b * 2 * b * 40:
                continue
            R = np.lib.stride_tricks.sliding_window_view(
                B[y - b - rad : y + b + rad, x - b - rad : x + b + rad], (2 * b, 2 * b)
            )
            m = R.mean((2, 3))
            num = (R * t).sum((2, 3))
            den = np.sqrt(((R**2).sum((2, 3)) - 4 * b * b * m * m).clip(1) * s)
            z = num / den
            k = np.unravel_index(z.argmax(), z.shape)
            if z[k] > 0.88 and 0 < k[0] < 2 * rad and 0 < k[1] < 2 * rad:
                f = lambda p, q, r: (p - r) / (2 * (p - 2 * q + r)) if abs(p - 2 * q + r) > 1e-6 else 0
                P.append(
                    (
                        x,
                        y,
                        k[1] - rad + f(z[k[0], k[1] - 1], z[k], z[k[0], k[1] + 1]),
                        k[0] - rad + f(z[k[0] - 1, k[1]], z[k], z[k[0] + 1, k[1]]),
                    )
                )
    P = np.array(P, np.float64).reshape(-1, 4)
    M = np.c_[np.ones(len(P)), P[:, 0] / w, P[:, 1] / h]
    ok = np.ones(len(P), bool)
    if len(P) < 12:
        return np.zeros((3, 2)), P, ok
    ok = (np.abs(P[:, 2:] - np.median(P[:, 2:], 0)) < 5).all(1)
    if ok.sum() < 6:
        return np.zeros((3, 2)), P, ok
    for _ in range(8):
        C = np.linalg.lstsq(M[ok], P[ok, 2:], rcond=None)[0]
        e = np.hypot(*(P[:, 2:] - M @ C).T)
        novo = e < max(1.0, 2 * np.median(e[ok]))
        if novo.sum() < 6:
            break
        ok = novo
    return C, P, ok


def poligono(h, w, pts):
    yy, xx = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if y1 != y2:
            m ^= ((yy < y1) != (yy < y2)) & (xx < (x2 - x1) * (yy - y1) / (y2 - y1) + x1)
    return m


def encaixar(dst, arq, b, pts=None, thr=14, grow=5, fe=3, nome="", prot=None, inset=6):
    """Cola em dst so o que mudou no recorte gerado, alinhado e com a cor igualada."""
    x0, y0, w, h = b
    c = dst[y0 : y0 + h, x0 : x0 + w].copy()
    g = ler(arq, w, h)
    C, P, ok = alinhar(c, g)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = C[0, 0] + C[1, 0] * xx / w + C[2, 0] * yy / h
    dy = C[0, 1] + C[1, 1] * xx / w + C[2, 1] * yy / h
    if ok.sum() > 30:  # pequenas diferencas locais de posicao
        res = P[ok, 2:] - np.c_[np.ones(ok.sum()), P[ok, 0] / w, P[ok, 1] / h] @ C
        n = np.zeros((h, w), np.float32)
        r = np.zeros((h, w, 2), np.float32)
        for (px, py), q in zip(P[ok, :2].astype(int), res):
            n[py, px] += 1
            r[py, px] += q
        k = max(w, h) // 14
        for _ in range(2):
            n = box(n, k)
            r = box(r, k)
        n0 = 1.5 / (2 * k + 1) ** 2
        dx = dx + r[..., 0] / (n + n0)
        dy = dy + r[..., 1] / (n + n0)
    g = bilinear(g, xx + dx, yy + dy)
    # iguala a cor usando so as areas que nao mudaram
    igual = np.abs(box(c - g, 1)).max(2) < 12
    off = np.median((c - g)[igual], 0) if igual.sum() > 500 else np.zeros(3)
    s = (igual & (box(igual.astype(np.float32), 3) > 0.7)).astype(np.float32)
    k = max(w, h) // 10
    a = (c - g - off) * s[..., None]
    q = s.copy()
    for _ in range(2):
        a = box(a, k)
        q = box(q, k)
    g = g + off + a / (q + 0.15)[..., None]
    # mascara: so onde ha diferenca, dentro do contorno
    m = (np.abs(box(c - g, 1)).max(2) > thr).astype(np.float32)
    m = box(m, 2) > 0.35
    L = np.zeros((h, w), bool)
    L[inset:-inset, inset:-inset] = True
    if pts:
        L &= poligono(h, w, [(x - x0, y - y0) for x, y in pts])
    m &= L
    m = box(m.astype(np.float32), grow) > 1e-4
    m = box(m.astype(np.float32), grow - 1) > 0.999
    m = box(m.astype(np.float32), 2) > 1e-4
    m &= L
    m = box(box(m.astype(np.float32), fe), fe)
    e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    m = m * np.clip(e / inset, 0, 1)
    if prot is not None:
        m = m * (1 - prot[y0 : y0 + h, x0 : x0 + w])
    dst[y0 : y0 + h, x0 : x0 + w] = c * (1 - m[..., None]) + g * m[..., None]
    passo = float(np.hypot(dx, dy).max())
    area = float(m.mean() * 100)
    aviso = "" if ok.sum() >= 12 else "  ATENCAO: poucos pontos para alinhar, confira a posicao"
    if passo > 8:
        aviso += "  ATENCAO: deslocamento grande, o recorte pode ter mudado de enquadramento"
    if area > 80:
        aviso += "  ATENCAO: quase o recorte todo mudou, use um contorno mais justo"
    print(
        f"{nome}: {int(ok.sum())} pontos de alinhamento, deslocamento max {passo:.1f} px, area trocada {area:.1f}%{aviso}",
        flush=True,
    )


def caixa_ok(b, W, H, nome):
    x, y, w, h = b
    if x < 0 or y < 0 or x + w > W or y + h > H or w < 120 or h < 120:
        sys.exit(f"{nome}: caixa {b} fora da imagem {W}x{H} ou menor que 120 px")
    return b


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("acao", choices=["comparar", "recortar", "escolher", "montar"])
    a.add_argument("plano")
    a.add_argument("--parte")
    a.add_argument("--de")
    a.add_argument("--versao", default="v1")
    a.add_argument("--opcoes", nargs="+")
    a = a.parse_args()
    p = ler_json(a.plano)
    C = lambda x: caminho(a.plano, x)
    O = ler(C(p["original"]))
    H, W = O.shape[:2]
    ref = ler(C(p["referencia"])) if p.get("referencia") else None
    pasta = C(p.get("recortes", "assets/recortes"))
    os.makedirs(pasta, exist_ok=True)
    partes = [q for q in p["partes"] if not a.parte or q["id"] == a.parte]
    if not partes:
        sys.exit(f"Parte {a.parte} nao existe no plano")
    corta = lambda im, b: im[b[1] : b[1] + b[3], b[0] : b[0] + b[2]]
    if a.acao == "comparar":
        for q in partes:
            ims = [corta(O, caixa_ok(q["caixa"], W, H, q["id"]))]
            if ref is not None and q.get("caixa_ref"):
                ims.append(corta(ref, caixa_ok(q["caixa_ref"], ref.shape[1], ref.shape[0], q["id"] + " (ref)")))
            f = os.path.join(pasta, f"comparar_{q['id']}.png")
            gravar(f, lado_a_lado(ims))
            print(f)
    elif a.acao == "recortar":
        base = ler(C(a.de)) if a.de else O
        if base.shape != O.shape:
            sys.exit("A imagem de --de precisa ter o tamanho da original")
        for q in partes:
            for tipo, im, b in (("entrada", base, q["caixa"]), ("ref", ref, q.get("caixa_ref"))):
                if im is None or not b:
                    continue
                c = corta(im, caixa_ok(b, im.shape[1], im.shape[0], q["id"]))
                h, w = c.shape[:2]
                k = max(1.0, min(4.0, 1600 / max(w, h)))  # sobe recortes pequenos: o modelo enxerga melhor o detalhe
                Y, X = np.mgrid[0 : round(h * k), 0 : round(w * k)].astype(np.float32)
                f = os.path.join(pasta, f"{q['id']}_{a.versao}_{tipo}.png")
                gravar(f, cubica(c, (X + 0.5) / k - 0.5, (Y + 0.5) / k - 0.5) if k > 1 else c)
                print(f)
    elif a.acao == "escolher":
        if not a.parte or not a.opcoes:
            sys.exit("Use --parte e --opcoes")
        q = partes[0]
        ims = [corta(O, q["caixa"])]
        if ref is not None and q.get("caixa_ref"):
            ims.append(corta(ref, q["caixa_ref"]))
        f = os.path.join(pasta, f"escolher_{q['id']}.png")
        gravar(f, lado_a_lado(ims + [ler(C(x)) for x in a.opcoes]))
        print(f, "| ordem: original, referencia, opcoes")
    else:
        saida = C(p["saida"])
        if os.path.abspath(saida) == os.path.abspath(C(p["original"])):
            sys.exit("A saida nao pode ser a propria original")
        prot = np.zeros((H, W), np.float32)
        for z in p.get("protegidos", []):
            x, y, w, h = z["caixa"]
            prot[max(0, y - 6) : y + h + 6, max(0, x - 6) : x + w + 6] = 1
        prot = np.clip(box(prot, 3) * 1.001, 0, 1)
        o = O.copy()
        for q in p["partes"]:
            if a.parte and q["id"] != a.parte:
                continue
            if not q.get("escolhida"):
                print(q["id"] + ": sem recorte escolhido, pulei")
                continue
            encaixar(
                o,
                C(q["escolhida"]),
                caixa_ok(q["caixa"], W, H, q["id"]),
                q.get("contorno"),
                q.get("limiar", 14),
                q.get("crescer", 5),
                q.get("borda", 3),
                q["id"],
                prot,
            )
        gravar(saida, o)
        f = ler(saida)
        d = np.abs(f - O).max(2)
        print(f"\nTamanho final: {f.shape[1]}x{f.shape[0]} (original {W}x{H})")
        print(f"Pixels identicos ao original: {(d == 0).mean() * 100:.1f}%")
        ruim = False
        for z in p.get("protegidos", []):
            x, y, w, h = z["caixa"]
            m = int(d[y : y + h, x : x + w].max())
            ruim |= m > 0
            print(f"Area protegida {z['nome']}: {'intacta' if m == 0 else 'MUDOU, diferenca ' + str(m)}")
        print(saida)
        if ruim or f.shape != O.shape:
            sys.exit(1)


if __name__ == "__main__":
    main()
