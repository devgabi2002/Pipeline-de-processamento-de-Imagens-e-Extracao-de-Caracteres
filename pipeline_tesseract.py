import sys
sys.path.append("src")

from ocr_engines import Tesseract
from pipeline import rodar

registros, metricas = rodar(Tesseract())
final = metricas["final"]["corrigido"]
print(f"\nTesseract: {final['certas']}/{metricas['n']} placas certas, "
      f"{final['acc_char']:.1%} dos caracteres")
