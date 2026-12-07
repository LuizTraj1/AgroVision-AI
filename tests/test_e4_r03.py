"""Verifica ablações, continuidade R02/R03 e consolidação sem datasets."""

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import consolidar_e4_r03 as consolidar
from src import treinar_e4_r03 as r03
from src.configuracao_e4 import PADROES
from src.configuracao_e4_r03 import EXTRAS, argumentos, validar_extensao

BASE = PADROES | EXTRAS


def config(opcoes, nome="execucao"):
    return {"parametros": opcoes, "run_id": nome, "classes": ["a", "b"], "fase": "R03"}


class TestProtocolo(unittest.TestCase):
    def test_perfis_isolam_fatores_em_qualquer_base(self):
        for base in ("controle", "aquecimento", "progressivo"):
            cli = ["--base", f"configs/e4/{base}.json", "--run-id", "sintetico"]
            original = argumentos(cli)[1]
            for perfil, variavel in (
                ("plateau", "scheduler"), ("cosine", "cosine_t_max"), ("adamw_sem_decay", "optimizer"),
                ("label_smoothing", "label_smoothing"), ("early_stopping", "early_stopping"),
            ):
                variante = argumentos([*cli, "--variant", f"configs/e4_r03/{perfil}.json"])[1]
                self.assertEqual({k for k in original if original[k] != variante[k]}, {variavel})
            adamw = [*cli, "--variant", "configs/e4_r03/adamw_sem_decay.json"]
            sem_decay = argumentos(adamw)[1]
            com_decay = argumentos([*adamw, "--variant", "configs/e4_r03/weight_decay.json"])[1]
            self.assertEqual({k for k in com_decay if com_decay[k] != sem_decay[k]}, {"weight_decay"})

    def test_extensao_r02_preserva_parametros(self):
        legado = config(PADROES)
        legado.pop("fase")
        estado = {"versao": 1, "epoca": 10, "configuracao": legado, "early_stopping": {"encerrado": False}}
        for epocas in (20, 50, 100):
            validar_extensao(estado, config(BASE | {"epochs": epocas}, "filha"))
        for alteracao in ({"epochs": 101}, {"epochs": 10}, {"epochs": 20, "scheduler": True},
                          {"epochs": 20, "label_smoothing": 0.05}):
            with self.subTest(alteracao=alteracao), self.assertRaises(ValueError):
                validar_extensao(estado, config(BASE | alteracao))
        with self.assertRaises(ValueError):
            validar_extensao(estado | {"early_stopping": {"encerrado": True}}, config(BASE | {"epochs": 20}))

    def test_cosine_com_horizonte_fixo(self):
        estado = {
            "versao": 3, "epoca": 10, "configuracao": config(BASE | {"cosine_t_max": 50}),
            "early_stopping": {"encerrado": False},
        }
        validar_extensao(estado, config(BASE | {"epochs": 50, "cosine_t_max": 50}))
        for alvo in ({"epochs": 100, "cosine_t_max": 50}, {"epochs": 50, "cosine_t_max": 100}):
            with self.assertRaises(ValueError):
                validar_extensao(estado, config(BASE | alvo))

    def test_consolidacao_csv_melhor_epoca_e_gap(self):
        with tempfile.TemporaryDirectory(dir=".") as temp:
            raiz = Path(temp).resolve()
            origem = raiz / "origem"
            origem.mkdir()
            config_csv = {"experimento": "augmentation_finetuning", "semente": 42, "run_id": "teste"}
            r03.gravar_json(origem / "configuracao.json", config_csv)
            r03.gravar_json(origem / "resumo.json", {"epocas_executadas": 2, "melhor_epoca": 1, "melhor_f1_macro": 0.8})
            linhas = [
                {"epoca": i, **dict.fromkeys(consolidar.CAMPOS, 0.9), "f1_macro_val": 0.8, "tempo_segundos": i}
                for i in (1, 2)
            ]
            consolidar.gravar_csv(origem / "metricas.csv", linhas)
            with patch.object(consolidar, "Path", side_effect=lambda p: raiz / p):
                consolidar.main(["--report-id", "teste", "--sem-graficos", str(origem)])
            with (raiz / "results/consolidacao_e4_r03/teste/resumo.csv").open() as arquivo:
                linha = next(csv.DictReader(arquivo))
            self.assertEqual(linha["melhor_epoca"], "1")
            self.assertAlmostEqual(float(linha["gap_f1_macro_pp"]), 10)
            self.assertEqual(float(linha["tempo_total_segundos"]), 3)

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib ausente")
    def test_grafico_sintetico(self):
        with tempfile.TemporaryDirectory(dir=".") as temp:
            pasta = Path(temp)
            resumo = {"run_id": "teste", "semente": 42, "melhor_epoca": 1, "f1_macro_val": 0.8, "tempo_total_segundos": 30}
            curvas = [{"epoca": 1, "f1_macro_treino": 0.9, "f1_macro_val": 0.8, "loss_val": 0.3}]
            consolidar.gerar_graficos(pasta, [(resumo, curvas)])
            self.assertTrue((pasta / "comparacao.png").read_bytes().startswith(b"\x89PNG"))


@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("torch", "numpy")), "PyTorch e NumPy ausentes")
class TestRetomada(unittest.TestCase):
    def test_extensao_e_retomada_preservam_trajetoria(self):
        import numpy as np
        import random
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
            loaders = {
                nome: DataLoader(dados, batch_size=3, shuffle=nome == "treino",
                                 generator=torch.Generator().manual_seed(seed))
                for nome, seed in (("treino", 42), ("val", 43))
            }
            return Modelo(), loaders

        def executar(pasta, opcoes, *, origem=None, retomar=False):
            modelo, loaders = preparar()
            r03.treinar(pasta, opcoes, config(opcoes, pasta.name), modelo, loaders,
                        torch.device("cpu"), origem=origem, retomar=retomar)
            return torch.load(pasta / "ultimo_checkpoint.pth", map_location="cpu", weights_only=False)

        for scheduler in ({}, {"scheduler": True}, {"cosine_t_max": 4}):
            with self.subTest(scheduler=scheduler), tempfile.TemporaryDirectory(dir=".") as temp:
                inicio, continuo, extensao = [Path(temp) / nome for nome in ("inicio", "continuo", "extensao")]
                for pasta in (inicio, continuo, extensao):
                    pasta.mkdir()
                opcoes = BASE | {"device": "cpu", "unfreeze": "1:0", "epochs": 4} | scheduler
                esperado = executar(continuo, opcoes)
                parcial = executar(inicio, opcoes | {"epochs": 2})
                anterior = (inicio / "ultimo_checkpoint.pth").read_bytes()
                real_epoca = r03.executar_epoca
                with patch.object(r03, "executar_epoca", side_effect=InterruptedError):
                    with self.assertRaises(InterruptedError):
                        executar(extensao, opcoes, origem=parcial)
                with patch.object(r03, "executar_epoca", wraps=real_epoca) as epoca:
                    real = executar(extensao, opcoes, retomar=True)
                self.assertEqual(epoca.call_count, 4)
                self.assertEqual(anterior, (inicio / "ultimo_checkpoint.pth").read_bytes())
                self.assertEqual(esperado["scheduler_state_dict"], real["scheduler_state_dict"])
                self.assertEqual(esperado["melhor"]["epoca"], real["melhor"]["epoca"])
                self.assertEqual(real["melhor"]["configuracao"]["run_id"], "extensao")
                for a, b in zip(esperado["historico"], real["historico"]):
                    self.assertEqual(a.keys(), b.keys())
                    self.assertEqual({k: v for k, v in a.items() if k != "tempo_segundos"},
                                     {k: v for k, v in b.items() if k != "tempo_segundos"})
                for nome, peso in esperado["model_state_dict"].items():
                    torch.testing.assert_close(peso, real["model_state_dict"][nome], rtol=0, atol=0)
                for indice, estado in esperado["optimizer_state_dict"]["state"].items():
                    for nome, tensor in estado.items():
                        torch.testing.assert_close(tensor, real["optimizer_state_dict"]["state"][indice][nome], rtol=0, atol=0)
