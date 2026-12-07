# ============================================================
# 1. IMPORTACOES
# ============================================================

import csv
import random
from pathlib import Path

import numpy as np
import torch

from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image, ImageOps


# ============================================================
# 2. CONFIGURACOES
# ============================================================

MANIFESTO = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

TAMANHO_IMAGEM = 224

BATCH_SIZE = 32

NUM_WORKERS = 4

SEMENTE = 42

NUM_CLASSES = 38


# ============================================================
# 3. DATASET PERSONALIZADO
# ============================================================

class DatasetPlantas(Dataset):

    def __init__(self, registros, transform=None):

        self.registros = registros
        self.transform = transform

    def __len__(self):

        return len(self.registros)

    def __getitem__(self, indice):

        item = self.registros[indice]

        caminho = Path(item["caminho"])

        with Image.open(caminho) as arquivo:

            imagem = ImageOps.exif_transpose(arquivo)
            imagem = imagem.convert("RGB")

        rotulo = int(item["indice_classe"])

        if self.transform is not None:

            imagem = self.transform(imagem)

        return imagem, rotulo


# ============================================================
# 4. REPRODUTIBILIDADE DOS WORKERS
# ============================================================

def inicializar_worker(worker_id):

    semente_worker = torch.initial_seed() % (2 ** 32)

    np.random.seed(semente_worker)

    random.seed(semente_worker)


# ============================================================
# 5. CRIAR OS DATALOADERS
# ============================================================

def criar_dataloaders(
    usar_aumento=False,
    batch_size=BATCH_SIZE,
    num_workers=NUM_WORKERS,
    semente=SEMENTE
):

    # --------------------------------------------------------
    # CARREGAR MANIFESTO VALIDADO
    # --------------------------------------------------------

    with MANIFESTO.open(encoding="utf-8") as arquivo:

        registros = list(csv.DictReader(arquivo))

    # --------------------------------------------------------
    # VALIDAR CLASSES E INDICES
    # --------------------------------------------------------

    classes = sorted({
        item["classe_plantvillage"]
        for item in registros
    })

    assert len(classes) == NUM_CLASSES

    indice_classes = {
        classe: indice
        for indice, classe in enumerate(classes)
    }

    for item in registros:

        assert int(item["indice_classe"]) == (
            indice_classes[item["classe_plantvillage"]]
        )

    # --------------------------------------------------------
    # NORMALIZACAO IMAGENET
    # --------------------------------------------------------

    normalizacao = transforms.Normalize(

        mean=[0.485, 0.456, 0.406],

        std=[0.229, 0.224, 0.225]

    )

    # --------------------------------------------------------
    # TRANSFORMACAO BASELINE
    # --------------------------------------------------------

    transformacao_normal = transforms.Compose([

        transforms.Resize(256),

        transforms.CenterCrop(TAMANHO_IMAGEM),

        transforms.ToTensor(),

        normalizacao

    ])

    # --------------------------------------------------------
    # DATA AUGMENTATION
    # --------------------------------------------------------

    transformacao_aumentada = transforms.Compose([

        transforms.RandomResizedCrop(
            TAMANHO_IMAGEM,
            scale=(0.80, 1.0)
        ),

        transforms.RandomHorizontalFlip(),

        transforms.RandomRotation(
            degrees=10,
            interpolation=transforms.InterpolationMode.BILINEAR,
            fill=(124, 116, 104)
        ),

        transforms.ColorJitter(
            brightness=0.15,
            contrast=0.15,
            saturation=0.10
        ),

        transforms.ToTensor(),

        normalizacao

    ])

    # --------------------------------------------------------
    # ESCOLHER TRANSFORMACAO DE TREINAMENTO
    # --------------------------------------------------------

    if usar_aumento:

        transformacao_treino = transformacao_aumentada

    else:

        transformacao_treino = transformacao_normal

    # --------------------------------------------------------
    # SEPARAR CONJUNTOS
    # --------------------------------------------------------

    registros_treino = [

        item for item in registros

        if item["split"] == "train"

    ]

    registros_validacao = [

        item for item in registros

        if item["split"] == "val"

    ]

    registros_teste = [

        item for item in registros

        if item["split"] == "test"

    ]

    assert len(registros_treino) == 38005

    assert len(registros_validacao) == 8156

    assert len(registros_teste) == 8144

    # --------------------------------------------------------
    # CRIAR DATASETS
    # --------------------------------------------------------

    dataset_treino = DatasetPlantas(

        registros_treino,

        transformacao_treino

    )

    dataset_validacao = DatasetPlantas(

        registros_validacao,

        transformacao_normal

    )

    dataset_teste = DatasetPlantas(

        registros_teste,

        transformacao_normal

    )

    # --------------------------------------------------------
    # CONFIGURACOES DOS DATALOADERS
    # --------------------------------------------------------

    configuracoes = {

        "batch_size": batch_size,

        "num_workers": num_workers,

        "pin_memory": torch.cuda.is_available(),

        "persistent_workers": num_workers > 0,

        "worker_init_fn": inicializar_worker

    }

    gerador_treino = torch.Generator()
    gerador_treino.manual_seed(semente)

    gerador_validacao = torch.Generator()
    gerador_validacao.manual_seed(semente + 1)

    gerador_teste = torch.Generator()
    gerador_teste.manual_seed(semente + 2)

    # --------------------------------------------------------
    # CRIAR DATALOADERS
    # --------------------------------------------------------

    loader_treino = DataLoader(

        dataset_treino,

        shuffle=True,

        generator=gerador_treino,

        **configuracoes

    )

    loader_validacao = DataLoader(

        dataset_validacao,

        shuffle=False,

        generator=gerador_validacao,

        **configuracoes

    )

    loader_teste = DataLoader(

        dataset_teste,

        shuffle=False,

        generator=gerador_teste,

        **configuracoes

    )

    # --------------------------------------------------------
    # RETORNAR RESULTADOS
    # --------------------------------------------------------

    return (

        loader_treino,

        loader_validacao,

        loader_teste,

        classes

    )