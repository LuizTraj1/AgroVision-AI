import csv
from pathlib import Path
from collections import Counter

ORIGEM = Path(
    "results/manifesto_teste_externo_limpo.csv"
)

DESTINO = Path(
    "results/manifesto_plantdoc_14_plantas.csv"
)

# Ordem original das classes utilizadas no E5.

CLASSES = [
    "Apple",
    "Blueberry",
    "Cherry_(including_sour)",
    "Corn_(maize)",
    "Grape",
    "Orange",
    "Peach",
    "Pepper,_bell",
    "Potato",
    "Raspberry",
    "Soybean",
    "Squash",
    "Strawberry",
    "Tomato",
]

# Correspondencia explicita dos rotulos vegetais.

MAPEAMENTO = {
    "Apple Scab Leaf": "Apple",
    "Apple leaf": "Apple",
    "Apple rust leaf": "Apple",

    "Bell_pepper leaf": "Pepper,_bell",
    "Bell_pepper leaf spot": "Pepper,_bell",

    "Blueberry leaf": "Blueberry",

    "Cherry leaf": "Cherry_(including_sour)",

    "Corn Gray leaf spot": "Corn_(maize)",
    "Corn leaf blight": "Corn_(maize)",
    "Corn rust leaf": "Corn_(maize)",

    "Peach leaf": "Peach",

    "Potato leaf early blight": "Potato",
    "Potato leaf late blight": "Potato",

    "Raspberry leaf": "Raspberry",

    "Soyabean leaf": "Soybean",

    "Squash Powdery mildew leaf": "Squash",

    "Strawberry leaf": "Strawberry",

    "Tomato Early blight leaf": "Tomato",
    "Tomato Septoria leaf spot": "Tomato",
    "Tomato leaf": "Tomato",
    "Tomato leaf bacterial spot": "Tomato",
    "Tomato leaf late blight": "Tomato",
    "Tomato leaf mosaic virus": "Tomato",
    "Tomato leaf yellow virus": "Tomato",
    "Tomato mold leaf": "Tomato",

    "grape leaf": "Grape",
    "grape leaf black rot": "Grape",
}

with ORIGEM.open(encoding="utf-8") as arquivo:

    registros = list(csv.DictReader(arquivo))

assert len(registros) == 222

assert len({
    item["imagem"] for item in registros
}) == 222

classes_origem = {
    item["classe"] for item in registros
}

assert classes_origem == set(MAPEAMENTO)

resultado = []

for item in registros:

    caminho = Path(item["imagem"])

    assert caminho.is_file(), caminho

    grupo = MAPEAMENTO[item["classe"]]

    resultado.append({
        "caminho": str(caminho),
        "classe_plantdoc_original": item["classe"],
        "dataset": "PlantDoc",
        "split": "external_test",
        "classe_planta": grupo,
        "indice_planta": CLASSES.index(grupo),
    })

contagem = Counter(
    item["classe_planta"]
    for item in resultado
)

assert len(contagem) == 13

assert set(CLASSES) - set(contagem) == {"Orange"}

with DESTINO.open(
    "x",
    encoding="utf-8",
    newline=""
) as arquivo:

    escritor = csv.DictWriter(
        arquivo,
        fieldnames=list(resultado[0])
    )

    escritor.writeheader()
    escritor.writerows(resultado)

print("=" * 65)
print("AGROVISION AI - MANIFESTO EXTERNO E5")
print("=" * 65)

for indice, grupo in enumerate(CLASSES):

    print(
        f"{indice:02d} | "
        f"{grupo:25s} | "
        f"{contagem[grupo]:3d} imagens"
    )

print("=" * 65)

print("Total de imagens:", len(resultado))
print("Grupos presentes:", len(contagem))
print("Grupos ausentes:", set(CLASSES) - set(contagem))
print("Classes originais mapeadas:", len(MAPEAMENTO))
print("Manifesto salvo em:", DESTINO)
print("VALIDACAO CONCLUIDA")
