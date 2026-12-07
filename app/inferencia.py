import argparse
from pathlib import Path
from pickle import UnpicklingError
from threading import Lock

import torch
from torch import nn
from torch.torch_version import TorchVersion
from torchvision import models, transforms
from PIL import Image, ImageOps


# =====================================================
# CONFIGURACOES
# =====================================================

RAIZ = Path(__file__).resolve().parents[1]

DIRETORIO_MODELOS = RAIZ / "results" / "experimentos"
_LOCK_CHECKPOINT = Lock()

EXPERIMENTOS = {
    "E1": "baseline",
    "E2": "augmentation",
    "E3": "finetuning",
    "E4": "augmentation_finetuning"
}

SEMENTES = [42, 123, 2026]

NUM_CLASSES = 38
TAMANHO_IMAGEM = 224


# =====================================================
# PRE-PROCESSAMENTO
# =====================================================

TRANSFORMACAO = transforms.Compose([
    transforms.Resize(256),

    transforms.CenterCrop(TAMANHO_IMAGEM),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# =====================================================
# CARREGAMENTO DO MODELO
# =====================================================

def carregar_checkpoint_confiavel(caminho):
    """Carrega um checkpoint original da aplicação em CPU."""
    safe_globals = getattr(torch.serialization, "safe_globals", None)
    if safe_globals is not None:
        # Evita sobreposição de contextos na lista compartilhada do PyTorch.
        with _LOCK_CHECKPOINT, safe_globals([TorchVersion]):
            return torch.load(caminho, map_location="cpu", weights_only=True)

    try:
        return torch.load(caminho, map_location="cpu", weights_only=True)
    except UnpicklingError as erro:
        if not str(erro).endswith("Unsupported class torch.torch_version.TorchVersion"):
            raise

    # PyTorch 2.0.1 não oferece safe_globals. Use somente arquivos originais.
    return torch.load(caminho, map_location="cpu", weights_only=False)


def carregar_modelo(experimento, semente, dispositivo):

    if experimento not in EXPERIMENTOS:
        raise ValueError("Experimento invalido.")

    if semente not in SEMENTES:
        raise ValueError("Semente invalida.")

    caminho = (
        DIRETORIO_MODELOS
        / EXPERIMENTOS[experimento]
        / f"seed_{semente}"
        / "melhor_modelo.pth"
    )

    if not caminho.is_file():

        raise FileNotFoundError(
            f"Checkpoint nao encontrado: {caminho}"
        )

    checkpoint = carregar_checkpoint_confiavel(caminho)

    classes = checkpoint["classes"]

    if (
        len(classes) != NUM_CLASSES
        or len(set(classes)) != NUM_CLASSES
    ):

        raise ValueError(
            "Quantidade ou identificacao de classes invalida."
        )

    # Nao baixar pesos adicionais da internet.
    modelo = models.efficientnet_b0(weights=None)

    entradas = modelo.classifier[1].in_features

    modelo.classifier[1] = nn.Linear(
        entradas,
        NUM_CLASSES
    )

    modelo.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True
    )

    modelo = modelo.to(dispositivo)

    modelo.eval()

    return modelo, classes


# =====================================================
# PROCESSAMENTO DA IMAGEM
# =====================================================

def preparar_imagem(imagem):

    imagem = ImageOps.exif_transpose(imagem)

    imagem = imagem.convert("RGB")

    tensor = TRANSFORMACAO(imagem)

    tensor = tensor.unsqueeze(0)

    return tensor


# =====================================================
# CLASSIFICACAO
# =====================================================

@torch.inference_mode()
def classificar(
    modelo,
    classes,
    imagem,
    dispositivo,
    top_k=5
):

    if not 1 <= top_k <= len(classes):

        raise ValueError("Valor de Top-K invalido.")

    tensor = preparar_imagem(imagem)

    tensor = tensor.to(dispositivo)

    logits = modelo(tensor)

    if logits.shape != (1, NUM_CLASSES):

        raise RuntimeError("Formato de saida invalido.")

    if not torch.isfinite(logits).all().item():

        raise RuntimeError("Saida numerica invalida.")

    probabilidades = torch.softmax(
        logits,
        dim=1
    )[0]

    valores, indices = torch.topk(
        probabilidades,
        k=top_k
    )

    resultados = []

    for valor, indice in zip(
        valores.cpu().tolist(),
        indices.cpu().tolist()
    ):

        classe = classes[indice]

        cultura, condicao = classe.split("___", 1)

        resultados.append({
            "indice": indice,
            "classe": classe,
            "cultura": cultura,
            "condicao": condicao,
            "probabilidade": valor
        })

    return resultados


# =====================================================
# TESTE PELO TERMINAL
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description="AgroVision AI - Inferencia"
    )

    parser.add_argument("imagem")

    parser.add_argument(
        "--experimento",
        choices=list(EXPERIMENTOS),
        default="E1"
    )

    parser.add_argument(
        "--seed",
        type=int,
        choices=SEMENTES,
        default=42
    )

    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default="auto"
    )

    args = parser.parse_args()

    dispositivo = args.device

    if dispositivo == "auto":

        dispositivo = (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

    if dispositivo == "cuda" and not torch.cuda.is_available():

        raise RuntimeError("CUDA indisponivel.")

    modelo, classes = carregar_modelo(
        args.experimento,
        args.seed,
        dispositivo
    )

    with Image.open(args.imagem) as imagem:

        resultados = classificar(
            modelo,
            classes,
            imagem,
            dispositivo
        )

    print("=" * 65)
    print("AGROVISION AI")
    print("=" * 65)

    print("Imagem:", args.imagem)
    print("Experimento:", args.experimento)
    print("Semente:", args.seed)
    print("Dispositivo:", dispositivo)
    print("Classes disponiveis:", len(classes))

    print("\nHIPOTESE PRINCIPAL")

    principal = resultados[0]

    print("Cultura:", principal["cultura"])
    print("Condicao:", principal["condicao"])

    print(
        "Confianca:",
        f'{principal["probabilidade"] * 100:.2f}%'
    )

    print("\nTOP 5 CLASSIFICACOES")

    for posicao, resultado in enumerate(
        resultados, start=1
    ):

        print(
            f'{posicao}. '
            f'{resultado["classe"]} | '
            f'{resultado["probabilidade"] * 100:.2f}%'
        )

    print("\nAVISO:")

    print(
        "Classificacao experimental por imagem. "
        "Nao constitui diagnostico confirmado."
    )


if __name__ == "__main__":
    main()
