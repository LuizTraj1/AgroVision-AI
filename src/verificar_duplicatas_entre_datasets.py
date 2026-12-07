import csv
from pathlib import Path
from collections import defaultdict

arquivo = Path("results/duplicatas.csv")

grupos = defaultdict(list)

with arquivo.open("r", encoding="utf-8") as f:
    leitor = csv.DictReader(f)

    for linha in leitor:
        grupos[linha["hash"]].append(linha)

print("\nDUPLICATAS ENTRE PLANTVILLAGE E PLANTDOC")
print("=" * 65)

resultados = []

for hash_imagem, arquivos in grupos.items():

    village = [
        item for item in arquivos
        if item["conjunto"] == "PlantVillage"
    ]

    plantdoc = [
        item for item in arquivos
        if item["conjunto"].startswith("PlantDoc")
    ]

    if village and plantdoc:

        print("\nDUPLICATA ENCONTRADA")

        for item in village:
            print("[PlantVillage]", item["caminho"])

        for item in plantdoc:
            print(f"[{item['conjunto']}]", item["caminho"])

            resultados.append({
                "hash": hash_imagem,
                "conjunto": item["conjunto"],
                "caminho": item["caminho"],
                "plantvillage": village[0]["caminho"],
            })

saida = Path("results/duplicatas_entre_datasets.csv")

with saida.open("w", newline="", encoding="utf-8") as f:
    campos = ["hash", "conjunto", "caminho", "plantvillage"]
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 65)
print("Total de ocorrências entre datasets:", len(resultados))
print("Relatório salvo em:", saida)