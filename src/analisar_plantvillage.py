
from pathlib import Path
import csv

# Localização do dataset
dataset_path = Path("datasets/plantvillage/raw/color")

# Extensões de imagens aceitas
extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

# Verificar se o diretório existe
if not dataset_path.exists():
    raise FileNotFoundError(f"Dataset não encontrado: {dataset_path}")

# Contar imagens de cada classe
resultados = []

for classe in sorted(dataset_path.iterdir()):
    if classe.is_dir():
        imagens = [
            arquivo for arquivo in classe.iterdir()
            if arquivo.is_file() and arquivo.suffix.lower() in extensoes
        ]

        resultados.append((classe.name, len(imagens)))

# Exibir resultados
print("\nANÁLISE DO DATASET PLANTVILLAGE")
print("-" * 65)
print(f"{'CLASSE':<48} {'IMAGENS':>10}")
print("-" * 65)

for nome, quantidade in resultados:
    print(f"{nome:<48} {quantidade:>10}")

# Estatísticas gerais
total = sum(qtd for _, qtd in resultados)
quantidades = [qtd for _, qtd in resultados]

print("-" * 65)
print(f"Total de classes: {len(resultados)}")
print(f"Total de imagens: {total}")

if quantidades:
    print(f"Menor classe: {min(quantidades)} imagens")
    print(f"Maior classe: {max(quantidades)} imagens")
    print(f"Média por classe: {total / len(quantidades):.2f}")

# Salvar os resultados em CSV
saida = Path("results/plantvillage_classes.csv")

with saida.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.writer(arquivo)
    escritor.writerow(["Classe", "Quantidade de imagens"])
    escritor.writerows(resultados)

print(f"\nRelatório salvo em: {saida}")
