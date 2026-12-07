
import csv
from pathlib import Path

import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
import matplotlib.pyplot as plt


# =====================================================
# CONFIGURAÇÕES
# =====================================================

MANIFESTO = Path("results/manifesto.csv")

TAMANHO_IMAGEM = 224
BATCH_SIZE = 32

SEMENTE = 42

torch.manual_seed(SEMENTE)

DISPOSITIVO = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Dispositivo:", DISPOSITIVO)


# =====================================================
# LEITURA DO MANIFESTO
# =====================================================

with MANIFESTO.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

classes = sorted({
    item["classe_plantvillage"]
    for item in registros
})

indice_classes = {
    classe: indice
    for indice, classe in enumerate(classes)
}

print("Número de classes:", len(classes))


# =====================================================
# TRANSFORMAÇÕES
# =====================================================

transformacao_treino = transforms.Compose([
    transforms.RandomResizedCrop(
        TAMANHO_IMAGEM,
        scale=(0.80, 1.0)
    ),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.ColorJitter(
        brightness=0.15,
        contrast=0.15,
        saturation=0.10
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

transformacao_avaliacao = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(TAMANHO_IMAGEM),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# =====================================================
# DATASET PERSONALIZADO
# =====================================================

class DatasetPlantas(Dataset):

    def __init__(self, registros, transform=None):

        self.registros = registros
        self.transform = transform

    def __len__(self):

        return len(self.registros)

    def __getitem__(self, indice):

        item = self.registros[indice]

        caminho = Path(item["caminho"])

        imagem = Image.open(caminho).convert("RGB")

        classe = item["classe_plantvillage"]

        rotulo = indice_classes[classe]

        if self.transform:
            imagem = self.transform(imagem)

        return imagem, rotulo


# =====================================================
# SEPARAR OS CONJUNTOS
# =====================================================

registros_treino = [
    item for item in registros
    if item["dataset"] == "PlantVillage"
    and item["split"] == "train"
]

registros_validacao = [
    item for item in registros
    if item["dataset"] == "PlantVillage"
    and item["split"] == "val"
]

registros_teste = [
    item for item in registros
    if item["dataset"] == "PlantVillage"
    and item["split"] == "test"
]

registros_externo = [
    item for item in registros
    if item["dataset"] == "PlantDoc"
    and item["split"] == "external_test"
]


# =====================================================
# CRIAR DATASETS
# =====================================================

dataset_treino = DatasetPlantas(
    registros_treino,
    transformacao_treino
)

dataset_validacao = DatasetPlantas(
    registros_validacao,
    transformacao_avaliacao
)

dataset_teste = DatasetPlantas(
    registros_teste,
    transformacao_avaliacao
)

dataset_externo = DatasetPlantas(
    registros_externo,
    transformacao_avaliacao
)


# =====================================================
# CRIAR DATALOADERS
# =====================================================

loader_treino = DataLoader(
    dataset_treino,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=0
)

loader_validacao = DataLoader(
    dataset_validacao,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

loader_teste = DataLoader(
    dataset_teste,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

loader_externo = DataLoader(
    dataset_externo,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)


# =====================================================
# VERIFICAR QUANTIDADES
# =====================================================

print("\n" + "=" * 55)
print("CONJUNTOS CARREGADOS")
print("=" * 55)

print("Treino:", len(dataset_treino))
print("Validação:", len(dataset_validacao))
print("Teste interno:", len(dataset_teste))
print("Teste externo:", len(dataset_externo))


# =====================================================
# TESTAR UM BATCH
# =====================================================

imagens, rotulos = next(iter(loader_treino))

print("\n" + "=" * 55)
print("TESTE DE UM BATCH")
print("=" * 55)

print("Formato das imagens:", imagens.shape)
print("Formato dos rótulos:", rotulos.shape)
print("Tipo das imagens:", imagens.dtype)
print("Tipo dos rótulos:", rotulos.dtype)
print("Valores mínimos:", imagens.min().item())
print("Valores máximos:", imagens.max().item())
print("Rótulos do lote:", rotulos.tolist())


# =====================================================
# TESTAR TRANSFERÊNCIA PARA GPU
# =====================================================

imagens_gpu = imagens.to(DISPOSITIVO)
rotulos_gpu = rotulos.to(DISPOSITIVO)

print("\nImagens na GPU:", imagens_gpu.device)
print("Rótulos na GPU:", rotulos_gpu.device)


# =====================================================
# VISUALIZAR O BATCH
# =====================================================

media = torch.tensor(
    [0.485, 0.456, 0.406]
).view(3, 1, 1)

desvio = torch.tensor(
    [0.229, 0.224, 0.225]
).view(3, 1, 1)

fig, axes = plt.subplots(4, 4, figsize=(12, 12))

for i, ax in enumerate(axes.flat):

    ax.axis("off")

    if i >= len(imagens):
        continue

    img = imagens[i].cpu() * desvio + media
    img = img.clamp(0, 1).permute(1, 2, 0)

    ax.imshow(img)

    nome_classe = classes[rotulos[i].item()]

    ax.set_title(nome_classe, fontsize=8)

plt.suptitle("BATCH DE TREINAMENTO - PLANTVILLAGE")

plt.tight_layout()

Path("results").mkdir(exist_ok=True)

plt.savefig(
    "results/batch_treinamento.png",
    dpi=150,
    bbox_inches="tight"
)

plt.show()

print("\nPipeline testado com sucesso!")
