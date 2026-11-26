import sys
sys.path.append("src")

from ocr_engines import EasyOCR
from pipeline import rodar

registros, metricas = rodar(EasyOCR())
final = metricas["final"]["corrigido"]
print(f"\nEasyOCR: {final['certas']}/{metricas['n']} placas certas, "
      f"{final['acc_char']:.1%} dos caracteres")
