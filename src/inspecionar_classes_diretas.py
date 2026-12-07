import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from PIL import Image, ImageOps

MANIFESTO = Path(
    "results/manifesto_teste_externo_limpo.csv"
)

SAIDA = Path("results/inspecao_classes_diretas")
SAIDA.mkdir(parents=True, exist_ok=True)

CLASSES = ['Apple Scab Leaf', 'Corn Gray leaf spot', 'Potato leaf early blight', 'Potato leaf late blight', 'Squash Powdery mildew leaf', 'Tomato Early blight leaf', 'Tomato Septoria leaf spot', 'Tomato leaf bacterial spot', 'Tomato leaf late blight', 'Tomato leaf mosaic virus', 'grape leaf black rot']

with MANIFESTO.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

indice_imagens = []

for numero, classe in enumerate(CLASSES, start=1):

    imagens = [
        item for item in registros
        if item["classe"] == classe
    ]

    colunas = 3
    linhas = math.ceil(len(imagens) / colunas)

    fig, eixos = plt.subplots(
        linhas,
        colunas,
        figsize=(12, linhas * 3.6),
        squeeze=False
    )

    fig.suptitle(
        f"{classe} - {len(imagens)} imagens",
        fontsize=17
    )

    for eixo in eixos.flat:
        eixo.axis("off")

    for i, item in enumerate(imagens):

        caminho = Path(item["imagem"])

        identificador = f"D{numero:02d}-{i+1:02d}"

        with Image.open(caminho) as imagem:
            imagem = ImageOps.exif_transpose(imagem)
            imagem = imagem.convert("RGB")

        eixo = eixos.flat[i]

        eixo.imshow(imagem)

        eixo.set_title(
            identificador,
            fontsize=12
        )

        indice_imagens.append({
            "id": identificador,
            "classe_original": classe,
            "imagem": str(caminho),
            "avaliacao_visual": "PENDENTE",
            "observacao": ""
        })

    fig.tight_layout(rect=[0, 0, 1, 0.95])

    arquivo = SAIDA / (
        f"{numero:02d}_"
        f"{classe.replace(' ', '_')}.png"
    )

    fig.savefig(
        arquivo,
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Painel salvo:", arquivo)

with (SAIDA / "indice_imagens.csv").open(
    "w",
    encoding="utf-8",
    newline=""
) as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=[
            "id",
            "classe_original",
            "imagem",
            "avaliacao_visual",
            "observacao"
        ]
    )

    escritor.writeheader()
    escritor.writerows(indice_imagens)

print("\n" + "=" * 60)
print("INSPECAO PREPARADA")
print("=" * 60)
print("Classes:", len(CLASSES))
print("Imagens:", len(indice_imagens))
print("Diretorio:", SAIDA)
