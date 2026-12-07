"""Testes da transição autorizada da taxa fixa para plateau na época 21."""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.configuracao_e4 import PADROES
from src.configuracao_e4_r03 import EXTRAS, argumentos, validar_extensao
from src import treinar_e4_r03 as r03

BASE = PADROES | EXTRAS


def config(opcoes, run_id):
    return {"run_id": run_id, "fase": "R03", "parametros": opcoes, "classes": ["a", "b"]}


class TestAutorizacao(unittest.TestCase):
    def test_transicao_requer_flag_e_preserva_demais_parametros(self):
        origem = {
            "versao": 3, "epoca": 20, "configuracao": config(BASE | {"epochs": 20}, "origem"),
            "scheduler_state_dict": None, "early_stopping": {"encerrado": False},
        }
        alvo = BASE | {"epochs": 50, "scheduler": True}
        validar_extensao(origem, config(alvo, "destino"), ativar_plateau=True)
        validar_extensao(origem, config(alvo | {"scheduler": False}, "controle"))
        with self.assertRaises(ValueError):
            validar_extensao(origem, config(alvo, "destino"))
        for alteracao in ({"epochs": 49}, {"weight_decay": 0.01}, {"lr_patience": 0},
                          {"label_smoothing": 0.05}, {"scheduler": False}):
            with self.subTest(alteracao=alteracao), self.assertRaises(ValueError):
                validar_extensao(origem, config(alvo | alteracao, "destino"), ativar_plateau=True)
        for alteracao in ({"scheduler_state_dict": {}}, {"versao": 1},
                          {"early_stopping": {"encerrado": True}}):
            with self.subTest(alteracao=alteracao), self.assertRaises(ValueError):
                validar_extensao(origem | alteracao, config(alvo, "destino"), ativar_plateau=True)
        with self.assertRaises(ValueError):
            validar_extensao(origem, config(alvo, "destino") | {"threads_torch": 2}, ativar_plateau=True)

    def test_cli_ativa_scheduler_apenas_na_extensao(self):
        cli = ["--base", "configs/e4/controle.json", "--run-id", "teste", "--epochs", "50"]
        args, opcoes = argumentos([*cli, "--extend-from", "origem.pth", "--activate-plateau-on-extension"])
        self.assertTrue(args.activate_plateau_on_extension)
        self.assertTrue(opcoes["scheduler"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            argumentos([*cli, "--resume", "--activate-plateau-on-extension"])


@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("torch", "numpy")), "PyTorch e NumPy ausentes")
class TestTransicaoSintetica(unittest.TestCase):
    def test_preserva_estado_e_restaura_scheduler_antes_da_epoca_21(self):
        import random

        import numpy as np
        import torch
        from torch import nn
        from torch.utils.data import DataLoader, TensorDataset

        class Modelo(nn.Module):
            def __init__(self):
                super().__init__()
                self.features = nn.Sequential(nn.Linear(3, 3))
                self.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(3, 2))

            def forward(self, batch):
                return self.classifier(self.features(batch))

        def preparar():
            torch.manual_seed(42)
            random.seed(42)
            np.random.seed(42)
            dados = TensorDataset(torch.randn(6, 3), torch.arange(6) % 2)
            return Modelo(), {
                nome: DataLoader(dados, batch_size=3, shuffle=nome == "treino",
                                 generator=torch.Generator().manual_seed(seed))
                for nome, seed in (("treino", 42), ("val", 43))
            }

        def carregar(pasta):
            return torch.load(pasta / "ultimo_checkpoint.pth", map_location="cpu", weights_only=False)

        dispositivo = torch.device("cpu")
        inicial = BASE | {"device": "cpu", "unfreeze": "1:0", "epochs": 1}
        final = inicial | {"epochs": 50, "scheduler": True}
        with tempfile.TemporaryDirectory(dir=".") as temp:
            pasta_origem, destino = [Path(temp) / nome for nome in ("origem", "destino")]
            pasta_origem.mkdir()
            destino.mkdir()
            modelo, loaders = preparar()
            r03.treinar(pasta_origem, inicial, config(inicial, "origem"), modelo, loaders, dispositivo)
            origem = carregar(pasta_origem)
            # Materializa o limite de época do protocolo sem rodar 20 épocas de teste.
            origem["epoca"] = 20
            origem["configuracao"]["parametros"]["epochs"] = 20
            origem["historico"] = [origem["historico"][0] | {"epoca": n} for n in range(1, 21)]
            origem["melhor"]["metricas_validacao"]["f1_macro"] = 1.0
            configuracao = config(final, "destino") | {"origem_extensao": {"epoca": 20}}
            modelo, loaders = preparar()
            with patch.object(r03, "executar_epoca", side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):
                    r03.treinar(destino, final, configuracao, modelo, loaders, dispositivo,
                                origem=origem, ativar_plateau=True)
            ponto = carregar(destino)
            self.assertEqual(ponto["epoca"], 20)
            self.assertEqual(ponto["historico"], origem["historico"])
            self.assertEqual(ponto["scheduler_state_dict"]["last_epoch"], 0)
            self.assertEqual(ponto["optimizer_state_dict"]["param_groups"], origem["optimizer_state_dict"]["param_groups"])
            for indice, estado in origem["optimizer_state_dict"]["state"].items():
                for nome, tensor in estado.items():
                    torch.testing.assert_close(ponto["optimizer_state_dict"]["state"][indice][nome], tensor, rtol=0, atol=0)
            for nome in loaders:
                torch.testing.assert_close(ponto["rng"]["loaders"][nome], origem["rng"]["loaders"][nome])
            torch.testing.assert_close(ponto["rng"]["torch"], origem["rng"]["torch"])

            modelo, loaders = preparar()
            executar = r03.executar_epoca
            chamadas = 0

            def interromper(*args):
                nonlocal chamadas
                chamadas += 1
                if chamadas == 3:
                    raise InterruptedError
                return executar(*args)

            with patch.object(r03, "executar_epoca", side_effect=interromper):
                with self.assertRaises(InterruptedError):
                    r03.treinar(destino, final, configuracao, modelo, loaders, dispositivo, retomar=True)
            depois = carregar(destino)
            self.assertEqual(depois["epoca"], 21)
            self.assertEqual(depois["historico"][:20], origem["historico"])
            self.assertEqual(depois["scheduler_state_dict"]["best"], depois["historico"][-1]["f1_macro_val"])
            self.assertEqual(depois["historico"][-1]["lr_backbone"], final["backbone_lr"])
            self.assertEqual(depois["melhor"]["epoca"], origem["melhor"]["epoca"])
