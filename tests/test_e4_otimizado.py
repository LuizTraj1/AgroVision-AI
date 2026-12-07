"""Testes da configuração e da retomada sem dados agrícolas."""

import hashlib
import importlib.util
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import avaliar_e4_otimizado as avaliador
from src import treinar_e4_otimizado as treino
from src.configuracao_e4 import PADROES, argumentos, calendario, validar, verificar_manifesto

TEM_TORCH = all(importlib.util.find_spec(nome) for nome in ("numpy", "torch"))
TEM_VISAO = TEM_TORCH and all(importlib.util.find_spec(nome) for nome in ("torchvision", "PIL"))


class TestConfiguracao(unittest.TestCase):
    def test_ablacoes_isolam_calendario(self):
        controle, aquecimento, progressivo = (
            argumentos(["--run-id", nome, "--config", f"configs/e4/{nome}.json"])[1]
            for nome in ("controle", "aquecimento", "progressivo")
        )
        self.assertEqual(controle.pop("unfreeze"), "1:7,8")
        self.assertEqual(aquecimento.pop("unfreeze"), "3:7,8")
        self.assertEqual(progressivo.pop("unfreeze"), "3:8;5:7")
        self.assertEqual(controle, aquecimento)
        self.assertEqual(controle, progressivo)

    def test_controle_mantem_hiperparametros_historicos(self):
        _, config = argumentos(["--run-id", "controle", "--config", "configs/e4/controle.json"])
        esperado = {
            "epochs": 10, "seed": 42, "batch_size": 32, "workers": 2,
            "head_lr": 0.001, "backbone_lr": 0.0001, "unfreeze": "1:7,8",
            "optimizer": "Adam", "weight_decay": 0.0, "dropout": 0.2,
            "label_smoothing": 0.0, "scheduler": False, "early_stopping": False,
        }
        self.assertEqual({chave: config[chave] for chave in esperado}, esperado)

    def test_avaliador_bloqueia_particao_incorreta_e_duplicata(self):
        val = {"caminho": "val.png", "split": "val", "indice_classe": "0", "classe_plantvillage": "A"}
        self.assertEqual(avaliador.selecionar_registros([val], [val], ["A"], "val"), [val])
        for registros, split in (([val, val], "val"), ([val | {"split": "test"}], "test"),
                                 ([val | {"split": "external_test"}], "external_test")):
            with self.subTest(split=split), self.assertRaises(ValueError):
                avaliador.selecionar_registros([val], registros, ["A"], split)


    def test_cli_sobrescreve_configuracao(self):
        _, config = argumentos([
            "--run-id", "execucao", "--config", "configs/e4/controle.json", "--epochs", "100",
            "--seed", "123", "--scheduler", "--no-early-stopping", "--unfreeze", "",
        ])
        self.assertEqual(config["epochs"], 100)
        self.assertEqual(config["seed"], 123)
        self.assertTrue(config["scheduler"])
        self.assertFalse(config["early_stopping"])
        self.assertEqual(calendario(config["unfreeze"], 100), {})

    def test_rejeita_parametros_invalidos(self):
        for alteracao in (
            {"epochs": 101}, {"seed": -1}, {"unfreeze": "1:8;2:8"}, {"unfreeze": "1:9"},
            {"unfreeze": "11:8"}, {"unfreeze": "4:8;2:7"}, {"head_lr": float("nan")},
        ):
            with self.subTest(alteracao=alteracao), self.assertRaises(ValueError):
                validar(PADROES | alteracao, "execucao")
        with self.assertRaises(ValueError):
            validar(PADROES, "../historico")

    def test_hash_rejeita_manifesto_alterado(self):
        with tempfile.TemporaryDirectory(dir=".") as raiz:
            arquivo = Path(raiz) / "manifesto.csv"
            dados = b"split,caminho\ntrain,folha.png\n"
            arquivo.write_bytes(dados)
            assinatura = hashlib.sha256(dados).hexdigest()
            self.assertEqual(verificar_manifesto(arquivo, assinatura), assinatura)
            arquivo.write_bytes(dados.replace(b"train", b"val"))
            with self.assertRaises(ValueError):
                verificar_manifesto(arquivo, assinatura)

    def test_nova_execucao_rejeita_colisao(self):
        with tempfile.TemporaryDirectory(dir=".") as raiz:
            pasta = Path(raiz)
            (pasta / "existente").write_text("preservar", encoding="utf-8")
            with patch.object(treino, "pasta_execucao", return_value=pasta):
                with self.assertRaises(FileExistsError):
                    treino.main(["--run-id", "existente"])
            self.assertEqual((pasta / "existente").read_text(encoding="utf-8"), "preservar")

    def test_escrita_interrompida_preserva_checkpoint_anterior(self):
        def falhar(arquivo):
            arquivo.write("parcial")
            raise RuntimeError("interrompido")

        with tempfile.TemporaryDirectory(dir=".") as raiz:
            caminho = Path(raiz) / "checkpoint"
            caminho.write_text("completo", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                treino.gravar_atomicamente(caminho, falhar)
            self.assertEqual(caminho.read_text(encoding="utf-8"), "completo")
            self.assertEqual(list(caminho.parent.iterdir()), [caminho])

    def test_parada_so_monitora_apos_ultimo_descongelamento(self):
        config = PADROES | {"early_stopping": True, "early_patience": 2, "early_min_delta": 0.01}
        estado = {"referencia": float("-inf"), "sem_melhora": 0, "encerrado": False}
        etapas = calendario("3:8;5:7", 10)
        for epoca, f1 in enumerate([0.9, 0.9, 0.9, 0.9, 0.6, 0.605, 0.605], start=1):
            treino.atualizar_parada(estado, f1, epoca, etapas, config)
            self.assertEqual(estado["encerrado"], epoca == 7)


@unittest.skipUnless(TEM_TORCH, "PyTorch e NumPy são necessários para o treino sintético.")
class TestTreinoSintetico(unittest.TestCase):
    def test_retomada_reproduz_treino_continuo(self):
        import numpy as np
        import torch
        from torch import nn
        from torch.utils.data import DataLoader, TensorDataset

        class Modelo(nn.Module):
            def __init__(self):
                super().__init__()
                self.features = nn.Sequential(*(nn.Linear(4, 4) for _ in range(9)))
                self.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(4, 2))

            def forward(self, imagens):
                return self.classifier(self.features(imagens))

        def preparar():
            torch.manual_seed(42)
            random.seed(42)
            np.random.seed(42)
            dados = TensorDataset(torch.randn(12, 4), torch.arange(12) % 2)
            return Modelo(), {
                nome: DataLoader(dados, batch_size=4, shuffle=nome == "treino",
                                 generator=torch.Generator().manual_seed(semente))
                for nome, semente in (("treino", 42), ("val", 43))
            }

        opcoes = PADROES | {
            "epochs": 4, "unfreeze": "2:8;3:7", "device": "cpu", "optimizer": "AdamW",
            "scheduler": True, "lr_patience": 0, "label_smoothing": 0.05, "weight_decay": 0.01,
        }
        configuracao = {"classes": ["A", "B"], "parametros": opcoes}
        dispositivo = torch.device("cpu")
        executar = treino.executar_epoca

        with tempfile.TemporaryDirectory(dir=".") as raiz:
            continuo = Path(raiz) / "continuo"
            recuperado = Path(raiz) / "recuperado"
            continuo.mkdir()
            recuperado.mkdir()
            modelo, loaders = preparar()
            treino.treinar(continuo, opcoes, configuracao, modelo, loaders, dispositivo)

            modelo, loaders = preparar()
            with patch.object(treino, "executar_epoca") as executar_mock:
                chamadas = 0

                def interromper(*args):
                    nonlocal chamadas
                    chamadas += 1
                    if chamadas == 5:
                        raise InterruptedError
                    return executar(*args)

                executar_mock.side_effect = interromper
                with self.assertRaises(InterruptedError):
                    treino.treinar(recuperado, opcoes, configuracao, modelo, loaders, dispositivo)

            modelo, loaders = preparar()
            treino.treinar(recuperado, opcoes, configuracao, modelo, loaders, dispositivo, retomar=True)
            esperado, real = (
                torch.load(pasta / "ultimo_checkpoint.pth", map_location="cpu", weights_only=False)
                for pasta in (continuo, recuperado)
            )
            self.assertEqual(real["epoca"], 4)
            self.assertEqual(real["scheduler_state_dict"], esperado["scheduler_state_dict"])
            for nome, tensor in esperado["model_state_dict"].items():
                torch.testing.assert_close(real["model_state_dict"][nome], tensor, rtol=0, atol=0)
            for registro, referencia in zip(real["historico"], esperado["historico"]):
                self.assertEqual(
                    {k: v for k, v in registro.items() if k != "tempo_segundos"},
                    {k: v for k, v in referencia.items() if k != "tempo_segundos"},
                )
            self.assertEqual(real["melhor"]["epoca"], esperado["melhor"]["epoca"])
            self.assertEqual(real["optimizer_state_dict"]["param_groups"], esperado["optimizer_state_dict"]["param_groups"])
            estados = real["optimizer_state_dict"]["state"]
            self.assertEqual(list(estados), list(esperado["optimizer_state_dict"]["state"]))
            for indice, estado in estados.items():
                for nome, tensor in estado.items():
                    torch.testing.assert_close(tensor, esperado["optimizer_state_dict"]["state"][indice][nome], rtol=0, atol=0)
            backbone, cabeca = real["optimizer_state_dict"]["param_groups"]
            for indices, passos in ((backbone["params"][:2], 6), (backbone["params"][2:], 9), (cabeca["params"], 12)):
                self.assertTrue(all(estados[indice]["step"].item() == passos for indice in indices))


    def test_blocos_congelados_preservam_batchnorm(self):
        import torch
        from torch import nn

        modelo = nn.Module()
        modelo.features = nn.Sequential(nn.BatchNorm1d(2), nn.BatchNorm1d(2))
        treino.configurar_blocos(modelo, [1])
        antes = modelo.features[0].running_mean.clone()
        modelo.features(torch.ones(4, 2))
        torch.testing.assert_close(antes, modelo.features[0].running_mean)
        self.assertFalse(modelo.features[0].weight.requires_grad)
        self.assertTrue(modelo.features[1].weight.requires_grad)
        self.assertTrue(modelo.features[1].training)


@unittest.skipUnless(TEM_VISAO, "PyTorch, NumPy, torchvision e Pillow são necessários.")
class TestPilhaHistorica(unittest.TestCase):
    def test_rng_dos_workers_com_transformacoes_reais(self):
        import torch
        from PIL import Image
        from torch.utils.data import DataLoader
        from torchvision import transforms

        from src.dados_38_classes import DatasetPlantas, inicializar_worker

        with tempfile.TemporaryDirectory(dir=".") as raiz:
            registros = []
            for indice in range(6):
                imagem = Path(raiz) / f"{indice}.png"
                Image.new("RGB", (24, 24), (60 + indice * 20, 90, 120)).save(imagem)
                registros.append({"caminho": str(imagem), "indice_classe": str(indice)})
            dataset = DatasetPlantas(registros, transforms.Compose([
                transforms.RandomResizedCrop(16), transforms.RandomHorizontalFlip(),
                transforms.ColorJitter(brightness=0.15), transforms.ToTensor(),
            ]))

            def loaders():
                return {"treino": treino.loader_recuperavel(DataLoader(
                    dataset, shuffle=True, batch_size=2, num_workers=2, persistent_workers=True,
                    generator=torch.Generator().manual_seed(42), worker_init_fn=inicializar_worker,
                ))}

            continuo = loaders()
            list(continuo["treino"])
            estado = treino.capturar_rng(continuo, torch.device("cpu"))
            esperado = list(continuo["treino"])
            retomado = loaders()
            treino.restaurar_rng(estado, retomado)
            real = list(retomado["treino"])
            self.assertEqual(len(esperado), len(real))
            for lote_esperado, lote_real in zip(esperado, real):
                for a, b in zip(lote_esperado, lote_real):
                    torch.testing.assert_close(a, b, rtol=0, atol=0)

    def test_contrato_checkpoint_e_previsao(self):
        import torch
        from torch import nn
        from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

        classes = [f"{i:02}" for i in range(38)]
        config = {"classes": classes, "experimento": "augmentation_finetuning",
                  "semente": 42, "sha256_manifesto": "referencia"}
        modelo = efficientnet_b0(weights=None)
        self.assertEqual(modelo.classifier[0].p, 0.2)
        self.assertIs(EfficientNet_B0_Weights.DEFAULT, EfficientNet_B0_Weights.IMAGENET1K_V1)
        self.assertEqual(len(modelo.features), 9)
        modelo.classifier[1] = nn.Linear(modelo.classifier[1].in_features, 38)
        estado = {"model_state_dict": modelo.state_dict(), "configuracao": config, "classes": classes, "epoca": 1}
        with tempfile.TemporaryDirectory(dir=".") as raiz:
            caminho = Path(raiz) / "melhor_modelo.pth"
            torch.save(estado, caminho)
            checkpoint = torch.load(caminho, map_location="cpu", weights_only=True)
        avaliador.validar_checkpoint(checkpoint, config, "referencia", classes)
        modelo.load_state_dict(checkpoint["model_state_dict"], strict=True)
        linhas = list(avaliador.avaliar(
            modelo, [(torch.zeros(1, 3, 32, 32), torch.tensor([0]))],
            [{"caminho": "sintetico.png", "split": "val"}], classes, checkpoint, torch.device("cpu"),
        ))
        self.assertEqual(linhas[0]["classe_verdadeira"], "00")
        self.assertEqual(linhas[0]["split"], "val")
        self.assertEqual(linhas[0]["melhor_epoca"], 1)


if __name__ == "__main__":
    unittest.main()
