import csv
from pathlib import Path
from collections import defaultdict

import cv2


PASTA_TREINO = Path("datasets/plantdoc/train")
PASTA_TESTE = Path("datasets/plantdoc/test")
ARQUIVO_SAIDA = Path("results/duplicatas_perceptuais_plantdoc.csv")

# Distância máxima inicial para considerar dois hashes semelhantes.
# Quanto menor, mais rigorosa é a comparação.
LIMITE_DISTANCIA = 8

EXTENSOES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def calcular_phash(caminho):
    imagem = cv2.imread(str(caminho))

    if imagem is None:
        return None

    imagem_cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)
    hash_imagem = cv2.img_hash.pHash(imagem_cinza)

    return hash_imagem


def carregar_imagens(pasta, conjunto):
    imagens = []

    for caminho in sorted(pasta.rglob("*")):
        if caminho.suffix.lower() not in EXTENSOES:
            continue

        hash_imagem = calcular_phash(caminho)

        if hash_imagem is None:
            print(f"Não foi possível ler: {caminho}")
            continue

        imagens.append({
            "caminho": caminho,
            "classe": caminho.parent.name,
            "conjunto": conjunto,
            "hash": hash_imagem,
        })

    return imagens


print("\nAUDITORIA PERCEPTUAL DO PLANTDOC")
print("=" * 70)

treino = carregar_imagens(PASTA_TREINO, "train")
teste = carregar_imagens(PASTA_TESTE, "test")

print(f"Imagens de treino analisadas: {len(treino)}")
print(f"Imagens de teste analisadas: {len(teste)}")

resultados = []

for i, imagem_teste in enumerate(teste, start=1):

    if i % 25 == 0:
        print(f"Comparando imagem {i}/{len(teste)}")

    for imagem_treino in treino:

        distancia = cv2.norm(
            imagem_teste["hash"],
            imagem_treino["hash"],
            cv2.NORM_HAMMING
        )

        if distancia <= LIMITE_DISTANCIA:

            resultados.append({
                "imagem_teste": str(imagem_teste["caminho"]),
                "classe_teste": imagem_teste["classe"],
                "imagem_treino": str(imagem_treino["caminho"]),
                "classe_treino": imagem_treino["classe"],
                "distancia_phash": int(distancia),
                "conflito_rotulo": (
                    imagem_teste["classe"] != imagem_treino["classe"]
                ),
            })

campos = [
    "imagem_teste",
    "classe_teste",
    "imagem_treino",
    "classe_treino",
    "distancia_phash",
    "conflito_rotulo",
]

ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)

with ARQUIVO_SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 70)
print(f"Pares semelhantes encontrados: {len(resultados)}")
print(
    "Pares com rótulos diferentes:",
    sum(r["conflito_rotulo"] for r in resultados)
)
print(f"Relatório salvo em: {ARQUIVO_SAIDA}")
