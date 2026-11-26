import json

import cv2
import matplotlib.pyplot as plt
import numpy as np

with open("results/tesseract/resultados.json", encoding="utf-8") as f:
    tess = json.load(f)
with open("results/easyocr/resultados.json", encoding="utf-8") as f:
    easy = json.load(f)

tecnicas = list(tess["metricas"]["tecnicas"]) + ["final"]


def valor(dados, t, chave):
    m = dados["metricas"]["final"] if t == "final" else dados["metricas"]["tecnicas"][t]
    return 100 * m["corrigido"][chave]


# grafico
fig, eixos = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
x = np.arange(len(tecnicas))
for ax, chave, titulo in zip(eixos, ["acc_placa", "acc_char"],
                             ["Placas 100% corretas", "Acerto por caractere"]):
    ax.bar(x - 0.2, [valor(tess, t, chave) for t in tecnicas], 0.38, label="Tesseract", color="#257de0", zorder=3)
    ax.bar(x + 0.2, [valor(easy, t, chave) for t in tecnicas], 0.38, label="EasyOCR", color="#f47230", zorder=3)
    ax.set_title(titulo, loc="left")
    ax.set_xticks(x)
    ax.set_xticklabels(tecnicas, fontsize=9)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", color="#e5e5e5", zorder=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
eixos[0].legend(frameon=False, loc="upper left", ncol=2)
fig.suptitle("Tesseract x EasyOCR por pre-processamento (depois da correcao de formato)", x=0.01, ha="left")
fig.tight_layout()
fig.savefig("results/comparacao_tecnicas.png", dpi=130)

# mosaico com as deteccoes
imgs = []
for i in range(1, 21):
    im = cv2.resize(cv2.imread(f"results/segmentacao/{i}_deteccao.jpg"), (400, 260))
    cv2.putText(im, str(i), (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    imgs.append(im)
mosaico = np.vstack([np.hstack(imgs[i:i + 5]) for i in range(0, 20, 5)])
cv2.imwrite("results/segmentacao_mosaico.jpg", mosaico, [cv2.IMWRITE_JPEG_QUALITY, 80])

# tabelas
md = ["# Comparacao Tesseract x EasyOCR", "",
      "| Tecnica | Tesseract placa (bruto -> corrigido) | EasyOCR placa (bruto -> corrigido) | Tesseract char | EasyOCR char |",
      "|---|---|---|---|---|"]
for t in tecnicas:
    mt = tess["metricas"]["final"] if t == "final" else tess["metricas"]["tecnicas"][t]
    me = easy["metricas"]["final"] if t == "final" else easy["metricas"]["tecnicas"][t]
    md.append(f"| {t} | {mt['bruto']['acc_placa']:.0%} -> {mt['corrigido']['acc_placa']:.0%} "
              f"| {me['bruto']['acc_placa']:.0%} -> {me['corrigido']['acc_placa']:.0%} "
              f"| {mt['corrigido']['acc_char']:.1%} | {me['corrigido']['acc_char']:.1%} |")
md += ["", f"Tempo medio por leitura: Tesseract {tess['metricas']['tempo_medio_ms']} ms, "
           f"EasyOCR {easy['metricas']['tempo_medio_ms']} ms", "",
       "| Imagem | Gabarito | Tesseract | EasyOCR |", "|---|---|---|---|"]
txt = ["# imagem | placa | gabarito | tesseract | easyocr", ""]
for rt, re_ in zip(tess["registros"], easy["registros"]):
    g = rt["gabarito"] or "-"
    a, b = rt["final"]["corrigido"], re_["final"]["corrigido"]
    if rt["gabarito"]:
        a += " (ok)" if a == g else " (erro)"
        b += " (ok)" if b == g else " (erro)"
    nome = rt["imagem"] if rt["placa"] == 1 else f"{rt['imagem']} (placa {rt['placa']})"
    md.append(f"| {nome} | {g} | {a} | {b} |")
    txt.append(f"{rt['imagem']} | {rt['placa']} | {g} | {rt['final']['corrigido']} | {re_['final']['corrigido']}")

with open("results/comparacao.md", "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
with open("results/comparacao.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(txt) + "\n")
print("\n".join(md))
