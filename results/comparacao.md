# Comparacao Tesseract x EasyOCR

| Tecnica | Tesseract placa (bruto -> corrigido) | EasyOCR placa (bruto -> corrigido) | Tesseract char | EasyOCR char |
|---|---|---|---|---|
| original | 35% -> 60% | 35% -> 55% | 79.3% | 90.0% |
| cinza | 30% -> 55% | 35% -> 55% | 69.3% | 90.0% |
| clahe | 10% -> 30% | 30% -> 60% | 74.3% | 90.7% |
| normalizado | 35% -> 55% | 50% -> 80% | 90.7% | 96.4% |
| otsu | 40% -> 55% | 30% -> 60% | 90.7% | 92.9% |
| adaptativo | 10% -> 35% | 30% -> 60% | 85.0% | 92.1% |
| morfologico | 35% -> 50% | 45% -> 75% | 89.3% | 95.7% |
| final | 45% -> 75% | 40% -> 75% | 94.3% | 96.4% |

Tempo medio por leitura: Tesseract 90.3 ms, EasyOCR 375.5 ms

| Imagem | Gabarito | Tesseract | EasyOCR |
|---|---|---|---|
| 1.JPG | IFA1T95 | IFA1T95 (ok) | IFA1T95 (ok) |
| 2.JPG | NEV1C08 | NEV1C65 (erro) | NEV1C08 (ok) |
| 2.JPG (placa 2) | - | TAD0P66 | TAD0P66 |
| 3.JPG | IYZ2Z18 | YZZ2Z18 (erro) | IYZ2Z18 (ok) |
| 4.JPG | QOW9N47 | QOW0N67 (erro) | QOW9N47 (ok) |
| 5.JPG | USQ0T32 | USQ6T32 (erro) | USQ0T32 (ok) |
| 6.JPG | TYL3X75 | TYL3X75 (ok) | TVL3X75 (erro) |
| 7.JPG | GXQ2J95 | GXQ2J95 (ok) | GXQ2J95 (ok) |
| 8.JPG | XHY6U29 | XHY6U29 (ok) | XHY6U29 (ok) |
| 9.JPG | AOA4J16 | AOA4J16 (ok) | AOA4J16 (ok) |
| 10.JPG | PDU7G22 | PDU7G22 (ok) | PDU7G22 (ok) |
| 11.JPG | MNL3U98 | MNL5U98 (erro) | MNL3U98 (ok) |
| 12.JPG | JET7G88 | JET7G88 (ok) | JET7G88 (ok) |
| 13.JPG | ABP8Q89 | ABP8Q89 (ok) | ABP8Q89 (ok) |
| 14.JPG | PHI8H00 | PHI8H00 (ok) | PHI8H00 (ok) |
| 15.JPG | THY7E19 | THY7E19 (ok) | THY2E19 (erro) |
| 16.JPG | UHK5O55 | UHK5O55 (ok) | UHK5O55 (ok) |
| 17.JPG | NZQ3M77 | NZQ3M77 (ok) | NZQ3M27 (erro) |
| 18.JPG | XDA5E50 | XDA5E50 (ok) | XDA5E50 (ok) |
| 19.JPG | ESI4I93 | ESI4I93 (ok) | ESI1I93 (erro) |
| 19.JPG (placa 2) | - | JPQ8C66 | JPQ8C66 |
| 20.JPG | TGG1D44 | TGG1D44 (ok) | TGG1D41 (erro) |
