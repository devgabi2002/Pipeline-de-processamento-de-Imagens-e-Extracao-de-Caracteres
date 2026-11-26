import re

# formato mercosul: letra letra letra numero letra numero numero
FORMATO = "LLLNLNN"

PARA_LETRA = {"0": "O", "1": "I", "2": "Z", "3": "B", "4": "A", "5": "S",
              "6": "G", "7": "T", "8": "B", "9": "B"}
PARA_NUMERO = {"O": "0", "Q": "0", "D": "0", "U": "0", "I": "1", "L": "1", "J": "1",
               "T": "7", "Z": "2", "S": "5", "B": "8", "G": "6", "A": "4", "E": "8"}


def limpar(texto):
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def encaixa(c, tipo):
    if tipo == "L":
        return c.isalpha()
    return c.isdigit()


def formato_valido(texto):
    return len(texto) == 7 and all(encaixa(c, t) for c, t in zip(texto, FORMATO))


def melhor_janela(texto):
    if len(texto) <= 7:
        return texto
    janelas = [texto[i:i + 7] for i in range(len(texto) - 6)]
    return max(janelas, key=lambda j: sum(encaixa(c, t) for c, t in zip(j, FORMATO)))


def corrigir(texto):
    t = melhor_janela(limpar(texto))
    if len(t) != 7:
        return t
    saida = ""
    for c, tipo in zip(t, FORMATO):
        if tipo == "L" and c.isdigit():
            c = PARA_LETRA.get(c, c)
        elif tipo == "N" and c.isalpha():
            c = PARA_NUMERO.get(c, c)
        saida += c
    return saida


def levenshtein(a, b):
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        anterior = atual
    return anterior[-1]


def acuracia_caracteres(pred, certo):
    return max(0.0, 1 - levenshtein(pred, certo) / len(certo))
