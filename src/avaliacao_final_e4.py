"""Executa ou consolida a avaliação final E4 no protocolo histórico."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

from src import avaliar_e4_otimizado as avaliador
from src.treinar_e4_otimizado import gravar_json

MANIFESTOS = Path("results/manifestos_avaliacao")
EXPERIMENTO = "augmentation_finetuning"
HISTORICOS = {
    "E4_10_historico": Path("results/probabilidades_completas") / EXPERIMENTO / "seed_42",
    "E4_20_historico": Path("results/probabilidades_completas_20_epocas") / EXPERIMENTO / "seed_42",
}
FINAIS = ("e4_final_controle50", "e4_final_plateau50")
CENARIOS = {
    "interno_completo": (8144, 38),
    "interno_A": (1995, 11), "interno_B": (3131, 15), "interno_C": (5526, 27),
    "externo_A": (83, 11), "externo_B": (113, 15), "externo_C": (222, 27),
}
BASE_E4 = Path("results/otimizacao_e4_r03")
SAIDA = Path("results/avaliacao_final_e4/seed_42")
ATRIBUTOS = ("acuracia", "precisao_macro", "recall_macro", "f1_macro", "top3", "ece")


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def ler_manifestos():
    hashes = {}
    recortes = {}
    for nome, (n, n_classes) in CENARIOS.items():
        caminho = MANIFESTOS / f"{nome}.csv"
        hashes[nome] = avaliador.sha256(caminho)
        linhas = avaliador.ler_registros(caminho)
        registros = {r["caminho"]: r for r in linhas}
        split = "test" if nome.startswith("interno") else "external_test"
        if len(linhas) != n or len(registros) != n or {r["split"] for r in linhas} != {split}:
            raise ValueError(f"Tamanho, caminhos ou split inválidos: {nome}.")
        if len(classes_presentes(registros)) != n_classes:
            raise ValueError(f"Quantidade de classes incompatível: {nome}.")
        recortes[nome] = registros
    for letra in "ABC":
        interno = recortes[f"interno_{letra}"]
        externo = recortes[f"externo_{letra}"]
        labels = classes_presentes(externo)
        esperado = {p: r for p, r in recortes["interno_completo"].items() if int(r["indice_classe"]) in labels}
        if interno != esperado or any(recortes["externo_C"].get(p) != r for p, r in externo.items()):
            raise ValueError(f"Correspondência histórica inválida no cenário {letra}.")
    return recortes, hashes


def classes_presentes(registros):
    return {int(r["indice_classe"]) for r in registros.values()}


def verificar_hashes_historicos(hashes):
    for pasta in HISTORICOS.values():
        metadados = ler_json(pasta / "metadados_avaliacao.json")
        for conjunto, cenario in (("interno", "interno_completo"), ("externo", "externo_C")):
            if metadados[f"sha256_manifesto_{conjunto}"] != hashes[cenario]:
                raise ValueError(f"Manifesto de {cenario} difere da referência publicada em {pasta}.")


def avaliar_final(run_id, hashes):
    pasta = BASE_E4 / run_id / "seed_42"
    config = ler_json(pasta / "configuracao.json")
    if config["run_id"] != run_id or config["semente"] != 42 or config["parametros"]["epochs"] != 50:
        raise ValueError(f"Configuração incompatível com o protocolo final: {pasta}.")
    for split, cenario in (("test", "interno_completo"), ("external_test", "externo_C")):
        avaliador.main([
            "--checkpoint", str(pasta / "melhor_modelo.pth"), "--split", split,
            "--manifest", str(MANIFESTOS / f"{cenario}.csv"), "--manifest-sha256", hashes[cenario],
            "--eval-id", f"{run_id}_{cenario}", "--full-probabilities",
        ])


def ler_predicoes(pasta, conjunto, referencias, classes):
    linhas = avaliador.ler_registros(pasta / f"predicoes_{conjunto}.csv")
    indice = {}
    for linha in linhas:
        caminho = linha["caminho"]
        ref = referencias[caminho]
        real = int(linha["indice_verdadeiro"])
        previsto = int(linha["indice_previsto"])
        probs = json.loads(linha["probabilidades_json"])
        confianca = float(linha["confianca_top1"])
        perda = float(linha["loss_individual"])
        if (
            caminho in indice or linha["experimento"] != EXPERIMENTO or linha["semente"] != "42"
            or linha["split"] != ref["split"] or int(ref["indice_classe"]) != real
            or not 0 <= real < 38 or not 0 <= previsto < 38
            or linha["classe_verdadeira"] != ref["classe_plantvillage"]
            or linha["classe_verdadeira"] != classes[real] or linha["classe_prevista"] != classes[previsto]
            or len(probs) != 38 or any(not 0 <= p <= 1 for p in probs)
            or not math.isclose(sum(probs), 1, abs_tol=1e-5)
            or not math.isclose(probs[previsto], max(probs), abs_tol=1e-7)
            or not math.isclose(confianca, probs[previsto], abs_tol=1e-6)
            or not math.isfinite(perda) or int(linha["acerto"]) != (real == previsto)
        ):
            raise ValueError(f"Predição incompatível em {pasta}: {caminho}.")
        top3 = sorted(range(38), key=lambda i: (-probs[i], i))[:3]
        indice[caminho] = (real, previsto, confianca, perda, real in top3)
    if indice.keys() != referencias.keys():
        raise ValueError(f"Cobertura incompleta: {pasta}.")
    return indice


def calcular(registros):
    """Macros sobre classes verdadeiras, saída de 38 classes e ECE de 10 bins."""
    matriz = Counter((r[0], r[1]) for r in registros)
    suporte = Counter(r[0] for r in registros)
    contagem = Counter(r[1] for r in registros)
    precisoes, recalls, f1s = [], [], []
    for label in sorted(suporte):
        tp = matriz[label, label]
        precisao = tp / contagem[label] if contagem[label] else 0.0
        recall = tp / suporte[label]
        precisoes.append(precisao)
        recalls.append(recall)
        f1s.append(2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0)
    bins = [[] for _ in range(10)]
    for real, previsto, confianca, _, _ in registros:
        bins[min(int(confianca * 10), 9)].append((confianca, real == previsto))
    calibracao = []
    ece = 0.0
    for i, grupo in enumerate(bins):
        confianca = mean(r[0] for r in grupo) if grupo else None
        acuracia = mean(r[1] for r in grupo) if grupo else None
        if grupo:
            ece += len(grupo) / len(registros) * abs(confianca - acuracia)
        calibracao.append({
            "bin": i, "limite_inferior": i / 10, "limite_superior": (i + 1) / 10,
            "n": len(grupo), "confianca_media": confianca, "acuracia": acuracia,
        })
    alta_confianca = [r for r in registros if r[2] >= 0.9]
    erros_alta = sum(r[0] != r[1] for r in alta_confianca)
    metricas = {
        "n_imagens": len(registros), "n_classes": len(suporte),
        "acuracia": mean(r[0] == r[1] for r in registros),
        "precisao_macro": mean(precisoes), "recall_macro": mean(recalls), "f1_macro": mean(f1s),
        "top3": mean(r[4] for r in registros), "loss": mean(r[3] for r in registros),
        "confianca_media": mean(r[2] for r in registros),
        "previsoes_fora_cenario": sum(r[1] not in suporte for r in registros),
        "ece": ece, "n_bins": 10,
        "n_alta_confianca": len(alta_confianca), "erros_alta_confianca": erros_alta,
        "taxa_erro_alta_confianca": erros_alta / len(alta_confianca) if alta_confianca else None,
    }
    return metricas, matriz, calibracao


def consolidar(recortes, hashes):
    if SAIDA.exists():
        raise FileExistsError(SAIDA)
    metricas, matrizes, calibracao, gaps, comparacoes = [], [], [], [], []
    referencia = ler_json(HISTORICOS["E4_10_historico"] / "metadados_avaliacao.json")
    classes = referencia["classes"]
    if len(classes) != 38 or len(set(classes)) != 38:
        raise ValueError("A ordem histórica deve conter 38 classes distintas.")
    por_modelo = {}
    for modelo in (*HISTORICOS, *FINAIS):
        conjuntos = {}
        for conjunto, nome in (("interno", "interno_completo"), ("externo", "externo_C")):
            pasta = HISTORICOS.get(modelo, avaliador.RAIZ_AVALIACAO / f"{modelo}_{nome}")
            meta = ler_json(pasta / "metadados_avaliacao.json")
            chave_hash = f"sha256_manifesto_{conjunto}" if modelo in HISTORICOS else "sha256_manifesto_avaliacao"
            if (
                meta["classes"] != classes or meta["semente"] != 42 or meta[chave_hash] != hashes[nome]
                or not meta["probabilidades_completas"]
                or meta.get("ordem_probabilidades", classes) != classes
            ):
                raise ValueError(f"Metadados incompatíveis em {pasta}.")
            if conjunto == "interno":
                hash_checkpoint = meta["sha256_checkpoint"]
            elif hash_checkpoint != meta["sha256_checkpoint"]:
                raise ValueError(f"Os conjuntos usaram checkpoints diferentes para {modelo}.")
            conjuntos[conjunto] = ler_predicoes(pasta, conjunto, recortes[nome], classes)
        cenarios = {}
        for nome, recorte in recortes.items():
            conjunto = nome.split("_", 1)[0]
            valores, matriz, bins = calcular([conjuntos[conjunto][p] for p in recorte])
            cenarios[nome] = valores
            chave = {"modelo": modelo, "cenario": nome}
            metricas.append(chave | valores)
            calibracao.extend(chave | b for b in bins)
            matrizes.extend(chave | {"indice_verdadeiro": i, "indice_previsto": j, "quantidade": matriz[i, j]}
                            for i in range(38) for j in range(38))
        por_modelo[modelo] = cenarios
        for letra in "ABC":
            for metrica in ATRIBUTOS[:-1]:
                gap = cenarios[f"interno_{letra}"][metrica] - cenarios[f"externo_{letra}"][metrica]
                gaps.append({"modelo": modelo, "cenario": letra, "metrica": metrica, "gap_pp": 100 * gap})
    for novo in FINAIS:
        for historico in HISTORICOS:
            for cenario in CENARIOS:
                for metrica in ATRIBUTOS:
                    final = por_modelo[novo][cenario][metrica]
                    anterior = por_modelo[historico][cenario][metrica]
                    comparacoes.append({
                        "modelo_final": novo, "referencia": historico, "cenario": cenario,
                        "metrica": metrica, "referencia_valor": anterior, "final_valor": final,
                        "delta_pp": 100 * (final - anterior),
                    })
    SAIDA.mkdir(parents=True, exist_ok=False)
    for nome, linhas in (
        ("metricas", metricas), ("matrizes_confusao", matrizes), ("calibracao_10_bins", calibracao),
        ("gaps", gaps), ("comparacao_historica", comparacoes),
    ):
        with (SAIDA / f"{nome}.csv").open("x", encoding="utf-8", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
            escritor.writeheader()
            escritor.writerows(linhas)
    gravar_json(SAIDA / "metadados.json", {"semente": 42, "classes": classes, "sha256_manifestos": hashes})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acao", choices=("avaliar", "consolidar"))
    parser.add_argument("--run-id", choices=FINAIS)
    args = parser.parse_args()
    if (args.acao == "avaliar") != bool(args.run_id):
        parser.error("Informe --run-id somente para avaliar.")
    recortes, hashes = ler_manifestos()
    verificar_hashes_historicos(hashes)
    if args.acao == "avaliar":
        avaliar_final(args.run_id, hashes)
    else:
        consolidar(recortes, hashes)


if __name__ == "__main__":
    main()
