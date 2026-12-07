import csv
from pathlib import Path
from collections import Counter
from statistics import median

from PIL import Image, ImageOps

ENTRADA = Path(
    "results/auditoria_visual_plantdoc_consolidada.csv"
)

SAIDA = Path(
    "results/caracterizacao_aquisicao_plantdoc_preliminar.csv"
)

with ENTRADA.open(encoding="utf-8", newline="") as f:
    registros = list(csv.DictReader(f))

assert len(registros) == 222
assert len({item["id"] for item in registros}) == 222
assert len({item["imagem"] for item in registros}) == 222

resultados = []

for item in registros:

    caminho = Path(item["imagem"])

    assert caminho.is_file(), (
        f"Imagem inexistente: {caminho}"
    )

    with Image.open(caminho) as imagem:

        formato = imagem.format

        imagem = ImageOps.exif_transpose(imagem)

        largura, altura = imagem.size

    if largura > altura:
        orientacao = "HORIZONTAL"

    elif altura > largura:
        orientacao = "VERTICAL"

    else:
        orientacao = "QUADRADA"

    resultados.append({
        **item,
        "formato_arquivo": formato,
        "largura_pixels": largura,
        "altura_pixels": altura,
        "total_pixels": largura * altura,
        "proporcao": round(largura / altura, 4),
        "orientacao": orientacao,
        "contexto_visual": "PENDENTE",
        "marca_dagua_comercial": "PENDENTE",
        "procedencia_confirmada": "NAO_VERIFICADA",
        "observacao_aquisicao": ""
    })

with SAIDA.open(
    "x",
    encoding="utf-8",
    newline=""
) as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=list(resultados[0].keys())
    )

    escritor.writeheader()
    escritor.writerows(resultados)

print("=" * 65)
print("CARACTERIZACAO PRELIMINAR DO PLANTDOC")
print("=" * 65)

print("Total de imagens:", len(resultados))

print("\nFORMATOS DE ARQUIVO:")

for categoria, quantidade in Counter(
    item["formato_arquivo"]
    for item in resultados
).most_common():
    print(f"{categoria}: {quantidade}")

print("\nORIENTACAO DAS IMAGENS:")

for categoria, quantidade in Counter(
    item["orientacao"]
    for item in resultados
).most_common():
    print(f"{categoria}: {quantidade}")

larguras = [
    item["largura_pixels"]
    for item in resultados
]

alturas = [
    item["altura_pixels"]
    for item in resultados
]

print("\nDIMENSOES:")

print("Menor largura:", min(larguras))
print("Maior largura:", max(larguras))
print("Largura mediana:", median(larguras))

print("Menor altura:", min(alturas))
print("Maior altura:", max(alturas))
print("Altura mediana:", median(alturas))

print("\nIMAGENS COM ALGUMA DIMENSAO INFERIOR A 224:")

pequenas = [
    item for item in resultados
    if min(
        item["largura_pixels"],
        item["altura_pixels"]
    ) < 224
]

print("Total:", len(pequenas))

for item in pequenas:
    print(
        item["id"],
        f'{item["largura_pixels"]}x{item["altura_pixels"]}'
    )

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nNenhuma imagem foi modificada.")
