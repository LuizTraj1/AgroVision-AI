import csv
import json
import math

from pathlib import Path
from collections import defaultdict


# =====================================================
# CONFIGURACOES
# =====================================================

RESULTS = Path("results")

PASTA_E5 = RESULTS / "avaliacao_identificacao_vegetal"

PASTA_PROBABILIDADES = RESULTS / "probabilidades_completas"

SAIDA = RESULTS / "avaliacao_hierarquica"

EXPERIMENTOS = {
    "E1": "baseline",
    "E2": "augmentation",
    "E3": "finetuning",
    "E4": "augmentation_finetuning",
}

SEMENTES = [42, 123, 2026]

CONJUNTOS = {
    "interno": 8144,
    "externo": 222,
}


# =====================================================
# FUNCOES AUXILIARES
# =====================================================

def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8",
        newline=""
    ) as arquivo:

        return list(csv.DictReader(arquivo))


def ler_json(caminho):

    with caminho.open(encoding="utf-8") as arquivo:

        return json.load(arquivo)


def grupo_vegetal(classe):

    return classe.split("___", 1)[0]


def validar_probabilidades(probabilidades, quantidade):

    assert len(probabilidades) == quantidade

    assert all(
        math.isfinite(p) and 0 <= p <= 1
        for p in probabilidades
    )

    assert math.isclose(
        sum(probabilidades),
        1.0,
        abs_tol=1e-5
    )


# =====================================================
# SELECIONAR CLASSE DENTRO DO GRUPO VEGETAL
# =====================================================

def selecionar_classe(probabilidades, classes, grupo):

    candidatos = [
        i for i, classe in enumerate(classes)
        if grupo_vegetal(classe) == grupo
    ]

    if not candidatos:

        raise ValueError(
            f"Grupo sem classes: {grupo}"
        )

    indice = max(
        candidatos,
        key=lambda i: probabilidades[i]
    )

    return {
        "classe": classes[indice],

        "pontuacao": probabilidades[indice],

        "pontuacao_grupo": sum(
            probabilidades[i]
            for i in candidatos
        ),

        "quantidade_classes": len(candidatos),
    }


# =====================================================
# CARREGAR PREVISOES DO E5
# =====================================================

def carregar_e5(semente):

    pasta = PASTA_E5 / f"seed_{semente}"

    registros = ler_csv(
        pasta / "predicoes.csv"
    )

    metricas = ler_json(
        pasta / "metricas.json"
    )

    indice = {}

    contagens = defaultdict(int)

    for item in registros:

        assert int(item["semente"]) == semente

        conjunto = item["conjunto"]

        chave = (
            conjunto,
            item["caminho"]
        )

        assert chave not in indice

        probabilidades = json.loads(
            item["probabilidades_json"]
        )

        validar_probabilidades(probabilidades, 14)

        classes = metricas[conjunto]["ordem_classes"]

        assert len(classes) == 14

        previsto = int(item["indice_previsto"])

        verdadeiro = int(item["indice_verdadeiro"])

        assert classes[previsto] == item["grupo_previsto"]

        assert classes[verdadeiro] == item["grupo_verdadeiro"]

        assert math.isclose(
            probabilidades[previsto],
            max(probabilidades),
            abs_tol=1e-7
        )

        indice[chave] = item

        contagens[conjunto] += 1

    assert dict(contagens) == CONJUNTOS

    return indice


# =====================================================
# CONSOLIDAR UMA IMAGEM
# =====================================================

def consolidar_imagem(
    registro,
    vegetal,
    classes,
    codigo,
    semente,
    conjunto
):

    probabilidades = json.loads(
        registro["probabilidades_json"]
    )

    validar_probabilidades(probabilidades, 38)

    classe_verdadeira = registro["classe_verdadeira"]

    grupo_verdadeiro = grupo_vegetal(
        classe_verdadeira
    )

    assert grupo_verdadeiro == vegetal["grupo_verdadeiro"]

    grupo_e5 = vegetal["grupo_previsto"]

    classe_direta = registro["classe_prevista"]

    grupo_direto = grupo_vegetal(
        classe_direta
    )

    indice_direto = int(registro["indice_previsto"])

    assert classes[indice_direto] == classe_direta

    assert math.isclose(
        probabilidades[indice_direto],
        max(probabilidades),
        abs_tol=1e-7
    )

    # Classificacao hierarquica.

    hierarquico = selecionar_classe(
        probabilidades,
        classes,
        grupo_e5
    )

    # Cenario ideal: planta correta conhecida.

    referencia = selecionar_classe(
        probabilidades,
        classes,
        grupo_verdadeiro
    )

    divergencia_hierarquica = (
        grupo_direto != grupo_e5
    )

    divergencia_referencia = (
        grupo_direto != grupo_verdadeiro
    )

    inconclusivo_hierarquico = (
        divergencia_hierarquica
        or hierarquico["quantidade_classes"] == 1
    )

    inconclusivo_referencia = (
        divergencia_referencia
        or referencia["quantidade_classes"] == 1
    )

    acerto_direto = int(
        classe_direta == classe_verdadeira
    )

    acerto_hierarquico = int(
        hierarquico["classe"] == classe_verdadeira
    )

    acerto_referencia = int(
        referencia["classe"] == classe_verdadeira
    )

    return {
        "codigo": codigo,

        "semente": semente,

        "conjunto": conjunto,

        "id": registro.get("id", ""),

        "caminho": registro["caminho"],

        "classe_plantdoc_original": registro.get(
            "classe_plantdoc_original", ""
        ),

        "classe_verdadeira": classe_verdadeira,

        "grupo_verdadeiro": grupo_verdadeiro,

        # MODO DIRETO

        "classe_direta": classe_direta,

        "grupo_direto": grupo_direto,

        "pontuacao_direta": probabilidades[indice_direto],

        "acerto_direto": acerto_direto,

        # IDENTIFICADOR E5

        "grupo_e5": grupo_e5,

        "pontuacao_e5": float(
            vegetal["confianca_top1"]
        ),

        "acerto_vegetal_e5": int(
            grupo_e5 == grupo_verdadeiro
        ),

        "acerto_vegetal_direto": int(
            grupo_direto == grupo_verdadeiro
        ),

        # MODO HIERARQUICO

        "classe_hierarquica": hierarquico["classe"],

        "pontuacao_hierarquica": hierarquico["pontuacao"],

        "pontuacao_grupo_hierarquico":
            hierarquico["pontuacao_grupo"],

        "classes_candidatas_hierarquico":
            hierarquico["quantidade_classes"],

        "acerto_hierarquico": acerto_hierarquico,

        "divergencia_hierarquica": int(
            divergencia_hierarquica
        ),

        "inconclusivo_hierarquico": int(
            inconclusivo_hierarquico
        ),

        # PLANTA DE REFERENCIA

        "classe_referencia": referencia["classe"],

        "pontuacao_referencia": referencia["pontuacao"],

        "pontuacao_grupo_referencia":
            referencia["pontuacao_grupo"],

        "classes_candidatas_referencia":
            referencia["quantidade_classes"],

        "acerto_referencia": acerto_referencia,

        "inconclusivo_referencia": int(
            inconclusivo_referencia
        ),

        # TRANSICOES DE ERROS

        "erro_corrigido_e5": int(
            not acerto_direto
            and acerto_hierarquico
        ),

        "novo_erro_e5": int(
            acerto_direto
            and not acerto_hierarquico
        ),

        "erro_corrigido_referencia": int(
            not acerto_direto
            and acerto_referencia
        ),

        "novo_erro_referencia": int(
            acerto_direto
            and not acerto_referencia
        ),
    }


# =====================================================
# EXECUCAO
# =====================================================

def main():

    if SAIDA.exists():

        raise FileExistsError(SAIDA)

    consolidados = []

    for semente in SEMENTES:

        indice_e5 = carregar_e5(semente)

        for codigo, experimento in EXPERIMENTOS.items():

            pasta = (
                PASTA_PROBABILIDADES
                / experimento
                / f"seed_{semente}"
            )

            metadados = ler_json(
                pasta / "metadados_avaliacao.json"
            )

            classes = metadados["ordem_probabilidades"]

            assert len(classes) == 38
            assert len(set(classes)) == 38

            assert classes == metadados["classes"]

            assert metadados["semente"] == semente

            assert metadados["experimento"] == experimento

            for conjunto, total in CONJUNTOS.items():

                reproducao = metadados[
                    "reproducao_avaliacao_original"
                ][conjunto]

                if reproducao["divergencias_top1"] != 0:

                    raise RuntimeError(
                        f"Divergencia na reproducao: "
                        f"{codigo}, seed {semente}, "
                        f"{conjunto}"
                    )

                registros = ler_csv(
                    pasta / f"predicoes_{conjunto}.csv"
                )

                assert len(registros) == total

                chaves = {
                    (conjunto, r["caminho"])
                    for r in registros
                }

                assert len(chaves) == total

                assert chaves == {
                    chave for chave in indice_e5
                    if chave[0] == conjunto
                }

                for registro in registros:

                    chave = (
                        conjunto,
                        registro["caminho"]
                    )

                    vegetal = indice_e5[chave]

                    linha = consolidar_imagem(
                        registro,
                        vegetal,
                        classes,
                        codigo,
                        semente,
                        conjunto
                    )

                    consolidados.append(linha)

                print(
                    codigo,
                    "| Seed:", semente,
                    "| Conjunto:", conjunto,
                    "| Imagens:", total,
                    "| OK",
                    flush=True
                )

    assert len(consolidados) == 100392

    SAIDA.mkdir(
        parents=True,
        exist_ok=False
    )

    destino = SAIDA / "predicoes_hierarquicas.csv"

    with destino.open(
        "x",
        encoding="utf-8",
        newline=""
    ) as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=list(consolidados[0])
        )

        escritor.writeheader()

        escritor.writerows(consolidados)

    print("=" * 65)
    print("CONSOLIDACAO HIERARQUICA CONCLUIDA")
    print("=" * 65)

    print("Modelos de diagnostico:", 12)
    print("Identificadores vegetais:", 3)
    print("Registros consolidados:", len(consolidados))
    print("Arquivo:", destino)
    print("Resultados originais preservados.")


if __name__ == "__main__":

    main()
