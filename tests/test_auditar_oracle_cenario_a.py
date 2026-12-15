"""Ensaios sintéticos da auditoria, sem imagens, modelos ou resultados de pesquisa."""

import csv
import tempfile
import unittest
from itertools import product
from pathlib import Path
from unittest.mock import patch

from src import auditar_oracle_cenario_a as auditoria


def gravar(caminho, registros):
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(registros[0]))
        escritor.writeheader()
        escritor.writerows(registros)


class AuditoriaOracleTest(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.manifesto = self.raiz / "externo_A.csv"
        self.predicoes = self.raiz / "predicoes.csv"
        self.saida = self.raiz / "saida"

        tamanhos = [1, 4] + [3] * 9 + [2] * 3
        taxonomia = [dict(codigo="E1", semente=42, cenario="interno_completo", modo="direto",
                          classe=f"G{g}___{c}") for g, n in enumerate(tamanhos) for c in range(n)]
        gravar(self.raiz / "metricas_por_classe.csv", taxonomia)
        # Três imagens unitárias e oito imagens de cada um dos dez grupos retidos.
        grupos = [0] * 3 + [g for g in range(1, 11) for _ in range(8)]
        imagens = [dict(id=str(i), caminho=f"teste/{i}.jpg", classe_plantvillage=f"G{g}___0",
                        split="external_test") for i, g in enumerate(grupos)]
        gravar(self.manifesto, imagens)

        self.registros = []
        referencias = []
        for e, s in product(auditoria.MODELOS, auditoria.SEMENTES):
            for i, (imagem, g) in enumerate(zip(imagens, grupos)):
                real = imagem["classe_plantvillage"]
                direto = "G1___0" if g == 0 else real
                oracle = real
                if i == 11:  # Saída válida da planta G2, ausente nos rótulos de A.
                    direto = oracle = "G2___1"
                hier = "G4___0" if i == 19 else direto
                g_e5 = auditoria.grupo(hier)
                self.registros.append(dict(
                    codigo=e, semente=s, conjunto="externo", id=imagem["id"], caminho=imagem["caminho"],
                    classe_verdadeira=real, grupo_verdadeiro=f"G{g}", grupo_e5=g_e5,
                    classe_direta=direto, classe_hierarquica=hier, classe_referencia=oracle,
                    classes_candidatas_referencia=tamanhos[g],
                    classes_candidatas_hierarquico=tamanhos[int(g_e5[1:])],
                ))
            for modo, acertos, f1 in [
                ("direto", 79, (16/19 + 14/15 + 8) / 11),
                ("hierarquico", 78, (16/19 + 14/15 + 14/15 + 16/17 + 6) / 11),
                ("referencia", 82, (10 + 14/15) / 11),
            ]:
                referencias.append(dict(codigo=e, semente=s, cenario="externo_A", modo=modo,
                                        acuracia=acertos/83, f1_macro=f1,
                                        total_imagens=83, classes_referencia=11))
        self.referencias = self.raiz / "metricas_individuais.csv"
        gravar(self.referencias, referencias)
        gravar(self.predicoes, self.registros)

    def executar_sintetico(self):
        # Apenas o teste substitui o hash publicado pelo hash do manifesto sintético.
        with patch.object(auditoria, "SHA_MANIFESTO", auditoria.sha256(self.manifesto)):
            auditoria.auditar(self.manifesto, self.predicoes, self.raiz, self.saida)

    def test_pareamento_filtro_macro_e_colisao(self):
        self.executar_sintetico()
        composicao = list(auditoria.linhas(self.saida / "composicao.csv"))
        self.assertEqual(sum(int(r["imagens_A"]) for r in composicao), 83)
        self.assertEqual(sum(int(r["imagens_retidas"]) for r in composicao), 80)
        registros = list(auditoria.linhas(self.saida / "individuais.csv"))
        self.assertEqual(len(registros), 72)
        for r in registros:
            if r["cenario"] == auditoria.FILTRADO:
                self.assertEqual((r["imagens"], r["classes_referencia"]), ("80", "10"))
                esperado = (7 + 14/15 + 14/15 + 16/17) / 10 if r["modo"] == "hierarquico" else (9 + 14/15) / 10
                self.assertAlmostEqual(float(r["f1_macro"]), esperado)
            if r["modo"] == "referencia":
                self.assertEqual(int(r["acertos_automaticos_oracle"]), 3 if r["cenario"] == auditoria.ORIGINAL else 0)
        ganhos = list(auditoria.linhas(self.saida / "ganhos_oracle_direto_medias_dp.csv"))
        for r in ganhos:
            self.assertAlmostEqual(float(r["ganho_acuracia_pp_media"]), 300/83 if r["cenario"] == auditoria.ORIGINAL else 0)
            self.assertEqual(float(r["ganho_f1_macro_pp_dp"]), 0)
        with self.assertRaises(FileExistsError):
            self.executar_sintetico()

    def test_referencia_divergente_interrompe_antes_do_filtro(self):
        dados = list(auditoria.linhas(self.referencias))
        dados[-1]["f1_macro"] = "0"
        gravar(self.referencias, dados)
        with patch.object(auditoria, "avaliar", wraps=auditoria.avaliar) as avaliar:
            with self.assertRaisesRegex(ValueError, "publicado"):
                self.executar_sintetico()
            self.assertEqual([c.args[0] for c in avaliar.call_args_list], [auditoria.ORIGINAL])
        self.assertFalse(self.saida.exists())

    def test_rejeita_manifesto_incorreto_e_predicoes_incompativeis(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            auditoria.auditar(self.manifesto, self.predicoes, self.raiz, self.saida)
        primeira = self.registros[0]
        for mensagem, linhas in [
            ("repetida", self.registros + [primeira]),
            ("Faltam imagens", self.registros[1:]),
            ("espaço de candidatas", [dict(primeira, classes_candidatas_hierarquico=1), *self.registros[1:]]),
            ("ID, caminho ou rótulo", [dict(primeira, id="outro"), *self.registros[1:]]),
        ]:
            with self.subTest(mensagem=mensagem):
                gravar(self.predicoes, linhas)
                with self.assertRaisesRegex(ValueError, mensagem):
                    self.executar_sintetico()
                self.assertFalse(self.saida.exists())


if __name__ == "__main__":
    unittest.main()
