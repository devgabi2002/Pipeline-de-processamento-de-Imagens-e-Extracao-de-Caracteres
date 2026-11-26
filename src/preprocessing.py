import cv2
import numpy as np

from segmentation import componentes_caractere, melhor_linha, remover_linhas

ALTURA = 120
BORDA = 20


def achar_caracteres(placa):
    H, W = placa.shape[:2]
    cinza = cv2.cvtColor(placa, cv2.COLOR_BGR2GRAY)
    bin_inv = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, 41, 10)
    bin_inv = remover_linhas(bin_inv, W // 6)
    linha = melhor_linha(componentes_caractere(bin_inv, int(0.30 * H), int(0.85 * H)), W)
    if len(linha) < 4:
        return None
    x0 = min(c[0] for c in linha)
    x1 = max(c[0] + c[2] for c in linha)
    y0 = min(c[1] for c in linha)
    y1 = max(c[1] + c[3] for c in linha)
    return x0, y0, x1, y1


def recortar_caracteres(placa):
    # tira a faixa azul, o "BR" e a bandeira, deixa so os caracteres
    H, W = placa.shape[:2]
    caixa = achar_caracteres(placa)
    if caixa is None:
        x0, y0, x1, y1 = int(0.06 * W), int(0.28 * H), int(0.97 * W), int(0.95 * H)
    else:
        x0, y0, x1, y1 = caixa
        mx, my = int(0.02 * W), int(0.06 * (y1 - y0))
        x0, y0 = max(0, x0 - mx), max(0, y0 - my)
        # vai ate o fim da placa pra nao cortar o ultimo caractere
        x1, y1 = max(min(W, x1 + mx), int(0.975 * W)), min(H, y1 + my)
    roi = placa[y0:y1, x0:x1]
    escala = ALTURA / roi.shape[0]
    return cv2.resize(roi, None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)


def colocar_borda(img):
    cor = (255, 255, 255) if img.ndim == 3 else 255
    return cv2.copyMakeBorder(img, BORDA, BORDA, BORDA, BORDA, cv2.BORDER_CONSTANT, value=cor)


def cinza(roi):
    return cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)


def clahe(roi):
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 8)).apply(cinza(roi))


def normalizar(roi):
    # estima o fundo com um fechamento grande e divide, assim some a sombra
    g = cinza(roi)
    fundo = cv2.morphologyEx(g, cv2.MORPH_CLOSE,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    norm = cv2.divide(g, fundo, scale=255)
    return cv2.normalize(norm, None, 0, 255, cv2.NORM_MINMAX)


def otsu(roi):
    g = cv2.GaussianBlur(normalizar(roi), (5, 5), 0)
    _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return bw


def adaptativo(roi):
    g = cv2.medianBlur(normalizar(roi), 5)
    return cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 51, 12)


def morfologico(roi):
    inv = 255 - otsu(roi)
    inv = remover_linhas(inv, inv.shape[1] // 4)
    # deixa so os componentes com tamanho de caractere
    n, rotulos, stats, _ = cv2.connectedComponentsWithStats(inv, 8)
    H = inv.shape[0]
    limpa = np.zeros_like(inv)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if 0.45 * H <= h <= 0.98 * H and w <= 1.6 * h and area > 0.1 * w * h:
            limpa[rotulos == i] = 255
    limpa = cv2.morphologyEx(limpa, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    return 255 - limpa


def original(roi):
    return roi


TECNICAS = {
    "original": original,
    "cinza": cinza,
    "clahe": clahe,
    "normalizado": normalizar,
    "otsu": otsu,
    "adaptativo": adaptativo,
    "morfologico": morfologico,
}


def preprocessar(placa):
    roi = recortar_caracteres(placa)
    return {nome: colocar_borda(f(roi)) for nome, f in TECNICAS.items()}
