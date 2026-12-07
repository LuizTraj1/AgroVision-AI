"""E4 R03 com schedulers e extensão isolada de execuções concluídas."""

import fcntl
import hashlib
import json
import random
import time

from src.configuracao_e4 import MANIFESTO, calendario, verificar_manifesto
from src.configuracao_e4_r03 import RAIZ_R03, argumentos, validar_extensao, tipo_scheduler
from src.treinar_e4_otimizado import (
    atualizar_parada, capturar_rng, configurar_blocos, executar_epoca,
    fingerprint_imagens, gravar_atomicamente, gravar_json, gravar_metricas,
    loader_recuperavel, restaurar_rng,
)


def construir_scheduler(otimizador, opcoes):
    from torch.optim import lr_scheduler

    tipo = tipo_scheduler(opcoes)
    if tipo == "plateau":
        return lr_scheduler.ReduceLROnPlateau(
            otimizador, mode="max", factor=opcoes["lr_factor"], patience=opcoes["lr_patience"],
            min_lr=opcoes["min_lr"], threshold=0.0,
        )
    if tipo == "cosine":
        return lr_scheduler.CosineAnnealingLR(
            otimizador, T_max=opcoes["cosine_t_max"], eta_min=opcoes["min_lr"],
        )
    return None


def carregar_origem(caminho):
    import torch

    with caminho.open("rb") as arquivo:
        digest = hashlib.file_digest(arquivo, "sha256").hexdigest()
        arquivo.seek(0)
        estado = torch.load(arquivo, map_location="cpu", weights_only=False)
    return estado, {"checkpoint": str(caminho), "sha256": digest, "epoca": estado["epoca"]}


def treinar(pasta, opcoes, configuracao, modelo, loaders, dispositivo, *, retomar=False, origem=None, ativar_plateau=False):
    import torch
    from torch import nn, optim

    etapas = calendario(opcoes["unfreeze"], opcoes["epochs"])
    futuros = sorted(indice for blocos in etapas.values() for indice in blocos)
    grupos = []
    if futuros:
        grupos.append({
            "params": [param for indice in futuros for param in modelo.features[indice].parameters()],
            "lr": opcoes["backbone_lr"],
            "nome": "backbone",
        })
    grupos.append({
        "params": list(modelo.classifier.parameters()),
        "lr": opcoes["head_lr"],
        "nome": "classificador",
    })
    classe_otimizador = {"Adam": optim.Adam, "AdamW": optim.AdamW}[opcoes["optimizer"]]
    otimizador = classe_otimizador(grupos, weight_decay=opcoes["weight_decay"])
    scheduler = None if ativar_plateau else construir_scheduler(otimizador, opcoes)
    criterio_treino = nn.CrossEntropyLoss(label_smoothing=opcoes["label_smoothing"])
    criterio_val = nn.CrossEntropyLoss()

    recuperacao = pasta / "ultimo_checkpoint.pth"
    historico = []
    parada = {"referencia": float("-inf"), "sem_melhora": 0, "encerrado": False}
    melhor = None

    def salvar_melhor():
        gravar_atomicamente(pasta / "melhor_modelo.pth", lambda arquivo: torch.save(melhor, arquivo), binario=True)

    estado = origem
    if retomar:
        estado = torch.load(recuperacao, map_location="cpu", weights_only=False)
        if estado["versao"] != 3 or estado["configuracao"] != configuracao:
            raise ValueError("Checkpoint incompatível com esta execução R03.")
        if json.loads((pasta / "configuracao.json").read_text(encoding="utf-8")) != configuracao:
            raise ValueError("A configuração publicada difere da configuração do checkpoint.")
    elif origem is not None:
        validar_extensao(origem, configuracao, ativar_plateau=ativar_plateau)

    if estado is not None:
        historico = estado["historico"]
        if estado["epoca"] < 1 or [linha["epoca"] for linha in historico] != list(range(1, estado["epoca"] + 1)):
            raise ValueError("Histórico de retomada inconsistente.")
        scheduler_salvo = estado["scheduler_state_dict"]
        if (scheduler is None) != (scheduler_salvo is None):
            raise ValueError("O estado do scheduler não corresponde à configuração.")
        if tipo_scheduler(opcoes) == "cosine" and scheduler_salvo["T_max"] != opcoes["cosine_t_max"]:
            raise ValueError("O horizonte cosine deve ser preservado.")
        modelo.load_state_dict(estado["model_state_dict"], strict=True)
        otimizador.load_state_dict(estado["optimizer_state_dict"])
        if ativar_plateau:
            scheduler = construir_scheduler(otimizador, opcoes)
        elif scheduler is not None:
            scheduler.load_state_dict(scheduler_salvo)
        parada = estado["early_stopping"]
        melhor = estado["melhor"] | {"configuracao": configuracao}
        restaurar_rng(estado["rng"], loaders)

    if not retomar:
        gravar_json(pasta / "configuracao.json", configuracao)
    if origem is not None:
        ponto_inicial = estado | {
            "versao": 3, "configuracao": configuracao, "melhor": melhor,
            "scheduler_state_dict": scheduler.state_dict() if scheduler is not None else None,
        }
        gravar_atomicamente(recuperacao, lambda arquivo: torch.save(ponto_inicial, arquivo), binario=True)
    if estado is not None:
        salvar_melhor()
        gravar_metricas(pasta, historico)

    ultima_epoca = len(historico)
    for epoca in range(ultima_epoca + 1, opcoes["epochs"] + 1):
        if parada["encerrado"]:
            break
        inicio = time.perf_counter()
        abertos = sorted(indice for inicio_bloco, blocos in etapas.items() if inicio_bloco <= epoca for indice in blocos)
        configurar_blocos(modelo, abertos)
        taxas = {grupo["nome"]: grupo["lr"] for grupo in otimizador.param_groups}
        treino = executar_epoca(modelo, loaders["treino"], criterio_treino, dispositivo, otimizador)
        validacao = executar_epoca(modelo, loaders["val"], criterio_val, dispositivo)
        f1 = validacao["f1_macro"]
        historico.append({
            "epoca": epoca,
            **{f"{nome}_treino": valor for nome, valor in treino.items()},
            **{f"{nome}_val": valor for nome, valor in validacao.items()},
            "tempo_segundos": time.perf_counter() - inicio,
            "blocos_treinaveis": ",".join(map(str, abertos)),
            "lr_classificador": taxas["classificador"],
            "lr_backbone": taxas.get("backbone"),
        })
        novo_melhor = melhor is None or f1 > melhor["metricas_validacao"]["f1_macro"]
        if novo_melhor:
            melhor = {
                "epoca": epoca,
                "model_state_dict": {nome: tensor.detach().to("cpu", copy=True) for nome, tensor in modelo.state_dict().items()},
                "classes": configuracao["classes"],
                "configuracao": configuracao,
                "metricas_validacao": validacao,
            }
        if tipo_scheduler(opcoes) == "plateau":
            scheduler.step(f1)
        elif scheduler is not None:
            scheduler.step()
        atualizar_parada(parada, f1, epoca, etapas, opcoes)
        estado = {
            "versao": 3,
            "epoca": epoca,
            "model_state_dict": modelo.state_dict(),
            "optimizer_state_dict": otimizador.state_dict(),
            "scheduler_state_dict": scheduler.state_dict() if scheduler is not None else None,
            "early_stopping": parada,
            "rng": capturar_rng(loaders, dispositivo),
            "historico": historico,
            "melhor": melhor,
            "configuracao": configuracao,
        }
        gravar_atomicamente(recuperacao, lambda arquivo: torch.save(estado, arquivo), binario=True)
        if novo_melhor or epoca == ultima_epoca + 1:
            salvar_melhor()
        gravar_metricas(pasta, historico)
        print(f"Época {epoca}/{opcoes['epochs']} | blocos {abertos} | F1 macro val {f1:.6f}", flush=True)

    gravar_json(pasta / "resumo.json", {
        "epocas_executadas": len(historico),
        "motivo_encerramento": "early_stopping" if parada["encerrado"] else "limite_epocas",
        "tempo_total_segundos": sum(linha["tempo_segundos"] for linha in historico),
        "tempo_segmento_segundos": sum(
            linha["tempo_segundos"] for linha in historico[configuracao.get("origem_extensao", {}).get("epoca", 0):]
        ),
        "melhor_epoca": melhor["epoca"],
        "melhor_f1_macro": melhor["metricas_validacao"]["f1_macro"],
        "metricas_melhor_validacao": melhor["metricas_validacao"],
    })


def main(argv=None):
    args, opcoes = argumentos(argv)
    pasta = (RAIZ_R03 / args.run_id / f"seed_{opcoes['seed']}").absolute()
    if pasta.resolve() != pasta:
        raise ValueError("O destino contém link simbólico.")
    if args.resume:
        if not (pasta / "ultimo_checkpoint.pth").is_file():
            raise FileNotFoundError(f"Checkpoint de retomada ausente em {pasta}.")
    elif pasta.exists():
        raise FileExistsError(f"Execução já existe: {pasta}.")
    sha256 = verificar_manifesto()

    import numpy as np
    import torch
    import torchvision
    from torch import nn
    from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

    from src.dados_38_classes import criar_dataloaders

    dispositivo = torch.device(opcoes["device"])
    if dispositivo.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA indisponível. Selecione --device cpu para execução em CPU.")
    semente = opcoes["seed"]
    random.seed(semente)
    np.random.seed(semente)
    torch.manual_seed(semente)
    torch.cuda.manual_seed_all(semente)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False

    treino, val, _, classes = criar_dataloaders(
        usar_aumento=True, batch_size=opcoes["batch_size"], num_workers=opcoes["workers"], semente=semente,
    )
    loaders = {"treino": loader_recuperavel(treino), "val": loader_recuperavel(val)}
    configuracao = {
        "run_id": args.run_id,
        "experimento": "augmentation_finetuning",
        "arquitetura": "EfficientNet-B0",
        "pesos_iniciais": "IMAGENET1K_V1",
        "semente": semente,
        "classes": classes,
        "num_classes": len(classes),
        "manifesto": str(MANIFESTO),
        "sha256_manifesto": sha256,
        "sha256_imagens_por_split": fingerprint_imagens(loaders),
        "criterio_selecao": "f1_macro_validacao",
        "persistent_workers": False,
        "parametros": opcoes,
        "pytorch": str(torch.__version__),
        "torchvision": str(torchvision.__version__),
        "cuda": torch.version.cuda,
        "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())] if dispositivo.type == "cuda" else [],
        "threads_torch": torch.get_num_threads(),
    }
    configuracao["fase"] = "R03"
    origem = None
    if args.extend_from:
        origem, linhagem = carregar_origem(args.extend_from)
        validar_extensao(origem, configuracao, ativar_plateau=args.activate_plateau_on_extension)
        if args.activate_plateau_on_extension:
            linhagem["mudanca_protocolo"] = {
                "epoca_inicio": origem["epoca"] + 1,
                "de": "taxa_fixa",
                "para": "ReduceLROnPlateau",
                "metrica": "f1_macro_validacao",
                "referencia_inicial": "primeira_validacao_apos_ativacao",
            }
        configuracao["origem_extensao"] = linhagem
    elif args.resume:
        anterior = json.loads((pasta / "configuracao.json").read_text(encoding="utf-8"))
        if "origem_extensao" in anterior:
            configuracao["origem_extensao"] = anterior["origem_extensao"]
    modelo = efficientnet_b0(
        weights=None if args.resume or origem is not None else EfficientNet_B0_Weights.IMAGENET1K_V1,
    )
    if len(modelo.features) != 9:
        raise RuntimeError("Layout inesperado dos blocos EfficientNet-B0.")
    modelo.classifier[0].p = opcoes["dropout"]
    modelo.classifier[1] = nn.Linear(modelo.classifier[1].in_features, len(classes))
    modelo.to(dispositivo)

    if not args.resume:
        pasta.mkdir(parents=True, exist_ok=False)
    with (pasta / ".treino.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        treinar(
            pasta, opcoes, configuracao, modelo, loaders, dispositivo,
            retomar=args.resume, origem=origem, ativar_plateau=args.activate_plateau_on_extension,
        )


if __name__ == "__main__":
    main()
