import cv2
import numpy as np

# placa mercosul: 400 x 130 mm
PROPORCAO = 400 / 130
LARG, ALT = 600, int(600 / PROPORCAO)

AZUL_MIN = (100, 110, 50)
AZUL_MAX = (130, 255, 255)


def ordenar_pontos(pts):
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)],
                     pts[np.argmax(s)], pts[np.argmax(d)]], dtype=np.float32)


def recortar(img, quad, w=LARG, h=ALT):
    destino = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(ordenar_pontos(quad), destino)
    return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def mascara_azul(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    return cv2.inRange(hsv, AZUL_MIN, AZUL_MAX)


def componentes_caractere(binaria, h_min, h_max):
    n, _, stats, _ = cv2.connectedComponentsWithStats(binaria, 8)
    comps = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if h_min <= h <= h_max and 0.12 * h <= w <= 1.6 * h and area > 0.15 * w * h:
            comps.append((x, y, w, h))
    return comps


def remover_linhas(binaria, tam):
    # a borda da placa encosta nos caracteres, entao tiro as linhas horizontais
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (tam, 1))
    linhas = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, k)
    linhas = cv2.dilate(linhas, np.ones((3, 1), np.uint8))
    return cv2.subtract(binaria, linhas)


def melhor_linha(comps, W):
    melhor = []
    for c in comps:
        linha = [d for d in comps
                 if abs(d[1] - c[1]) < 0.03 * W and abs(d[3] - c[3]) < 0.25 * c[3]]
        if len(linha) > len(melhor):
            melhor = linha
    return melhor


def altura_pelos_caracteres(img, tl, tr, v, rw):
    # pega uma regiao abaixo da faixa azul e procura a linha dos caracteres
    W = 600
    alt_roi = rw / 2.0
    H = int(W * alt_roi / rw)
    roi = recortar(img, np.array([tl, tr, tr + v * alt_roi, tl + v * alt_roi]), W, H)
    cinza = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    bin_inv = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, 41, 10)
    bin_inv = remover_linhas(bin_inv, W // 6)
    linha = melhor_linha(componentes_caractere(bin_inv, int(0.05 * W), int(0.28 * W)), W)
    if len(linha) < 4:
        return None
    base = np.median([c[1] + c[3] for c in linha])
    alt_char = np.median([c[3] for c in linha])
    return (base + 0.15 * alt_char) * rw / W


def candidatos_cor(img):
    h, w = img.shape[:2]
    mask = mascara_azul(img)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (max(15, w // 40), 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    quads = []
    contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contornos:
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
        if rw < rh:
            rw, rh, ang = rh, rw, ang + 90
        if ang > 45:
            ang -= 180
        # a faixa azul e comprida e fina
        if rw < 0.08 * w or rw / max(rh, 1) < 4:
            continue
        t = np.deg2rad(ang)
        u = np.array([np.cos(t), np.sin(t)])
        v = np.array([-np.sin(t), np.cos(t)])
        if v[1] < 0:
            v = -v
        topo = np.array([cx, cy]) - v * rh / 2
        tl = topo - u * rw / 2
        tr = topo + u * rw / 2
        alt = altura_pelos_caracteres(img, tl, tr, v, rw) or rw / PROPORCAO
        quads.append(np.array([tl, tr, tr + v * alt, tl + v * alt]))
    return quads


def candidatos_bordas(img):
    h, w = img.shape[:2]
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    suave = cv2.bilateralFilter(cinza, 11, 17, 17)
    bordas = cv2.Canny(suave, 30, 200)
    bordas = cv2.dilate(bordas, np.ones((3, 3), np.uint8))

    quads = []
    contornos, _ = cv2.findContours(bordas, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:60]
    for c in contornos:
        area = cv2.contourArea(c)
        if area < 0.004 * w * h or area > 0.5 * w * h:
            continue
        aprox = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(aprox) == 4 and cv2.isContourConvex(aprox):
            q = ordenar_pontos(aprox)
        else:
            q = ordenar_pontos(cv2.boxPoints(cv2.minAreaRect(c)))
        qw = np.linalg.norm(q[1] - q[0])
        qh = np.linalg.norm(q[3] - q[0])
        if qh > 0 and 2.0 <= qw / qh <= 5.0:
            quads.append(q)
    return quads


def pontuacao(placa, quad):
    # nota de "parecer placa": azul em cima, fundo claro e 7 caracteres
    hh = placa.shape[0]
    topo = placa[: int(hh * 0.22)]
    corpo = placa[int(hh * 0.30): int(hh * 0.92)]

    azul_topo = (mascara_azul(topo) > 0).mean()
    azul_corpo = (mascara_azul(corpo) > 0).mean()

    cinza = cv2.cvtColor(corpo, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(cinza, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    escuro = (bw == 0).mean()
    contraste = cinza.std() / 64.0
    claro = np.percentile(cinza, 75) / 255.0

    q = ordenar_pontos(quad)
    prop = np.linalg.norm(q[1] - q[0]) / max(np.linalg.norm(q[3] - q[0]), 1)
    pen_prop = abs(np.log(prop / PROPORCAO))

    bin_inv = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, 41, 10)
    bin_inv = remover_linhas(bin_inv, placa.shape[1] // 6)
    bh = corpo.shape[0]
    comps = componentes_caractere(bin_inv, int(0.35 * bh), int(1.0 * bh))
    n_chars = len(melhor_linha(comps, placa.shape[1]))

    nota_escuro = 1.0 - min(abs(escuro - 0.30) / 0.30, 1.0)
    nota_chars = 1.0 - min(abs(n_chars - 7), 7) / 7.0

    return (2.0 * azul_topo - 2.0 * azul_corpo + nota_escuro + 2.5 * nota_chars
            + 0.5 * min(contraste, 1.0) + 0.5 * claro - pen_prop)


def sobreposicao(a, b):
    h = int(max(a[:, 1].max(), b[:, 1].max())) + 2
    w = int(max(a[:, 0].max(), b[:, 0].max())) + 2
    ma = np.zeros((h, w), np.uint8)
    mb = np.zeros((h, w), np.uint8)
    cv2.fillPoly(ma, [a.astype(np.int32)], 1)
    cv2.fillPoly(mb, [b.astype(np.int32)], 1)
    menor = min(ma.sum(), mb.sum())
    if menor == 0:
        return 0.0
    return np.logical_and(ma, mb).sum() / menor


def detectar_placas(img, nota_min=3.0):
    candidatos = [(q, "cor") for q in candidatos_cor(img)]
    candidatos += [(q, "bordas") for q in candidatos_bordas(img)]

    lista = []
    for quad, origem in candidatos:
        placa = recortar(img, quad)
        q = ordenar_pontos(quad)
        lista.append({"placa": placa, "quad": q, "nota": pontuacao(placa, q),
                      "origem": origem, "area": cv2.contourArea(q)})
    lista.sort(key=lambda d: d["nota"], reverse=True)

    # nms simples
    escolhidos = []
    for d in lista:
        if all(sobreposicao(d["quad"], e["quad"]) < 0.3 for e in escolhidos):
            escolhidos.append(d)
    placas = [d for d in escolhidos if d["nota"] >= nota_min]
    if not placas and escolhidos:
        placas = escolhidos[:1]
    placas.sort(key=lambda d: d["area"], reverse=True)
    return placas


def desenhar(img, quad, texto=""):
    saida = img.copy()
    cv2.polylines(saida, [quad.astype(np.int32)], True, (0, 255, 0), 3)
    if texto:
        x, y = quad[0].astype(int)
        cv2.putText(saida, texto, (x, max(25, y - 10)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, (0, 255, 0), 2)
    return saida
