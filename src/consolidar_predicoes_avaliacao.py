import csv
import json
import math
import hashlib
from pathlib import Path

BASE = Path("results/predicoes_avaliacao")

MANIFESTOS = Path("results/manifestos_avaliacao")

MODELOS = Path("results/experimentos")

SAIDA = BASE / "predicoes_consolidadas.csv"

EXPERIMENTOS = {
    "E1": "baseline",
    "E2": "augmentation",
    "E3": "finetuning",
    "E4": "augmentation_finetuning"
}

SEMENTES = [42, 123, 2026]

CONJUNTOS = {
    "interno": (
        "interno_completo.csv",
        8144,
        "test"
    ),
    "externo": (
        "externo_C.csv",
        222,
        "external_test"
    )
}


def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8", newline=""
    ) as f:

        return list(csv.DictReader(f))


def ler_json(caminho):

    with caminho.open(encoding="utf-8") as f:

        return json.load(f)


def sha256(caminho):

    return hashlib.sha256(
        caminho.read_bytes()
    ).hexdigest()


# =====================================================
# VERIFICAR DISPONIBILIDADE DOS ARQUIVOS
# =====================================================

pendencias = []

for experimento in EXPERIMENTOS.values():

    for semente in SEMENTES:

        pasta = BASE / experimento / f"seed_{semente}"

        for nome in [
            "predicoes_interno.csv",
            "predicoes_externo.csv",
            "metadados_avaliacao.json"
        ]:

            arquivo = pasta / nome

            if (
                not arquivo.is_file()
                or arquivo.stat().st_size == 0
            ):

                pendencias.append(str(arquivo))

if pendencias:

    print("ARQUIVOS PENDENTES:")

    for arquivo in pendencias:
        print(arquivo)

    raise SystemExit(
        "Consolidacao interrompida: arquivos pendentes."
    )


# =====================================================
# CARREGAR MANIFESTOS DE REFERENCIA
# =====================================================

referencias = {}

for conjunto, (nome, total, split) in CONJUNTOS.items():

    arquivo = MANIFESTOS / nome

    registros = ler_csv(arquivo)

    assert len(registros) == total

    referencias[conjunto] = {
        r["caminho"]: r
        for r in registros
    }

    assert len(referencias[conjunto]) == total


# =====================================================
# VALIDAR AS PREVISOES DOS 12 MODELOS
# =====================================================

resultados = []

total_interno = 0
total_externo = 0

modelos_aprovados = 0

print("=" * 70)
print("CONSOLIDACAO DAS PREVISOES DE AVALIACAO")
print("=" * 70)

for codigo, experimento in EXPERIMENTOS.items():

    for semente in SEMENTES:

        pasta = BASE / experimento / f"seed_{semente}"

        pasta_modelo = (
            MODELOS / experimento / f"seed_{semente}"
        )

        meta = ler_json(
            pasta / "metadados_avaliacao.json"
        )

        config = ler_json(
            pasta_modelo / "configuracao.json"
        )

        resumo = ler_json(
            pasta_modelo / "resumo.json"
        )

        assert meta["experimento"] == experimento
        assert meta["semente"] == semente

        assert meta["num_classes_saida"] == 38

        assert meta["data_augmentation"] is False

        assert meta["restricao_classes_saida"] is False

        assert meta["melhor_epoca"] == (
            resumo["melhor_epoca"]
        )

        assert meta["sha256_checkpoint"] == sha256(
            pasta_modelo / "melhor_modelo.pth"
        )

        assert meta["sha256_manifesto_treinamento"] == (
            config["sha256_manifesto"]
        )

        classes = meta["classes"]

        assert len(classes) == 38
        assert len(set(classes)) == 38
        assert classes == config["classes"]

        print(f"\n{codigo} | {experimento} | Seed {semente}")

        for conjunto, (nome, total, split) in CONJUNTOS.items():

            assert meta[
                f"sha256_manifesto_{conjunto}"
            ] == sha256(MANIFESTOS / nome)

            assert meta[f"total_{conjunto}"] == total

            predicoes = ler_csv(
                pasta / f"predicoes_{conjunto}.csv"
            )

            assert len(predicoes) == total

            caminhos = [
                r["caminho"] for r in predicoes
            ]

            assert len(set(caminhos)) == total

            assert set(caminhos) == set(
                referencias[conjunto]
            )

            for r in predicoes:

                referencia = referencias[conjunto][
                    r["caminho"]
                ]

                verdadeiro = int(r["indice_verdadeiro"])
                previsto = int(r["indice_previsto"])

                confianca = float(r["confianca_top1"])
                loss = float(r["loss_individual"])

                assert r["experimento"] == experimento
                assert int(r["semente"]) == semente

                assert int(r["melhor_epoca"]) == (
                    meta["melhor_epoca"]
                )

                assert r["split"] == split

                assert 0 <= verdadeiro < 38
                assert 0 <= previsto < 38

                assert verdadeiro == int(
                    referencia["indice_classe"]
                )

                assert r["classe_verdadeira"] == (
                    referencia["classe_plantvillage"]
                )

                assert r["classe_verdadeira"] == (
                    classes[verdadeiro]
                )

                assert r["classe_prevista"] == (
                    classes[previsto]
                )

                assert int(r["acerto"]) == int(
                    verdadeiro == previsto
                )

                assert math.isfinite(confianca)
                assert 0 <= confianca <= 1

                assert math.isfinite(loss)
                assert loss >= 0

                if conjunto == "externo":

                    assert r["id"] == referencia["id"]

                    assert r["classe_plantdoc_original"] == (
                        referencia["classe_plantdoc"]
                    )

                resultados.append({
                    "codigo": codigo,
                    "conjunto": conjunto,
                    **r
                })

            if conjunto == "interno":
                total_interno += len(predicoes)

            else:
                total_externo += len(predicoes)

            print(
                f"  {conjunto}: "
                f"{len(predicoes)} previsoes | OK"
            )

        modelos_aprovados += 1

        print("  STATUS: APROVADO")


# =====================================================
# VALIDACOES GERAIS
# =====================================================

assert modelos_aprovados == 12

assert total_interno == 97728
assert total_externo == 2664
assert len(resultados) == 100392

assert len({
    (
        r["codigo"],
        r["semente"],
        r["conjunto"],
        r["caminho"]
    )
    for r in resultados
}) == 100392


# =====================================================
# SALVAR RESULTADOS
# =====================================================

with SAIDA.open(
    "x",
    encoding="utf-8",
    newline=""
) as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=list(resultados[0].keys())
    )

    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 70)
print("RESULTADO GERAL")
print("=" * 70)

print("Modelos aprovados:", modelos_aprovados)
print("Previsoes internas:", total_interno)
print("Previsoes externas:", total_externo)
print("Total de previsoes:", len(resultados))

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nTodas as validacoes foram aprovadas.")
print("Nenhum resultado original foi modificado.")
