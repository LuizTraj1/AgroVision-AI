"""Avaliação parametrizável de checkpoints do E4, com saídas isoladas."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from src.configuracao_e4 import MANIFESTO, verificar_manifesto
from src.treinar_e4_otimizado import gravar_atomicamente, gravar_json

RAIZ_AVALIACAO = Path("results/avaliacoes_e4_otimizado")


def sha256(caminho):
    with caminho.open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def ler_registros(caminho):
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def validar_checkpoint(checkpoint, config, hash_manifesto, classes):
    if checkpoint["configuracao"] != config:
        raise ValueError("A configuração JSON difere da configuração do checkpoint.")
    if config["experimento"] != "augmentation_finetuning":
        raise ValueError("O checkpoint deve pertencer ao E4.")
    if config["sha256_manifesto"] != hash_manifesto:
        raise ValueError("O manifesto histórico não corresponde ao checkpoint.")
    if len(classes) != 38 or checkpoint["classes"] != classes or config["classes"] != classes:
        raise ValueError("As classes do checkpoint devem seguir a ordem do manifesto histórico.")
    if type(checkpoint["epoca"]) is not int or checkpoint["epoca"] < 1:
        raise ValueError("Época de seleção inválida.")


def selecionar_registros(historicos, candidatos, classes, split):
    internos = {
        Path(r["caminho"]).resolve(): r
        for r in historicos if r["split"] == split
    }
    caminhos_plantvillage = {Path(r["caminho"]).resolve() for r in historicos} if split == "external_test" else set()
    referencias = set()
    if not candidatos:
        raise ValueError("O recorte de avaliação está vazio.")
    for registro in candidatos:
        caminho = Path(registro["caminho"]).resolve()
        indice = int(registro["indice_classe"])
        if registro["split"] != split or not 0 <= indice < len(classes):
            raise ValueError(f"Partição ou índice incorreto: {caminho}.")
        if registro["classe_plantvillage"] != classes[indice] or caminho in referencias:
            raise ValueError(f"Rótulo incompatível ou caminho duplicado: {caminho}.")
        if split != "external_test":
            original = internos.get(caminho)
            if original is None or int(original["indice_classe"]) != indice:
                raise ValueError(f"Caminho ou rótulo fora da partição histórica: {caminho}.")
        elif caminho in caminhos_plantvillage:
            raise ValueError(f"Imagem PlantVillage no recorte externo: {caminho}.")
        referencias.add(caminho)
    return candidatos


def avaliar(modelo, loader, registros, classes, checkpoint, dispositivo, *, probabilidades_completas=False):
    import torch
    from torch.nn import functional as F

    inicio = 0
    config = checkpoint["configuracao"]
    modelo.eval()
    with torch.inference_mode():
        for imagens, rotulos in loader:
            logits = modelo(imagens.to(dispositivo))
            if logits.shape != (len(imagens), len(classes)) or not torch.isfinite(logits).all().item():
                raise RuntimeError("Saída inválida da EfficientNet-B0.")
            perdas = F.cross_entropy(logits, rotulos.to(dispositivo), reduction="none")
            probabilidades = logits.softmax(dim=1)
            confiancas, previsoes = probabilidades.max(dim=1)
            vetores = probabilidades.tolist() if probabilidades_completas else [None] * len(imagens)
            for verdadeiro, previsto, confianca, perda, vetor in zip(
                rotulos.tolist(), previsoes.tolist(), confiancas.tolist(), perdas.tolist(), vetores
            ):
                registro = registros[inicio]
                inicio += 1
                yield {
                    "experimento": config["experimento"],
                    "semente": config["semente"],
                    "melhor_epoca": checkpoint["epoca"],
                    "id": registro.get("id", ""),
                    "caminho": registro["caminho"],
                    "split": registro["split"],
                    "classe_plantdoc_original": registro.get("classe_plantdoc", ""),
                    "indice_verdadeiro": verdadeiro,
                    "classe_verdadeira": classes[verdadeiro],
                    "indice_previsto": previsto,
                    "classe_prevista": classes[previsto],
                    "confianca_top1": confianca,
                    **({"probabilidades_json": json.dumps(vetor)} if vetor is not None else {}),
                    "loss_individual": perda,
                    "acerto": int(verdadeiro == previsto),
                }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--config", type=Path, help="Padrão: configuracao.json junto ao checkpoint.")
    parser.add_argument("--eval-id", required=True)
    parser.add_argument("--split", choices=["val", "test", "external_test"], default="val")
    parser.add_argument("--manifest", type=Path, help="Manifesto de recorte. O padrão usa a partição histórica inteira.")
    parser.add_argument("--manifest-sha256", help="Hash de referência obrigatório para um manifesto de recorte.")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--full-probabilities", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.eval_id):
        parser.error("Identificador de avaliação inválido.")
    if args.batch_size < 1 or args.workers < 0:
        parser.error("Use batch positivo e workers não negativos.")
    if bool(args.manifest) != bool(args.manifest_sha256) or (args.split == "external_test" and not args.manifest):
        parser.error("Recortes e teste externo exigem --manifest e --manifest-sha256.")
    pasta = (RAIZ_AVALIACAO / args.eval_id).absolute()
    if pasta.resolve() != pasta or pasta.exists():
        parser.error("O destino já existe ou contém link simbólico.")

    hash_manifesto = verificar_manifesto()
    historicos = ler_registros(MANIFESTO)
    classes = sorted({r["classe_plantvillage"] for r in historicos})
    manifesto_avaliacao = args.manifest or MANIFESTO
    hash_avaliacao = sha256(manifesto_avaliacao) if args.manifest else hash_manifesto
    if args.manifest and hash_avaliacao != args.manifest_sha256:
        raise ValueError("O SHA-256 do manifesto de avaliação diverge da referência fornecida.")
    candidatos = ler_registros(args.manifest) if args.manifest else [r for r in historicos if r["split"] == args.split]
    registros = selecionar_registros(historicos, candidatos, classes, args.split)

    import torch
    from torch import nn
    from torch.utils.data import DataLoader
    from torchvision import transforms
    from torchvision.models import efficientnet_b0

    from src.dados_38_classes import DatasetPlantas

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA indisponível.")
    dispositivo = torch.device(args.device)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    hash_checkpoint = sha256(args.checkpoint)
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    config_path = args.config or args.checkpoint.with_name("configuracao.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    validar_checkpoint(checkpoint, config, hash_manifesto, classes)
    modelo = efficientnet_b0(weights=None)
    modelo.classifier[1] = nn.Linear(modelo.classifier[1].in_features, len(classes))
    modelo.load_state_dict(checkpoint["model_state_dict"], strict=True)
    modelo.to(dispositivo)
    transformacao = transforms.Compose([
        transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    loader = DataLoader(
        DatasetPlantas(registros, transformacao), batch_size=args.batch_size,
        shuffle=False, num_workers=args.workers, pin_memory=args.device == "cuda",
    )

    def escrever(arquivo):
        previsoes = avaliar(
            modelo, loader, registros, classes, checkpoint, dispositivo,
            probabilidades_completas=args.full_probabilities,
        )
        primeira = next(previsoes)
        escritor = csv.DictWriter(arquivo, fieldnames=list(primeira))
        escritor.writeheader()
        escritor.writerow(primeira)
        escritor.writerows(previsoes)

    nome = {"val": "validacao", "test": "interno", "external_test": "externo"}[args.split]
    pasta.mkdir(parents=True, exist_ok=False)
    gravar_atomicamente(pasta / f"predicoes_{nome}.csv", escrever)
    gravar_json(pasta / "metadados_avaliacao.json", {
        "checkpoint": str(args.checkpoint),
        "sha256_checkpoint": hash_checkpoint,
        "manifesto": str(manifesto_avaliacao),
        "sha256_manifesto_avaliacao": hash_avaliacao,
        "sha256_manifesto_treinamento": hash_manifesto,
        "classes": classes,
        "split": args.split,
        "total_imagens": len(registros),
        "semente": config["semente"],
        "melhor_epoca": checkpoint["epoca"],
        "device": args.device,
        "batch_size": args.batch_size,
        "num_workers": args.workers,
        "pytorch": str(torch.__version__),
        "probabilidades_completas": args.full_probabilities,
    })


if __name__ == "__main__":
    main()
