"""Auditoria em CPU do cenário A usando as predições históricas de 10 épocas."""

import argparse
import csv
import hashlib
import json
import math
import os
import statistics
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

MODELOS = ("E1", "E2", "E3", "E4")
SEMENTES = (42, 123, 2026)
MODOS = {"direto": "classe_direta", "hierarquico": "classe_hierarquica", "referencia": "classe_referencia"}
ORIGINAL = "externo_A"
FILTRADO = "externo_A_sem_grupos_unitarios"
# scientific_results/e4_encerramento_seed42/proveniencia.json, sha256_manifestos.externo_A
SHA_MANIFESTO = "d49d28f6f405a48a980cfbbaf3a953b4a329afc31943039b8887d0d3cddf7d42"


def linhas(arquivo):
    with arquivo.open(encoding="utf-8-sig", newline="") as entrada:
        yield from csv.DictReader(entrada)


def sha256(arquivo):
    with arquivo.open("rb") as entrada:
        return hashlib.file_digest(entrada, "sha256").hexdigest()


def grupo(classe):
    return classe.split("___", 1)[0]


def ler_taxonomia(arquivo):
    # Um único teste interno completo contém a taxonomia inteira, inclusive grupos ausentes em A.
    classes = [r["classe"] for r in linhas(arquivo)
               if (r["codigo"], r["semente"], r["cenario"], r["modo"]) ==
               ("E1", "42", "interno_completo", "direto")]
    tamanhos = Counter(map(grupo, classes))
    if len(classes) != 38 or len(set(classes)) != 38 or len(tamanhos) != 14:
        raise ValueError("A referência interna deve conter as 38 classes dos 14 grupos.")
    return set(classes), tamanhos


def ler_manifesto(arquivo, classes):
    if sha256(arquivo) != SHA_MANIFESTO:
        raise ValueError("SHA-256 diferente do manifesto externo_A publicado.")
    imagens = {}
    caminhos = set()
    for r in linhas(arquivo):
        ident = r["id"]
        caminho = os.path.normpath(r["caminho"])
        classe = r["classe_plantvillage"]
        if not ident or not r["caminho"] or ident in imagens or caminho in caminhos:
            raise ValueError(f"ID ou caminho ausente ou repetido no manifesto: {ident}.")
        if r["split"] != "external_test" or classe not in classes:
            raise ValueError(f"Partição ou classe inválida no manifesto: {ident}.")
        imagens[ident] = (caminho, classe)
        caminhos.add(caminho)
    if len(imagens) != 83 or len({c for _, c in imagens.values()}) != 11:
        raise ValueError("O cenário A deve conter 83 imagens únicas e 11 classes de referência.")
    return imagens


def ler_predicoes(arquivo, imagens, classes, tamanhos):
    por_execucao = {chave: {} for chave in product(MODELOS, SEMENTES)}
    caminhos = {c for c, _ in imagens.values()}
    for r in linhas(arquivo):
        if r["conjunto"] != "externo":
            continue
        ident = r["id"]
        caminho = os.path.normpath(r["caminho"])
        if ident not in imagens and caminho not in caminhos:
            continue  # O consolidado inclui o restante do PlantDoc.
        chave = (r["codigo"], int(r["semente"]))
        if chave not in por_execucao or ident in por_execucao[chave]:
            raise ValueError(f"Execução inesperada ou imagem repetida: {chave}, {ident}.")
        real = r["classe_verdadeira"]
        if imagens.get(ident) != (caminho, real) or r["grupo_verdadeiro"] != grupo(real):
            raise ValueError(f"ID, caminho ou rótulo incompatível com o manifesto: {chave}, {ident}.")
        if any(r[campo] not in classes for campo in MODOS.values()):
            raise ValueError(f"Predição fora da taxonomia de 38 classes: {chave}, {ident}.")
        for modo, planta in (("referencia", grupo(real)), ("hierarquico", r["grupo_e5"])):
            if (grupo(r[MODOS[modo]]) != planta
                    or int(r[f"classes_candidatas_{modo}"]) != tamanhos[planta]):
                raise ValueError(f"Grupo ou espaço de candidatas divergente: {chave}, {ident}, {modo}.")
        por_execucao[chave][ident] = r
    for chave, predicoes in por_execucao.items():
        if predicoes.keys() != imagens.keys():
            raise ValueError(f"Faltam imagens do manifesto na execução {chave}.")
    return por_execucao


def avaliar(cenario, ids, imagens, por_execucao, tamanhos):
    suporte = Counter(imagens[i][1] for i in ids)
    resultados = []
    for (codigo, semente), predicoes in por_execucao.items():
        for modo, campo in MODOS.items():
            previstos = Counter(predicoes[i][campo] for i in ids)
            acertos = Counter(imagens[i][1] for i in ids if imagens[i][1] == predicoes[i][campo])
            # 2 VP / (suporte + total previsto), com média sobre os rótulos de referência.
            f1 = statistics.mean(2 * acertos[c] / (n + previstos[c]) for c, n in suporte.items())
            automaticos = sum(n for c, n in acertos.items() if tamanhos[grupo(c)] == 1)
            resultados.append(dict(
                cenario=cenario, codigo=codigo, semente=semente, modo=modo, imagens=len(ids),
                classes_referencia=len(suporte), acertos=acertos.total(), acuracia=acertos.total() / len(ids),
                f1_macro=f1, acertos_automaticos_oracle=automaticos if modo == "referencia" else None,
            ))
    return resultados


def conferir_original(resultados, historico):
    originais = {}
    for r in linhas(historico):
        if r["cenario"] == ORIGINAL:
            chave = (r["codigo"], int(r["semente"]), r["modo"])
            if chave in originais:
                raise ValueError(f"Referência histórica duplicada: {chave}.")
            originais[chave] = r
    if originais.keys() != set(product(MODELOS, SEMENTES, MODOS)):
        raise ValueError("A referência histórica precisa conter as 36 avaliações de A.")
    verificacoes = []
    for novo in resultados:
        chave = (novo["codigo"], novo["semente"], novo["modo"])
        antigo = originais[chave]
        if (novo["imagens"], novo["classes_referencia"]) != (
                int(antigo["total_imagens"]), int(antigo["classes_referencia"])):
            raise ValueError(f"Suporte histórico divergente em {chave}.")
        verificacao = dict(zip(("codigo", "semente", "modo"), chave))
        for metrica in ("acuracia", "f1_macro"):
            publicado = float(antigo[metrica])
            if not math.isclose(novo[metrica], publicado, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"{chave}: {metrica} = {novo[metrica]}, publicado = {publicado}.")
            verificacao[f"{metrica}_publicada"] = publicado
            verificacao[f"{metrica}_reproduzida"] = novo[metrica]
        verificacoes.append(verificacao)
    return verificacoes


def ganhos_pareados(resultados):
    indice = {(r["cenario"], r["codigo"], r["semente"], r["modo"]): r for r in resultados}
    ganhos = []
    for cenario, codigo, semente in product((ORIGINAL, FILTRADO), MODELOS, SEMENTES):
        direto = indice[cenario, codigo, semente, "direto"]
        oracle = indice[cenario, codigo, semente, "referencia"]
        ganhos.append(dict(cenario=cenario, codigo=codigo, semente=semente,
                           imagens=direto["imagens"], classes_referencia=direto["classes_referencia"],
                           ganho_acuracia_pp=100 * (oracle["acuracia"] - direto["acuracia"]),
                           ganho_f1_macro_pp=100 * (oracle["f1_macro"] - direto["f1_macro"])))
    return ganhos


def resumir(linhas_individuais, campos, metricas):
    grupos = defaultdict(list)
    for r in linhas_individuais:
        grupos[tuple(r[c] for c in campos)].append(r)
    resumo = []
    for chave, itens in grupos.items():
        if sorted(r["semente"] for r in itens) != list(SEMENTES):
            raise ValueError(f"Sementes incompletas ou repetidas: {chave}.")
        linha = dict(zip(campos, chave))
        linha.update(imagens=itens[0]["imagens"], classes_referencia=itens[0]["classes_referencia"],
                     sementes=len(itens))
        for metrica in metricas:
            valores = [r[metrica] for r in itens]
            linha[f"{metrica}_media"] = statistics.mean(valores)
            linha[f"{metrica}_dp"] = statistics.stdev(valores)
        resumo.append(linha)
    return resumo


def auditar(manifesto, predicoes, referencias, saida):
    if saida.exists():
        raise FileExistsError(f"Destino já existente: {saida}")
    individuais = referencias / "metricas_individuais.csv"
    por_classe = referencias / "metricas_por_classe.csv"
    classes, tamanhos = ler_taxonomia(por_classe)
    imagens = ler_manifesto(manifesto, classes)
    por_execucao = ler_predicoes(predicoes, imagens, classes, tamanhos)
    resultados = avaliar(ORIGINAL, imagens.keys(), imagens, por_execucao, tamanhos)
    validacoes = conferir_original(resultados, individuais)

    retidos = [i for i, (_, c) in imagens.items() if tamanhos[grupo(c)] > 1]
    resultados.extend(avaliar(FILTRADO, retidos, imagens, por_execucao, tamanhos))
    suporte = Counter(grupo(c) for _, c in imagens.values())
    composicao = [dict(grupo_vegetal=g, classes_candidatas=n, unitario=int(n == 1),
                       imagens_A=suporte[g], percentual_A=100 * suporte[g] / len(imagens),
                       imagens_retidas=suporte[g] if n > 1 else 0) for g, n in sorted(tamanhos.items())]
    ganhos = ganhos_pareados(resultados)
    tabelas = {
        "validacao_original": validacoes, "composicao": composicao, "individuais": resultados,
        "medias_dp": resumir(resultados, ("cenario", "codigo", "modo"), ("acuracia", "f1_macro")),
        "ganhos_oracle_direto": ganhos,
        "ganhos_oracle_direto_medias_dp": resumir(ganhos, ("cenario", "codigo"),
                                                  ("ganho_acuracia_pp", "ganho_f1_macro_pp")),
    }
    metadados = dict(imagens_originais=len(imagens), imagens_unitarias=len(imagens) - len(retidos),
                     percentual_unitarias=100 * (len(imagens) - len(retidos)) / len(imagens),
                     imagens_retidas=len(retidos), avaliacoes_originais_validadas=len(validacoes),
                     sha256_entradas={p.name: sha256(p) for p in (manifesto, predicoes, individuais, por_classe)})
    saida.mkdir(parents=True, exist_ok=False)
    criados = []
    try:
        for nome, tabela in tabelas.items():
            caminho = saida / f"{nome}.csv"
            with caminho.open("x", encoding="utf-8", newline="") as arquivo:
                criados.append(caminho)
                escritor = csv.DictWriter(arquivo, fieldnames=list(tabela[0]))
                escritor.writeheader()
                escritor.writerows(tabela)
        with (saida / "auditoria.json").open("x", encoding="utf-8") as arquivo:
            criados.append(saida / "auditoria.json")
            json.dump(metadados, arquivo, indent=2, ensure_ascii=False)
            arquivo.write("\n")
    except BaseException:
        for caminho in criados:
            caminho.unlink()
        saida.rmdir()
        raise
    print(f"{len(validacoes)} avaliações originais reproduzidas. {len(retidos)}/{len(imagens)} imagens retidas. {saida}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifesto", type=Path, default=Path("results/manifestos_avaliacao/externo_A.csv"))
    parser.add_argument("--predicoes", type=Path,
                        default=Path("results/avaliacao_hierarquica/predicoes_hierarquicas.csv"))
    parser.add_argument("--referencias", type=Path, default=Path("scientific_results/metricas_hierarquicas"))
    parser.add_argument("--saida", type=Path, required=True, help="Novo diretório exclusivo para a auditoria.")
    args = parser.parse_args()
    try:
        auditar(args.manifesto, args.predicoes, args.referencias, args.saida)
    except (OSError, ValueError, KeyError) as erro:
        parser.exit(1, f"Auditoria interrompida: {erro}\n")
