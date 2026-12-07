from pathlib import Path
import json

import torch
from torch import nn
from torchvision import models

from app.inferencia import preparar_imagem

from app.diagnostico import (
    carregar_base,
    listar_plantas,
)


# =====================================================
# CONFIGURACOES
# =====================================================

RAIZ = Path(__file__).resolve().parents[1]

DIRETORIO_E5 = (
    RAIZ
    / "results"
    / "experimentos"
    / "identificacao_vegetal"
)

SEMENTES = [42, 123, 2026]

NUM_PLANTAS = 14

CLASSES_PLANTAS = [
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

SHA256_MANIFESTO = (
    "fdba93c4a3603cda2bd704ab6d113fe836"
    "7c9aafb84cb919ca1d0a2876262ee6"
)


# =====================================================
# VALIDAR CLASSES VEGETAIS
# =====================================================

def validar_classes_vegetais(classes):

    if list(classes) != CLASSES_PLANTAS:

        raise ValueError(
            "Classes ou ordem das classes E5 invalidas."
        )

    plantas = listar_plantas(carregar_base())

    if set(classes) != set(plantas):

        raise ValueError(
            "Incompatibilidade com a base de diagnostico."
        )


# =====================================================
# CARREGAR IDENTIFICADOR VEGETAL
# =====================================================

def carregar_identificador(semente, dispositivo):

    if semente not in SEMENTES:

        raise ValueError("Semente invalida.")

    pasta = DIRETORIO_E5 / f"seed_{semente}"

    caminho = pasta / "melhor_modelo.pth"

    caminho_config = pasta / "configuracao.json"

    caminho_resumo = pasta / "resumo.json"

    # Nao utilizar checkpoints de treinamentos
    # ainda em andamento.

    if not caminho_resumo.is_file():

        raise RuntimeError(
            f"Treinamento E5 seed {semente} "
            "ainda nao finalizado."
        )

    if not caminho.is_file():

        raise FileNotFoundError(caminho)

    with caminho_config.open(
        encoding="utf-8"
    ) as arquivo:

        config = json.load(arquivo)

    verificacoes = {
        "codigo_experimento": "E5",
        "tarefa": "classificacao_grupo_vegetal",
        "arquitetura": "EfficientNet-B0",
        "semente": semente,
        "num_classes": NUM_PLANTAS,
        "sha256_manifesto": SHA256_MANIFESTO,
    }

    for campo, esperado in verificacoes.items():

        if config.get(campo) != esperado:

            raise ValueError(
                f"Configuracao E5 invalida: {campo}"
            )

    validar_classes_vegetais(config["classes"])

    # Carregar exclusivamente checkpoints
    # produzidos pelo nosso treinamento.

    checkpoint = torch.load(
        caminho,
        map_location="cpu"
    )

    classes = list(checkpoint["classes"])

    validar_classes_vegetais(classes)

    modelo = models.efficientnet_b0(
        weights=None
    )

    entradas = modelo.classifier[1].in_features

    modelo.classifier[1] = nn.Linear(
        entradas,
        NUM_PLANTAS
    )

    modelo.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True
    )

    modelo = modelo.to(dispositivo)

    modelo.eval()

    return modelo, classes


# =====================================================
# IDENTIFICAR A PLANTA
# =====================================================

@torch.inference_mode()
def identificar_planta(
    modelo,
    classes,
    imagem,
    dispositivo,
    top_k=3
):

    validar_classes_vegetais(classes)

    if not 1 <= top_k <= NUM_PLANTAS:

        raise ValueError("Top-K invalido.")

    plantas = listar_plantas(carregar_base())

    tensor = preparar_imagem(imagem)

    tensor = tensor.to(dispositivo)

    logits = modelo(tensor)

    if logits.shape != (1, NUM_PLANTAS):

        raise RuntimeError(
            "Formato de saida E5 invalido."
        )

    if not torch.isfinite(logits).all().item():

        raise RuntimeError(
            "Saida numerica E5 invalida."
        )

    probabilidades = torch.softmax(
        logits,
        dim=1
    )[0]

    valores, indices = torch.topk(
        probabilidades,
        k=top_k
    )

    previsoes = []

    for valor, indice in zip(
        valores.cpu().tolist(),
        indices.cpu().tolist()
    ):

        grupo = classes[indice]

        previsoes.append({
            "indice": indice,
            "grupo": grupo,
            "nome": plantas[grupo],
            "probabilidade": valor,
        })

    principal = previsoes[0]

    return {
        "experimento": "E5",
        "arquitetura": "EfficientNet-B0",
        "grupo_planta": principal["grupo"],
        "planta_nome": principal["nome"],
        "confianca": principal["probabilidade"],
        "alternativas": previsoes,
        "aviso": (
            "Identificacao vegetal experimental, "
            "restrita aos 14 grupos do treinamento. "
            "A pontuacao nao confirma a identidade "
            "botanica da planta."
        ),
    }
