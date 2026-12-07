
import csv
from collections import defaultdict
from pathlib import Path

arquivo = Path("results/manifesto.csv")

registros = []

with arquivo.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

# Contagem por dataset e divisão
contagens = defaultdict(int)

# Hashes por divisão
hashes_por_split = defaultdict(set)

# Hashes por dataset
hashes_por_dataset = defaultdict(set)

for item in registros:

    dataset = item["dataset"]
    split = item["split"]
    hash_imagem = item["hash"]

    contagens[(dataset, split)] += 1
    hashes_por_split[(dataset, split)].add(hash_imagem)
    hashes_por_dataset[dataset].add(hash_imagem)

print("=" * 65)
print("AUDITORIA DO MANIFESTO")
print("=" * 65)

for (dataset, split), quantidade in sorted(contagens.items()):

    print(f"{dataset:12} | {split:15} | {quantidade:6} imagens")

# Verifica sobreposição de hashes entre splits do PlantVillage
splits = ["train", "val", "test"]

print("\nVERIFICAÇÃO DE DUPLICATAS ENTRE SPLITS")
print("-" * 65)

problemas = 0

for i in range(len(splits)):
    for j in range(i + 1, len(splits)):

        a = hashes_por_split[("PlantVillage", splits[i])]
        b = hashes_por_split[("PlantVillage", splits[j])]

        intersecao = a.intersection(b)

        print(
            f"{splits[i]} x {splits[j]}: "
            f"{len(intersecao)} hashes repetidos"
        )

        problemas += len(intersecao)

print("\n" + "=" * 65)

if problemas == 0:
    print("SUCESSO: nenhuma duplicata entre splits do PlantVillage.")
else:
    print("ATENÇÃO: foram encontradas duplicatas entre splits.")

print("Total de registros:", len(registros))
print("=" * 65)
