"""Argumentos e verificação dos dados do E4 experimental."""

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

MANIFESTO = Path("results/manifesto_plantvillage_38_classes.csv")
SHA256_MANIFESTO = "77ec78ae4ec80dce342746bc6d9a0bd5ce370f916531c1f7de810f9a5daacc63"
RAIZ_SAIDA = Path("results/otimizacao_e4")

PADROES = {
    "epochs": 10,
    "seed": 42,
    "batch_size": 32,
    "workers": 2,
    "head_lr": 0.001,
    "backbone_lr": 0.0001,
    "unfreeze": "1:7,8",
    "optimizer": "Adam",
    "weight_decay": 0.0,
    "dropout": 0.2,
    "label_smoothing": 0.0,
    "scheduler": False,
    "lr_patience": 2,
    "lr_factor": 0.5,
    "min_lr": 0.0,
    "early_stopping": False,
    "early_patience": 4,
    "early_min_delta": 0.0,
    "device": "cuda",
}


def calendario(texto, epocas):
    """Mapeia cada época de abertura aos novos índices de features."""
    etapas = {}
    vistos = set()
    if texto == "":
        return etapas
    for etapa in texto.split(";"):
        epoca, blocos = etapa.split(":")
        epoca = int(epoca)
        indices = tuple(int(bloco) for bloco in blocos.split(","))
        if not max(etapas, default=0) < epoca <= epocas:
            raise ValueError("As épocas de abertura devem ser crescentes e caber no orçamento.")
        if len(set(indices)) != len(indices) or vistos.intersection(indices):
            raise ValueError("Cada bloco pode ser aberto apenas uma vez.")
        if any(not 0 <= indice <= 8 for indice in indices):
            raise ValueError("Use índices de features entre 0 e 8.")
        etapas[epoca] = indices
        vistos.update(indices)
    return etapas


def argumentos(argv=None):
    parser = argparse.ArgumentParser(description="Treinamento recuperável do E4.")
    parser.add_argument("--config", type=Path, help="Arquivo JSON com parâmetros.")
    parser.add_argument("--run-id", required=True, help="Identificador exclusivo sob results/otimizacao_e4.")
    parser.add_argument("--resume", action="store_true", help="Retomar a execução com os mesmos parâmetros.")
    for nome, valor in PADROES.items():
        opcao = "--" + nome.replace("_", "-")
        if isinstance(valor, bool):
            parser.add_argument(opcao, action=argparse.BooleanOptionalAction, default=None)
        else:
            parser.add_argument(opcao, type=type(valor), default=None)
    args = parser.parse_args(argv)
    opcoes = PADROES.copy()
    try:
        if args.config:
            arquivo = json.loads(args.config.read_text(encoding="utf-8"))
            if not isinstance(arquivo, dict):
                raise ValueError("A configuração deve ser um objeto JSON.")
            for chave, valor in arquivo.items():
                if chave not in PADROES:
                    raise ValueError(f"Parâmetro desconhecido: {chave}.")
                tipo = type(PADROES[chave])
                if type(valor) is not tipo and not (tipo is float and type(valor) is int):
                    raise ValueError(f"Tipo inválido para {chave}.")
                opcoes[chave] = valor
        opcoes.update({nome: getattr(args, nome) for nome in PADROES if getattr(args, nome) is not None})
        validar(opcoes, args.run_id)
    except (OSError, ValueError) as erro:
        parser.error(str(erro))
    return args, opcoes


def validar(opcoes, run_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run_id):
        raise ValueError("Identificador inválido.")
    if not 1 <= opcoes["epochs"] <= 100 or not 0 <= opcoes["seed"] < 2**32:
        raise ValueError("Use 1 a 100 épocas e uma semente entre 0 e 2³²−1.")
    if opcoes["batch_size"] < 1 or opcoes["workers"] < 0:
        raise ValueError("Batch size deve ser positivo e workers deve ser não negativo.")
    if opcoes["optimizer"] not in ("Adam", "AdamW") or opcoes["device"] not in ("cpu", "cuda"):
        raise ValueError("Use Adam ou AdamW e dispositivo cpu ou cuda.")
    for nome, padrao in PADROES.items():
        if type(padrao) is float and not math.isfinite(opcoes[nome]):
            raise ValueError(f"{nome} deve ser finito.")
    if min(opcoes["head_lr"], opcoes["backbone_lr"]) <= 0:
        raise ValueError("Learning rates devem ser positivos.")
    if not 0 <= opcoes["dropout"] < 1 or not 0 <= opcoes["label_smoothing"] <= 1:
        raise ValueError("Dropout deve estar em [0, 1) e label smoothing em [0, 1].")
    if min(opcoes["weight_decay"], opcoes["early_min_delta"], opcoes["min_lr"]) < 0:
        raise ValueError("Weight decay, delta mínimo e piso de taxa devem ser não negativos.")
    if opcoes["min_lr"] > min(opcoes["head_lr"], opcoes["backbone_lr"]):
        raise ValueError("O piso do scheduler não pode exceder as taxas iniciais.")
    if opcoes["lr_patience"] < 0 or opcoes["early_patience"] < 1 or not 0 < opcoes["lr_factor"] < 1:
        raise ValueError("Paciência ou fator de redução inválido.")
    calendario(opcoes["unfreeze"], opcoes["epochs"])


def verificar_manifesto(caminho=MANIFESTO, esperado=SHA256_MANIFESTO):
    real = hashlib.sha256(caminho.read_bytes()).hexdigest()
    if real != esperado:
        raise ValueError(f"SHA-256 incompatível em {caminho}: esperado {esperado}, encontrado {real}.")
    return real


def pasta_execucao(run_id, seed):
    raiz = RAIZ_SAIDA.absolute()
    pasta = raiz / run_id / f"seed_{seed}"
    if pasta.resolve() != pasta:
        raise ValueError("O destino de saída contém um link simbólico.")
    return pasta
