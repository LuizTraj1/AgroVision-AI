import io
import os
import secrets
import logging

from functools import lru_cache
from threading import Lock

from app.identificacao_vegetal import (
    DIRETORIO_E5,
    carregar_identificador,
    identificar_planta,
)

from app.diagnostico_hierarquico import (
    aplicar_identificacao_vegetal,
)

import torch

from fastapi import FastAPI, UploadFile, File, Form
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse

from PIL import Image, ImageOps, UnidentifiedImageError

from app.inferencia import (
    EXPERIMENTOS,
    SEMENTES,
    carregar_modelo,
)

from app.diagnostico import (
    carregar_base,
    validar_base,
    gerar_diagnostico,
    listar_plantas,
    obter_grupo_vegetal,
)


# =====================================================
# CONFIGURACOES
# =====================================================

VERSAO_API = "0.3.0"

LIMITE_BYTES = 10 * 1024 * 1024

LIMITE_PIXELS = 20_000_000

DISPOSITIVO = os.getenv(
    "AGROVISION_DEVICE",
    "cuda",
)

LOCK_INFERENCIA = Lock()

logger = logging.getLogger("agrovision")


# =====================================================
# APLICACAO FASTAPI
# =====================================================

app = FastAPI(
    title="AgroVision AI API",
    description="API experimental de analise foliar",
    version=VERSAO_API,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


# =====================================================
# AUTENTICACAO
# =====================================================

@app.middleware("http")
async def verificar_acesso(request: Request, call_next):

    chave_servidor = os.getenv(
        "AGROVISION_API_KEY",
        "",
    )

    chave_cliente = request.headers.get(
        "X-API-Key",
        "",
    )

    if not chave_servidor:
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Chave do servidor nao configurada."
            },
        )

    if not secrets.compare_digest(
        chave_servidor.encode(),
        chave_cliente.encode(),
    ):
        return JSONResponse(
            status_code=401,
            content={
                "detail": "Acesso nao autorizado."
            },
        )

    tamanho = request.headers.get("content-length")

    if tamanho is not None:
        try:
            if int(tamanho) > LIMITE_BYTES + 1024 * 1024:
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Requisicao muito grande."
                    },
                )
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={
                    "detail": "Tamanho invalido."
                },
            )

    return await call_next(request)


# =====================================================
# CARREGAMENTO DOS MODELOS
# =====================================================

@lru_cache(maxsize=1)
def obter_base():
    return carregar_base()


@lru_cache(maxsize=1)
def obter_modelo(experimento, semente):

    dispositivo = torch.device(DISPOSITIVO)

    if dispositivo.type == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError(
                "GPU CUDA indisponivel."
            )

    modelo, classes = carregar_modelo(
        experimento,
        semente,
        dispositivo,
    )

    validar_base(obter_base(), classes)

    return modelo, classes, dispositivo


# =====================================================
# VALIDACAO DAS IMAGENS
# =====================================================

def carregar_imagem(arquivo):

    dados = arquivo.file.read(
        LIMITE_BYTES + 1
    )

    if not dados:
        raise HTTPException(
            status_code=400,
            detail="Arquivo vazio.",
        )

    if len(dados) > LIMITE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Imagem superior a 10 MB.",
        )

    try:
        with Image.open(io.BytesIO(dados)) as imagem:

            if imagem.format not in ("JPEG", "PNG"):
                raise HTTPException(
                    status_code=415,
                    detail="Utilize JPEG ou PNG.",
                )

            largura, altura = imagem.size

            if largura * altura > LIMITE_PIXELS:
                raise HTTPException(
                    status_code=413,
                    detail="Imagem superior a 20 megapixels.",
                )

            imagem = ImageOps.exif_transpose(imagem)

            return imagem.convert("RGB")

    except HTTPException:
        raise

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ):
        raise HTTPException(
            status_code=400,
            detail="Imagem invalida ou corrompida.",
        )


# =====================================================
# ENDPOINT: HEALTH
# =====================================================

@app.get("/health")
def health():

    return {
        "status": "online",
        "aplicacao": "AgroVision AI",
        "versao": VERSAO_API,
        "arquitetura": "EfficientNet-B0",
        "numero_classes": 38,

        "numero_grupos_vegetais": 14,

        "modos_analise": [
            "direto",
            "manual",
            "hierarquico"
        ],

        "identificador_vegetal": {
            "experimento": "E5",
            "arquitetura": "EfficientNet-B0",
            "experimental": True,
            "sementes_disponiveis":
                sementes_e5_disponiveis(),
        },
        "numero_modelos": (
            len(EXPERIMENTOS) * len(SEMENTES)
        ),
        "dispositivo_configurado": DISPOSITIVO,
    }


# =====================================================
# ENDPOINT: MODELOS
# =====================================================

@app.get("/modelos")
def listar_modelos():

    modelos = []

    for experimento, nome in EXPERIMENTOS.items():

        for semente in SEMENTES:

            modelos.append({
                "experimento": experimento,
                "nome": nome,
                "semente": semente,
                "arquitetura": "EfficientNet-B0",
                "classes": 38,
            })

    return {
        "total": len(modelos),
        "modelos": modelos,
    }


# =====================================================
# ENDPOINT: DIAGNOSTICO
# =====================================================

@app.get("/plantas")
def endpoint_plantas():

    base = obter_base()
    plantas = listar_plantas(base)

    return {
        "total": len(plantas),
        "plantas": [
            {
                "grupo": grupo,
                "nome": nome,
                "quantidade_classes": sum(
                    obter_grupo_vegetal(c) == grupo
                    for c in base
                ),
            }
            for grupo, nome in plantas.items()
        ],
    }


def validar_planta_selecionada(planta):

    if planta is not None:

        if planta not in listar_plantas(obter_base()):

            raise HTTPException(
                status_code=422,
                detail="Grupo vegetal nao contemplado.",
            )


def sementes_e5_disponiveis():

    return [
        semente for semente in SEMENTES
        if all(
            (
                DIRETORIO_E5
                / f"seed_{semente}"
                / nome
            ).is_file()
            for nome in [
                "resumo.json",
                "configuracao.json",
                "melhor_modelo.pth",
            ]
        )
    ]


@lru_cache(maxsize=1)
def obter_identificador(semente):

    dispositivo = torch.device(DISPOSITIVO)

    if dispositivo.type == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError(
                "GPU CUDA indisponivel."
            )

    modelo, classes = carregar_identificador(
        semente,
        dispositivo
    )

    return modelo, classes, dispositivo


def resolver_modo(modo_analise, planta_selecionada):

    # Compatibilidade com clientes antigos.

    if modo_analise is None:

        modo_analise = (
            "manual"
            if planta_selecionada is not None
            else "direto"
        )

    if modo_analise not in (
        "direto",
        "manual",
        "hierarquico"
    ):

        raise HTTPException(
            status_code=422,
            detail="Modo de analise invalido."
        )

    if modo_analise == "manual":

        if planta_selecionada is None:

            raise HTTPException(
                status_code=422,
                detail="Informe a planta no modo manual."
            )

        validar_planta_selecionada(
            planta_selecionada
        )

    elif planta_selecionada is not None:

        raise HTTPException(
            status_code=422,
            detail=(
                "A selecao da planta so pode "
                "ser utilizada no modo manual."
            )
        )

    return modo_analise


def identificar_para_modo(modo, semente, fotografia):

    if modo != "hierarquico":

        return None

    if semente not in sementes_e5_disponiveis():

        raise HTTPException(
            status_code=503,
            detail=(
                "Identificador E5 indisponivel "
                "para esta semente."
            )
        )

    modelo, classes, dispositivo = (
        obter_identificador(semente)
    )

    return identificar_planta(
        modelo,
        classes,
        fotografia,
        dispositivo,
        top_k=3
    )


def executar_diagnostico(
    modelo,
    classes,
    imagem,
    dispositivo,
    base,
    top_k=5,
    planta_selecionada=None,
    identificacao=None
):

    if identificacao is not None:

        return aplicar_identificacao_vegetal(
            modelo,
            classes,
            imagem,
            dispositivo,
            base,
            identificacao,
            top_k=top_k
        )

    return gerar_diagnostico(
        modelo,
        classes,
        imagem,
        dispositivo,
        base,
        top_k=top_k,
        planta_selecionada=planta_selecionada
    )


@app.post("/diagnostico")
def diagnostico(
    imagem: UploadFile = File(...),
    experimento: str = Form("E1"),
    semente: int = Form(42),
    planta_selecionada: str | None = Form(None),
    modo_analise: str | None = Form(None),
):

    if experimento not in EXPERIMENTOS:
        raise HTTPException(
            status_code=422,
            detail="Experimento invalido.",
        )

    if semente not in SEMENTES:
        raise HTTPException(
            status_code=422,
            detail="Semente invalida.",
        )

    modo = resolver_modo(
        modo_analise,
        planta_selecionada
    )

    fotografia = carregar_imagem(imagem)

    try:

        with LOCK_INFERENCIA:

            modelo, classes, dispositivo = obter_modelo(
                experimento,
                semente,
            )

            identificacao = identificar_para_modo(
                modo,
                semente,
                fotografia
            )

            resultado = executar_diagnostico(
                modelo,
                classes,
                fotografia,
                dispositivo,
                obter_base(),
                top_k=5,
                planta_selecionada=planta_selecionada,
                    identificacao=identificacao,
            )

        return {
            "status": "sucesso",
            "experimento": experimento,
            "semente": semente,
            "dispositivo": str(dispositivo),
            "arquitetura": "EfficientNet-B0",
            "modo_analise": modo,
            "identificacao_vegetal": identificacao,
            "diagnostico": resultado,
            "aviso_cientifico": (
                "Sistema experimental. A predicao "
                "nao confirma a presenca de uma doenca "
                "e nao substitui avaliacao especializada."
            ),
        }

    except HTTPException:

        raise

    except Exception:

        logger.exception(
            "Falha durante a inferencia."
        )

        raise HTTPException(
            status_code=500,
            detail="Falha no processamento da imagem.",
        )


# =====================================================
# GRAD-CAM - EXPLICABILIDADE DA INTELIGENCIA ARTIFICIAL
# =====================================================

import base64

from app.gradcam import gerar_gradcam


def imagem_para_base64(imagem):

    buffer = io.BytesIO()

    imagem.save(buffer, format="PNG")

    return base64.b64encode(
        buffer.getvalue()
    ).decode("ascii")


@app.post("/gradcam")
def endpoint_gradcam(
    imagem: UploadFile = File(...),
    experimento: str = Form("E1"),
    semente: int = Form(42),
    classe_original: str = Form(...),
):

    # Validar os parametros recebidos.

    if experimento not in EXPERIMENTOS:

        raise HTTPException(
            status_code=422,
            detail="Experimento invalido.",
        )

    if semente not in SEMENTES:

        raise HTTPException(
            status_code=422,
            detail="Semente invalida.",
        )

    fotografia = carregar_imagem(imagem)

    try:

        with LOCK_INFERENCIA:

            modelo, classes, dispositivo = obter_modelo(
                experimento,
                semente,
            )

            # Explicar exatamente a classe apresentada
            # no diagnostico anterior.

            if classe_original not in classes:

                raise HTTPException(
                    status_code=422,
                    detail="Classe de referencia invalida.",
                )

            indice = list(classes).index(
                classe_original
            )

            resultado = gerar_gradcam(
                modelo=modelo,
                imagem=fotografia,
                dispositivo=dispositivo,
                indice_classe=indice,
            )

        mapa_valido = bool(
            resultado["mapa_valido"]
        )

        imagens = {
            "recorte": imagem_para_base64(
                resultado["recorte"]
            ),
            "mapa_calor": None,
            "sobreposicao": None,
        }

        if mapa_valido:

            imagens["mapa_calor"] = imagem_para_base64(
                resultado["mapa_calor"]
            )

            imagens["sobreposicao"] = imagem_para_base64(
                resultado["sobreposicao"]
            )

        return {

            "status": "sucesso",

            "metodo": "Grad-CAM",

            "arquitetura": "EfficientNet-B0",

            "experimento": experimento,

            "semente": semente,

            "dispositivo": str(dispositivo),

            "classe_original": classe_original,

            "indice_classe": int(
                resultado["indice_classe"]
            ),

            "mapa_valido": mapa_valido,

            "formato_ativacoes": [
                int(valor)
                for valor in resultado["formato_ativacoes"]
            ],

            "resolucao_imagens": [224, 224],

            "formato_imagens": "PNG",

            "codificacao": "Base64",

            "imagens": imagens,

            "interpretacao": (
                "As cores representam a importancia "
                "relativa das regioes da imagem para "
                "a classe analisada."
            ),

            "aviso_cientifico": (
                "O Grad-CAM nao representa segmentacao "
                "de lesoes e nao confirma a localizacao "
                "ou a presenca de uma doenca."
            ),

            "aviso_mapa": (
                None if mapa_valido else
                "O mapa nao apresentou contraste "
                "espacial suficiente para interpretacao."
            ),
        }

    except HTTPException:

        raise

    except Exception:

        logger.exception(
            "Falha durante a geracao do Grad-CAM."
        )

        raise HTTPException(
            status_code=500,
            detail="Falha na geracao do Grad-CAM.",
        )



# =====================================================
# COMPARACAO DOS QUATRO EXPERIMENTOS
# =====================================================

NOMES_COMPARACAO = {
    "E1": "Baseline",
    "E2": "Data Augmentation",
    "E3": "Fine-tuning",
    "E4": "Augmentation + Fine-tuning",
}


@app.post("/comparacao")
def endpoint_comparacao(
    imagem: UploadFile = File(...),
    semente: int = Form(42),
    incluir_gradcam: bool = Form(True),
    planta_selecionada: str | None = Form(None),
    modo_analise: str | None = Form(None),
):

    # =============================================
    # VALIDACAO
    # =============================================

    if semente not in SEMENTES:

        raise HTTPException(
            status_code=422,
            detail="Semente invalida.",
        )

    modo = resolver_modo(
        modo_analise,
        planta_selecionada
    )

    fotografia = carregar_imagem(imagem)

    resultados = []

    recorte_base64 = None

    try:

        with LOCK_INFERENCIA:

            base = obter_base()

            identificacao = identificar_para_modo(
                modo,
                semente,
                fotografia
            )

            # =====================================
            # EXECUTAR OS QUATRO MODELOS
            # =====================================

            for experimento, nome in (
                NOMES_COMPARACAO.items()
            ):

                logger.info(
                    "Comparacao: %s, seed %s",
                    experimento,
                    semente,
                )

                modelo, classes, dispositivo = (
                    obter_modelo(
                        experimento,
                        semente,
                    )
                )

                diagnostico = executar_diagnostico(
                    modelo,
                    classes,
                    fotografia,
                    dispositivo,
                    base,
                    top_k=5,
                    planta_selecionada=planta_selecionada,
                    identificacao=identificacao,
                )

                gradcam = None

                # =================================
                # GRAD-CAM OPCIONAL
                # =================================

                if incluir_gradcam:

                    indice = list(classes).index(
                        diagnostico["classe_original"]
                    )

                    cam = gerar_gradcam(
                        modelo=modelo,
                        imagem=fotografia,
                        dispositivo=dispositivo,
                        indice_classe=indice,
                    )

                    mapa_valido = bool(
                        cam["mapa_valido"]
                    )

                    if recorte_base64 is None:

                        recorte_base64 = (
                            imagem_para_base64(
                                cam["recorte"]
                            )
                        )

                    gradcam = {

                        "indice_classe": int(
                            cam["indice_classe"]
                        ),

                        "mapa_valido": mapa_valido,

                        "formato_ativacoes": [
                            int(valor)
                            for valor in
                            cam["formato_ativacoes"]
                        ],

                        "sobreposicao": (
                            imagem_para_base64(
                                cam["sobreposicao"]
                            )
                            if mapa_valido
                            else None
                        ),

                        "mapa_calor": (
                            imagem_para_base64(
                                cam["mapa_calor"]
                            )
                            if mapa_valido
                            else None
                        ),
                    }

                    del cam

                # =================================
                # ARMAZENAR RESULTADOS
                # =================================

                resultados.append({

                    "experimento": experimento,

                    "nome": nome,

                    "semente": semente,

                    "dispositivo": str(
                        dispositivo
                    ),

                    "diagnostico": diagnostico,

                    "gradcam": gradcam,
                })

                del modelo

        # =============================================
        # ANALISE DE CONCORDANCIA
        # =============================================

        classes_previstas = [

            item["diagnostico"]["classe_original"]

            for item in resultados
        ]

        culturas_previstas = [

            item["diagnostico"]["cultura"]

            for item in resultados
        ]

        confiancas = [

            float(
                item["diagnostico"]["confianca"]
            )

            for item in resultados
        ]

        frequencias = {}

        for classe in classes_previstas:

            frequencias[classe] = (
                frequencias.get(classe, 0) + 1
            )

        maior_concordancia = max(
            frequencias.values()
        )

        concordancia_total = (
            len(set(classes_previstas)) == 1
        )

        # =============================================
        # RESPOSTA DA API
        # =============================================

        return {

            "status": "sucesso",

            "arquitetura": "EfficientNet-B0",

            "semente": semente,

            "modo_analise": modo,

            "identificacao_vegetal": identificacao,

            "planta_identificada": (
                identificacao["planta_nome"]
                if identificacao is not None
                else None
            ),

            "grupo_planta_identificada": (
                identificacao["grupo_planta"]
                if identificacao is not None
                else None
            ),

            "planta_informada": resultados[0]["diagnostico"].get(
                "planta_informada"
            ),

            "grupo_planta_informada": planta_selecionada,

            "total_modelos": len(resultados),

            "gradcam_incluido": incluir_gradcam,

            "resultados": resultados,

            "recorte": recorte_base64,

            "resumo": {

                "resultados_inconclusivos": sum(
                    item["diagnostico"].get("status_analise")
                    == "inconclusivo"
                    for item in resultados
                ),

                "divergencias_planta": sum(
                    bool(item["diagnostico"].get("divergencia_planta"))
                    for item in resultados
                ),

                "classes_distintas": len(
                    set(classes_previstas)
                ),

                "culturas_distintas": len(
                    set(culturas_previstas)
                ),

                "concordancia_total": (
                    concordancia_total
                ),

                "maior_concordancia": (
                    maior_concordancia
                ),

                "fracao_maior_concordancia": (
                    maior_concordancia
                    / len(resultados)
                ),

                "frequencias_classes": frequencias,

                "confianca_media": (
                    sum(confiancas)
                    / len(confiancas)
                ),
            },

            "aviso_concordancia": (
                "Concordância entre os modelos "
                "não confirma uma doença."
                + (
                    " No modo manual, a concordância vegetal "
                    "decorre da seleção do usuário."
                    if modo == "manual"
                    else (
                        " No modo hierarquico, todos os "
                        "modelos utilizam a mesma planta "
                        "identificada pelo E5."
                        if modo == "hierarquico"
                        else ""
                    )
                )
            ),

            "aviso_confianca": (
                "Maior confiança não significa "
                "necessariamente maior precisão "
                "diagnóstica."
            ),

            "aviso_gradcam": (
                "Cada mapa é normalizado "
                "individualmente e explica a "
                "classe prevista pelo respectivo "
                "modelo. As intensidades não são "
                "diretamente comparáveis."
            ),

            "aviso_cientifico": (
                "Os quatro experimentos compartilham "
                "a arquitetura EfficientNet-B0 e "
                "os dados de treinamento do "
                "PlantVillage. Sistema experimental "
                "de auxílio ao diagnóstico."
            ),
        }

    except HTTPException:

        raise

    except Exception:

        logger.exception(
            "Falha durante a comparacao."
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Falha na comparacao "
                "dos experimentos."
            ),
        )

