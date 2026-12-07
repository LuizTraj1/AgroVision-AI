import csv
import statistics

from pathlib import Path
from collections import Counter, defaultdict
from itertools import groupby
from functools import lru_cache


# =====================================================
# CONFIGURACOES
# =====================================================

RESULTS = Path("results")

ORIGEM = (
    RESULTS
    / "avaliacao_hierarquica"
    / "predicoes_hierarquicas.csv"
)

MANIFESTOS = RESULTS / "manifestos_avaliacao"

SAIDA = RESULTS / "metricas_hierarquicas"

MODOS = {
    "direto": "classe_direta",
    "hierarquico": "classe_hierarquica",
    "referencia": "classe_referencia",
}

CENARIOS = {
    "interno_completo": 8144,
    "interno_A": 1995,
    "interno_B": 3131,
    "interno_C": 5526,
    "externo_A": 83,
    "externo_B": 113,
    "externo_C": 222,
    "externo_A_sem_texto_identificado": 76,
    "externo_B_sem_texto_identificado": 104,
    "externo_C_sem_texto_identificado": 213,
}

METRICAS = [
    "acuracia",
    "precisao_macro",
    "recall_macro",
    "f1_macro",
    "acuracia_vegetal",
    "taxa_inconclusivos",
    "cobertura",
    "acuracia_seletiva",
    "ganho_acuracia_pp",
    "erros_corrigidos",
    "novos_erros",
]


# =====================================================
# FUNCOES AUXILIARES
# =====================================================

def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8",
        newline=""
    ) as arquivo:

        return list(csv.DictReader(arquivo))


def salvar_csv(caminho, registros):

    assert registros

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


@lru_cache(maxsize=None)
def normalizar_caminho(caminho):

    return str(Path(caminho).resolve())


def grupo_vegetal(classe):

    return classe.split("___", 1)[0]


# =====================================================
# METRICAS DE CLASSIFICACAO
# =====================================================

def metricas_classificacao(verdadeiros, previstos):

    assert len(verdadeiros) == len(previstos)
    assert verdadeiros

    suporte = Counter(verdadeiros)

    total_previsto = Counter(previstos)

    acertos = Counter(
        v for v, p in zip(verdadeiros, previstos)
        if v == p
    )

    por_classe = []

    for classe in sorted(suporte):

        vp = acertos[classe]

        precisao = (
            vp / total_previsto[classe]
            if total_previsto[classe] else 0.0
        )

        recall = vp / suporte[classe]

        f1 = (
            2 * precisao * recall
            / (precisao + recall)
            if precisao + recall else 0.0
        )

        por_classe.append({
            "classe": classe,
            "suporte": suporte[classe],
            "total_previsto": total_previsto[classe],
            "precisao": precisao,
            "recall": recall,
            "f1": f1,
        })

    metricas = {
        "acuracia": (
            sum(acertos.values())
            / len(verdadeiros)
        ),
        "precisao_macro": statistics.mean(
            r["precisao"] for r in por_classe
        ),
        "recall_macro": statistics.mean(
            r["recall"] for r in por_classe
        ),
        "f1_macro": statistics.mean(
            r["f1"] for r in por_classe
        ),
    }

    return metricas, por_classe


# =====================================================
# AVALIAR MODO DE DIAGNOSTICO
# =====================================================

def avaliar_modo(registros, modo):

    campo = MODOS[modo]

    verdadeiros = [
        r["classe_verdadeira"]
        for r in registros
    ]

    previstos = [
        r[campo]
        for r in registros
    ]

    total = len(registros)

    metricas, por_classe = (
        metricas_classificacao(
            verdadeiros,
            previstos
        )
    )

    acerto_direto = [
        int(r["acerto_direto"])
        for r in registros
    ]

    acertos = [
        int(v == p)
        for v, p in zip(verdadeiros, previstos)
    ]

    inconclusivos = [
        0 if modo == "direto"
        else int(r[f"inconclusivo_{modo}"])
        for r in registros
    ]

    aceitos = [
        a for a, i in zip(
            acertos,
            inconclusivos
        )
        if i == 0
    ]

    corrigidos = sum(
        d == 0 and a == 1
        for d, a in zip(acerto_direto, acertos)
    )

    novos_erros = sum(
        d == 1 and a == 0
        for d, a in zip(acerto_direto, acertos)
    )

    acertos_preservados = sum(
        d == 1 and a == 1
        for d, a in zip(acerto_direto, acertos)
    )

    erros_persistentes = sum(
        d == 0 and a == 0
        for d, a in zip(acerto_direto, acertos)
    )

    assert (
        corrigidos
        + novos_erros
        + acertos_preservados
        + erros_persistentes
    ) == total

    metricas.update({
        "total_imagens": total,

        "classes_referencia": len(set(verdadeiros)),

        "acuracia_vegetal": sum(
            grupo_vegetal(v) == grupo_vegetal(p)
            for v, p in zip(verdadeiros, previstos)
        ) / total,

        "total_inconclusivos": sum(inconclusivos),

        "taxa_inconclusivos": (
            sum(inconclusivos) / total
        ),

        "total_aceitos": len(aceitos),

        "cobertura": len(aceitos) / total,

        "acuracia_seletiva": (
            sum(aceitos) / len(aceitos)
            if aceitos else None
        ),

        "acertos_preservados": acertos_preservados,

        "erros_corrigidos": corrigidos,

        "novos_erros": novos_erros,

        "erros_persistentes": erros_persistentes,

        "ganho_acuracia_pp": (
            (corrigidos - novos_erros)
            / total * 100
        ),
    })

    return metricas, por_classe


# =====================================================
# CARREGAR CENARIOS FIXOS
# =====================================================

def carregar_cenarios():

    cenarios = {}

    for nome, total in CENARIOS.items():

        registros = ler_csv(
            MANIFESTOS / f"{nome}.csv"
        )

        indice = {
            normalizar_caminho(r["caminho"]):
                r["classe_plantvillage"]
            for r in registros
        }

        assert len(registros) == total
        assert len(indice) == total

        cenarios[nome] = indice

    return cenarios


# =====================================================
# ESTATISTICAS DAS TRES SEMENTES
# =====================================================

def agregar_sementes(registros):

    grupos = defaultdict(list)

    for r in registros:

        chave = (
            r["codigo"],
            r["cenario"],
            r["modo"],
        )

        grupos[chave].append(r)

    estatisticas = []

    for chave, itens in sorted(grupos.items()):

        assert {
            r["semente"] for r in itens
        } == {42, 123, 2026}

        codigo, cenario, modo = chave

        linha = {
            "codigo": codigo,
            "cenario": cenario,
            "modo": modo,
            "sementes": len(itens),
        }

        for metrica in METRICAS:

            valores = [
                r[metrica]
                for r in itens
                if r[metrica] is not None
            ]

            linha[f"{metrica}_media"] = (
                statistics.mean(valores)
                if valores else None
            )

            linha[f"{metrica}_desvio_padrao"] = (
                statistics.stdev(valores)
                if len(valores) > 1 else None
            )

            linha[f"{metrica}_n"] = len(valores)

        estatisticas.append(linha)

    return estatisticas


# =====================================================
# GAP DE GENERALIZACAO
# =====================================================

def calcular_gaps(registros):

    indice = {
        (
            r["codigo"],
            r["semente"],
            r["cenario"],
            r["modo"]
        ): r
        for r in registros
    }

    gaps = []

    for codigo in ["E1", "E2", "E3", "E4"]:

        for semente in [42, 123, 2026]:

            for cenario in ["A", "B", "C"]:

                for modo in MODOS:

                    interno = indice[
                        codigo,
                        semente,
                        f"interno_{cenario}",
                        modo
                    ]

                    externo = indice[
                        codigo,
                        semente,
                        f"externo_{cenario}",
                        modo
                    ]

                    gaps.append({
                        "codigo": codigo,
                        "semente": semente,
                        "cenario": cenario,
                        "modo": modo,

                        "f1_macro_interno":
                            interno["f1_macro"],

                        "f1_macro_externo":
                            externo["f1_macro"],

                        "gap_f1_macro_pp": (
                            interno["f1_macro"]
                            - externo["f1_macro"]
                        ) * 100,

                        "gap_acuracia_pp": (
                            interno["acuracia"]
                            - externo["acuracia"]
                        ) * 100,
                    })

    return gaps


# =====================================================
# EXECUCAO PRINCIPAL
# =====================================================

def main():

    if SAIDA.exists():
        raise FileExistsError(SAIDA)

    cenarios = carregar_cenarios()

    individuais = []

    todas_classes = []

    grupos_processados = set()

    total_registros = 0

    # Processar um modelo por vez para reduzir
    # o consumo de memoria.

    with ORIGEM.open(
        encoding="utf-8",
        newline=""
    ) as arquivo:

        leitor = csv.DictReader(arquivo)

        for chave, grupo in groupby(
            leitor,
            key=lambda r: (
                r["codigo"],
                int(r["semente"]),
                r["conjunto"]
            )
        ):

            codigo, semente, conjunto = chave

            assert chave not in grupos_processados

            grupos_processados.add(chave)

            registros = list(grupo)

            total_registros += len(registros)

            indice = {
                normalizar_caminho(r["caminho"]): r
                for r in registros
            }

            assert len(indice) == len(registros)

            for nome, manifesto in cenarios.items():

                if not nome.startswith(conjunto):
                    continue

                assert set(manifesto) <= set(indice)

                selecionados = [
                    indice[caminho]
                    for caminho in manifesto
                ]

                for r in selecionados:

                    caminho = normalizar_caminho(
                        r["caminho"]
                    )

                    assert r["classe_verdadeira"] == (
                        manifesto[caminho]
                    )

                for modo in MODOS:

                    metricas, por_classe = (
                        avaliar_modo(
                            selecionados,
                            modo
                        )
                    )

                    identificacao = {
                        "codigo": codigo,
                        "semente": semente,
                        "cenario": nome,
                        "modo": modo,
                    }

                    individuais.append({
                        **identificacao,
                        **metricas,
                    })

                    for r in por_classe:

                        todas_classes.append({
                            **identificacao,
                            **r,
                        })

                print(
                    codigo,
                    semente,
                    nome,
                    "| OK",
                    flush=True
                )

    assert total_registros == 100392

    assert len(grupos_processados) == 24

    assert len(individuais) == 360

    estatisticas = agregar_sementes(
        individuais
    )

    assert len(estatisticas) == 120

    gaps = calcular_gaps(individuais)

    assert len(gaps) == 108

    SAIDA.mkdir(
        parents=True,
        exist_ok=False
    )

    salvar_csv(
        SAIDA / "metricas_individuais.csv",
        individuais
    )

    salvar_csv(
        SAIDA / "metricas_por_classe.csv",
        todas_classes
    )

    salvar_csv(
        SAIDA / "estatisticas_comparativas.csv",
        estatisticas
    )

    salvar_csv(
        SAIDA / "gaps_generalizacao.csv",
        gaps
    )

    print("=" * 65)
    print("AVALIACAO CIENTIFICA CONCLUIDA")
    print("=" * 65)

    print("Registros originais:", total_registros)

    print("Avaliacoes individuais:", len(individuais))

    print("Estatisticas agregadas:", len(estatisticas))

    print("Gaps calculados:", len(gaps))

    print("Resultados:", SAIDA)


if __name__ == "__main__":

    main()
