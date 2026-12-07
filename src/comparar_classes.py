
from pathlib import Path

# Caminhos dos datasets
caminho_plantvillage = Path("datasets/plantvillage/raw/color")
caminho_plantdoc = Path("datasets/plantdoc")

# Identificar as classes de cada conjunto
classes_plantvillage = sorted(
    pasta.name for pasta in caminho_plantvillage.iterdir()
    if pasta.is_dir()
)

classes_plantdoc = sorted(
    pasta.name for pasta in (caminho_plantdoc / "train").iterdir()
    if pasta.is_dir()
)

# Exibir resultados
print("=" * 60)
print("CLASSES DO PLANTVILLAGE")
print("=" * 60)

for classe in classes_plantvillage:
    print(classe)

print("\n" + "=" * 60)
print("CLASSES DO PLANTDOC")
print("=" * 60)

for classe in classes_plantdoc:
    print(classe)

print("\n" + "=" * 60)
print("RESUMO")
print("=" * 60)

print(f"Classes no PlantVillage: {len(classes_plantvillage)}")
print(f"Classes no PlantDoc: {len(classes_plantdoc)}")
