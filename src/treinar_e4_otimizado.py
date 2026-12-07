"""Treino experimental do E4 com retomada em fronteiras de época."""

import csv
import fcntl
import hashlib
import json
import os
import random
import tempfile
import time
from pathlib import Path

from src.configuracao_e4 import MANIFESTO, argumentos, calendario, pasta_execucao, verificar_manifesto


def fingerprint_imagens(loaders):
    """Identifica os bytes de desenvolvimento usados nesta execução."""
    resultado = {}
    for nome, loader in loaders.items():
        combinado = hashlib.sha256()
        for registro in loader.dataset.registros:
            caminho = Path(registro["caminho"])
            with caminho.open("rb") as arquivo:
                digest = hashlib.file_digest(arquivo, "sha256")
            combinado.update(digest.digest())
        resultado[nome] = combinado.hexdigest()
    return resultado


def gravar_atomicamente(caminho, escrever, *, binario=False):
    modo = "wb" if binario else "w"
    opcoes = {} if binario else {"encoding": "utf-8", "newline": ""}
    with tempfile.NamedTemporaryFile(mode=modo, dir=caminho.parent, delete=False, **opcoes) as arquivo:
        temporario = Path(arquivo.name)
        try:
            escrever(arquivo)
            arquivo.flush()
            os.fsync(arquivo.fileno())
            os.replace(temporario, caminho)
        finally:
            temporario.unlink(missing_ok=True)


def gravar_json(caminho, dados):
    gravar_atomicamente(caminho, lambda arquivo: json.dump(dados, arquivo, indent=2, ensure_ascii=False))


def gravar_metricas(pasta, historico):
    def escrever(arquivo):
        escritor = csv.DictWriter(arquivo, fieldnames=list(historico[0]))
        escritor.writeheader()
        escritor.writerows(historico)

    gravar_atomicamente(pasta / "metricas.csv", escrever)


def configurar_blocos(modelo, abertos):
    modelo.train()
    for indice, bloco in enumerate(modelo.features):
        ativo = indice in abertos
        bloco.requires_grad_(ativo)
        bloco.train(ativo)


def loader_recuperavel(loader):
    from torch.utils.data import DataLoader

    # O sampler e o loader histórico compartilham o mesmo gerador.
    # Sem workers persistentes, as sementes dos subprocessos derivam dele a cada época.
    return DataLoader(
        loader.dataset, batch_size=loader.batch_size, sampler=loader.sampler,
        num_workers=loader.num_workers, pin_memory=loader.pin_memory,
        generator=loader.generator, worker_init_fn=loader.worker_init_fn,
        persistent_workers=False,
    )


def executar_epoca(modelo, loader, criterio, dispositivo, otimizador=None):
    import torch

    treinamento = otimizador is not None
    if not treinamento:
        modelo.eval()
    n_classes = modelo.classifier[1].out_features
    matriz = torch.zeros((n_classes, n_classes), dtype=torch.int64, device=dispositivo)
    perda_total = 0.0
    total = 0
    with torch.set_grad_enabled(treinamento):
        for imagens, rotulos in loader:
            imagens = imagens.to(dispositivo, non_blocking=True)
            rotulos = rotulos.to(dispositivo, non_blocking=True)
            if treinamento:
                otimizador.zero_grad(set_to_none=True)
            saidas = modelo(imagens)
            perda = criterio(saidas, rotulos)
            if not torch.isfinite(perda).item():
                raise RuntimeError("Loss inválida.")
            if treinamento:
                perda.backward()
                otimizador.step()
            indices = rotulos * n_classes + saidas.argmax(dim=1)
            matriz += torch.bincount(indices, minlength=n_classes**2).reshape(n_classes, n_classes)
            perda_total += perda.item() * imagens.size(0)
            total += imagens.size(0)

    matriz = matriz.cpu().float()
    acertos = matriz.diag()
    precisao = acertos / matriz.sum(dim=0).clamp(min=1)
    recall = acertos / matriz.sum(dim=1).clamp(min=1)
    f1 = 2 * precisao * recall / (precisao + recall).clamp(min=1e-12)
    return {
        "loss": perda_total / total,
        "acuracia": (acertos.sum() / matriz.sum().clamp(min=1)).item(),
        "precisao_macro": precisao.mean().item(),
        "recall_macro": recall.mean().item(),
        "f1_macro": f1.mean().item(),
    }


def capturar_rng(loaders, dispositivo):
    import numpy as np
    import torch

    return {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
        "cuda": torch.cuda.get_rng_state_all() if dispositivo.type == "cuda" else [],
        "loaders": {nome: loader.generator.get_state() for nome, loader in loaders.items()},
    }


def restaurar_rng(estado, loaders):
    import numpy as np
    import torch

    random.setstate(estado["python"])
    np.random.set_state(estado["numpy"])
    torch.set_rng_state(estado["torch"])
    if estado["cuda"]:
        torch.cuda.set_rng_state_all(estado["cuda"])
    for nome, loader in loaders.items():
        loader.generator.set_state(estado["loaders"][nome])


def atualizar_parada(parada, f1, epoca, etapas, opcoes):
    if not opcoes["early_stopping"] or epoca < max(etapas, default=1):
        return
    if f1 > parada["referencia"] + opcoes["early_min_delta"]:
        parada.update(referencia=f1, sem_melhora=0)
    else:
        parada["sem_melhora"] += 1
    parada["encerrado"] = parada["sem_melhora"] >= opcoes["early_patience"]


def treinar(pasta, opcoes, configuracao, modelo, loaders, dispositivo, *, retomar=False):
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
    scheduler = None
    if opcoes["scheduler"]:
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            otimizador, mode="max", factor=opcoes["lr_factor"], patience=opcoes["lr_patience"],
            min_lr=opcoes["min_lr"], threshold=0.0,
        )
    criterio_treino = nn.CrossEntropyLoss(label_smoothing=opcoes["label_smoothing"])
    criterio_val = nn.CrossEntropyLoss()

    recuperacao = pasta / "ultimo_checkpoint.pth"
    historico = []
    parada = {"referencia": float("-inf"), "sem_melhora": 0, "encerrado": False}
    melhor = None

    def salvar_melhor():
        gravar_atomicamente(pasta / "melhor_modelo.pth", lambda arquivo: torch.save(melhor, arquivo), binario=True)

    if retomar:
        estado = torch.load(recuperacao, map_location="cpu", weights_only=False)
        if estado["versao"] != 1 or estado["configuracao"] != configuracao:
            raise ValueError("O checkpoint não corresponde à configuração ou ao ambiente desta execução.")
        modelo.load_state_dict(estado["model_state_dict"])
        otimizador.load_state_dict(estado["optimizer_state_dict"])
        if scheduler is not None:
            scheduler.load_state_dict(estado["scheduler_state_dict"])
        historico = estado["historico"]
        if estado["epoca"] < 1 or [linha["epoca"] for linha in historico] != list(range(1, estado["epoca"] + 1)):
            raise ValueError("Histórico de retomada inconsistente.")
        if json.loads((pasta / "configuracao.json").read_text(encoding="utf-8")) != configuracao:
            raise ValueError("A configuração publicada difere da configuração do checkpoint.")
        parada = estado["early_stopping"]
        melhor = estado["melhor"]
        restaurar_rng(estado["rng"], loaders)
        salvar_melhor()
        gravar_metricas(pasta, historico)
    else:
        gravar_json(pasta / "configuracao.json", configuracao)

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
        if scheduler is not None:
            scheduler.step(f1)
        atualizar_parada(parada, f1, epoca, etapas, opcoes)
        estado = {
            "versao": 1,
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
        if novo_melhor:
            salvar_melhor()
        gravar_metricas(pasta, historico)
        print(f"Época {epoca}/{opcoes['epochs']} | blocos {abertos} | F1 macro val {f1:.6f}", flush=True)

    gravar_json(pasta / "resumo.json", {
        "epocas_executadas": len(historico),
        "motivo_encerramento": "early_stopping" if parada["encerrado"] else "limite_epocas",
        "melhor_epoca": melhor["epoca"],
        "melhor_f1_macro": melhor["metricas_validacao"]["f1_macro"],
        "metricas_melhor_validacao": melhor["metricas_validacao"],
    })


def main(argv=None):
    args, opcoes = argumentos(argv)
    pasta = pasta_execucao(args.run_id, opcoes["seed"])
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
    modelo = efficientnet_b0(weights=None if args.resume else EfficientNet_B0_Weights.IMAGENET1K_V1)
    if len(modelo.features) != 9:
        raise RuntimeError("Layout inesperado dos blocos EfficientNet-B0.")
    modelo.classifier[0].p = opcoes["dropout"]
    modelo.classifier[1] = nn.Linear(modelo.classifier[1].in_features, len(classes))
    modelo.to(dispositivo)

    if not args.resume:
        pasta.mkdir(parents=True, exist_ok=False)
    with (pasta / ".treino.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        treinar(pasta, opcoes, configuracao, modelo, loaders, dispositivo, retomar=args.resume)


if __name__ == "__main__":
    main()
