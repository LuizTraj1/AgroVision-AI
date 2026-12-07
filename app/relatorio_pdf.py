from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape, quoteattr

from PIL import ImageOps

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image as PDFImage,
    Table,
    TableStyle,
    KeepTogether
)


VERDE = colors.HexColor("#193426")
VERDE_CLARO = colors.HexColor("#EAF3ED")
CINZA = colors.HexColor("#647568")

NOMES_MODELOS = {
    "E1": "Baseline",
    "E2": "Data Augmentation",
    "E3": "Fine-tuning",
    "E4": "Augmentation + Fine-tuning"
}


# =====================================================
# FORMATACAO
# =====================================================


def formatar_confianca(valor):

    percentual = float(valor) * 100

    if percentual > 99.99:
        return ">99,99%"

    if 0 < percentual < 0.01:
        return "<0,01%"

    return f"{percentual:.2f}%".replace(".", ",")


def criar_estilos():

    estilos = getSampleStyleSheet()

    estilos["Title"].textColor = VERDE
    estilos["Title"].fontSize = 23
    estilos["Title"].leading = 28

    estilos["Heading2"].textColor = VERDE
    estilos["Heading2"].spaceBefore = 14
    estilos["Heading2"].spaceAfter = 8

    estilos["Normal"].fontSize = 10
    estilos["Normal"].leading = 15
    estilos["Normal"].spaceAfter = 5

    estilos["BodyText"].fontSize = 10
    estilos["BodyText"].leading = 15

    return estilos


def imagem_pdf(imagem, largura, altura):

    imagem = ImageOps.exif_transpose(imagem)
    imagem = imagem.convert("RGB")
    imagem.thumbnail((1200, 1200))

    buffer = BytesIO()
    imagem.save(buffer, format="PNG")
    buffer.seek(0)

    w, h = imagem.size

    escala = min(largura / w, altura / h)

    return PDFImage(
        buffer,
        width=w * escala,
        height=h * escala
    )


def decorar_pagina(canvas, doc):

    largura, altura = A4

    canvas.saveState()

    canvas.setFillColor(VERDE)

    canvas.rect(
        0, altura - 1.6 * cm,
        largura, 1.6 * cm,
        fill=1, stroke=0
    )

    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 14)

    canvas.drawString(
        1.7 * cm,
        altura - 1.0 * cm,
        "AgroVision AI"
    )

    canvas.setFillColor(CINZA)
    canvas.setFont("Helvetica", 8)

    canvas.drawString(
        1.7 * cm, 1.0 * cm,
        "UFRN | Protótipo acadêmico experimental"
    )

    canvas.drawRightString(
        largura - 1.7 * cm,
        1.0 * cm,
        f"Página {doc.page}"
    )

    canvas.restoreState()


# =====================================================
# GERAR RELATORIO
# =====================================================

def gerar_pdf(
    resultado,
    imagem,
    experimento,
    semente,
    dispositivo,
    gradcam=None,
    comparacao=None
):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.7 * cm,
        leftMargin=1.7 * cm,
        topMargin=2.2 * cm,
        bottomMargin=1.8 * cm,
        title="Relatorio AgroVision AI",
        author="AgroVision AI - Projeto academico UFRN"
    )

    estilos = criar_estilos()
    elementos = []

    def texto(conteudo, estilo="Normal"):

        elementos.append(
            Paragraph(
                escape(str(conteudo)),
                estilos[estilo]
            )
        )

    def secao(titulo):

        texto(titulo, "Heading2")

    def lista(itens):

        if not itens:

            texto("Não se aplica ou não informado.")
            return

        for item in itens:

            texto(f"- {item}")

    def tabela(cabecalho, linhas, larguras):

        dados = [
            [
                Paragraph(
                    escape(str(c)),
                    estilos["Normal"]
                )
                for c in linha
            ]
            for linha in [cabecalho] + linhas
        ]

        t = Table(
            dados,
            colWidths=larguras,
            repeatRows=1
        )

        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             VERDE_CLARO),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("GRID", (0, 0), (-1, -1),
             0.4, colors.lightgrey),

            ("LEFTPADDING", (0, 0), (-1, -1), 8),

            ("RIGHTPADDING", (0, 0), (-1, -1), 8),

            ("TOPPADDING", (0, 0), (-1, -1), 6),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
        ]))

        elementos.append(t)
        elementos.append(Spacer(1, 0.3 * cm))

    # =================================================
    # IDENTIFICACAO
    # =================================================

    texto(
        "Relatório de auxílio ao diagnóstico vegetal",
        "Title"
    )

    texto("Universidade Federal do Rio Grande do Norte")
    texto("Escola de Ciências e Tecnologia")
    texto("Aprendizado Profundo - 2026.2")

    texto(
        "Gerado em: "
        + datetime.now(timezone.utc).strftime(
            "%d/%m/%Y %H:%M UTC"
        )
    )

    secao("1. Informações da análise")

    tabela(
        ["Parâmetro", "Resultado"],
        [
            ["Experimento",
             f"{experimento} - {NOMES_MODELOS[experimento]}"],

            ["Semente", semente],
            ["Dispositivo", "GPU (CUDA)" if str(dispositivo).startswith("cuda") else str(dispositivo).upper()],
            ["Arquitetura", "EfficientNet-B0"],
            ["Classes disponíveis", 38]
        ],
        [doc.width * 0.35, doc.width * 0.65]
    )

    secao("2. Fotografia analisada")

    elementos.append(
        imagem_pdf(
            imagem,
            12 * cm,
            5.5 * cm
        )
    )

    # =================================================
    # HIPOTESE PRINCIPAL
    # =================================================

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

    inicio_resultado = len(elementos)

    secao("3. Resultado da classificação")

    texto(
        "Modo de análise: "
        + (
            "Seleção manual da planta"
            if manual
            else "Identificação automática pelo E5"
            if hierarquico
            else "Classificação direta entre 38 classes"
        )
    )

    if hierarquico:

        identificacao = resultado["identificacao_vegetal"]

        texto("Identificação vegetal experimental - E5")

        texto(
            "Planta identificada automaticamente: "
            + identificacao["planta_nome"]
        )

        texto(
            "Pontuação da identificação vegetal: "
            + formatar_confianca(
                identificacao["confianca"]
            )
        )

        texto(
            "Pontuação total do grupo no diagnóstico: "
            + formatar_confianca(
                resultado["pontuacao_grupo_diagnostico"]
            )
        )

        texto(
            "Quantidade de classes candidatas: "
            + str(
                resultado["quantidade_classes_candidatas"]
            )
        )

        direta = resultado["previsao_direta"]

        texto(
            "Classificação direta da rede: "
            + direta["planta_nome"]
            + " - "
            + direta["hipotese"]
            + " ("
            + formatar_confianca(direta["confianca"])
            + ")"
        )

        if resultado["divergencia_planta"]:

            texto(
                "ATENÇÃO: o E5 e o modelo de "
                "diagnóstico discordam sobre a planta."
            )

        texto("Três principais identificações vegetais:")

        tabela(
            ["Posição", "Planta", "Pontuação"],
            [
                [
                    i,
                    item["nome"],
                    formatar_confianca(
                        item["probabilidade"]
                    )
                ]
                for i, item in enumerate(
                    identificacao["alternativas"],
                    start=1
                )
            ],
            [
                doc.width * 0.15,
                doc.width * 0.55,
                doc.width * 0.30
            ]
        )

        texto(
            "As pontuações das duas redes são "
            "apresentadas separadamente e não "
            "representam confirmação botânica "
            "ou fitopatológica."
        )

    if manual:

        direta = resultado["previsao_direta"]

        texto(
            "Planta informada pelo usuário: "
            + resultado["planta_informada"]
        )

        texto(
            "Classificação direta da rede: "
            + direta["planta_nome"]
            + " - "
            + direta["hipotese"]
            + " ("
            + formatar_confianca(direta["confianca"])
            + ")"
        )

        texto(
            "Pontuação total da planta informada: "
            + formatar_confianca(
                resultado["pontuacao_planta_informada"]
            )
        )

        texto(
            "Quantidade de classes candidatas: "
            + str(
                resultado["quantidade_classes_candidatas"]
            )
        )

        if resultado["divergencia_planta"]:

            texto(
                "ATENÇÃO: a classificação direta "
                "diverge da planta informada."
            )

    if inconclusivo:

        texto(
            "RESULTADO INCONCLUSIVO",
            "Heading2"
        )

        texto(
            "A condição apresentada abaixo é somente "
            "uma classe candidata, não um diagnóstico."
        )

    elif restrito:

        texto("Hipótese candidata")

    texto(
        resultado["hipotese_principal"],
        "Heading2"
    )

    tabela(
        ["Informação", "Resultado"],
        [
            [
             "Planta informada"
             if manual
             else "Planta identificada pelo E5"
             if hierarquico
             else "Planta provável",
             resultado.get("planta_nome", resultado["cultura"])],

            ["Taxonomia de referência",
             resultado.get("nome_cientifico") or "Não informada"],

            ["Categoria",
             resultado.get("categoria", resultado["tipo"])],

            ["Nomes alternativos",
             ", ".join(resultado.get("nomes_alternativos") or [])
             or "Não informados"],

            ["Nomenclatura original do dataset",
             resultado.get("nome_original_dataset") or "Não informada"],

            [
             "Pontuação original do modelo"
             if restrito
             else "Confiança do modelo",
             formatar_confianca(resultado["confianca"])],

            ["Classe original",
             resultado["classe_original"]]
        ],
        [doc.width * 0.35, doc.width * 0.65]
    )

    texto(
        "A confiança do modelo não representa "
        "a probabilidade de confirmação da condição."
    )

    texto(resultado["aviso"])

    bloco_resultado = elementos[inicio_resultado:]

    if not hierarquico:

        elementos[inicio_resultado:] = [
            KeepTogether(bloco_resultado)
        ]

    if inconclusivo:

        texto(
            "As informações fitopatológicas a seguir "
            "pertencem à ficha da classe candidata. "
            "Não representam confirmação da doença "
            "nem devem fundamentar decisões de tratamento."
        )

    secao("4. Possíveis agentes causadores")

    lista(resultado["agentes_associados"])

    texto(resultado["descricao"])

    secao("5. Sintomas típicos da condição")

    lista(resultado["sintomas_caracteristicos"])

    texto(
        "Os sintomas descritos são informações "
        "da ficha fitopatológica, não detecções "
        "individuais realizadas na fotografia."
    )

    secao("6. Condições favoráveis")

    lista(resultado["condicoes_favoraveis"])

    secao("7. Disseminação")

    texto(resultado["disseminacao"])

    secao("8. Orientações preventivas")

    lista(resultado["prevencao"])

    # =================================================
    # TOP 5
    # =================================================

    secao(
        "9. Classes candidatas da planta informada"
        if manual
        else "9. Classes candidatas da planta identificada"
        if hierarquico
        else "9. Classificações alternativas"
    )

    if restrito:

        texto(
            "As pontuações originais foram preservadas "
            "sem renormalização após o filtro vegetal."
        )

    linhas = []

    for i, item in enumerate(
        resultado["alternativas"], start=1
    ):

        linhas.append([
            i,
            item.get("planta_nome", item["cultura"]),
            item["nome"],
            item.get("categoria", item["tipo"]),
            formatar_confianca(item["probabilidade"])
        ])

    tabela(
        [
            "Pos.",
            "Planta",
            "Hipótese candidata"
            if restrito else "Possível diagnóstico",
            "Categoria",
            "Pontuação"
            if restrito else "Confiança"
        ],
        linhas,
        [
            doc.width * 0.08,
            doc.width * 0.17,
            doc.width * 0.35,
            doc.width * 0.23,
            doc.width * 0.17
        ]
    )

    # =================================================
    # GRAD-CAM
    # =================================================

    secao("10. Inteligência artificial explicável")

    if hierarquico:

        texto(
            "O Grad-CAM explica a classe candidata "
            "do modelo de diagnóstico, não a "
            "identificação vegetal do E5."
        )

    if gradcam is None:

        texto("Grad-CAM não solicitado nesta análise.")

    elif not gradcam["mapa_valido"]:

        texto(
            "Mapa sem contraste espacial suficiente "
            "para interpretação."
        )

    else:

        figuras = [
            imagem_pdf(
                gradcam[chave],
                5 * cm,
                5 * cm
            )
            for chave in [
                "recorte",
                "mapa_calor",
                "sobreposicao"
            ]
        ]

        rotulos = [
            Paragraph(nome, estilos["Normal"])
            for nome in [
                "Entrada da rede",
                "Mapa de calor",
                "Sobreposição"
            ]
        ]

        t = Table(
            [figuras, rotulos],
            colWidths=[doc.width / 3] * 3
        )

        t.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ]))

        elementos.append(t)

        texto(
            "Resolução original das ativações: "
            + str(gradcam["formato_ativacoes"])
        )

        texto(
            "Regiões mais quentes representam maior "
            "contribuição positiva relativa para a "
            "classe analisada."
        )

        texto(
            "O Grad-CAM não constitui segmentação "
            "da doença nem confirmação da lesão."
        )

    # =================================================
    # COMPARACAO DOS EXPERIMENTOS
    # =================================================

    secao("11. Comparação entre experimentos")

    if not comparacao:

        texto(
            "Comparação não realizada nesta análise."
        )

    else:

        linhas = []

        for item in comparacao:

            d = item["diagnostico"]

            linhas.append([
                item["experimento"],
                d.get("planta_nome", d["cultura"]),
                d["hipotese_principal"],
                d.get("categoria", d["tipo"]),
                formatar_confianca(d["confianca"])
            ])

        tabela(
            [
                "Modelo",
                "Planta",
                "Hipótese candidata"
                if restrito else "Possível diagnóstico",
                "Categoria",
                "Pontuação"
                if restrito else "Confiança"
            ],
            linhas,
            [
                doc.width * 0.10,
                doc.width * 0.17,
                doc.width * 0.33,
                doc.width * 0.23,
                doc.width * 0.17
            ]
        )

        classes = [
            item["diagnostico"]["classe_original"]
            for item in comparacao
        ]

        plantas = [
            item["diagnostico"]["cultura"]
            for item in comparacao
        ]

        maior = max(
            classes.count(c)
            for c in set(classes)
        )

        media = sum(
            float(item["diagnostico"]["confianca"])
            for item in comparacao
        ) / len(comparacao)

        texto(
            f"Maior concordância: {maior}/{len(comparacao)} | "
            f"Classes distintas: {len(set(classes))} | "
            f"Plantas distintas: {len(set(plantas))}"
        )

        texto(
            "Confiança média: "
            + formatar_confianca(media)
            + " (indicador descritivo, não acurácia)."
        )

        avisos = {}

        for item in comparacao:
            aviso = item["diagnostico"].get("aviso")

            if aviso and aviso != resultado["aviso"]:
                avisos.setdefault(aviso, []).append(
                    item["experimento"]
                )

        for aviso, modelos in avisos.items():
            texto(", ".join(modelos) + ": " + aviso)

        if manual:

            texto(
                "A planta foi informada pelo usuário "
                "e compartilhada entre os quatro modelos. "
                "A concordância vegetal não representa "
                "reconhecimento independente da planta."
            )

        if hierarquico:

            texto(
                "A identificação vegetal do E5 "
                "foi compartilhada entre os quatro "
                "modelos de diagnóstico. A concordância "
                "vegetal não representa quatro "
                "identificações independentes."
            )

        if restrito:

            total_inconclusivos = sum(
                item["diagnostico"]["status_analise"]
                == "inconclusivo"
                for item in comparacao
            )

            texto(
                "Resultados inconclusivos: "
                + f"{total_inconclusivos}/{len(comparacao)}"
            )

            for item in comparacao:

                d = item["diagnostico"]

                status = (
                    "Inconclusivo"
                    if d["status_analise"] == "inconclusivo"
                    else "Hipótese candidata"
                )

                texto(
                    item["experimento"]
                    + " - " + status
                    + " | Classificação direta: "
                    + d["previsao_direta"]["planta_nome"]
                    + " | Pontuação do grupo vegetal: "
                    + formatar_confianca(
                        d["pontuacao_grupo_diagnostico"]
                        if hierarquico
                        else d["pontuacao_planta_informada"]
                    )
                )

        celulas = []

        for item in comparacao:

            cam = item.get("gradcam")
            d = item["diagnostico"]

            titulo = Paragraph(
                escape(
                    f'{item["experimento"]} - '
                    f'{item["nome"]}'
                ),
                estilos["Heading2"]
            )

            legenda = Paragraph(
                escape(
                    d.get("planta_nome", d["cultura"])
                    + " | " + d["hipotese_principal"]
                    + " | "
                    + formatar_confianca(d["confianca"])
                    + (
                        " | INCONCLUSIVO"
                        if d.get("status_analise")
                        == "inconclusivo"
                        else ""
                    )
                ),
                estilos["Normal"]
            )

            celula = [titulo]

            if cam and cam["mapa_valido"]:

                celula.append(
                    imagem_pdf(
                        cam["sobreposicao"],
                        5 * cm,
                        5 * cm
                    )
                )

            else:

                celula.append(
                    Paragraph(
                        "Mapa não disponível ou sem contraste.",
                        estilos["Normal"]
                    )
                )

            celula.append(legenda)
            celulas.append(celula)

        if any(
            item.get("gradcam") is not None
            for item in comparacao
        ):

            if len(celulas) % 2:
                celulas.append("")

            linhas = [
                celulas[i:i + 2]
                for i in range(0, len(celulas), 2)
            ]

            grade = Table(
                linhas,
                colWidths=[doc.width / 2] * 2
            )

            grade.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1),
                 0.5, colors.lightgrey),
                ("INNERGRID", (0, 0), (-1, -1),
                 0.5, colors.lightgrey),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
            ]))

            elementos.append(KeepTogether([grade]))
            elementos.append(Spacer(1, 0.4 * cm))

        texto(
            "Os mapas são normalizados individualmente "
            "e explicam as respectivas classes previstas. "
            "As intensidades não são diretamente "
            "comparáveis entre modelos."
        )

        texto(
            "A concordância entre modelos não confirma "
            "a doença. Maior confiança não implica "
            "maior precisão."
        )

    # =================================================
    # REFERENCIAS E LIMITACOES
    # =================================================

    secao("12. Referências fitopatológicas")

    if resultado["referencias"]:

        for url in resultado["referencias"]:

            if url.startswith("https://"):

                elementos.append(
                    Paragraph(
                        f'<link href={quoteattr(url)} '
                        f'color="#236B45">'
                        f'{escape(url)}</link>',
                        estilos["Normal"]
                    )
                )

            else:
                texto(url)

    else:
        texto("Não se aplica ou não informado.")

    secao("13. Limitações e avisos")

    texto(resultado["aviso_confianca"])

    texto(
        "O sistema foi desenvolvido para fins "
        "acadêmicos e apresenta limitações de "
        "generalização em ambientes não controlados."
    )

    texto(
        "Este relatório não substitui avaliação "
        "por profissional especializado."
    )

    doc.build(
        elementos,
        onFirstPage=decorar_pagina,
        onLaterPages=decorar_pagina
    )

    return buffer.getvalue()
