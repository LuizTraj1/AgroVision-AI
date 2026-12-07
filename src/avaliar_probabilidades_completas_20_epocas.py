import argparse
import csv
import json
import hashlib
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from torch.nn import functional as F

from torchvision import transforms
from torchvision.models import efficientnet_b0

from PIL import Image, ImageOps


# =====================================================
# CONFIGURACOES
# =====================================================

EXPERIMENTOS = [
    "baseline",
    "augmentation",
    "finetuning",
    "augmentation_finetuning"
]

parser = argparse.ArgumentParser()

parser.add_argument(
    "--experimento",
    required=True,
    choices=EXPERIMENTOS
)

parser.add_argument(
    "--seed",
    required=True,
    type=int,
    choices=[42, 123, 2026]
)

args = parser.parse_args()

BATCH_SIZE = 32
NUM_WORKERS = 0

BASE = Path("results/experimentos_20_epocas")

MANIFESTOS = Path(
    "results/manifestos_avaliacao"
)

PASTA_MODELO = (
    BASE / args.experimento / f"seed_{args.seed}"
)

CHECKPOINT = PASTA_MODELO / "melhor_modelo.pth"

SAIDA = (
    Path("results/probabilidades_completas_20_epocas")
    / args.experimento
    / f"seed_{args.seed}"
)

assert not SAIDA.exists(), (
    f"Diretorio de resultados ja existe: {SAIDA}"
)

assert torch.cuda.is_available(), (
    "GPU indisponivel. Execute em um no GPU."
)

DISPOSITIVO = torch.device("cuda")

torch.backends.cudnn.benchmark = False
torch.backends.cudnn.deterministic = True


# =====================================================
# PRE-PROCESSAMENTO
# =====================================================

transformacao = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# =====================================================
# FUNCOES AUXILIARES
# =====================================================

def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8",
        newline=""
    ) as f:

        return list(csv.DictReader(f))


def sha256(caminho):

    return hashlib.sha256(
        caminho.read_bytes()
    ).hexdigest()


# =====================================================
# CARREGAMENTO DO MODELO
# =====================================================

print("=" * 70)
print("AVALIACAO DOS MODELOS")
print("=" * 70)

print("Experimento:", args.experimento)
print("Semente:", args.seed)
print("GPU:", torch.cuda.get_device_name(0))

checkpoint = torch.load(
    CHECKPOINT,
    map_location="cpu"
)

with (PASTA_MODELO / "configuracao.json").open(
    encoding="utf-8"
) as f:

    config = json.load(f)

assert checkpoint["configuracao"] == config
assert config["semente"] == args.seed
assert config["experimento"] == args.experimento

manifesto_treinamento = Path(
    config["manifesto"]
)

assert sha256(manifesto_treinamento) == (
    config["sha256_manifesto"]
)

classes = list(checkpoint["classes"])

assert len(classes) == 38
assert len(set(classes)) == 38
assert classes == config["classes"]

modelo = efficientnet_b0(weights=None)

modelo.classifier[1] = nn.Linear(
    modelo.classifier[1].in_features,
    38
)

modelo.load_state_dict(
    checkpoint["model_state_dict"],
    strict=True
)

modelo.to(DISPOSITIVO)

# Desativar Dropout e utilizar BatchNorm
# no modo de avaliacao.
modelo.eval()

melhor_epoca = int(checkpoint["epoca"])

print("Melhor epoca:", melhor_epoca)
print("Modelo carregado: OK")

del checkpoint


# =====================================================
# DATASET DE AVALIACAO
# =====================================================

class DatasetAvaliacao(Dataset):

    def __init__(self, registros):

        self.registros = registros

    def __len__(self):

        return len(self.registros)

    def __getitem__(self, indice):

        registro = self.registros[indice]

        caminho = Path(registro["caminho"])

        rotulo = int(registro["indice_classe"])

        with Image.open(caminho) as imagem:

            imagem = ImageOps.exif_transpose(imagem)
            imagem = imagem.convert("RGB")

            imagem = transformacao(imagem)

        return imagem, rotulo, indice


# =====================================================
# FUNCAO DE INFERENCIA
# =====================================================

def avaliar(arquivo, total_esperado,
            classes_esperadas, split_esperado):

    registros = ler_csv(arquivo)

    assert len(registros) == total_esperado

    assert len({
        Path(r["caminho"]).resolve()
        for r in registros
    }) == total_esperado

    assert len({
        r["classe_plantvillage"]
        for r in registros
    }) == classes_esperadas

    for registro in registros:

        indice = int(registro["indice_classe"])

        assert 0 <= indice < 38

        assert classes[indice] == (
            registro["classe_plantvillage"]
        )

        assert registro["split"] == split_esperado

        assert Path(registro["caminho"]).is_file()

    dataset = DatasetAvaliacao(registros)

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS,
        pin_memory=True,
        drop_last=False
    )

    resultados = []

    print("\nAvaliando:", arquivo.name)
    print("Imagens:", len(dataset))
    print("Classes de referencia:", classes_esperadas)

    with torch.inference_mode():

        for numero_lote, lote in enumerate(
            loader, start=1
        ):

            imagens, rotulos, indices = lote

            imagens = imagens.to(
                DISPOSITIVO,
                non_blocking=True
            )

            rotulos = rotulos.to(
                DISPOSITIVO,
                non_blocking=True
            )

            logits = modelo(imagens)

            assert logits.shape == (
                len(indices), 38
            )

            assert torch.isfinite(logits).all()

            probabilidades = torch.softmax(
                logits, dim=1
            )

            confiancas, previsoes = (
                probabilidades.max(dim=1)
            )

            perdas = F.cross_entropy(
                logits,
                rotulos,
                reduction="none"
            )

            rotulos = rotulos.cpu().tolist()
            previsoes = previsoes.cpu().tolist()
            confiancas = confiancas.cpu().tolist()
            perdas = perdas.cpu().tolist()

            probabilidades_completas = (
                probabilidades.cpu().tolist()
            )

            for i, indice_registro in enumerate(
                indices.tolist()
            ):

                registro = registros[indice_registro]

                verdadeiro = rotulos[i]
                previsto = previsoes[i]

                resultados.append({
                    "experimento": args.experimento,
                    "semente": args.seed,
                    "melhor_epoca": melhor_epoca,
                    "id": registro.get("id", ""),
                    "caminho": registro["caminho"],
                    "split": registro["split"],
                    "classe_plantdoc_original":
                        registro.get("classe_plantdoc", ""),
                    "indice_verdadeiro": verdadeiro,
                    "classe_verdadeira": classes[verdadeiro],
                    "indice_previsto": previsto,
                    "classe_prevista": classes[previsto],
                    "confianca_top1": confiancas[i],

                    "probabilidades_json": json.dumps(
                        probabilidades_completas[i]
                    ),
                    "loss_individual": perdas[i],
                    "acerto": int(verdadeiro == previsto)
                })

            if (
                numero_lote % 25 == 0
                or numero_lote == len(loader)
            ):

                print(
                    f"  Processadas: "
                    f"{len(resultados)}/{total_esperado}",
                    flush=True
                )

    assert len(resultados) == total_esperado

    assert [
        r["caminho"] for r in resultados
    ] == [
        r["caminho"] for r in registros
    ]

    print("Inferencia concluida:", arquivo.name)

    return resultados


# =====================================================
# EXECUTAR AS DUAS AVALIACOES COMPLETAS
# =====================================================

PASTA_ORIGINAL = (
    Path("results/predicoes_avaliacao_20_epocas")
    / args.experimento
    / f"seed_{args.seed}"
)

with (
    PASTA_ORIGINAL / "metadados_avaliacao.json"
).open(encoding="utf-8") as f:

    metadados_originais = json.load(f)

assert metadados_originais["classes"] == classes

assert metadados_originais["melhor_epoca"] == melhor_epoca

assert metadados_originais["sha256_checkpoint"] == (
    sha256(CHECKPOINT)
)

assert metadados_originais["sha256_manifesto_interno"] == (
    sha256(MANIFESTOS / "interno_completo.csv")
)

assert metadados_originais["sha256_manifesto_externo"] == (
    sha256(MANIFESTOS / "externo_C.csv")
)

print("Rastreabilidade original: OK")

interno = avaliar(
    MANIFESTOS / "interno_completo.csv",
    total_esperado=8144,
    classes_esperadas=38,
    split_esperado="test"
)

externo = avaliar(
    MANIFESTOS / "externo_C.csv",
    total_esperado=222,
    classes_esperadas=27,
    split_esperado="external_test"
)


# =====================================================
# SALVAR PREVISOES
# =====================================================

def conferir_reproducao(nome, novas):

    antigas = ler_csv(
        PASTA_ORIGINAL / nome
    )

    assert len(antigas) == len(novas)

    divergencias = 0

    maior_diferenca = 0.0

    for antiga, nova in zip(antigas, novas):

        assert antiga["caminho"] == nova["caminho"]

        assert antiga["classe_verdadeira"] == (
            nova["classe_verdadeira"]
        )

        divergencias += int(
            antiga["classe_prevista"] !=
            nova["classe_prevista"]
        )

        diferenca = abs(
            float(antiga["confianca_top1"])
            - nova["confianca_top1"]
        )

        maior_diferenca = max(
            maior_diferenca,
            diferenca
        )

    print(
        nome,
        "| Divergencias Top-1:",
        divergencias
    )

    print(
        "Maior diferenca numerica:",
        maior_diferenca
    )

    return {
        "total": len(novas),
        "divergencias_top1": divergencias,
        "maior_diferenca_confianca": maior_diferenca,
    }


reproducao = {
    "interno": conferir_reproducao(
        "predicoes_interno.csv",
        interno
    ),
    "externo": conferir_reproducao(
        "predicoes_externo.csv",
        externo
    ),
}

SAIDA.mkdir(parents=True, exist_ok=False)

def salvar_csv(nome, resultados):

    caminho = SAIDA / nome

    with caminho.open(
        "x",
        encoding="utf-8",
        newline=""
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=list(resultados[0].keys())
        )

        escritor.writeheader()
        escritor.writerows(resultados)

    print(f"{nome}: {len(resultados)} registros")


salvar_csv("predicoes_interno.csv", interno)

salvar_csv("predicoes_externo.csv", externo)


# =====================================================
# RASTREABILIDADE DA AVALIACAO
# =====================================================

metadados = {
    "experimento": args.experimento,
    "semente": args.seed,
    "melhor_epoca": melhor_epoca,
    "arquitetura": "EfficientNet-B0",
    "num_classes_saida": 38,
    "classes": classes,
    "batch_size": BATCH_SIZE,
    "num_workers": NUM_WORKERS,
    "pytorch": torch.__version__,
    "gpu": torch.cuda.get_device_name(0),
    "checkpoint": str(CHECKPOINT),
    "sha256_checkpoint": sha256(CHECKPOINT),
    "sha256_manifesto_treinamento":
        config["sha256_manifesto"],
    "sha256_manifesto_interno":
        sha256(MANIFESTOS / "interno_completo.csv"),
    "sha256_manifesto_externo":
        sha256(MANIFESTOS / "externo_C.csv"),
    "pre_processamento": [
        "EXIF transpose",
        "RGB",
        "Resize(256)",
        "CenterCrop(224)",
        "ToTensor",
        "Normalize ImageNet"
    ],
    "data_augmentation": False,
    "restricao_classes_saida": False,

    "probabilidades_completas": True,

    "ordem_probabilidades": classes,

    "reproducao_avaliacao_original": reproducao,
    "total_interno": len(interno),
    "total_externo": len(externo)
}

with (SAIDA / "metadados_avaliacao.json").open(
    "x",
    encoding="utf-8"
) as f:

    json.dump(
        metadados,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\n" + "=" * 70)
print("AVALIACAO CONCLUIDA")
print("=" * 70)

print("Previsoes internas:", len(interno))
print("Previsoes externas:", len(externo))
print("Total:", len(interno) + len(externo))
print("Resultados salvos em:", SAIDA)

print("Nenhum checkpoint foi modificado.")
