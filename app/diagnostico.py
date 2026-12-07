import argparse
import json
from pathlib import Path

import torch
from PIL import Image

from app.inferencia import (
    carregar_modelo,
    classificar,
    EXPERIMENTOS,
    SEMENTES
)

RAIZ = Path(__file__).resolve().parents[1]

ARQUIVO_BASE = (
    RAIZ / "knowledge" / "doencas.json"
)


# =====================================================
# CARREGAR BASE FITOPATOLOGICA
# =====================================================

def carregar_base():

    with ARQUIVO_BASE.open(
        encoding="utf-8"
    ) as f:

        base = json.load(f)

    if len(base) != 38:

        raise ValueError(
            "Base fitopatologica incompleta."
        )

    return base


# =====================================================
# VALIDAR COMPATIBILIDADE COM O MODELO
# =====================================================

def validar_base(base, classes):

    if set(base) != set(classes):

        raise ValueError(
            "Classes da base e do modelo divergentes."
        )

    for indice, classe in enumerate(classes):

        if base[classe]["indice_classe"] != indice:

            raise ValueError(
                f"Indice divergente: {classe}"
            )


# =====================================================
# INTEGRAR CLASSIFICACAO E CONHECIMENTO
# =====================================================

def campos_apresentacao(ficha):

    return {
        "planta_nome": ficha.get(
            "planta_nome", ficha["cultura"]
        ),
        "nome_cientifico": ficha.get(
            "nome_cientifico", ""
        ),
        "categoria": ficha.get(
            "categoria", ficha["tipo"]
        ),
        "nomes_alternativos": ficha.get(
            "nomes_alternativos", []
        ),
        "nome_original_dataset": ficha.get(
            "nome_original_dataset", ""
        )
    }


def obter_grupo_vegetal(classe):

    return classe.split("___", 1)[0]


def listar_plantas(base):

    plantas = {}

    for classe, ficha in base.items():

        grupo = obter_grupo_vegetal(classe)

        nome = ficha.get(
            "planta_nome", ficha["cultura"]
        )

        if grupo in plantas and plantas[grupo] != nome:
            raise ValueError(
                f"Nomenclatura vegetal divergente: {grupo}"
            )

        plantas[grupo] = nome

    return dict(
        sorted(
            plantas.items(),
            key=lambda item: item[1]
        )
    )


def gerar_diagnostico(
    modelo,
    classes,
    imagem,
    dispositivo,
    base,
    top_k=5,
    planta_selecionada=None
):

    validar_base(base, classes)

    if top_k < 1:
        raise ValueError("top_k deve ser positivo.")

    plantas = listar_plantas(base)

    if (
        planta_selecionada is not None
        and planta_selecionada not in plantas
    ):
        raise ValueError(
            "Grupo vegetal nao contemplado."
        )

    previsoes = classificar(
        modelo,
        classes,
        imagem,
        dispositivo,
        top_k=len(classes)
        if planta_selecionada is not None
        else top_k
    )

    metadados = {
        "modo_analise": "direto",
        "status_analise": "hipotese_candidata",
        "planta_informada": None,
        "divergencia_planta": False
    }

    aviso_assistido = ""

    if planta_selecionada is not None:

        if (
            len(previsoes) != len(classes)
            or {p["classe"] for p in previsoes} != set(classes)
        ):
            raise RuntimeError(
                "A inferencia nao retornou todas as classes."
            )

        previsoes = sorted(
            previsoes,
            key=lambda p: p["probabilidade"],
            reverse=True
        )

        previsao_direta = previsoes[0]

        grupo_direto = obter_grupo_vegetal(
            previsao_direta["classe"]
        )

        candidatos = [
            p for p in previsoes
            if obter_grupo_vegetal(p["classe"])
            == planta_selecionada
        ]

        if not candidatos:
            raise RuntimeError(
                "Nenhuma classe candidata encontrada."
            )

        pontuacao_planta = sum(
            p["probabilidade"]
            for p in candidatos
        )

        divergencia = (
            grupo_direto != planta_selecionada
        )

        metadados = {
            "modo_analise": "manual",

            "status_analise": (
                "inconclusivo"
                if divergencia or len(candidatos) == 1
                else "hipotese_candidata"
            ),

            "planta_informada":
                plantas[planta_selecionada],

            "grupo_planta_informada":
                planta_selecionada,

            "divergencia_planta":
                divergencia,

            "pontuacao_planta_informada":
                pontuacao_planta,

            "quantidade_classes_candidatas":
                len(candidatos),

            "previsao_direta": {
                "classe_original":
                    previsao_direta["classe"],

                "planta_nome":
                    plantas[grupo_direto],

                "hipotese":
                    base[previsao_direta["classe"]]["nome"],

                "confianca":
                    previsao_direta["probabilidade"]
            }
        }

        aviso_assistido = (
            "A analise foi restringida a planta "
            "informada pelo usuario. As pontuacoes "
            "originais do modelo foram preservadas. "
            "Outras condicoes podem nao estar "
            "representadas no treinamento."
        )

        if divergencia:

            aviso_assistido += (
                " Resultado inconclusivo: a classificacao "
                "direta indicou "
                + plantas[grupo_direto]
                + ", divergindo da planta informada."
            )

        if len(candidatos) == 1:

            aviso_assistido += (
                " Resultado inconclusivo: existe apenas "
                "uma classe cadastrada para esta planta. "
                "Nao e possivel diferenciar suas condicoes."
            )

        previsoes = candidatos[:top_k]

    principal = previsoes[0]

    ficha = base[principal["classe"]]

    alternativas = []

    for previsao in previsoes:

        conhecimento = base[
            previsao["classe"]
        ]

        alternativas.append({
            "classe": previsao["classe"],
            "cultura": conhecimento["cultura"],
            "nome": conhecimento["nome"],
            "tipo": conhecimento["tipo"],
            **campos_apresentacao(conhecimento),
            "probabilidade":
                previsao["probabilidade"]
        })

    return {
        **metadados,
        "hipotese_principal": ficha["nome"],
        "cultura": ficha["cultura"],
        "classe_original": principal["classe"],
        "confianca": principal["probabilidade"],
        "tipo": ficha["tipo"],
        **campos_apresentacao(ficha),
        "agentes_associados":
            ficha["agentes_associados"],
        "descricao": ficha["descricao"],
        "sintomas_caracteristicos":
            ficha["sintomas"],
        "condicoes_favoraveis":
            ficha["condicoes_favoraveis"],
        "disseminacao": ficha["disseminacao"],
        "prevencao": ficha["prevencao"],
        "referencias": ficha["referencias"],
        "alternativas": alternativas,
        "aviso": " ".join(
            texto for texto in [
                ficha["aviso"],
                aviso_assistido
            ]
            if texto
        ),
        "aviso_confianca": (
            "A confiança do modelo não representa "
            "a probabilidade de confirmação da condição. "
            "Os modelos apresentaram baixa capacidade "
            "de generalização nas imagens do PlantDoc."
        )
    }


# =====================================================
# APRESENTAR RELATORIO
# =====================================================

def imprimir_lista(titulo, itens):

    print(f"\n{titulo}")

    if not itens:

        print("  Nao se aplica ou nao informado.")
        return

    for item in itens:

        print(f"  - {item}")


def imprimir_diagnostico(resultado):

    print("=" * 65)
    print("AGROVISION AI")
    print("RELATORIO DE AUXILIO AO DIAGNOSTICO VEGETAL")
    print("=" * 65)

    print("\nHIPOTESE PRINCIPAL")

    print("Planta provável:", resultado["planta_nome"])

    print(
        "Taxonomia de referência:",
        resultado["nome_cientifico"] or "Não informada"
    )

    if resultado["nomes_alternativos"]:
        print(
            "Também conhecida como:",
            ", ".join(resultado["nomes_alternativos"])
        )

    print(
        "Condicao:",
        resultado["hipotese_principal"]
    )

    print("Categoria:", resultado["categoria"])

    print(
        "Confianca da rede:",
        f'{resultado["confianca"] * 100:.2f}%'
    )

    imprimir_lista(
        "POSSIVEIS AGENTES ASSOCIADOS A CONDICAO",
        resultado["agentes_associados"]
    )

    print("\nSOBRE A CONDICAO")
    print(resultado["descricao"])

    imprimir_lista(
        "SINTOMAS CARACTERISTICOS DA CONDICAO",
        resultado["sintomas_caracteristicos"]
    )

    imprimir_lista(
        "CONDICOES FAVORAVEIS",
        resultado["condicoes_favoraveis"]
    )

    print("\nDISSEMINACAO")
    print(resultado["disseminacao"])

    imprimir_lista(
        "ORIENTACOES PREVENTIVAS",
        resultado["prevencao"]
    )

    print("\nTOP 5 CLASSIFICACOES")

    for i, alternativa in enumerate(
        resultado["alternativas"], start=1
    ):

        print(
            f'{i}. {alternativa["planta_nome"]}'
            f' | {alternativa["nome"]}'
            f' | {alternativa["probabilidade"] * 100:.2f}%'
        )

    imprimir_lista(
        "REFERENCIAS TECNICAS",
        resultado["referencias"]
    )

    print("\nAVISOS IMPORTANTES")

    print(resultado["aviso"])
    print(resultado["aviso_confianca"])

    print(
        "Os sintomas descritos pertencem a ficha "
        "da condicao prevista e nao foram "
        "detectados individualmente na fotografia."
    )


# =====================================================
# EXECUCAO PELO TERMINAL
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description="AgroVision AI"
    )

    parser.add_argument("imagem")

    parser.add_argument(
        "--experimento",
        choices=list(EXPERIMENTOS),
        default="E1"
    )

    parser.add_argument(
        "--seed",
        type=int,
        choices=SEMENTES,
        default=42
    )

    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default="auto"
    )

    args = parser.parse_args()

    dispositivo = args.device

    if dispositivo == "auto":

        dispositivo = (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

    if (
        dispositivo == "cuda"
        and not torch.cuda.is_available()
    ):

        raise RuntimeError("CUDA indisponivel.")

    base = carregar_base()

    modelo, classes = carregar_modelo(
        args.experimento,
        args.seed,
        dispositivo
    )

    with Image.open(args.imagem) as imagem:

        resultado = gerar_diagnostico(
            modelo,
            classes,
            imagem,
            dispositivo,
            base
        )

    imprimir_diagnostico(resultado)

    print("\nINFORMACOES DA EXECUCAO")
    print("Experimento:", args.experimento)
    print("Semente:", args.seed)
    print("Dispositivo:", dispositivo)


if __name__ == "__main__":
    main()
