
import csv
import random
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image

random.seed(42)

base = Path("datasets/plantdoc")
resultados = Path("results")
resultados.mkdir(exist_ok=True)

# --------------------------------------------------
# 1. INSPEÇÃO DAS 15 CLASSES
# --------------------------------------------------

with open("results/mapeamento_classes.csv",
          encoding="utf-8") as f:
    mapeamento = list(csv.DictReader(f))

fig, axes = plt.subplots(
    len(mapeamento), 3,
    figsize=(15, len(mapeamento) * 3)
)

for i, classe in enumerate(mapeamento):

    nome = classe["classe_plantdoc"]

    pasta_treino = base / "train" / nome
    pasta_teste = base / "test" / nome

    imagens_treino = list(pasta_treino.glob("*"))
    imagens_teste = list(pasta_teste.glob("*"))

    amostras_treino = random.sample(
        imagens_treino,
        min(1, len(imagens_treino))
    )

    amostras_teste = random.sample(
        imagens_teste,
        min(2, len(imagens_teste))
    )

    imagens = amostras_teste + amostras_treino

    titulos = [
        "Teste 1",
        "Teste 2",
        "Treino"
    ]

    for j, ax in enumerate(axes[i]):

        ax.axis("off")

        if j < len(imagens):
            try:
                img = Image.open(imagens[j]).convert("RGB")
                ax.imshow(img)
                ax.set_title(titulos[j], fontsize=9)
            except Exception:
                ax.set_title("Erro ao abrir imagem")

        if j == 0:
            ax.set_ylabel(
                nome,
                fontsize=9,
                rotation=0,
                labelpad=100,
                va="center"
            )

plt.suptitle(
    "INSPEÇÃO VISUAL DAS 15 CLASSES DO PLANTDOC",
    fontsize=16
)

plt.tight_layout()
plt.savefig(
    resultados / "inspecao_15_classes.png",
    dpi=150,
    bbox_inches="tight"
)
plt.close()

# --------------------------------------------------
# 2. INSPEÇÃO DOS 8 CONFLITOS
# --------------------------------------------------

with open("results/auditoria_plantdoc.csv",
          encoding="utf-8") as f:
    auditoria = list(csv.DictReader(f))

conflitos = [
    item for item in auditoria
    if item["conflito"].lower() == "true"
]

fig, axes = plt.subplots(
    len(conflitos), 2,
    figsize=(12, len(conflitos) * 4)
)

for i, item in enumerate(conflitos):

    imagem = item["imagem"]

    caminho_treino = (
        base / "train" / item["classe_treino"] / imagem
    )

    caminho_teste = (
        base / "test" / item["classe_teste"] / imagem
    )

    for j, (caminho, classe) in enumerate([
        (caminho_treino, item["classe_treino"]),
        (caminho_teste, item["classe_teste"])
    ]):

        ax = axes[i, j]
        ax.axis("off")

        if caminho.exists():
            img = Image.open(caminho).convert("RGB")
            ax.imshow(img)
            ax.set_title(classe, fontsize=10)
        else:
            ax.set_title("Imagem não encontrada")

plt.suptitle(
    "IMAGENS COM CONFLITOS DE CLASSIFICAÇÃO",
    fontsize=16
)

plt.tight_layout()
plt.savefig(
    resultados / "inspecao_conflitos.png",
    dpi=150,
    bbox_inches="tight"
)
plt.close()

print("Inspeção concluída!")
print("Arquivos gerados:")
print(" - results/inspecao_15_classes.png")
print(" - results/inspecao_conflitos.png")
print("Conflitos analisados:", len(conflitos))
