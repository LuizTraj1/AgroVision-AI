from pathlib import Path
from collections import defaultdict
import hashlib
import csv

pastas = {
    "PlantVillage": Path("datasets/plantvillage/raw/color"),
    "PlantDoc_train": Path("datasets/plantdoc/train"),
    "PlantDoc_test": Path("datasets/plantdoc/test"),
}

extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

hashes = defaultdict(list)

print("VERIFICANDO DUPLICATAS EXATAS")
print("=" * 60)

for conjunto, pasta in pastas.items():

    print(f"\nAnalisando: {conjunto}")

    arquivos = [
        arquivo
        for arquivo in pasta.rglob("*")
        if arquivo.is_file()
        and arquivo.suffix.lower() in extensoes
    ]

    print(f"Imagens encontradas: {len(arquivos)}")

    for i, arquivo in enumerate(arquivos, start=1):

        sha256 = hashlib.sha256()

        with arquivo.open("rb") as imagem:
            for bloco in iter(lambda: imagem.read(1024 * 1024), b""):
                sha256.update(bloco)

        hashes[sha256.hexdigest()].append(
            (conjunto, str(arquivo))
        )

        if i % 5000 == 0:
            print(f"  Processadas: {i}/{len(arquivos)}")

duplicatas = {
    hash_imagem: arquivos
    for hash_imagem, arquivos in hashes.items()
    if len(arquivos) > 1
}

print("\n" + "=" * 60)
print("RESULTADO")
print("=" * 60)

print(f"Grupos de imagens duplicadas: {len(duplicatas)}")

linhas = []

for hash_imagem, arquivos in duplicatas.items():

    conjuntos = sorted(set(conjunto for conjunto, _ in arquivos))

    print("\nDuplicata encontrada:")

    for conjunto, caminho in arquivos:
        print(f"  [{conjunto}] {caminho}")

        linhas.append({
            "hash": hash_imagem,
            "conjunto": conjunto,
            "caminho": caminho,
        })

    if "PlantDoc_train" in conjuntos and "PlantDoc_test" in conjuntos:
        print("  ATENÇÃO: duplicata entre treino e teste do PlantDoc!")

saida = Path("results/duplicatas.csv")

with saida.open("w", newline="", encoding="utf-8") as arquivo:
    campos = ["hash", "conjunto", "caminho"]
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(linhas)

print("\nRelatório salvo em:", saida)