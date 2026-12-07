from collections import Counter

import streamlit as st

from app.diagnostico import gerar_diagnostico

from app.diagnostico_hierarquico import (
    aplicar_identificacao_vegetal,
)
from app.gradcam import gerar_gradcam


NOMES = {
    "E1": "Baseline",
    "E2": "Data Augmentation",
    "E3": "Fine-tuning",
    "E4": "Augmentation + Fine-tuning"
}


def formatar_confianca(valor):

    p = float(valor) * 100

    if 99.99 < p < 100:
        return ">99,99%"

    if 0 < p < 0.01:
        return "<0,01%"

    return f"{p:.2f}%".replace(".", ",")


def exibir_comparacao(
    imagem,
    salvo,
    semente,
    dispositivo,
    obter_modelo,
    obter_base
):

    st.divider()

    st.header("Comparação entre experimentos")

    diagnostico_principal = salvo["resultado"]

    manual = (
        diagnostico_principal.get("modo_analise")
        == "manual"
    )

    hierarquico = (
        diagnostico_principal.get("modo_analise")
        == "hierarquico"
    )

    restrito = manual or hierarquico

    identificacao = (
        diagnostico_principal["identificacao_vegetal"]
        if hierarquico
        else None
    )

    if hierarquico:

        st.info(
            "Comparação hierárquica — planta "
            "identificada pelo E5: "
            + identificacao["planta_nome"]
        )

        st.caption(
            "Pontuação E5: "
            + formatar_confianca(
                identificacao["confianca"]
            )
        )

        st.caption(
            "A mesma identificação vegetal será "
            "reutilizada nos quatro experimentos."
        )

    planta_selecionada = (
        diagnostico_principal.get("grupo_planta_informada")
        if manual
        else None
    )

    if manual:

        if not planta_selecionada:
            raise ValueError("Planta informada ausente.")

        st.info(
            "Comparação em modo manual. Planta informada: "
            + diagnostico_principal["planta_informada"]
        )

        st.caption(
            "Todos os modelos analisarão somente as "
            "classes da planta selecionada. As pontuações "
            "originais serão preservadas."
        )

    st.write(
        "Compare as classificações dos quatro "
        "experimentos utilizando a mesma imagem "
        "e a mesma semente."
    )

    st.caption(f"Semente selecionada: {semente}")

    incluir_gradcam = st.checkbox(
        "Incluir mapas de calor Grad-CAM",
        value=True,
        key="comparacao_incluir_gradcam"
    )

    if st.button(
        "Comparar os quatro modelos",
        key="comparar_modelos",
        type="primary"
    ):

        salvo.pop("comparacao", None)

        resultados = []

        progresso = st.progress(0.0)

        status = st.empty()

        try:

            base = obter_base()

            for i, experimento in enumerate(NOMES):

                status.info(
                    f"Processando {experimento} "
                    f"- {NOMES[experimento]}..."
                )

                modelo, classes = obter_modelo(
                    experimento,
                    semente
                )

                if hierarquico:

                    diagnostico = aplicar_identificacao_vegetal(
                        modelo,
                        classes,
                        imagem,
                        dispositivo,
                        base,
                        identificacao
                    )

                else:

                    diagnostico = gerar_diagnostico(
                        modelo,
                        classes,
                        imagem,
                        dispositivo,
                        base,
                        planta_selecionada=planta_selecionada
                    )

                cam = None

                if incluir_gradcam:

                    indice = classes.index(
                        diagnostico["classe_original"]
                    )

                    cam = gerar_gradcam(
                        modelo,
                        imagem,
                        dispositivo,
                        indice_classe=indice
                    )

                resultados.append({
                    "experimento": experimento,
                    "nome": NOMES[experimento],
                    "diagnostico": diagnostico,
                    "gradcam": cam
                })

                progresso.progress(
                    (i + 1) / len(NOMES)
                )

            salvo["comparacao"] = resultados

            st.session_state[
                "resultado_agrovision"
            ] = salvo

            status.success(
                "Comparação concluída."
            )

        except Exception as erro:

            status.error(
                f"Erro na comparação: {erro}"
            )

        finally:

            progresso.empty()

    resultados = salvo.get("comparacao")

    if not resultados:
        return

    # =============================================
    # TABELA COMPARATIVA
    # =============================================

    st.subheader("Resultados dos quatro modelos")

    tabela = []

    for item in resultados:

        d = item["diagnostico"]

        tabela.append({
            "Modelo": item["experimento"],
            "Método": item["nome"],
            (
                "Planta informada"
                if manual
                else "Planta identificada pelo E5"
                if hierarquico
                else "Planta provável"
            ): d.get(
                "planta_nome", d["cultura"]
            ),
            "Taxonomia de referência": d.get(
                "nome_cientifico", ""
            ),
            (
                "Hipótese candidata"
                if restrito
                else "Possível diagnóstico"
            ): d["hipotese_principal"],
            "Categoria": d.get(
                "categoria", d["tipo"]
            ),
            "Confiança": formatar_confianca(d["confianca"])
        })

    if restrito:

        for linha, item in zip(tabela, resultados):

            d = item["diagnostico"]

            linha["Status"] = (
                "Inconclusivo"
                if d["status_analise"] == "inconclusivo"
                else "Hipótese candidata"
            )

            linha["Planta na classificação direta"] = (
                d["previsao_direta"]["planta_nome"]
            )

    st.table(tabela)

    # =============================================
    # CONFIANCA DOS MODELOS
    # =============================================

    st.subheader("Confiança dos modelos")

    for item in resultados:

        d = item["diagnostico"]

        st.markdown(
            f'**{item["experimento"]} — '
            f'{item["nome"]}**'
        )

        if restrito:

            if d["status_analise"] == "inconclusivo":

                st.warning(
                    "Resultado inconclusivo"
                )

            st.caption(
                "Classificação direta: "
                + d["previsao_direta"]["planta_nome"]
            )

            st.caption(
                "Pontuação total do grupo vegetal: "
                + formatar_confianca(
                    d["pontuacao_grupo_diagnostico"]
                    if hierarquico
                    else d["pontuacao_planta_informada"]
                )
            )

            st.caption(
                "Hipótese candidata:"
            )

        st.write(
            d["hipotese_principal"]
        )

        st.caption(
            "Planta provável: " +
            d.get("planta_nome", d["cultura"])
        )

        nomes = d.get("nomes_alternativos", [])

        if nomes:
            st.caption(
                "Também conhecida como: " +
                ", ".join(nomes)
            )

        st.progress(
            float(d["confianca"]),
            text=formatar_confianca(d["confianca"])
        )

        if d.get("aviso"):
            st.caption(d["aviso"])

    # =============================================
    # CONCORDANCIA ENTRE OS MODELOS
    # =============================================

    classes_previstas = [
        item["diagnostico"]["classe_original"]
        for item in resultados
    ]

    plantas_previstas = [
        item["diagnostico"].get(
            "planta_nome",
            item["diagnostico"]["cultura"]
        )
        for item in resultados
    ]

    frequencias = Counter(classes_previstas)

    maior_concordancia = max(
        frequencias.values()
    )

    confianca_media = sum(
        float(item["diagnostico"]["confianca"])
        for item in resultados
    ) / len(resultados)

    st.subheader("Concordância entre os modelos")

    if manual:

        st.warning(
            "No modo manual, a concordância sobre a "
            "planta decorre da seleção do usuário. "
            "Ela não representa reconhecimento vegetal "
            "independente pelos quatro modelos."
        )

    if hierarquico:

        st.warning(
            "A concordância vegetal decorre da "
            "identificação compartilhada do E5. "
            "Não representa quatro identificações "
            "vegetais independentes."
        )

    if restrito:

        total_inconclusivos = sum(
            item["diagnostico"]["status_analise"]
            == "inconclusivo"
            for item in resultados
        )

        st.metric(
            "Resultados inconclusivos",
            f"{total_inconclusivos}/{len(resultados)}"
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Maior concordância",
        f"{maior_concordancia}/{len(resultados)}"
    )

    c2.metric(
        "Confiança média",
        formatar_confianca(confianca_media)
    )

    c3.metric(
        "Classes distintas",
        len(set(classes_previstas))
    )

    c4.metric(
        "Plantas distintas",
        len(set(plantas_previstas))
    )

    st.caption(
        "A confiança média é um indicador "
        "descritivo, não uma medida de acurácia."
    )

    if len(set(classes_previstas)) == 1:

        st.info(
            "Os quatro modelos apresentaram "
            "a mesma classificação."
        )

    else:

        st.warning(
            "Os modelos apresentaram "
            "classificações divergentes."
        )

    # =============================================
    # COMPARACAO GRAD-CAM
    # =============================================

    if any(
        item["gradcam"] is not None
        for item in resultados
    ):

        st.subheader(
            "Comparação visual — Grad-CAM"
        )

        primeiro_cam = next(
            item["gradcam"]
            for item in resultados
            if item["gradcam"] is not None
        )

        st.image(
            primeiro_cam["recorte"],
            caption="Entrada da rede",
            width=224
        )

        mostrar_mapa_calor = st.checkbox(
            "Exibir mapas de calor em vez de sobreposições",
            value=False,
            key="comparacao_mostrar_mapa_calor"
        )

        campo_imagem = (
            "mapa_calor"
            if mostrar_mapa_calor
            else "sobreposicao"
        )

        for inicio in range(0, len(resultados), 2):

            colunas = st.columns(2)

            for coluna, item in zip(
                colunas,
                resultados[inicio:inicio + 2]
            ):

                with coluna:

                    st.markdown(
                        f'**{item["experimento"]} — '
                        f'{item["nome"]}**'
                    )

                    cam = item["gradcam"]

                    if (
                        cam is not None
                        and cam["mapa_valido"]
                    ):

                        st.image(
                            cam[campo_imagem],
                            width=280
                        )

                    else:

                        st.info(
                            "Mapa sem contraste "
                            "espacial suficiente."
                        )

                    d = item["diagnostico"]

                    if d.get("status_analise") == "inconclusivo":

                        st.warning(
                            "Resultado inconclusivo — "
                            "mapa da classe candidata."
                        )

                    st.write(
                        d["hipotese_principal"]
                    )

                    st.caption(
                        "Planta provável: " +
                        d.get("planta_nome", d["cultura"])
                    )

                    st.caption(
                        "Confiança: " +
                        formatar_confianca(d["confianca"])
                    )

        st.caption(
            "Cada mapa é normalizado individualmente "
            "e explica a classe prevista pelo "
            "respectivo modelo. As intensidades "
            "não são diretamente comparáveis."
        )

    st.warning(
        "Concordância entre modelos não confirma "
        "uma doença. O modelo com maior confiança "
        "não é necessariamente o mais correto."
    )

    st.caption(
        "Os quatro experimentos compartilham "
        "a arquitetura EfficientNet-B0 e os "
        "dados de treinamento do PlantVillage."
    )
