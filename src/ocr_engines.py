import numpy as np

CARACTERES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


class Tesseract:
    nome = "tesseract"

    def __init__(self):
        import pytesseract
        self.pt = pytesseract
        # psm 7 = uma linha so de texto
        self.config = f"--oem 1 --psm 7 -c tessedit_char_whitelist={CARACTERES}"

    def ler(self, img):
        dados = self.pt.image_to_data(img, lang="eng", config=self.config,
                                      output_type=self.pt.Output.DICT)
        textos, confs = [], []
        for t, c in zip(dados["text"], dados["conf"]):
            if t.strip():
                textos.append(t.strip())
                confs.append(max(float(c), 0) / 100)
        conf = float(np.mean(confs)) if confs else 0.0
        return "".join(textos), conf


class EasyOCR:
    nome = "easyocr"

    def __init__(self):
        import easyocr
        self.reader = easyocr.Reader(["en"], gpu=False, verbose=False)

    def ler(self, img):
        res = self.reader.readtext(img, allowlist=CARACTERES, detail=1, paragraph=False)
        res.sort(key=lambda r: min(p[0] for p in r[0]))
        texto = "".join(r[1] for r in res)
        conf = float(np.mean([r[2] for r in res])) if res else 0.0
        return texto, conf
