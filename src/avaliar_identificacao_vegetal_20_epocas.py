import argparse
import csv
import json
import hashlib
from pathlib import Path

import torch

from PIL import Image
from torch.utils.data import Dataset, DataLoader

from app.inferencia import preparar_imagem

from app.identificacao_vegetal import (
    carregar_identificador,
    CLASSES_PLANTAS,
    SHA256_MANIFESTO,
)


MANIFESTO_INTERNO = Path(
    "results/manifesto_plantvillage_14_plantas.csv"
)

MANIFESTO_EXTERNO = Path(
    "results/manifesto_plantdoc_14_plantas.csv"
)


class DatasetAvaliacao(Dataset):

    def __init__(self, registros):

        self.registros = registros

    def __len__(self):

        return len(self.registros)

    def __getitem__(self, indice):

        item = self.registros[indice]

        with Image.open(item["caminho"]) as imagem:

            tensor = preparar_imagem(imagem).squeeze(0)

        return tensor, indice


def carregar_registros(caminho, split, quantidade):

    with caminho.open(encoding="utf-8") as arquivo:

        registros = [
            item for item in csv.DictReader(arquivo)
            if item["split"] == split
        ]

    assert len(registros) == quantidade

    assert len({
        item["caminho"] for item in registros
    }) == quantidade

    for item in registros:

        assert CLASSES_PLANTAS[
            int(item["indice_planta"])
        ] == item["classe_planta"]

    return registros


def calcular_metricas(matriz, predicoes):

    total = matriz.sum().item()

    metricas_classes = []

    for indice, classe in enumerate(CLASSES_PLANTAS):

        vp = matriz[indice, indice].item()

        suporte = matriz[indice, :].sum().item()

        total_previsto = matriz[:, indice].sum().item()

        precisao = (
            vp / total_previsto
            if total_previsto else 0.0
        )

        recall = vp / suporte if suporte else 0.0

        f1 = (
            2 * precisao * recall / (precisao + recall)
            if precisao + recall else 0.0
        )

        metricas_classes.append({
            "classe": classe,
            "suporte": suporte,
            "total_previsto": total_previsto,
            "precisao": precisao,
            "recall": recall,
            "f1": f1,
        })

    presentes = [
        item for item in metricas_classes
        if item["suporte"] > 0
    ]

    return {
        "total_imagens": total,
        "classes_referencia_presentes": len(presentes),
        "acuracia": matriz.diag().sum().item() / total,
        "acuracia_top3": sum(
            item["acerto_top3"] for item in predicoes
        ) / total,
        "precisao_macro": sum(
            item["precisao"] for item in presentes
        ) / len(presentes),
        "recall_macro": sum(
            item["recall"] for item in presentes
        ) / len(presentes),
        "f1_macro": sum(
            item["f1"] for item in presentes
        ) / len(presentes),
        "metricas_por_classe": metricas_classes,
        "ordem_classes": CLASSES_PLANTAS,
        "matriz_confusao": matriz.tolist(),
    }


@torch.inference_mode()
def avaliar(
    modelo,
    registros,
    dispositivo,
    nome_conjunto,
    semente
):

    loader = DataLoader(
        DatasetAvaliacao(registros),
        batch_size=32,
        shuffle=False,
        num_workers=0,
        pin_memory=dispositivo.type == "cuda"
    )

    matriz = torch.zeros(
        (14, 14),
        dtype=torch.int64
    )

    predicoes = []

    for batch, (imagens, indices) in enumerate(
        loader, start=1
    ):

        imagens = imagens.to(dispositivo)

        logits = modelo(imagens)

        assert logits.shape == (len(indices), 14)

        assert torch.isfinite(logits).all().item()

        probabilidades = torch.softmax(
            logits, dim=1
        ).cpu()

        valores, previstos = probabilidades.topk(
            3, dim=1
        )

        for posicao, indice in enumerate(
            indices.tolist()
        ):

            item = registros[indice]

            verdadeiro = int(item["indice_planta"])

            previsto = int(previstos[posicao, 0])

            top3 = previstos[posicao].tolist()

            matriz[verdadeiro, previsto] += 1

            predicoes.append({
                "codigo": "E5",
                "semente": semente,
                "conjunto": nome_conjunto,
                "caminho": item["caminho"],
                "classe_original": item.get(
                    "classe_plantdoc_original",
                    item.get("classe_plantvillage", "")
                ),
                "indice_verdadeiro": verdadeiro,
                "grupo_verdadeiro": CLASSES_PLANTAS[
                    verdadeiro
                ],
                "indice_previsto": previsto,
                "grupo_previsto": CLASSES_PLANTAS[
                    previsto
                ],
                "confianca_top1": float(
                    valores[posicao, 0]
                ),
                "acerto_top1": int(
                    previsto == verdadeiro
                ),
                "acerto_top3": int(
                    verdadeiro in top3
                ),
                "probabilidades_json": json.dumps(
                    probabilidades[posicao].tolist()
                ),
            })

        if batch % 25 == 0 or batch == len(loader):

            print(
                nome_conjunto,
                f"| Batch {batch}/{len(loader)}",
                flush=True
            )

    assert len(predicoes) == len(registros)

    metricas = calcular_metricas(
        matriz, predicoes
    )

    return predicoes, metricas


def salvar_csv(caminho, registros):

    with caminho.open(
        "x",
        encoding="utf-8",
        newline=""
    ) as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=list(registros[0])
        )

        escritor.writeheader()
        escritor.writerows(registros)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seed",
        type=int,
        required=True,
        choices=[42, 123, 2026]
    )

    parser.add_argument(
        "--device",
        choices=["cpu", "cuda"],
        default="cuda"
    )

    args = parser.parse_args()

    dispositivo = torch.device(args.device)

    if args.device == "cuda":

        assert torch.cuda.is_available()

    sha256 = hashlib.sha256(
        MANIFESTO_INTERNO.read_bytes()
    ).hexdigest()

    assert sha256 == SHA256_MANIFESTO

    pasta = (
        Path("results/avaliacao_identificacao_vegetal_20_epocas")
        / f"seed_{args.seed}"
    )

    if pasta.exists():

        raise FileExistsError(pasta)

    # Utilizar exclusivamente o E5 de 20 epocas.
    import app.identificacao_vegetal as identificacao

    identificacao.DIRETORIO_E5 = Path(
        "results/experimentos_20_epocas/identificacao_vegetal"
    ).resolve()

    pasta_modelo = (
        identificacao.DIRETORIO_E5
        / f"seed_{args.seed}"
    )

    assert (pasta_modelo / "melhor_modelo.pth").is_file()
    assert (pasta_modelo / "resumo.json").is_file()

    config = json.loads(
        (pasta_modelo / "configuracao.json").read_text()
    )

    assert config["epocas"] == 20
    assert config["semente"] == args.seed
    assert config["num_classes"] == 14
    assert config["sha256_manifesto"] == SHA256_MANIFESTO

    print("CHECKPOINT E5:", pasta_modelo / "melhor_modelo.pth")
    print("EPOCAS:", config["epocas"])
    print("SEMENTE:", config["semente"])
    print("MANIFESTO: VALIDADO")

    modelo, classes = carregar_identificador(
        args.seed,
        dispositivo
    )

    assert classes == CLASSES_PLANTAS

    conjuntos = {
        "interno": carregar_registros(
            MANIFESTO_INTERNO,
            "test",
            8144
        ),
        "externo": carregar_registros(
            MANIFESTO_EXTERNO,
            "external_test",
            222
        ),
    }

    resultados = {}

    todas_predicoes = []

    for nome, registros in conjuntos.items():

        print("\nAVALIANDO:", nome, flush=True)

        predicoes, metricas = avaliar(
            modelo,
            registros,
            dispositivo,
            nome,
            args.seed
        )

        resultados[nome] = metricas

        todas_predicoes.extend(predicoes)

        for campo in [
            "acuracia",
            "acuracia_top3",
            "precisao_macro",
            "recall_macro",
            "f1_macro",
        ]:

            print(
                campo,
                f"{metricas[campo] * 100:.4f}%"
            )

    resultados["gap_f1_macro_pp"] = (
        resultados["interno"]["f1_macro"]
        - resultados["externo"]["f1_macro"]
    ) * 100

    pasta.mkdir(
        parents=True,
        exist_ok=False
    )

    salvar_csv(
        pasta / "predicoes.csv",
        todas_predicoes
    )

    with (pasta / "metricas.json").open(
        "x", encoding="utf-8"
    ) as arquivo:

        json.dump(
            resultados,
            arquivo,
            ensure_ascii=False,
            indent=4
        )

    print("\nAVALIACAO CONCLUIDA")

    print("Semente:", args.seed)

    print("Predicoes:", len(todas_predicoes))

    print(
        "Gap F1 Macro:",
        resultados["gap_f1_macro_pp"]
    )

    print("Resultados:", pasta)


if __name__ == "__main__":

    main()
