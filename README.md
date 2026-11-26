# Reconhecimento de placas - Tesseract x EasyOCR

Trabalho de Processamento de Imagens. A ideia é detectar e recortar as placas das imagens do dataset e depois ler os caracteres com dois OCRs diferentes (Tesseract e EasyOCR), usando o mesmo pipeline para comparar os dois.

![deteccoes](results/segmentacao_mosaico.jpg)

## Como rodar

Precisa ter o Tesseract instalado (no Linux `sudo apt install tesseract-ocr`, no Windows pelo instalador da UB-Mannheim).

```
pip install -r requirements.txt
python pipeline_tesseract.py
python pipeline_easyocr.py
python compare.py
```

Na primeira vez o EasyOCR baixa os modelos dele.

## Organização

- `dataset/` - as 20 imagens
- `ground_truth.txt` - as placas certas (li manualmente) para calcular a acurácia
- `pipeline_tesseract.py` e `pipeline_easyocr.py` - pipeline completo de cada OCR
- `compare.py` - gera a comparação e o gráfico
- `src/segmentation.py` - detecção e recorte da placa
- `src/preprocessing.py` - técnicas de pré-processamento
- `src/ocr_engines.py` - chamada do Tesseract e do EasyOCR
- `src/postprocessing.py` - correção pelo formato da placa e métricas
- `src/pipeline.py` - junta tudo e salva os resultados
- `results/tesseract/resultados.txt` e `results/easyocr/resultados.txt` - **textos extraídos por cada pipeline**
- `results/*/por_tecnica/` - resultado de cada pré-processamento separado
- `results/segmentacao/` e `results/preprocessamento/` - imagens intermediárias

## Etapas

### 1. Detecção da placa

Todas as placas do dataset são do modelo Mercosul, então usei duas formas de achar candidatos:

- **Cor:** converti para HSV e fiz uma máscara do azul da faixa de cima da placa. Depois um fechamento morfológico para juntar a faixa (o "BRASIL" e a bandeira separam ela em pedaços). Com o `minAreaRect` dá para pegar o ângulo da placa. Para saber a altura, procuro a linha de caracteres logo abaixo da faixa.
- **Bordas:** filtro bilateral, Canny, dilatação e `findContours`, ficando com os contornos que têm formato de retângulo de placa.

Cada candidato é recortado com `warpPerspective` (isso já endireita placas tortas) e ganha uma nota: azul em cima, fundo claro e 7 componentes do tamanho de caractere. Fica o de maior nota. Algumas imagens têm mais de uma placa (a 2 e a 19 têm outra placa no fundo), então deixei detectar mais de uma e a principal é a maior.

Um problema que tive foi que a borda tracejada das placas encostava nos caracteres e virava um componente só. Resolvi tirando as linhas horizontais com uma abertura morfológica.

### 2. Pré-processamento

Primeiro recorto só a parte dos caracteres. Depois testei 7 técnicas:

![pre-processamento](docs/preprocessamento_exemplo.png)

- **original** - sem nada
- **cinza** - escala de cinza
- **clahe** - equalização de histograma adaptativa
- **normalizado** - divide a imagem pelo fundo (estimado com um fechamento grande) para tirar sombra
- **otsu** - normalizado + blur + Otsu
- **adaptativo** - normalizado + mediana + threshold adaptativo
- **morfologico** - Otsu + remove o que não tem tamanho de caractere + fechamento

### 3. OCR

- Tesseract com `--psm 7` (uma linha só) e whitelist só com A-Z e 0-9
- EasyOCR com allowlist A-Z e 0-9

### 4. Correção

A placa Mercosul segue o formato LLLNLNN (L = letra, N = número). Então depois do OCR eu troco os erros comuns pela posição, por exemplo um `0` onde deveria ser letra vira `O`, um `I` onde deveria ser número vira `1`, etc.

O resultado final de cada placa é o da técnica com maior confiança do OCR, entre as que deram um texto no formato certo.

## Resultados

![grafico](results/comparacao_tecnicas.png)

| | Tesseract | EasyOCR |
|---|---|---|
| Placas totalmente certas | 15/20 | 15/20 |
| Acerto por caractere | 94,3% | 96,4% |
| Melhor técnica | original (60%) | normalizado (80%) |
| Tempo por leitura | ~90 ms | ~375 ms |

Tabela completa, imagem por imagem, em [results/comparacao.md](results/comparacao.md).

## Conclusões

- A detecção funcionou nas 20 imagens, então os erros que sobraram são do OCR.
- No final os dois acertaram 15 placas, mas o EasyOCR errou menos caracteres.
- O Tesseract depende muito do pré-processamento: em cinza acertou 69% dos caracteres e com a imagem normalizada 91%. Na imagem 3 sem pré-processamento ele não leu nada.
- O EasyOCR foi mais estável, ficou acima de 90% em todas as técnicas. A que mais ajudou foi a normalização da iluminação.
- O CLAHE e o threshold adaptativo pioraram o Tesseract porque realçaram a marca d'água "MERCOSUL" do fundo da placa.
- A correção pelo formato da placa aumentou bastante o acerto dos dois (de 15 a 30 pontos percentuais).
- O EasyOCR é umas 4 vezes mais lento rodando em CPU.
- Erros mais comuns: o Tesseract confunde números (9 com 0, 4 com 6, 3 com 5) e o EasyOCR confundiu W com V e 7 com 2.

Limitações: placas do modelo antigo (cinza, sem a faixa azul) não são detectadas, como a pequena no canto da imagem 16. E como só tinha 20 imagens, ajustei os parâmetros olhando elas mesmas.
