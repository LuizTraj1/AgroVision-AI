from pathlib import Path
import csv

mapeamento = {
    "Apple Scab Leaf": "Apple___Apple_scab",
    "Apple rust leaf": "Apple___Cedar_apple_rust",
    "Corn Gray leaf spot": "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn rust leaf": "Corn_(maize)___Common_rust_",
    "Potato leaf early blight": "Potato___Early_blight",
    "Potato leaf late blight": "Potato___Late_blight",
    "Squash Powdery mildew leaf": "Squash___Powdery_mildew",
    "Tomato Early blight leaf": "Tomato___Early_blight",
    "Tomato Septoria leaf spot": "Tomato___Septoria_leaf_spot",
    "Tomato leaf bacterial spot": "Tomato___Bacterial_spot",
    "Tomato leaf late blight": "Tomato___Late_blight",
    "Tomato leaf mosaic virus": "Tomato___Tomato_mosaic_virus",
    "Tomato leaf yellow virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato mold leaf": "Tomato___Leaf_Mold",
    "grape leaf black rot": "Grape___Black_rot",
}

plantdoc = Path("datasets/plantdoc")
plantvillage = Path("datasets/plantvillage/raw/color")

extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

def contar_imagens(pasta):
    if not pasta.exists():
        return 0

    return sum(
        1 for arquivo in pasta.iterdir()
        if arquivo.is_file() and arquivo.suffix.lower() in extensoes
    )

resultados = []

print("\nVERIFICAÇÃO DAS CLASSES")
print("=" * 90)

for classe_doc, classe_village in mapeamento.items():

    pasta_doc_train = plantdoc / "train" / classe_doc
    pasta_doc_test = plantdoc / "test" / classe_doc
    pasta_village = plantvillage / classe_village

    doc_train = contar_imagens(pasta_doc_train)
    doc_test = contar_imagens(pasta_doc_test)
    village = contar_imagens(pasta_village)

    status = (
        "OK" if doc_train and doc_test and village
        else "VERIFICAR"
    )

    print(f"\n{classe_doc}")
    print(f"  PlantDoc - treino: {doc_train}")
    print(f"  PlantDoc - teste:  {doc_test}")
    print(f"  PlantVillage:      {village}")
    print(f"  Status: {status}")

    resultados.append({
        "classe_plantdoc": classe_doc,
        "classe_plantvillage": classe_village,
        "plantdoc_treino": doc_train,
        "plantdoc_teste": doc_test,
        "plantvillage": village,
        "status": status
    })

arquivo_saida = Path("results/mapeamento_classes.csv")

with arquivo_saida.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(
        arquivo,
        fieldnames=resultados[0].keys()
    )
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 90)
print(f"Arquivo salvo em: {arquivo_saida}")