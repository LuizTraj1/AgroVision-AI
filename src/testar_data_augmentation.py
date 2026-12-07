import csv
import random
from pathlib import Path

import torch
from PIL import Image, ImageDraw, ImageOps, ImageFont

from dados_38_classes import criar_dataloaders


# =====================================================
# CONFIGURACOES
# =====================================================

SEMENTE = 42

NUM_IMAGENS = 8

NUM_TRANSFORMACOES = 4

TAMANHO = 224

MARGEM = 15

ALTURA_TITULO = 45

SAIDA = Path(
    "results/teste_data_augmentation.png"
)

random.seed(SEMENTE)
torch.manual_seed(SEMENTE)


# =====================================================
# CARREGAR DATASETS
# =====================================================

loader_normal, _, _, classes = criar_dataloaders(
    usar_aumento=False,
    num_workers=0,
    semente=SEMENTE
)

loader_aumentado, _, _, _ = criar_dataloaders(
    usar_aumento=True,
    num_workers=0,
    semente=SEMENTE
)

dataset_normal = loader_normal.dataset

dataset_aumentado = loader_aumentado.dataset

assert (
    dataset_normal.registros
    == dataset_aumentado.registros
)


# =====================================================
# REVERTER NORMALIZACAO
# =====================================================

media = torch.tensor(
    [0.485, 0.456, 0.406]
).view(3, 1, 1)

desvio = torch.tensor(
    [0.229, 0.224, 0.225]
).view(3, 1, 1)


def tensor_para_imagem(tensor):

    tensor = tensor.cpu()

    tensor = tensor * desvio + media

    tensor = tensor.clamp(0, 1)

    matriz = (
        tensor.permute(1, 2, 0).numpy() * 255
    ).astype("uint8")

    return Image.fromarray(matriz)


# =====================================================
# SELECIONAR AMOSTRAS
# =====================================================

indices = random.sample(
    range(len(dataset_normal)),
    NUM_IMAGENS
)


# =====================================================
# CRIAR PAINEL VISUAL
# =====================================================

colunas = NUM_TRANSFORMACOES + 1

largura = (
    colunas * TAMANHO
    + (colunas + 1) * MARGEM
)

altura = (
    NUM_IMAGENS
    * (TAMANHO + ALTURA_TITULO + MARGEM)
    + MARGEM
)

painel = Image.new(
    "RGB",
    (largura, altura),
    "white"
)

draw = ImageDraw.Draw(painel)

try:

    fonte = ImageFont.truetype(
        "DejaVuSans.ttf",
        16
    )

except OSError:

    fonte = ImageFont.load_default()


# =====================================================
# GERAR TRANSFORMACOES
# =====================================================

print("=" * 60)
print("TESTE DE DATA AUGMENTATION")
print("=" * 60)

total_transformacoes = 0

for linha, indice in enumerate(indices):

    imagem_normal, rotulo = dataset_normal[indice]

    classe = classes[rotulo]

    y = (
        MARGEM
        + linha * (
            TAMANHO + ALTURA_TITULO + MARGEM
        )
    )

    draw.text(
        (MARGEM, y),
        classe,
        fill="black",
        font=fonte
    )

    draw.text(
        (MARGEM, y + 22),
        "Baseline",
        fill="black",
        font=fonte
    )

    painel.paste(
        tensor_para_imagem(imagem_normal),
        (MARGEM, y + ALTURA_TITULO)
    )

    for coluna in range(1, colunas):

        imagem_aumentada, rotulo_aumentado = (
            dataset_aumentado[indice]
        )

        assert rotulo == rotulo_aumentado

        assert imagem_aumentada.shape == (
            3, 224, 224
        )

        assert torch.isfinite(
            imagem_aumentada
        ).all().item()

        x = (
            MARGEM
            + coluna * (TAMANHO + MARGEM)
        )

        draw.text(
            (x, y + 22),
            f"Aumento {coluna}",
            fill="black",
            font=fonte
        )

        painel.paste(
            tensor_para_imagem(imagem_aumentada),
            (x, y + ALTURA_TITULO)
        )

        total_transformacoes += 1

    print(f"Amostra {linha + 1}: {classe}")


# =====================================================
# SALVAR RESULTADO
# =====================================================

SAIDA.parent.mkdir(
    parents=True,
    exist_ok=True
)

painel.save(SAIDA)

print("\n" + "=" * 60)
print("RESULTADO DO TESTE")
print("=" * 60)

print("Imagens selecionadas:", NUM_IMAGENS)

print(
    "Transformacoes geradas:",
    total_transformacoes
)

print(
    "Total de imagens no painel:",
    NUM_IMAGENS + total_transformacoes
)

print("Arquivo salvo:", SAIDA)

print("STATUS: APROVADO")

print("Nenhuma imagem original foi modificada.")