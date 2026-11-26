import json
import time
from pathlib import Path

import cv2

from postprocessing import acuracia_caracteres, corrigir, formato_valido, limpar
from preprocessing import TECNICAS, preprocessar
from segmentation import desenhar, detectar_placas

PASTA = Path(__file__).resolve().parents[1]
DATASET = PASTA / "dataset"
RESULTADOS = PASTA / "results"


def carregar_gabarito():
    gabarito = {}
    with open(PASTA / "ground_truth.txt", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha and not linha.startswith("#"):
                img, placa = linha.split(";")
                gabarito[img] = placa
    return gabarito


def escolher_final(resultados):
    # pega a tecnica com maior confianca entre as que deram formato valido
    validos = {t: r for t, r in resultados.items() if formato_valido(r["corrigido"])}
    if not validos:
        validos = resultados
    melhor = max(validos, key=lambda t: validos[t]["confianca"])
    return melhor, validos[melhor]


def rodar(ocr, salvar_imagens=True):
    pasta_saida = RESULTADOS / ocr.nome
    (pasta_saida / "por_tecnica").mkdir(parents=True, exist_ok=True)
    pasta_seg = RESULTADOS / "segmentacao"
    pasta_pre = RESULTADOS / "preprocessamento"
    pasta_seg.mkdir(parents=True, exist_ok=True)

    gabarito = carregar_gabarito()
    registros = []
    tempo_ocr = 0.0

    imagens = sorted(DATASET.glob("*.JPG"), key=lambda p: int(p.stem))
    for caminho in imagens:
        img = cv2.imread(str(caminho))
        placas = detectar_placas(img)

        vis = img
        for i, det in enumerate(placas):
            vis = desenhar(vis, det["quad"], "principal" if i == 0 else f"placa {i + 1}")
            if salvar_imagens:
                cv2.imwrite(str(pasta_seg / f"{caminho.stem}_placa{i + 1}.png"), det["placa"])
        if salvar_imagens:
            cv2.imwrite(str(pasta_seg / f"{caminho.stem}_deteccao.jpg"), vis)

        for i, det in enumerate(placas):
            por_tecnica = {}
            for tecnica, img_pre in preprocessar(det["placa"]).items():
                if salvar_imagens and i == 0:
                    (pasta_pre / caminho.stem).mkdir(parents=True, exist_ok=True)
                    cv2.imwrite(str(pasta_pre / caminho.stem / f"{tecnica}.png"), img_pre)
                t0 = time.perf_counter()
                texto, conf = ocr.ler(img_pre)
                tempo_ocr += time.perf_counter() - t0
                por_tecnica[tecnica] = {"bruto": texto, "limpo": limpar(texto),
                                        "corrigido": corrigir(texto), "confianca": round(conf, 3)}
            tec_final, final = escolher_final(por_tecnica)
            registros.append({
                "imagem": caminho.name,
                "placa": i + 1,
                "gabarito": gabarito.get(caminho.name) if i == 0 else None,
                "tecnicas": por_tecnica,
                "tecnica_final": tec_final,
                "final": final,
            })
        lidas = [r["final"]["corrigido"] for r in registros if r["imagem"] == caminho.name]
        print(f"[{ocr.nome}] {caminho.name}: {' | '.join(lidas)}")

    metricas = calcular_metricas(registros)
    n = sum(len(r["tecnicas"]) for r in registros)
    metricas["tempo_total_s"] = round(tempo_ocr, 2)
    metricas["tempo_medio_ms"] = round(1000 * tempo_ocr / n, 1)
    salvar(ocr.nome, pasta_saida, registros, metricas)
    return registros, metricas


def avaliar(registros, pegar_texto):
    principais = [r for r in registros if r["gabarito"]]
    certas = sum(pegar_texto(r) == r["gabarito"] for r in principais)
    chars = sum(acuracia_caracteres(pegar_texto(r), r["gabarito"]) for r in principais)
    n = len(principais)
    return {"certas": certas, "acc_placa": round(certas / n, 3), "acc_char": round(chars / n, 3)}


def calcular_metricas(registros):
    m = {"n": sum(1 for r in registros if r["gabarito"]), "tecnicas": {}}
    for t in TECNICAS:
        m["tecnicas"][t] = {
            "bruto": avaliar(registros, lambda r: r["tecnicas"][t]["limpo"]),
            "corrigido": avaliar(registros, lambda r: r["tecnicas"][t]["corrigido"]),
        }
    m["final"] = {
        "bruto": avaliar(registros, lambda r: r["final"]["limpo"]),
        "corrigido": avaliar(registros, lambda r: r["final"]["corrigido"]),
    }
    return m


def salvar(nome, pasta, registros, metricas):
    with open(pasta / "resultados.txt", "w", encoding="utf-8") as f:
        f.write(f"# resultados {nome}\n")
        f.write("# imagem | placa | texto | texto_bruto | confianca | tecnica\n\n")
        for r in registros:
            tag = "principal" if r["placa"] == 1 else f"placa_{r['placa']}"
            fi = r["final"]
            f.write(f"{r['imagem']} | {tag} | {fi['corrigido']} | {fi['bruto']} | "
                    f"{fi['confianca']:.2f} | {r['tecnica_final']}\n")

    for t in TECNICAS:
        with open(pasta / "por_tecnica" / f"{t}.txt", "w", encoding="utf-8") as f:
            f.write(f"# {nome} - {t}\n# imagem | placa | bruto | corrigido | confianca\n\n")
            for r in registros:
                x = r["tecnicas"][t]
                f.write(f"{r['imagem']} | {r['placa']} | {x['bruto']} | {x['corrigido']} | "
                        f"{x['confianca']:.2f}\n")

    with open(pasta / "metricas.txt", "w", encoding="utf-8") as f:
        f.write(f"# metricas {nome} ({metricas['n']} imagens, placa principal)\n\n")
        f.write(f"{'tecnica':<14}{'placa bruto':>13}{'placa corr':>12}{'char bruto':>12}{'char corr':>11}\n")
        linhas = list(metricas["tecnicas"].items()) + [("final", metricas["final"])]
        for t, m in linhas:
            f.write(f"{t:<14}{m['bruto']['acc_placa']:>13.0%}{m['corrigido']['acc_placa']:>12.0%}"
                    f"{m['bruto']['acc_char']:>12.1%}{m['corrigido']['acc_char']:>11.1%}\n")
        f.write(f"\ntempo de ocr: {metricas['tempo_total_s']} s "
                f"({metricas['tempo_medio_ms']} ms por imagem)\n")

    with open(pasta / "resultados.json", "w", encoding="utf-8") as f:
        json.dump({"registros": registros, "metricas": metricas}, f, ensure_ascii=False, indent=1)
