from pathlib import Path
import pandas as pd

ENTRADA = Path("results/duplicatas.csv")

SAIDA = Path(
    "results/auditoria_duplicatas_plantvillage.csv"
)

# Carregar auditoria anterior
df = pd.read_csv(ENTRADA)

# Selecionar somente o PlantVillage
pv = df[df["conjunto"] == "PlantVillage"].copy()

# Identificar a classe pelo nome da pasta
pv["classe"] = pv["caminho"].apply(
    lambda caminho: Path(caminho).parent.name
)

registros = []

for hash_imagem, grupo in pv.groupby("hash"):

    if len(grupo) < 2:
        continue

    classes = sorted(grupo["classe"].unique())

    conflito = len(classes) > 1

    registros.append({
        "hash": hash_imagem,
        "quantidade_imagens": len(grupo),
        "quantidade_classes": len(classes),
        "classes": " | ".join(classes),
        "conflito_rotulo": conflito,
        "caminhos": " | ".join(grupo["caminho"])
    })

resultado = pd.DataFrame(
    registros,
    columns=[
        "hash",
        "quantidade_imagens",
        "quantidade_classes",
        "classes",
        "conflito_rotulo",
        "caminhos"
    ]
)

resultado.to_csv(SAIDA, index=False)

conflitos = resultado[
    resultado["conflito_rotulo"] == True
]

print("=" * 60)
print("AUDITORIA DE DUPLICATAS DO PLANTVILLAGE")
print("=" * 60)

print("Grupos de duplicatas:", len(resultado))

print(
    "Imagens envolvidas:",
    resultado["quantidade_imagens"].sum()
)

print(
    "Grupos com conflito de rotulo:",
    len(conflitos)
)

print(
    "Grupos sem conflito de rotulo:",
    len(resultado) - len(conflitos)
)

print("\nCONFLITOS ENCONTRADOS:")

if conflitos.empty:
    print("Nenhum conflito identificado.")
else:
    for _, linha in conflitos.iterrows():
        print("\nClasses:", linha["classes"])
        print("Imagens:", linha["quantidade_imagens"])
        print("Caminhos:", linha["caminhos"])

print("\nRelatorio salvo em:", SAIDA)
print("Nenhum arquivo original foi modificado.")