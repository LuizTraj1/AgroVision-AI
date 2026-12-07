"""Consolida execuções concluídas de E4 R02/R03 usando treino e validação."""

import argparse
import csv
import math
import re
from pathlib import Path

from src.configuracao_e4_r03 import ler_objeto

METRICAS = ("acuracia", "f1_macro", "precisao_macro", "recall_macro", "loss")
CAMPOS = tuple(f"{metrica}_{split}" for split in ("treino", "val") for metrica in METRICAS)


def ler_execucao(pasta):
    config = ler_objeto(pasta / "configuracao.json")
    resumo = ler_objeto(pasta / "resumo.json")
    if config["experimento"] != "augmentation_finetuning":
        raise ValueError(f"Execução fora do protocolo E4: {pasta}.")
    with (pasta / "metricas.csv").open(encoding="utf-8", newline="") as arquivo:
        linhas = [
            {"epoca": int(r["epoca"]), **{k: float(r[k]) for k in (*CAMPOS, "tempo_segundos")}}
            for r in csv.DictReader(arquivo)
        ]
    if not linhas or [r["epoca"] for r in linhas] != list(range(1, len(linhas) + 1)):
        raise ValueError(f"Histórico vazio ou não contíguo: {pasta}.")
    if not all(math.isfinite(r[k]) for r in linhas for k in (*CAMPOS, "tempo_segundos")):
        raise ValueError(f"Métricas não finitas: {pasta}.")
    melhor = max(linhas, key=lambda r: r["f1_macro_val"])
    if resumo["epocas_executadas"] != len(linhas) or resumo["melhor_epoca"] != melhor["epoca"]:
        raise ValueError(f"Resumo inconsistente com o histórico: {pasta}.")
    if melhor["f1_macro_val"] != resumo["melhor_f1_macro"]:
        raise ValueError(f"F1 divergente entre CSV e resumo: {pasta}.")
    inicio = config.get("origem_extensao", {}).get("epoca", 0)
    linha = {
        "run_id": config["run_id"],
        "semente": config["semente"],
        "fase": config.get("fase", "R02"),
        "caminho": str(pasta),
        "epocas_executadas": len(linhas),
        "melhor_epoca": melhor["epoca"],
        "epocas_herdadas": inicio,
        "tempo_total_segundos": sum(r["tempo_segundos"] for r in linhas),
        "tempo_segmento_segundos": sum(r["tempo_segundos"] for r in linhas[inicio:]),
        "gap_f1_macro_pp": 100 * (melhor["f1_macro_treino"] - melhor["f1_macro_val"]),
        "gap_acuracia_pp": 100 * (melhor["acuracia_treino"] - melhor["acuracia_val"]),
        **{k: melhor[k] for k in CAMPOS},
    }
    return linha, linhas


def gravar_csv(caminho, linhas):
    with caminho.open("x", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)


def gerar_graficos(pasta, execucoes):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figura, eixos = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for resumo, linhas in execucoes:
        nome = f"{resumo['run_id']} / {resumo['semente']}"
        epocas = [r["epoca"] for r in linhas]
        curva, = eixos[0, 0].plot(epocas, [100 * r["f1_macro_val"] for r in linhas], label=nome)
        cor = curva.get_color()
        eixos[0, 0].scatter(resumo["melhor_epoca"], 100 * resumo["f1_macro_val"], color=cor)
        eixos[0, 1].plot(epocas, [r["loss_val"] for r in linhas], color=cor)
        eixos[1, 0].plot(epocas, [100 * (r["f1_macro_treino"] - r["f1_macro_val"]) for r in linhas], color=cor)
        eixos[1, 1].bar(nome, resumo["tempo_total_segundos"] / 60, color=cor)
    eixos[0, 0].set_ylabel("F1 macro de validação (%)")
    eixos[0, 1].set_ylabel("Loss de validação")
    eixos[1, 0].set_ylabel("Gap de F1 treino − validação (p.p.)")
    eixos[1, 1].set_ylabel("Tempo total por execução (min)")
    eixos[1, 1].tick_params(axis="x", labelrotation=35)
    eixos[0, 0].legend(fontsize="small")
    for eixo in (eixos[0, 0], eixos[0, 1], eixos[1, 0]):
        eixo.set_xlabel("Época")
    figura.savefig(pasta / "comparacao.png", dpi=160)
    plt.close(figura)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-id", required=True)
    parser.add_argument("execucoes", type=Path, nargs="+")
    parser.add_argument("--sem-graficos", action="store_true", help="Gera somente CSVs, sem matplotlib.")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.report_id):
        parser.error("Identificador inválido.")
    destino = (Path("results/consolidacao_e4_r03") / args.report_id).absolute()
    if destino.resolve() != destino or destino.exists():
        parser.error("O destino já existe ou contém link simbólico.")
    caminhos = [p.resolve() for p in args.execucoes]
    if len(set(caminhos)) != len(caminhos):
        parser.error("Há execuções duplicadas.")
    execucoes = [ler_execucao(pasta) for pasta in caminhos]
    identidades = [(r["run_id"], r["semente"]) for r, _ in execucoes]
    if len(set(identidades)) != len(identidades):
        parser.error("Há identidades de execução duplicadas.")
    if not args.sem_graficos:
        try:
            import matplotlib
        except ImportError:
            parser.error("Instale matplotlib no ambiente de análise ou use --sem-graficos.")
    destino.mkdir(parents=True, exist_ok=False)
    gravar_csv(destino / "resumo.csv", [r for r, _ in execucoes])
    gravar_csv(destino / "curvas.csv", [
        {"run_id": r["run_id"], "semente": r["semente"], **epoca}
        for r, linhas in execucoes for epoca in linhas
    ])
    if not args.sem_graficos:
        gerar_graficos(destino, execucoes)


if __name__ == "__main__":
    main()
