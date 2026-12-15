# Revisão final do AgroVision AI

Os quatro pontos da revisão científica foram atendidos.

| Ponto verificado | Evidência |
|---|---|
| Identificar o protocolo e a origem dos 99,25% | O [README](../README.md) separa as 10 épocas com três sementes dos complementos com a semente 42. Os 99,25% são a acurácia interna do [Plateau 50](AVALIACAO_FINAL_E4.md), checkpoint da época 45. |
| Mostrar a variação entre sementes | As [tabelas e figuras](../scientific_results/README.md) identificam as médias e os desvios-padrão amostrais. As etapas com uma única semente permanecem separadas. |
| Interpretar as diferenças no teste pequeno | Em 83 imagens, um acerto líquido vale cerca de 1,20 p.p. de acurácia. O F1 macro depende das classes afetadas. O DP entre treinamentos no mesmo teste não estabelece superioridade estatística. |
| Quantificar os acertos automáticos do Oracle | A [auditoria](AUDITORIA_ORACLE_A.md) reproduziu as 36 avaliações e comparou os três modos antes e depois de excluir seis imagens de abóbora. Os ganhos pareados persistiram no cenário idealizado. |

A [lista do commit](ARQUIVOS_PUBLICACAO.txt) inclui a documentação, o código da auditoria e seus testes, o gerador, as figuras da revisão e os sete arquivos científicos com seus hashes. Manifestos brutos, previsões por imagem, checkpoints, logs e arquivos de transporte ficam fora da seleção. Os resultados históricos e os aplicativos foram preservados.

## Conferência local

Na raiz do projeto, os comandos abaixo conferem a integridade dos resultados, executam os testes da auditoria e comparam a lista com as alterações locais em uma árvore sem mudanças preparadas para commit.

```bash
(
  set -e
  for pasta in comparacao_10_20_epocas e4_encerramento_seed42 auditoria_oracle_A revisao_cientifica
  do
    (cd "scientific_results/$pasta" && sha256sum -c SHA256SUMS)
  done
  python3 -m unittest discover -s tests -p 'test_auditar_oracle_cenario_a.py' -v
  git diff --check
  git ls-files --modified --others --exclude-standard | LC_ALL=C sort -u | diff -u docs/ARQUIVOS_PUBLICACAO.txt -
)
```

O [guia de reprodução](REPRODUCAO.md) detalha como gerar as figuras em um diretório novo e verificar as cópias.
