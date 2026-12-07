"""Testes das regras históricas usadas na avaliação final, sem imagens reais."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import avaliacao_final_e4 as final


class TestAvaliacaoFinal(unittest.TestCase):
    def test_macro_matriz_e_ece_historicos(self):
        dados = [(0, 0, 1.0, 0.0, True), (1, 0, 0.9, 2.0, True), (1, 2, 0.2, 3.0, False)]
        metricas, matriz, bins = final.calcular(dados)
        self.assertAlmostEqual(metricas["acuracia"], 1 / 3)
        self.assertEqual(metricas["precisao_macro"], 0.25)
        self.assertEqual(metricas["recall_macro"], 0.5)
        self.assertAlmostEqual(metricas["f1_macro"], 1 / 3)
        self.assertEqual(metricas["previsoes_fora_cenario"], 1)
        self.assertAlmostEqual(metricas["top3"], 2 / 3)
        self.assertAlmostEqual(metricas["ece"], (2 * 0.45 + 0.2) / 3)
        self.assertEqual(metricas["taxa_erro_alta_confianca"], 0.5)
        self.assertEqual(matriz[1, 2], 1)
        self.assertEqual(bins[9]["n"], 2)

    def test_leitura_probabilidades_historicas_top3(self):
        classes = [str(i) for i in range(38)]
        ref = {"split": "external_test", "indice_classe": "2", "classe_plantvillage": "2"}
        linha = {
            "caminho": "imagem.png", "split": "external_test", "experimento": final.EXPERIMENTO,
            "semente": 42, "indice_verdadeiro": 2, "indice_previsto": 0, "classe_verdadeira": "2",
            "classe_prevista": "0", "probabilidades_json": json.dumps([0.5, 0.25, 0.25] + [0.0] * 35),
            "confianca_top1": 0.5, "loss_individual": 1.38, "acerto": 0,
        }
        with tempfile.TemporaryDirectory(dir=".") as temp:
            pasta = Path(temp)
            with (pasta / "predicoes_externo.csv").open("w", newline="") as arquivo:
                escritor = csv.DictWriter(arquivo, fieldnames=list(linha))
                escritor.writeheader()
                escritor.writerow(linha)
            indice = final.ler_predicoes(pasta, "externo", {"imagem.png": ref}, classes)
            self.assertTrue(indice["imagem.png"][-1])
            with self.assertRaises(ValueError):
                final.ler_predicoes(pasta, "externo", {"imagem.png": ref | {"indice_classe": "1"}}, classes)

    def test_usa_diretorio_r03_e_avalia_apenas_conjuntos_completos(self):
        for run in final.FINAIS:
            config = {"run_id": run, "semente": 42, "parametros": {"epochs": 50}}
            with patch.object(final, "ler_json", return_value=config), patch.object(final.avaliador, "main") as executar:
                final.avaliar_final(run, {"interno_completo": "hash1", "externo_C": "hash2"})
            self.assertEqual(executar.call_count, 2)
            for chamada, manifesto in zip(executar.call_args_list, ("interno_completo", "externo_C")):
                args = chamada.args[0]
                self.assertIn(f"results/otimizacao_e4_r03/{run}/seed_42/melhor_modelo.pth", args)
                self.assertIn(f"results/manifestos_avaliacao/{manifesto}.csv", args)
                self.assertIn("--full-probabilities", args)
