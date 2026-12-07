# ============================================================
# 1. IMPORTACOES
# ============================================================

import csv
import json
import random
import time
import hashlib
import argparse
from pathlib import Path

import numpy as np
import torch

from torch import nn, optim

from torchvision.models import (
    efficientnet_b0,
    EfficientNet_B0_Weights
)

from dados_14_plantas import criar_dataloaders


# ============================================================
# 2. CONFIGURACOES EXPERIMENTAIS
# ============================================================
parser = argparse.ArgumentParser(
    description="E5 - Identificacao vegetal - 14 plantas"
)

parser.add_argument(
    "--seed",
    type=int,
    default=42,
    choices=[42, 123, 2026],
    help="Semente experimental"
)

args = parser.parse_args()

SEMENTE = args.seed

NUM_EPOCAS = 20

BATCH_SIZE = 32

NUM_WORKERS = 2

LEARNING_RATE_CLASSIFICADOR = 0.001
LEARNING_RATE_BACKBONE = 0.0001

NUM_CLASSES = 14

USAR_AUMENTO = True

MANIFESTO = Path(
    "results/manifesto_plantvillage_14_plantas.csv"
)

PASTA_SAIDA = Path(
    f"results/experimentos_20_epocas/identificacao_vegetal/seed_{SEMENTE}"
)

# Proteger resultados contra sobrescrita
if PASTA_SAIDA.exists():
    raise FileExistsError(
        f"A pasta experimental ja existe: {PASTA_SAIDA}. "
        "Treinamento interrompido para evitar sobrescrita."
    )

PASTA_SAIDA.mkdir(
    parents=True,
    exist_ok=False
)

ARQUIVO_MODELO = PASTA_SAIDA / "melhor_modelo.pth"

ARQUIVO_METRICAS = PASTA_SAIDA / "metricas.csv"

ARQUIVO_CONFIG = PASTA_SAIDA / "configuracao.json"

ARQUIVO_RESUMO = PASTA_SAIDA / "resumo.json"


# ============================================================
# 3. REPRODUTIBILIDADE
# ============================================================

random.seed(SEMENTE)

np.random.seed(SEMENTE)

torch.manual_seed(SEMENTE)

torch.cuda.manual_seed_all(SEMENTE)

torch.backends.cudnn.deterministic = True

torch.backends.cudnn.benchmark = False


# ============================================================
# 4. DISPOSITIVO COMPUTACIONAL
# ============================================================

assert torch.cuda.is_available(), (
    "GPU indisponivel. Execute em um no computacional."
)

dispositivo = torch.device("cuda")

print("=" * 65)
print("EXPERIMENTO 5 - IDENTIFICACAO VEGETAL")
print("=" * 65)

print("GPU:", torch.cuda.get_device_name(0))

print("PyTorch:", torch.__version__)

print("CUDA:", torch.version.cuda)

print("Semente:", SEMENTE)


# ============================================================
# 5. CARREGAR DADOS
# ============================================================

loader_treino, loader_val, _, classes = criar_dataloaders(

    usar_aumento=USAR_AUMENTO,

    batch_size=BATCH_SIZE,

    num_workers=NUM_WORKERS,

    semente=SEMENTE

)

assert len(classes) == NUM_CLASSES

print("\nDADOS CARREGADOS")

print("Treinamento:", len(loader_treino.dataset))

print("Validacao:", len(loader_val.dataset))

print("Classes:", len(classes))


# ============================================================
# 6. CONFIGURAR EFFICIENTNET-B0
# ============================================================

modelo = efficientnet_b0(
    weights=EfficientNet_B0_Weights.DEFAULT
)

# Congelar todos os parametros originais
modelo.requires_grad_(False)

# Descongelar os dois ultimos modulos do backbone
assert len(modelo.features) == 9
for bloco in modelo.features[7:]:
    bloco.requires_grad_(True)

# Substituir classificador
modelo.classifier[1] = nn.Linear(
    1280,
    NUM_CLASSES
)

modelo = modelo.to(dispositivo)

total_parametros = sum(
    p.numel()
    for p in modelo.parameters()
)

parametros_treinaveis = sum(
    p.numel()
    for p in modelo.parameters()
    if p.requires_grad
)

print("\nMODELO CONFIGURADO")

print("Parametros totais:", total_parametros)

print("Parametros treinaveis:", parametros_treinaveis)

print(
    "Parametros congelados:",
    total_parametros - parametros_treinaveis
)


# ============================================================
# 7. FUNCAO DE PERDA E OTIMIZADOR
# ============================================================

criterio = nn.CrossEntropyLoss()

otimizador = optim.Adam([
    {"params": modelo.features[7:].parameters(),
     "lr": LEARNING_RATE_BACKBONE},
    {"params": modelo.classifier.parameters(),
     "lr": LEARNING_RATE_CLASSIFICADOR}
])

# Verificar que o otimizador inclui exatamente os parametros treinaveis
assert {id(p) for g in otimizador.param_groups for p in g["params"]} == {
    id(p) for p in modelo.parameters() if p.requires_grad
}


# ============================================================
# 8. REGISTRAR CONFIGURACAO EXPERIMENTAL
# ============================================================

hash_manifesto = hashlib.sha256(
    MANIFESTO.read_bytes()
).hexdigest()

configuracao = {

    "experimento": "identificacao_vegetal",

    "codigo_experimento": "E5",

    "tarefa": "classificacao_grupo_vegetal",

    "arquitetura": "EfficientNet-B0",

    "pesos_iniciais": "ImageNet",

    "semente": SEMENTE,

    "epocas": NUM_EPOCAS,

    "batch_size": BATCH_SIZE,

    "num_workers": NUM_WORKERS,

    "learning_rate_classificador": LEARNING_RATE_CLASSIFICADOR,

    "learning_rate_backbone": LEARNING_RATE_BACKBONE,

    "otimizador": "Adam",

    "funcao_perda": "CrossEntropyLoss",

    "data_augmentation": USAR_AUMENTO,

    "fine_tuning": True,
    
    "blocos_descongelados": [7, 8],
    "batchnorm_blocos_congelados": "eval",
    "batchnorm_blocos_descongelados": "train",

    "num_classes": NUM_CLASSES,

    "classes": classes,

    "parametros_totais": total_parametros,

    "parametros_treinaveis": parametros_treinaveis,

    "gpu": torch.cuda.get_device_name(0),

    "pytorch": torch.__version__,

    "cuda": torch.version.cuda,

    "manifesto": str(MANIFESTO),

    "sha256_manifesto": hash_manifesto,

    "criterio_selecao": "f1_macro_validacao",

    "cudnn_deterministic": True,

    "cudnn_benchmark": False

}

with ARQUIVO_CONFIG.open(
    "w",
    encoding="utf-8"
) as arquivo:

    json.dump(
        configuracao,
        arquivo,
        indent=4,
        ensure_ascii=False
    )


# ============================================================
# 9. CALCULAR METRICAS
# ============================================================

def calcular_metricas(matriz):

    matriz = matriz.float()

    verdadeiros_positivos = matriz.diag()

    total_reais = matriz.sum(dim=1)

    total_previstos = matriz.sum(dim=0)

    precisao = (
        verdadeiros_positivos
        / total_previstos.clamp(min=1)
    )

    recall = (
        verdadeiros_positivos
        / total_reais.clamp(min=1)
    )

    f1 = (

        2 * precisao * recall

        / (precisao + recall).clamp(min=1e-12)

    )

    acuracia = (

        verdadeiros_positivos.sum()

        / matriz.sum().clamp(min=1)

    )

    return {

        "acuracia": acuracia.item(),

        "precisao_macro": precisao.mean().item(),

        "recall_macro": recall.mean().item(),

        "f1_macro": f1.mean().item()

    }


# ============================================================
# 10. EXECUTAR UMA EPOCA
# ============================================================

def executar_epoca(loader, treinamento):

    if treinamento:

        modelo.train()

        # Preservar parametros e buffers dos modulos congelados
        modelo.features[:7].eval()

    else:

        modelo.eval()

    perda_total = 0.0

    total_imagens = 0

    matriz = torch.zeros(

        (NUM_CLASSES, NUM_CLASSES),

        dtype=torch.int64,

        device=dispositivo

    )

    with torch.set_grad_enabled(treinamento):

        for numero, (imagens, rotulos) in enumerate(
            loader,
            start=1
        ):

            imagens = imagens.to(
                dispositivo,
                non_blocking=True
            )

            rotulos = rotulos.to(
                dispositivo,
                non_blocking=True
            )

            if treinamento:

                otimizador.zero_grad(
                    set_to_none=True
                )

            saidas = modelo(imagens)

            perda = criterio(
                saidas,
                rotulos
            )

            if not torch.isfinite(perda).item():

                raise RuntimeError(
                    "Loss invalida encontrada."
                )

            if treinamento:

                perda.backward()

                otimizador.step()

            previsoes = saidas.argmax(dim=1)

            indices = (
                rotulos * NUM_CLASSES + previsoes
            )

            matriz += torch.bincount(

                indices,

                minlength=NUM_CLASSES ** 2

            ).reshape(
                NUM_CLASSES,
                NUM_CLASSES
            )

            quantidade = imagens.size(0)

            perda_total += (
                perda.item() * quantidade
            )

            total_imagens += quantidade

            if treinamento and numero % 100 == 0:

                print(

                    f"  Batch {numero}/{len(loader)}"

                    f" | Loss: {perda.item():.4f}",

                    flush=True

                )

    metricas = calcular_metricas(
        matriz.cpu()
    )

    metricas["loss"] = (
        perda_total / total_imagens
    )

    return metricas


# ============================================================
# 11. TREINAMENTO EXPERIMENTAL
# ============================================================

melhor_f1 = -1.0

melhor_epoca = 0

melhor_validacao = {}

inicio_total = time.perf_counter()

campos = [

    "epoca",

    "loss_treino",

    "acuracia_treino",

    "precisao_macro_treino",

    "recall_macro_treino",

    "f1_macro_treino",

    "loss_val",

    "acuracia_val",

    "precisao_macro_val",

    "recall_macro_val",

    "f1_macro_val",

    "tempo_segundos"

]

with ARQUIVO_METRICAS.open(
    "w",
    newline="",
    encoding="utf-8"
) as arquivo:

    escritor = csv.DictWriter(

        arquivo,

        fieldnames=campos

    )

    escritor.writeheader()

    for epoca in range(1, NUM_EPOCAS + 1):

        inicio_epoca = time.perf_counter()

        print("\n" + "=" * 65)

        print(f"EPOCA {epoca}/{NUM_EPOCAS}")

        print("=" * 65)

        treino = executar_epoca(

            loader_treino,

            treinamento=True

        )

        validacao = executar_epoca(

            loader_val,

            treinamento=False

        )

        torch.cuda.synchronize()

        tempo_epoca = (
            time.perf_counter() - inicio_epoca
        )

        registro = {

            "epoca": epoca,

            "loss_treino": treino["loss"],

            "acuracia_treino": treino["acuracia"],

            "precisao_macro_treino":
                treino["precisao_macro"],

            "recall_macro_treino":
                treino["recall_macro"],

            "f1_macro_treino":
                treino["f1_macro"],

            "loss_val": validacao["loss"],

            "acuracia_val": validacao["acuracia"],

            "precisao_macro_val":
                validacao["precisao_macro"],

            "recall_macro_val":
                validacao["recall_macro"],

            "f1_macro_val":
                validacao["f1_macro"],

            "tempo_segundos": tempo_epoca

        }

        escritor.writerow(registro)

        arquivo.flush()

        print("\nRESULTADOS DA EPOCA")

        print(
            f"Loss treino: {treino['loss']:.4f}"
        )

        print(
            f"Acuracia treino: "
            f"{treino['acuracia'] * 100:.2f}%"
        )

        print(
            f"F1 Macro treino: "
            f"{treino['f1_macro']:.4f}"
        )

        print(
            f"Loss validacao: "
            f"{validacao['loss']:.4f}"
        )

        print(
            f"Acuracia validacao: "
            f"{validacao['acuracia'] * 100:.2f}%"
        )

        print(
            f"F1 Macro validacao: "
            f"{validacao['f1_macro']:.4f}"
        )

        print(
            f"Tempo da epoca: "
            f"{tempo_epoca:.2f} segundos"
        )

        # Selecionar melhor modelo pela validacao
        if validacao["f1_macro"] > melhor_f1:

            melhor_f1 = validacao["f1_macro"]

            melhor_epoca = epoca

            melhor_validacao = validacao.copy()

            torch.save({

                "epoca": epoca,

                "model_state_dict": modelo.state_dict(),

                "optimizer_state_dict":
                    otimizador.state_dict(),

                "classes": classes,

                "configuracao": configuracao,

                "metricas_validacao": validacao

            }, ARQUIVO_MODELO)

            print("NOVO MELHOR MODELO SALVO")


# ============================================================
# 12. RESUMO FINAL
# ============================================================

tempo_total = (
    time.perf_counter() - inicio_total
)

resumo = {

    "melhor_epoca": melhor_epoca,

    "melhor_f1_macro": melhor_f1,

    "metricas_melhor_validacao":
        melhor_validacao,

    "tempo_total_segundos": tempo_total,

    "memoria_maxima_gpu_mib": (

        torch.cuda.max_memory_allocated()

        / 1024 ** 2

    )

}

with ARQUIVO_RESUMO.open(
    "w",
    encoding="utf-8"
) as arquivo:

    json.dump(
        resumo,
        arquivo,
        indent=4
    )

print("\n" + "=" * 65)

print("TREINAMENTO E5 - IDENTIFICACAO VEGETAL CONCLUIDO")

print("=" * 65)

print("Melhor epoca:", melhor_epoca)

print(f"Melhor F1 Macro: {melhor_f1:.4f}")

print(
    f"Tempo total: {tempo_total / 60:.2f} minutos"
)

print("Melhor modelo:", ARQUIVO_MODELO)

print("Metricas:", ARQUIVO_METRICAS)

print("Configuracao:", ARQUIVO_CONFIG)

print("Resumo:", ARQUIVO_RESUMO)