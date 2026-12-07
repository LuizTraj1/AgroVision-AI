# ============================================================
# 1. IMPORTAÇÕES
# ============================================================

import csv
from pathlib import Path

import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image


# ============================================================
# 2. CONFIGURAÇÕES
# ============================================================

MANIFESTO = Path("results/manifesto.csv")

TAMANHO_IMAGEM = 224
BATCH_SIZE = 32

SEMENTE = 42


# ============================================================
# 3. DATASET PERSONALIZADO
# ============================================================

class DatasetPlantas(Dataset):

    def __init__(self, registros, indice_classes, transform=None):

        self.registros = registros
        self.indice_classes = indice_classes
        self.transform = transform

    def __len__(self):

        return len(self.registros)

    def __getitem__(self, indice):

        item = self.registros[indice]

        caminho = Path(item["caminho"])

        imagem = Image.open(caminho).convert("RGB")

        classe = item["classe_plantvillage"]

        rotulo = self.indice_classes[classe]

        if self.transform:
            imagem = self.transform(imagem)

        return imagem, rotulo


# ============================================================
# 4. FUNÇÃO PARA CRIAR OS DATALOADERS
# ============================================================

def criar_dataloaders(usar_aumento=False):

    torch.manual_seed(SEMENTE)

    # Ler manifesto
    with MANIFESTO.open(encoding="utf-8") as f:
        registros = list(csv.DictReader(f))

    # Identificar classes
    classes = sorted({
        item["classe_plantvillage"]
        for item in registros
    })

    indice_classes = {
        classe: indice
        for indice, classe in enumerate(classes)
    }

    # Transformação sem aumento de dados
    transformacao_normal = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(TAMANHO_IMAGEM),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        )
    ])

    # Transformação com aumento de dados
    transformacao_aumentada = transforms.Compose([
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

    # Escolher transformação de treinamento
    if usar_aumento:
        transformacao_treino = transformacao_aumentada
    else:
        transformacao_treino = transformacao_normal

    # Separar conjuntos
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

    # Criar datasets
    dataset_treino = DatasetPlantas(
        registros_treino,
        indice_classes,
        transformacao_treino
    )

    dataset_validacao = DatasetPlantas(
        registros_validacao,
        indice_classes,
        transformacao_normal
    )

    dataset_teste = DatasetPlantas(
        registros_teste,
        indice_classes,
        transformacao_normal
    )

    dataset_externo = DatasetPlantas(
        registros_externo,
        indice_classes,
        transformacao_normal
    )

    # Criar DataLoaders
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

    return (
        loader_treino,
        loader_validacao,
        loader_teste,
        loader_externo,
        classes
    )