"""Exporta tabelas agregadas e figuras públicas do E4, somente por leitura."""

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path

RUNS = {
    "controle_r02": ("otimizacao_e4", "e4_controle_r02"),
    "aquecimento_r02": ("otimizacao_e4", "e4_aquecimento_r02"),
    "progressivo_r02": ("otimizacao_e4", "e4_progressivo_r02"),
    "controle_20": ("otimizacao_e4_r03", "e4_controle_ext20_r03"),
    "controle_50": ("otimizacao_e4_r03", "e4_final_controle50"),
    "plateau_50": ("otimizacao_e4_r03", "e4_final_plateau50"),
}
MODELOS = ("E4_10_historico", "E4_20_historico", "e4_final_controle50", "e4_final_plateau50")
CENARIOS = ("interno_completo", "interno_A", "interno_B", "interno_C", "externo_A", "externo_B", "externo_C")
METRICAS = ("acuracia", "precisao_macro", "recall_macro", "f1_macro", "top3")
CURVAS = tuple(f"{m}_{split}" for split in ("treino", "val") for m in (*METRICAS[:4], "loss"))
CAMPOS = {
    "metricas": {
        "modelo": MODELOS, "cenario": CENARIOS, "n_imagens": int, "n_classes": int,
        **dict.fromkeys(METRICAS, float), "loss": float, "confianca_media": float,
        "previsoes_fora_cenario": int, "ece": float, "n_bins": int, "n_alta_confianca": int,
        "erros_alta_confianca": int, "taxa_erro_alta_confianca": float,
    },
    "matrizes_confusao": {
        "modelo": MODELOS, "cenario": CENARIOS,
        "indice_verdadeiro": int, "indice_previsto": int, "quantidade": int,
    },
    "calibracao_10_bins": {
        "modelo": MODELOS, "cenario": CENARIOS, "bin": int,
        "limite_inferior": float, "limite_superior": float,
        "n": int, "confianca_media": float, "acuracia": float,
    },
    "gaps": {"modelo": MODELOS, "cenario": tuple("ABC"), "metrica": METRICAS, "gap_pp": float},
    "comparacao_historica": {
        "modelo_final": MODELOS[2:], "referencia": MODELOS[:2], "cenario": CENARIOS,
        "metrica": (*METRICAS, "ece"), "referencia_valor": float, "final_valor": float, "delta_pp": float,
    },
}


def projetar(caminho, campos):
    """Emite somente números finitos e identificadores de vocabulário fixo."""
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        linhas = []
        leitor = csv.DictReader(arquivo)
        if not campos.keys() <= set(leitor.fieldnames or ()):
            raise ValueError(f"Colunas científicas ausentes em {caminho.name}.")
        for registro in leitor:
            linha = {}
            for nome, tipo in campos.items():
                valor = registro[nome]
                if isinstance(tipo, tuple) and valor in tipo:
                    linha[nome] = valor
                elif tipo in (float, int):
                    if valor == "" and nome in ("confianca_media", "acuracia", "taxa_erro_alta_confianca"):
                        linha[nome] = None
                    else:
                        numero = tipo(valor)
                        if not math.isfinite(numero):
                            raise ValueError(f"Número inválido em {caminho.name}, coluna {nome}.")
                        linha[nome] = numero
                else:
                    raise ValueError(f"Identificador não autorizado em {caminho.name}, coluna {nome}.")
            linhas.append(linha)
    if not linhas:
        raise ValueError(f"Tabela vazia: {caminho.name}.")
    return linhas


def salvar_csv(caminho, linhas):
    with caminho.open("x", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)


def coletar(raiz):
    curvas, resumos = [], []
    for nome, (grupo, run) in RUNS.items():
        pasta = raiz / grupo / run / "seed_42"
        linhas = projetar(pasta / "metricas.csv", {"epoca": int, **dict.fromkeys((*CURVAS, "tempo_segundos"), float)})
        resumo = json.loads((pasta / "resumo.json").read_text(encoding="utf-8"))
        teto = 50 if nome.endswith("_50") else 20 if nome == "controle_20" else 10
        melhor = max(linhas, key=lambda linha: linha["f1_macro_val"])
        if (
            [r["epoca"] for r in linhas] != list(range(1, teto + 1))
            or resumo["epocas_executadas"] != teto or resumo["melhor_epoca"] != melhor["epoca"]
            or resumo["melhor_f1_macro"] != melhor["f1_macro_val"]
        ):
            raise ValueError(f"Histórico incoerente: {nome}.")
        curvas.extend({"modelo": nome, "semente": 42, **r} for r in linhas)
        resumos.append({
            "modelo": nome, "semente": 42, "epocas_executadas": teto, "melhor_epoca": melhor["epoca"],
            "tempo_total_segundos": sum(r["tempo_segundos"] for r in linhas),
            "gap_f1_treino_val_pp": 100 * (melhor["f1_macro_treino"] - melhor["f1_macro_val"]),
            **{k: melhor[k] for k in CURVAS},
        })

    pasta = raiz / "avaliacao_final_e4" / "seed_42"
    tabelas = {nome: projetar(pasta / f"{nome}.csv", campos) for nome, campos in CAMPOS.items()}
    pares = {(r["modelo"], r["cenario"]) for r in tabelas["metricas"]}
    if pares != {(m, c) for m in MODELOS for c in CENARIOS} or len(tabelas["metricas"]) != len(pares):
        raise ValueError("A grade de métricas finais está incompleta ou duplicada.")
    metadados = json.loads((pasta / "metadados.json").read_text(encoding="utf-8"))
    hashes = metadados["sha256_manifestos"]
    if metadados["semente"] != 42 or set(hashes) != set(CENARIOS) or not all(
        isinstance(h, str) and re.fullmatch(r"[a-f0-9]{64}", h) for h in hashes.values()
    ):
        raise ValueError("Metadados de avaliação incompatíveis.")
    return {"curvas_treino": curvas, "resumo_treino": resumos, **tabelas}, hashes


def graficos(destino, tabelas):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    for modelo, rotulo in (("controle_50", "Controle 50"), ("plateau_50", "Plateau 50")):
        linhas = [r for r in tabelas["curvas_treino"] if r["modelo"] == modelo]
        ax.plot([r["epoca"] for r in linhas], [100 * r["f1_macro_val"] for r in linhas], label=rotulo)
    ax.axvline(20.5, color="gray", linestyle=":", label="Início da intervenção")
    ax.set(xlabel="Época", ylabel="F1 macro de validação (%)")
    ax.legend()
    fig.savefig(destino / "curvas_validacao.png", dpi=160)
    plt.close(fig)

    tabela = {(r["modelo"], r["cenario"]): r for r in tabelas["metricas"]}
    fig, eixos = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for modelo, rotulo in zip(MODELOS, ("E4 histórico 10", "E4 histórico 20", "Controle 50", "Plateau 50")):
        linhas = [tabela[modelo, f"externo_{c}"] for c in "ABC"]
        for eixo, campo in zip(eixos, ("f1_macro", "ece")):
            eixo.plot(list("ABC"), [100 * r[campo] for r in linhas], "o-", label=rotulo)
            eixo.set_xlabel("Cenário externo")
    eixos[0].set_ylabel("F1 macro (%)")
    eixos[1].set_ylabel("ECE em 10 intervalos (%)")
    eixos[1].legend(fontsize="small")
    fig.savefig(destino / "generalizacao_calibracao.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sem-graficos", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("O destino já existe.")
    tabelas, hashes = coletar(args.results)
    if not args.sem_graficos:
        try:
            import matplotlib
        except ImportError:
            parser.error("Gráficos exigem matplotlib. Use --sem-graficos para exportar somente tabelas.")
    args.output.mkdir(parents=True, exist_ok=False)
    for nome, linhas in tabelas.items():
        salvar_csv(args.output / f"{nome}.csv", linhas)
    with (args.output / "proveniencia.json").open("x", encoding="utf-8") as arquivo:
        json.dump({"semente": 42, "sha256_manifestos": hashes}, arquivo, indent=2)
    if not args.sem_graficos:
        graficos(args.output, tabelas)
    assinaturas = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in sorted(args.output.iterdir())
    ]
    with (args.output / "SHA256SUMS").open("x", encoding="utf-8") as arquivo:
        arquivo.writelines(assinaturas)


if __name__ == "__main__":
    main()
