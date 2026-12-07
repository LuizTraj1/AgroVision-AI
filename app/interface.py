import sys
import json
import hashlib
from pathlib import Path
from io import BytesIO
from time import perf_counter

import streamlit as st
import torch
from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parents[1]

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.inferencia import carregar_modelo
from app.gradcam import gerar_gradcam
from app.comparacao import exibir_comparacao
from app.relatorio_pdf import gerar_pdf
from app.diagnostico import (
    carregar_base,
    gerar_diagnostico,
    listar_plantas,
    obter_grupo_vegetal
)

# =====================================================
# CONFIGURACAO DA INTERFACE
# =====================================================

st.set_page_config(
    page_title="AgroVision AI",
    page_icon="🌱",
    layout="wide"
)

NOMES_MODELOS = {
    "E1": "Baseline",
    "E2": "Data Augmentation",
    "E3": "Fine-tuning",
    "E4": "Augmentation + Fine-tuning"
}

DISPOSITIVO = (
    "cuda" if torch.cuda.is_available()
    else "cpu"
)

# =====================================================
# CARREGAMENTO DOS RECURSOS
# =====================================================

@st.cache_resource(max_entries=4)
def obter_modelo(experimento, semente):
    return carregar_modelo(
        experimento,
        semente,
        DISPOSITIVO
    )


@st.cache_data
def obter_base():
    return carregar_base()


# =====================================================
# CONFIGURACOES LATERAIS
# =====================================================

with st.sidebar:

    st.title("🌱 AgroVision AI")

    st.caption(
        "Sistema inteligente de auxílio "
        "ao diagnóstico vegetal"
    )

    st.divider()

    st.subheader("Configurações")

    experimento = st.selectbox(
        "Modelo",
        options=list(NOMES_MODELOS),
        format_func=lambda x: (
            f"{x} - {NOMES_MODELOS[x]}"
        )
    )

    semente = st.selectbox(
        "Semente",
        options=[42, 123, 2026]
    )

    st.divider()

    st.write(
        "Dispositivo:",
        "GPU (CUDA)" if DISPOSITIVO == "cuda" else "CPU"
    )

    st.metric("Grupos de plantas", 14)

    st.metric("Classes disponíveis", 38)

    st.metric("Modelos treinados", 12)

    st.caption(
        "Arquitetura EfficientNet-B0"
    )

    st.divider()

    st.caption(
        "Projeto acadêmico de Aprendizado Profundo."
    )


# =====================================================
# FUNCOES AUXILIARES
# =====================================================

from app.identificacao_vegetal import (
    DIRETORIO_E5,
    carregar_identificador,
)

from app.diagnostico_hierarquico import (
    gerar_diagnostico_hierarquico,
)


def e5_disponivel(semente):

    pasta = DIRETORIO_E5 / f"seed_{semente}"

    return all(
        (pasta / nome).is_file()
        for nome in [
            "resumo.json",
            "configuracao.json",
            "melhor_modelo.pth",
        ]
    )


@st.cache_resource(max_entries=1)
def obter_identificador_web(semente, dispositivo):

    return carregar_identificador(
        semente,
        dispositivo
    )


def exibir_lista(itens):

    if not itens:
        st.write("Não se aplica ou não informado.")
        return

    for item in itens:
        st.markdown(f"- {item}")


def formatar_confianca(valor):

    p = float(valor) * 100

    if 99.99 < p < 100:
        return ">99,99%"

    if 0 < p < 0.01:
        return "<0,01%"

    return f"{p:.2f}%".replace(".", ",")


def exibir_relatorio(resultado, tempo):

    st.divider()

    st.header("Resultado da classificação")

    manual = (
        resultado.get("modo_analise") == "manual"
    )

    hierarquico = (
        resultado.get("modo_analise") == "hierarquico"
    )

    restrito = manual or hierarquico

    inconclusivo = (
        resultado.get("status_analise")
        == "inconclusivo"
    )

    if hierarquico:

        st.caption("MODO HIERÁRQUICO EXPERIMENTAL")

        identificacao = resultado["identificacao_vegetal"]

        st.subheader(
            "Planta identificada pelo E5"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            identificacao["planta_nome"],
            formatar_confianca(
                identificacao["confianca"]
            )
        )

        c2.metric(
            "Pontuação vegetal do diagnóstico",
            formatar_confianca(
                resultado["pontuacao_grupo_diagnostico"]
            )
        )

        with st.expander("Top 3 plantas identificadas"):

            for alternativa in identificacao["alternativas"]:

                st.write(alternativa["nome"])

                st.progress(
                    float(alternativa["probabilidade"]),
                    text=formatar_confianca(
                        alternativa["probabilidade"]
                    )
                )

        direta = resultado["previsao_direta"]

        st.write(
            "Classificação direta:",
            direta["planta_nome"],
            "—",
            direta["hipotese"],
            formatar_confianca(direta["confianca"])
        )

        if resultado["divergencia_planta"]:

            st.warning(
                "O E5 e o modelo de diagnóstico "
                "discordam sobre a planta."
            )

        st.caption(
            "As pontuações das duas redes são "
            "independentes no cálculo e não "
            "devem ser multiplicadas nem interpretadas "
            "como confirmação da doença."
        )

    if manual:

        st.caption("MODO MANUAL")

        st.write(
            "Planta informada pelo usuário:",
            resultado["planta_informada"]
        )

        direta = resultado["previsao_direta"]

        st.write(
            "Classificação direta da rede:",
            direta["planta_nome"],
            "—",
            direta["hipotese"],
            formatar_confianca(direta["confianca"])
        )

        st.metric(
            "Pontuação total da planta informada",
            formatar_confianca(
                resultado["pontuacao_planta_informada"]
            )
        )

        if resultado["divergencia_planta"]:

            st.warning(
                "A classificação direta diverge "
                "da planta informada pelo usuário."
            )

    if inconclusivo:

        st.warning(
            "RESULTADO INCONCLUSIVO. "
            "A condição abaixo é somente uma "
            "classe candidata, não um diagnóstico."
        )

    st.caption(
        "Hipótese candidata"
        if restrito
        else "Possível diagnóstico"
    )

    st.subheader(
        resultado["hipotese_principal"]
    )

    nomes = resultado.get("nomes_alternativos", [])

    if nomes:
        st.caption(
            "Também conhecida como: " + ", ".join(nomes)
        )

    c1, c2, c3 = st.columns(3)

    with c1:

        st.caption(
            "Planta informada"
            if manual
            else "Planta identificada pelo E5"
            if hierarquico
            else "Planta provável"
        )

        st.subheader(
            resultado.get(
                "planta_nome", resultado["cultura"]
            )
        )

        taxonomia = resultado.get("nome_cientifico")

        if taxonomia:
            st.caption("Taxonomia de referência")
            st.markdown(f"*{taxonomia}*")

    with c2:

        st.caption("Categoria")

        st.write(
            resultado.get(
                "categoria", resultado["tipo"]
            )
        )

    c3.metric(
        "Pontuação original do modelo"
        if restrito
        else "Confiança do modelo",
        formatar_confianca(resultado["confianca"])
    )

    st.progress(
        float(resultado["confianca"])
    )

    st.warning(resultado["aviso"])
    st.info(resultado["aviso_confianca"])

    if inconclusivo:

        st.info(
            "As informações abaixo pertencem à ficha "
            "da classe candidata. Não devem ser "
            "interpretadas como confirmação da doença "
            "nem utilizadas para decidir tratamentos."
        )

    st.subheader("Possíveis agentes causadores")

    agentes = resultado["agentes_associados"]

    if agentes:

        for agente in agentes:
            st.markdown(f"- *{agente}*")

    else:

        st.write(
            "Nenhum agente associado à classe "
            "prevista como saudável."
        )

    st.write(resultado["descricao"])

    abas = st.tabs([
        "Sintomas",
        "Condições favoráveis",
        "Disseminação",
        "Prevenção",
        "Referências"
    ])

    with abas[0]:

        st.subheader("Sintomas típicos da condição")

        exibir_lista(
            resultado["sintomas_caracteristicos"]
        )

        st.caption(
            "Estes sintomas pertencem à ficha "
            "fitopatológica. Não foram detectados "
            "individualmente na fotografia."
        )

    with abas[1]:

        exibir_lista(
            resultado["condicoes_favoraveis"]
        )

    with abas[2]:

        st.write(
            resultado["disseminacao"]
        )

    with abas[3]:

        exibir_lista(
            resultado["prevencao"]
        )

    with abas[4]:

        nome_original = resultado.get(
            "nome_original_dataset"
        )

        if nome_original:
            st.write(
                "Nomenclatura original do dataset:",
                nome_original
            )

        exibir_lista(
            resultado["referencias"]
        )

    st.divider()

    st.subheader(
        f'{len(resultado["alternativas"])} '
        "classes com maior pontuação"
    )

    for i, alternativa in enumerate(
        resultado["alternativas"],
        start=1
    ):

        probabilidade = alternativa["probabilidade"]

        st.markdown(
            f'**{i}. {alternativa.get("planta_nome", alternativa["cultura"])} — '
            f'{alternativa["nome"]}**'
        )

        st.caption(
            alternativa.get(
                "categoria", alternativa["tipo"]
            )
        )

        st.progress(
            float(probabilidade),
            text=formatar_confianca(probabilidade)
        )

    st.divider()

    st.caption(
        f"Tempo de processamento do relatório: "
        f"{tempo:.3f} segundos"
    )

    st.caption(
        f"Classe original: "
        f'{resultado["classe_original"]}'
    )

    relatorio = {
        "experimento": experimento,
        "semente": semente,
        "dispositivo": DISPOSITIVO,
        "tempo_processamento_segundos": tempo,
        **resultado
    }

    st.download_button(
        label="Baixar relatório em JSON",
        data=json.dumps(
            relatorio,
            ensure_ascii=False,
            indent=4
        ),
        file_name="relatorio_agrovision.json",
        mime="application/json"
    )






# =====================================================
# EXPLICABILIDADE - GRAD-CAM
# =====================================================

def exibir_gradcam(
    imagem,
    salvo,
    experimento,
    semente
):

    st.divider()

    st.header("Inteligência Artificial Explicável")

    st.write(
        "Visualize as regiões da imagem que "
        "contribuíram positivamente para a "
        "classificação da rede neural."
    )

    st.caption(
        "Método: Grad-CAM | EfficientNet-B0"
    )

    if salvo["resultado"].get("modo_analise") == "hierarquico":

        st.info(
            "O mapa explica a classe candidata "
            "do modelo de diagnóstico, não a "
            "identificação vegetal do E5."
        )

    if st.button(
        "Gerar mapa de calor",
        key="gerar_gradcam"
    ):

        salvo.pop("gradcam", None)

        try:

            with st.spinner(
                "Calculando o mapa de ativação..."
            ):

                modelo, classes = obter_modelo(
                    experimento,
                    semente
                )

                classe = salvo["resultado"][
                    "classe_original"
                ]

                indice = classes.index(classe)

                resultado_cam = gerar_gradcam(
                    modelo,
                    imagem,
                    DISPOSITIVO,
                    indice_classe=indice
                )

                salvo["gradcam"] = resultado_cam

                st.session_state[
                    "resultado_agrovision"
                ] = salvo

        except Exception as erro:

            st.error(
                f"Erro ao gerar Grad-CAM: {erro}"
            )

    cam = salvo.get("gradcam")

    if cam is None:
        return

    if not cam["mapa_valido"]:

        st.warning(
            "O mapa não apresenta contraste "
            "espacial suficiente para interpretação."
        )

        return

    c1, c2, c3 = st.columns(3)

    with c1:

        st.image(
            cam["recorte"],
            caption="Entrada da rede — 224 x 224"
        )

    with c2:

        st.image(
            cam["mapa_calor"],
            caption="Mapa de calor Grad-CAM"
        )

    with c3:

        st.image(
            cam["sobreposicao"],
            caption="Sobreposição do mapa"
        )

    st.subheader("Como interpretar")

    st.markdown(
        "- **Vermelho e amarelo:** maior "
        "contribuição positiva relativa.\n"
        "- **Verde:** contribuição intermediária.\n"
        "- **Azul:** menor contribuição relativa."
    )

    st.write(
        "Classe analisada:",
        salvo["resultado"]["hipotese_principal"]
    )

    st.caption(
        "Resolução original das ativações: "
        f'{cam["formato_ativacoes"]}'
    )

    st.warning(
        "O Grad-CAM não representa uma segmentação "
        "da doença. As regiões destacadas podem "
        "incluir folhas, lesões, fundos ou outras "
        "características utilizadas pela rede."
    )

    buffer = BytesIO()

    cam["sobreposicao"].save(
        buffer,
        format="PNG"
    )

    st.download_button(
        label="Baixar visualização Grad-CAM",
        data=buffer.getvalue(),
        file_name="agrovision_gradcam.png",
        mime="image/png"
    )




# =====================================================
# EXPORTACAO DO RELATORIO PDF
# =====================================================

def exibir_exportacao_pdf(
    imagem,
    salvo,
    experimento,
    semente
):

    st.divider()

    st.header("Exportar relatório completo")



    st.write(
        "Gere um documento PDF contendo "
        "os resultados da análise vegetal."
    )

    gradcam = salvo.get("gradcam")
    comparacao = salvo.get("comparacao")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Relatório fitopatológico",
        "Disponível"
    )

    c2.metric(
        "Grad-CAM",
        "Incluído" if gradcam else "Não gerado"
    )

    c3.metric(
        "Comparação",
        "Incluída" if comparacao else "Não realizada"
    )

    if st.button(
        "Gerar relatório em PDF",
        key="gerar_relatorio_pdf",
        type="primary"
    ):

        salvo.pop("pdf", None)

        try:

            with st.spinner(
                "Preparando o relatório PDF..."
            ):

                pdf = gerar_pdf(
                    resultado=salvo["resultado"],
                    imagem=imagem,
                    experimento=experimento,
                    semente=semente,
                    dispositivo=DISPOSITIVO,
                    gradcam=gradcam,
                    comparacao=comparacao
                )

                salvo["pdf"] = {
                    "dados": pdf,
                    "gradcam": gradcam,
                    "comparacao": comparacao
                }

                st.session_state[
                    "resultado_agrovision"
                ] = salvo

            st.success(
                "Relatório PDF gerado com sucesso."
            )

        except Exception as erro:

            st.error(
                f"Erro ao gerar relatório: {erro}"
            )

    pdf_salvo = salvo.get("pdf")

    if pdf_salvo is not None:

        atualizado = (
            pdf_salvo["gradcam"] is gradcam
            and pdf_salvo["comparacao"] is comparacao
        )

        if not atualizado:

            st.info(
                "A análise foi atualizada. "
                "Gere novamente o relatório PDF."
            )

        else:

            st.download_button(
                label="Baixar relatório em PDF",
                data=pdf_salvo["dados"],
                file_name=(
                    f"agrovision_{experimento}"
                    f"_seed_{semente}.pdf"
                ),
                mime="application/pdf",
                key="baixar_relatorio_pdf"
            )

            st.caption(
                "Tamanho do documento: "
                f'{len(pdf_salvo["dados"]) / 1024:.2f} KB'
            )

    st.caption(
        "Documento experimental de auxílio "
        "ao diagnóstico vegetal."
    )


# =====================================================
# PAGINA PRINCIPAL
# =====================================================

st.markdown("""
<div style="
    background: linear-gradient(120deg, #193426, #23553A);
    padding: 32px;
    border-radius: 18px;
    border: 1px solid #398653;
    margin-bottom: 24px;
">
    <p style="
        color: #8ED9A5;
        font-size: 12px;
        letter-spacing: 2px;
    ">
        AGRICULTURA DIGITAL · DEEP LEARNING
    </p>
    <h1 style="color: #F1F8EF; margin: 0;">
        🌱 AgroVision AI
    </h1>
    <p style="color: #B4CBB9; margin-top: 12px;">
        UFRN · Escola de Ciências e Tecnologia
    </p>
</div>
""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)

c1.metric("Grupos de plantas", 14)
c2.metric("Classes foliares", 38)
c3.metric("Modelos de diagnóstico", 12)

st.divider()

st.markdown(
    "### Sistema inteligente de auxílio "
    "ao diagnóstico de doenças foliares"
)

st.write(
    "Envie uma fotografia de uma folha para "
    "consultar possíveis condições foliares, "
    "agentes associados e orientações preventivas."
)

st.warning(
    "Protótipo acadêmico experimental. "
    "O sistema possui limitações importantes "
    "em fotografias de ambientes não controlados "
    "e não substitui um profissional especializado."
)

pagina_diagnostico, pagina_pesquisa = st.tabs([
    "🔍 Diagnóstico vegetal",
    "📊 Resultados científicos"
])


# =====================================================
# DIAGNOSTICO VEGETAL
# =====================================================

with pagina_diagnostico:

    base_seletor = obter_base()
    plantas_disponiveis = listar_plantas(base_seletor)

    planta_selecionada = st.selectbox(
        "Identificação da planta",
        options=[
            None,
            "__e5__",
            *plantas_disponiveis.keys(),
            "__outra__"
        ],
        format_func=lambda grupo: (
            "Classificação direta — 38 classes"
            if grupo is None
            else "Identificação automática — E5"
            if grupo == "__e5__"
            else "Outra planta (não cadastrada)"
            if grupo == "__outra__"
            else plantas_disponiveis[grupo]
        ),
        key="seletor_planta"
    )

    if planta_selecionada is None:

        st.caption(
            "Modo direto: análise de todas as "
            "38 classes disponíveis."
        )

    elif planta_selecionada == "__e5__":

        st.info(
            "Modo hierárquico experimental: "
            "o E5 identifica a planta antes "
            "da classificação foliar."
        )

        st.caption(
            "Identificação restrita aos 14 grupos "
            "vegetais cadastrados. Não representa "
            "confirmação botânica."
        )

        if not e5_disponivel(semente):

            st.warning(
                "O identificador E5 ainda não está "
                "disponível para esta semente."
            )

    elif planta_selecionada == "__outra__":

        st.warning(
            "Esta planta não está contemplada "
            "no treinamento dos modelos."
        )

    else:

        candidatas = [
            ficha["nome"]
            for classe, ficha in base_seletor.items()
            if obter_grupo_vegetal(classe)
            == planta_selecionada
        ]

        st.success(
            "Modo manual: "
            + plantas_disponiveis[planta_selecionada]
        )

        with st.expander(
            f"Condições cadastradas ({len(candidatas)})"
        ):

            for nome in candidatas:
                st.write("- " + nome)

        if len(candidatas) == 1:

            st.warning(
                "Existe apenas uma classe para esta "
                "planta. Não é possível diferenciar "
                "suas condições foliares."
            )

    arquivo = st.file_uploader(
        "Enviar fotografia da folha",
        type=["jpg", "jpeg", "png"]
    )

    if arquivo is None:

        st.info(
            "Selecione uma fotografia "
            "para iniciar a análise."
        )

    else:

        imagem = None

        try:

            if arquivo.size > 10 * 1024 * 1024:
                raise ValueError(
                    "O arquivo excede 10 MB."
                )

            conteudo = arquivo.getvalue()

            with Image.open(
                BytesIO(conteudo)
            ) as original:

                if original.width * original.height > 20000000:
                    raise ValueError(
                        "Imagem excede 20 megapixels."
                    )

                imagem = ImageOps.exif_transpose(
                    original
                ).convert("RGB")

        except Exception as erro:

            st.error(
                f"Não foi possível abrir "
                f"a fotografia: {erro}"
            )

        if imagem is not None:

            assinatura = (
                hashlib.sha256(conteudo).hexdigest(),
                experimento,
                semente,
                planta_selecionada
            )

            coluna_imagem, coluna_info = st.columns(
                [1, 1]
            )

            with coluna_imagem:

                st.image(
                    imagem,
                    caption="Fotografia enviada",
                    width=350
                )

            with coluna_info:

                st.subheader(
                    "Informações da análise"
                )

                st.write(
                    "Arquivo:",
                    arquivo.name
                )

                st.write(
                    "Dimensões:",
                    f"{imagem.width} x {imagem.height}"
                )

                st.write(
                    "Modelo:",
                    NOMES_MODELOS[experimento]
                )

                st.write(
                    "Semente:",
                    semente
                )

                executar = st.button(
                    "Analisar fotografia",
                    type="primary",
                    disabled=(
                        planta_selecionada == "__outra__"
                        or (
                            planta_selecionada == "__e5__"
                            and not e5_disponivel(semente)
                        )
                    )
                )

            if executar:

                st.session_state.pop(
                    "resultado_agrovision",
                    None
                )

                try:

                    with st.spinner(
                        "Analisando a fotografia..."
                    ):

                        modelo, classes = obter_modelo(
                            experimento,
                            semente
                        )

                        base = obter_base()

                        inicio = perf_counter()

                        if planta_selecionada == "__e5__":

                            identificador, classes_vegetais = (
                                obter_identificador_web(
                                    semente,
                                    str(DISPOSITIVO)
                                )
                            )

                            resultado = gerar_diagnostico_hierarquico(
                                identificador,
                                classes_vegetais,
                                modelo,
                                classes,
                                imagem,
                                DISPOSITIVO,
                                base
                            )

                        else:

                            resultado = gerar_diagnostico(
                                modelo,
                                classes,
                                imagem,
                                DISPOSITIVO,
                                base,
                                planta_selecionada=planta_selecionada
                            )

                        tempo = perf_counter() - inicio

                    st.session_state[
                        "resultado_agrovision"
                    ] = {
                        "assinatura": assinatura,
                        "resultado": resultado,
                        "tempo": tempo
                    }

                except Exception as erro:

                    st.error(
                        f"Erro durante a classificação: "
                        f"{erro}"
                    )

            salvo = st.session_state.get(
                "resultado_agrovision"
            )

            if (
                salvo
                and salvo["assinatura"] == assinatura
            ):

                exibir_relatorio(
                    salvo["resultado"],
                    salvo["tempo"]
                )

                exibir_gradcam(
                    imagem,
                    salvo,
                    experimento,
                    semente
                )

                exibir_comparacao(
                    imagem,
                    salvo,
                    semente,
                    DISPOSITIVO,
                    obter_modelo,
                    obter_base
                )

                exibir_exportacao_pdf(
                    imagem,
                    salvo,
                    experimento,
                    semente
                )



# =====================================================
# RESULTADOS DA PESQUISA
# =====================================================

with pagina_pesquisa:

    st.header("Avaliação científica dos modelos")

    st.write(
        "O projeto investiga a capacidade de "
        "generalização de modelos de Deep Learning "
        "treinados no PlantVillage e avaliados "
        "externamente no PlantDoc."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Modelos avaliados",
        12
    )

    c2.metric(
        "Previsões validadas",
        "100.392"
    )

    c3.metric(
        "Imagens externas",
        222
    )

    st.subheader(
        "F1 Macro médio entre três sementes"
    )

    st.table({
        "Experimento": [
            "E1 - Baseline",
            "E2 - Augmentation",
            "E3 - Fine-tuning",
            "E4 - Combinado"
        ],
        "PlantVillage - cenário A (%)": [
            96.4635,
            95.0710,
            98.0611,
            97.7298
        ],
        "PlantDoc - cenário A (%)": [
            33.6391,
            30.5539,
            29.2682,
            31.9669
        ]
    })

    st.caption(
        "Cenário A: 11 classes de referência, "
        "1.995 imagens internas e 83 externas."
    )

    st.subheader("Gráficos científicos")

    pasta_graficos = (
        RAIZ / "results" / "graficos_cientificos"
    )

    figuras = {
        "Generalização entre domínios":
            "fig02_gap_generalizacao.png",

        "Cenários externos":
            "fig03_cenarios_externos.png",

        "Calibração dos modelos":
            "fig04_calibracao.png",

        "Decomposição dos erros":
            "fig05_decomposicao_erros.png",

        "Desempenho por classe":
            "fig06_f1_por_classe.png"
    }

    figura = st.selectbox(
        "Selecionar gráfico",
        list(figuras)
    )

    caminho = pasta_graficos / figuras[figura]

    if caminho.is_file():

        st.image(str(caminho))

    else:

        st.info(
            "Gráfico não disponível nesta instalação."
        )

    st.warning(
        "Os resultados demonstram uma queda "
        "expressiva de desempenho e um elevado "
        "excesso de confiança no domínio externo."
    )


# =====================================================
# RODAPE INSTITUCIONAL
# =====================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align: center;
        color: #B4CBB9;
        padding: 24px;
        font-size: 13px;
    ">
        <strong>AgroVision AI — 2026</strong><br>
        Universidade Federal do Rio Grande do Norte<br>
        Escola de Ciências e Tecnologia<br>
        Aprendizado Profundo<br><br>
        Protótipo acadêmico experimental
    </div>
    """,
    unsafe_allow_html=True
)
