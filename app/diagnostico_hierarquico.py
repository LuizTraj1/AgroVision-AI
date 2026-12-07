from app.diagnostico import (
    gerar_diagnostico,
    listar_plantas,
)

from app.identificacao_vegetal import (
    identificar_planta,
)


# =====================================================
# APLICAR IDENTIFICACAO VEGETAL AO DIAGNOSTICO
# =====================================================

def aplicar_identificacao_vegetal(
    modelo,
    classes,
    imagem,
    dispositivo,
    base,
    identificacao,
    top_k=5
):

    grupo = identificacao["grupo_planta"]

    plantas = listar_plantas(base)

    if grupo not in plantas:

        raise ValueError(
            "Grupo vegetal identificado invalido."
        )

    if identificacao["planta_nome"] != plantas[grupo]:

        raise ValueError(
            "Identificacao vegetal inconsistente."
        )

    # Reutilizar o mecanismo de restricao vegetal
    # anteriormente validado.

    resultado = gerar_diagnostico(
        modelo,
        classes,
        imagem,
        dispositivo,
        base,
        top_k=top_k,
        planta_selecionada=grupo
    )

    # =================================================
    # DIFERENCIAR IDENTIFICACAO AUTOMATICA E MANUAL
    # =================================================

    pontuacao_grupo = resultado.pop(
        "pontuacao_planta_informada"
    )

    resultado.pop("planta_informada", None)

    resultado.pop("grupo_planta_informada", None)

    resultado["modo_analise"] = "hierarquico"

    resultado["origem_planta"] = "E5"

    resultado["planta_identificada"] = plantas[grupo]

    resultado["grupo_planta_identificada"] = grupo

    resultado["identificacao_vegetal"] = identificacao

    resultado["pontuacao_identificacao_vegetal"] = (
        identificacao["confianca"]
    )

    resultado["pontuacao_grupo_diagnostico"] = (
        pontuacao_grupo
    )

    # =================================================
    # AVISOS CIENTIFICOS
    # =================================================

    avisos = [

        "A classificacao por imagem representa "
        "uma hipotese experimental.",

        "A planta foi identificada automaticamente "
        "pelo modelo E5 e nao pelo usuario.",

        "As pontuacoes originais das duas redes "
        "foram preservadas separadamente.",

        "Os modelos possuem um conjunto fechado "
        "de plantas e condicoes. Plantas desconhecidas "
        "podem receber classificacoes incorretas.",

        "O agente causador nao foi confirmado "
        "por exames fitopatologicos ou laboratoriais.",
    ]

    if resultado["divergencia_planta"]:

        resultado["status_analise"] = "inconclusivo"

        direta = resultado["previsao_direta"]

        avisos.append(
            "Resultado inconclusivo: o identificador "
            "vegetal E5 indicou "
            + plantas[grupo]
            + ", mas a classificacao direta "
            "do modelo de diagnostico indicou "
            + direta["planta_nome"]
            + "."
        )

    if resultado["quantidade_classes_candidatas"] == 1:

        resultado["status_analise"] = "inconclusivo"

        avisos.append(
            "Existe apenas uma classe cadastrada "
            "para esta planta. Nao e possivel "
            "diferenciar suas condicoes foliares."
        )

    resultado["aviso"] = " ".join(avisos)

    return resultado


# =====================================================
# EXECUTAR DIAGNOSTICO HIERARQUICO COMPLETO
# =====================================================

def gerar_diagnostico_hierarquico(
    modelo_identificador,
    classes_vegetais,
    modelo_diagnostico,
    classes_diagnostico,
    imagem,
    dispositivo,
    base,
    top_k=5
):

    identificacao = identificar_planta(
        modelo_identificador,
        classes_vegetais,
        imagem,
        dispositivo,
        top_k=3
    )

    return aplicar_identificacao_vegetal(
        modelo_diagnostico,
        classes_diagnostico,
        imagem,
        dispositivo,
        base,
        identificacao,
        top_k=top_k
    )
