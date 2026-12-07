"""Composição das ablações e regras de continuidade do E4 R03."""

import argparse
import json
from pathlib import Path

from src.configuracao_e4 import PADROES, validar

RAIZ_R03 = Path("results/otimizacao_e4_r03")
EXTRAS = {"cosine_t_max": None}


def ler_objeto(caminho):
    objeto = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(objeto, dict):
        raise ValueError(f"Esperado objeto JSON em {caminho}.")
    return objeto


def tipo_scheduler(opcoes):
    if opcoes["cosine_t_max"] is not None:
        return "cosine"
    return "plateau" if opcoes["scheduler"] else "fixo"


def validar_r03(opcoes, run_id):
    validar(opcoes, run_id)
    horizonte = opcoes["cosine_t_max"]
    if horizonte is not None and (
        opcoes["scheduler"] or type(horizonte) is not int or not opcoes["epochs"] <= horizonte <= 100
    ):
        raise ValueError("Cosine exige horizonte inteiro entre o orçamento e 100 e plateau desativado.")


def argumentos(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="JSON base R02 ou R03.")
    parser.add_argument("--variant", type=Path, action="append", default=[], help="JSON de intervenção, aplicável em ordem.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--cosine-t-max", type=int, help="Horizonte cosseno fixo, definido antes do treino.")
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--resume", action="store_true")
    modos.add_argument("--extend-from", type=Path, help="ultimo_checkpoint.pth de uma execução concluída.")
    parser.add_argument(
        "--activate-plateau-on-extension", action="store_true",
        help="Ativa ReduceLROnPlateau exclusivamente na extensão 20→50.",
    )
    args = parser.parse_args(argv)
    if args.activate_plateau_on_extension and not args.extend_from:
        parser.error("--activate-plateau-on-extension exige --extend-from.")
    try:
        opcoes = PADROES | EXTRAS
        for caminho in (args.base, *args.variant):
            for chave, valor in ler_objeto(caminho).items():
                if chave not in opcoes:
                    raise ValueError(f"Campo desconhecido: {chave}.")
                padrao = (PADROES | EXTRAS)[chave]
                if chave != "cosine_t_max" and type(valor) is not type(padrao):
                    if not (type(padrao) is float and type(valor) is int):
                        raise ValueError(f"Tipo inválido: {chave}.")
                opcoes[chave] = valor
        for chave in ("epochs", "seed", "cosine_t_max"):
            valor = getattr(args, chave)
            if valor is not None:
                opcoes[chave] = valor
        if args.activate_plateau_on_extension:
            opcoes["scheduler"] = True
        validar_r03(opcoes, args.run_id)
    except (OSError, ValueError) as erro:
        parser.error(str(erro))
    return args, opcoes


def validar_extensao(estado, destino, *, ativar_plateau=False):
    """Valida continuidade estrita ou a intervenção autorizada na época 21."""
    origem = estado["configuracao"]
    parametros = EXTRAS | origem["parametros"]
    alvo = destino["parametros"]
    validar_r03(alvo, destino["run_id"])
    if estado["versao"] not in (1, 3):
        raise ValueError("Versão de checkpoint desconhecida.")
    if estado["early_stopping"]["encerrado"]:
        raise ValueError("A política de Early Stopping já encerrou esta execução.")
    if not estado["epoca"] == parametros["epochs"] < alvo["epochs"]:
        raise ValueError("A origem deve ter atingido seu orçamento e o novo orçamento deve ser maior.")
    esperados = parametros | {"epochs": alvo["epochs"]}
    if ativar_plateau:
        if (
            estado["versao"] != 3 or estado["epoca"] != 20 or alvo["epochs"] != 50
            or tipo_scheduler(parametros) != "fixo" or estado["scheduler_state_dict"] is not None
            or tipo_scheduler(alvo) != "plateau"
        ):
            raise ValueError("A intervenção exige extensão R03 de 20 para 50 com origem em taxa fixa.")
        esperados["scheduler"] = True
    if esperados != alvo:
        raise ValueError("A extensão difere do orçamento e da intervenção de scheduler autorizada.")
    excluir = {"run_id", "parametros", "fase", "origem_extensao"}
    if {k: v for k, v in origem.items() if k not in excluir} != {
        k: v for k, v in destino.items() if k not in excluir
    }:
        raise ValueError("Dados, ambiente ou identidade experimental diferem da origem.")
