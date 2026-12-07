import csv
import json
import math
import hashlib
from pathlib import Path

import torch
from torch import nn
from torchvision.models import efficientnet_b0


BASE = Path("results/experimentos")

MANIFESTO = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

EXPERIMENTOS = [
    "baseline",
    "augmentation",
    "finetuning",
    "augmentation_finetuning"
]

SEMENTES = [42, 123, 2026]

HASH_MANIFESTO = hashlib.sha256(
    MANIFESTO.read_bytes()
).hexdigest()

with MANIFESTO.open(encoding="utf-8") as f:
    manifesto = list(csv.DictReader(f))

indice_classes = {
    int(r["indice_classe"]): r["classe_plantvillage"]
    for r in manifesto
}

assert set(indice_classes) == set(range(38))

classes_esperadas = [
    indice_classes[i] for i in range(38)
]

# Criar arquitetura sem baixar pesos ImageNet.
modelo = efficientnet_b0(weights=None)

modelo.classifier[1] = nn.Linear(
    modelo.classifier[1].in_features,
    38
)

modelo.eval()

assert sum(
    p.numel() for p in modelo.parameters()
) == 4056226

aprovados = 0

hashes_classificadores = set()

print("=" * 70)
print("VALIDACAO DOS 12 CHECKPOINTS")
print("=" * 70)

for experimento in EXPERIMENTOS:

    print("\n" + "=" * 70)
    print("EXPERIMENTO:", experimento)
    print("=" * 70)

    for semente in SEMENTES:

        pasta = BASE / experimento / f"seed_{semente}"

        with (pasta / "configuracao.json").open(
            encoding="utf-8"
        ) as f:
            config = json.load(f)

        with (pasta / "metricas.csv").open(
            encoding="utf-8"
        ) as f:
            metricas = list(csv.DictReader(f))

        with (pasta / "resumo.json").open(
            encoding="utf-8"
        ) as f:
            resumo = json.load(f)

        checkpoint = torch.load(
            pasta / "melhor_modelo.pth",
            map_location="cpu"
        )

        # =============================================
        # VERIFICAR ESTRUTURA
        # =============================================

        campos = {
            "epoca",
            "model_state_dict",
            "optimizer_state_dict",
            "classes",
            "configuracao",
            "metricas_validacao"
        }

        assert campos <= set(checkpoint)

        # =============================================
        # VERIFICAR CONFIGURACAO
        # =============================================

        assert config["semente"] == semente

        assert config["experimento"] == experimento

        assert config["sha256_manifesto"] == HASH_MANIFESTO

        assert checkpoint["configuracao"] == config

        assert list(checkpoint["classes"]) == classes_esperadas

        assert list(config["classes"]) == classes_esperadas

        # =============================================
        # CARREGAR OS PESOS
        # =============================================

        modelo.load_state_dict(
            checkpoint["model_state_dict"],
            strict=True
        )

        for nome, tensor in modelo.state_dict().items():

            if tensor.is_floating_point():

                assert torch.isfinite(tensor).all(), (
                    f"NaN ou Inf encontrado: {nome}"
                )

        peso_classificador = (
            modelo.classifier[1].weight
            .detach()
            .cpu()
            .contiguous()
            .numpy()
            .tobytes()
        )

        hash_classificador = hashlib.sha256(
            peso_classificador
        ).hexdigest()

        hashes_classificadores.add(hash_classificador)

        # =============================================
        # VERIFICAR HISTORICO DE TREINAMENTO
        # =============================================

        assert len(metricas) == 10

        assert [
            int(r["epoca"]) for r in metricas
        ] == list(range(1, 11))

        for registro in metricas:

            for campo, valor in registro.items():

                assert math.isfinite(float(valor)), (
                    f"Metrica invalida: {campo}"
                )

        melhor_f1 = max(
            float(r["f1_macro_val"])
            for r in metricas
        )

        epoca_checkpoint = int(checkpoint["epoca"])

        registro_checkpoint = next(
            r for r in metricas
            if int(r["epoca"]) == epoca_checkpoint
        )

        assert math.isclose(
            float(registro_checkpoint["f1_macro_val"]),
            melhor_f1,
            rel_tol=1e-7,
            abs_tol=1e-8
        ), "Checkpoint nao corresponde ao maior F1 Macro."

        # =============================================
        # TESTE DE INFERENCIA
        # =============================================

        with torch.no_grad():

            entrada = torch.zeros(1, 3, 224, 224)

            saida = modelo(entrada)

        assert saida.shape == (1, 38)

        assert torch.isfinite(saida).all()

        # =============================================
        # APRESENTAR RESULTADOS
        # =============================================

        print(f"\nSEMENTE: {semente}")
        print("  Estrutura: OK")
        print("  Configuracao: OK")
        print("  Ordem das classes: OK")
        print("  Pesos: OK")
        print("  Historico: OK")
        print("  Selecao por F1 Macro: OK")
        print("  Inferencia: OK")

        print("  Melhor epoca:", epoca_checkpoint)

        print(
            "  Acuracia validacao:",
            f'{float(registro_checkpoint["acuracia_val"]):.6f}'
        )

        print(
            "  Precisao macro:",
            f'{float(registro_checkpoint["precisao_macro_val"]):.6f}'
        )

        print(
            "  Recall macro:",
            f'{float(registro_checkpoint["recall_macro_val"]):.6f}'
        )

        print("  F1 Macro:", f"{melhor_f1:.6f}")

        print(
            "  Loss validacao:",
            f'{float(registro_checkpoint["loss_val"]):.6f}'
        )

        print("  Hash classificador:", hash_classificador[:16])

        print("  Resumo:", resumo)

        print("  STATUS: APROVADO")

        aprovados += 1

        del checkpoint

print("\n" + "=" * 70)
print("RESULTADO GERAL")
print("=" * 70)

print("Checkpoints esperados: 12")
print("Checkpoints aprovados:", aprovados)

print(
    "Classificadores distintos:",
    len(hashes_classificadores)
)

assert aprovados == 12
assert len(hashes_classificadores) == 12

print("\nTodas as validacoes foram aprovadas.")
print("Nenhum arquivo foi modificado.")
