# Auditoria do Oracle no cenário externo A

## Alcance da verificação

O protocolo auditado é o de 10 épocas, com E1–E4 e E5 nas sementes 42, 123 e 2026. O cenário original contém 83 imagens e 11 classes de referência. O filtro exclui uma imagem somente quando o grupo vegetal verdadeiro corresponde a uma única classe entre as 38 do PlantVillage. Nesses casos, conhecer o grupo basta para determinar a classe, sem que o modelo precise distinguir sintomas nas folhas.

A auditoria com o manifesto e as previsões originais reproduziu **36 de 36 avaliações** de acurácia e F1 macro. Das 83 imagens, **6 eram acertos automáticos do Oracle (7,2289%)**, todas de abóbora. Após a exclusão, o ganho médio de F1 macro do Oracle sobre o direto permaneceu positivo em E1–E4. O recorte é uma análise de sensibilidade do teste original. [Validação](../scientific_results/auditoria_oracle_A/validacao_original.csv) · [Resumo e hashes das entradas](../scientific_results/auditoria_oracle_A/auditoria.json)

## Composição do cenário A

O [CSV de composição](../scientific_results/auditoria_oracle_A/composicao.csv) conta cada imagem do manifesto uma única vez, independentemente do modelo ou da semente. As candidatas vêm da [taxonomia do teste interno completo](../scientific_results/metricas_hierarquicas/metricas_por_classe.csv) de E1 direto, semente 42.

| Grupo PlantVillage | Condições candidatas no espaço original | Imagens em A | Única classe, quando aplicável |
|---|---:|---:|---|
| Apple | 4 | 10 | — |
| Blueberry | 1 | 0 | `Blueberry___healthy` |
| Cherry_(including_sour) | 2 | 0 | — |
| Corn_(maize) | 4 | 3 | — |
| Grape | 4 | 8 | — |
| Orange | 1 | 0 | `Orange___Haunglongbing_(Citrus_greening)` |
| Peach | 2 | 0 | — |
| Pepper,_bell | 2 | 0 | — |
| Potato | 3 | 11 | — |
| Raspberry | 1 | 0 | `Raspberry___healthy` |
| Soybean | 1 | 0 | `Soybean___healthy` |
| Squash | 1 | 6 | `Squash___Powdery_mildew` |
| Strawberry | 2 | 0 | — |
| Tomato | 10 | 45 | — |
| **Total** | **38** | **83** | **5 grupos unitários** |

Entre os grupos unitários, apenas **Squash** aparece em A. A exclusão de suas seis imagens deixou **77 imagens e 10 classes de referência**. Maçã, milho e uva têm uma única classe *observada* em A, mas cada um desses grupos oferece quatro candidatas no PlantVillage. Suas imagens permanecem no recorte.

## Comparação original por modelo e semente

Cada célula apresenta **acurácia / F1 macro**, em porcentagem. O direto pode prever qualquer uma das 38 condições. O hierárquico escolhe entre todas as condições da planta indicada pelo E5 da mesma semente. O Oracle (modo `referencia` no CSV) faz a mesma escolha usando a planta verdadeira. As métricas globais incluem a candidata das imagens sinalizadas como inconclusivas.

| Modelo | Semente | Direto | Hierárquico | Oracle | Acertos automáticos do Oracle |
|---|---:|---:|---:|---:|---:|
| E1 | 42 | 27,7108 / 32,9760 | 22,8916 / 27,6318 | 50,6024 / 51,5657 | 6 |
| E1 | 123 | 27,7108 / 31,8867 | 27,7108 / 31,5289 | 53,0120 / 54,6301 | 6 |
| E1 | 2026 | 31,3253 / 36,0545 | 24,0964 / 28,3045 | 49,3976 / 49,7345 | 6 |
| E2 | 42 | 24,0964 / 26,5925 | 19,2771 / 23,8091 | 46,9880 / 48,2507 | 6 |
| E2 | 123 | 30,1205 / 31,8711 | 25,3012 / 28,2988 | 46,9880 / 47,4018 | 6 |
| E2 | 2026 | 28,9157 / 33,1980 | 24,0964 / 27,5399 | 51,8072 / 51,4041 | 6 |
| E3 | 42 | 32,5301 / 34,4392 | 27,7108 / 33,1775 | 56,6265 / 55,8665 | 6 |
| E3 | 123 | 22,8916 / 23,1897 | 28,9157 / 32,6127 | 56,6265 / 55,9227 | 6 |
| E3 | 2026 | 28,9157 / 30,1757 | 24,0964 / 27,2370 | 46,9880 / 48,8947 | 6 |
| E4 | 42 | 33,7349 / 36,4432 | 28,9157 / 34,1499 | 62,6506 / 63,4959 | 6 |
| E4 | 123 | 28,9157 / 28,5438 | 31,3253 / 36,1820 | 60,2410 / 61,9072 | 6 |
| E4 | 2026 | 26,5060 / 30,9138 | 27,7108 / 30,7837 | 55,4217 / 57,0467 | 6 |

Os seis acertos automáticos por execução correspondem às mesmas seis imagens do manifesto. Em cada uma das 12 execuções, a classe de abóbora tem suporte 6 e recall 1 no Oracle. Esses acertos entram na métrica global mesmo com a sinalização de inconclusivo por candidata única. No E4, por exemplo, o direto já acertava 5, 2 e 4 dessas seis imagens nas sementes 42, 123 e 2026. Nelas, a contribuição líquida do Oracle foi de 1, 4 e 2 acertos, respectivamente. [Regras originais de seleção](../src/consolidar_diagnostico_hierarquico.py) · [Registros por classe](../scientific_results/metricas_hierarquicas/metricas_por_classe.csv)

| Modelo | Modo | Acurácia (%) · média ± DP | F1 macro (%) · média ± DP |
|---|---|---:|---:|
| E1 | Direto | 28,9157 ± 2,0868 | 33,6391 ± 2,1616 |
| E1 | Hierárquico | 24,8996 ± 2,5080 | 29,1551 ± 2,0831 |
| E1 | Oracle | 51,0040 ± 1,8404 | 51,9767 ± 2,4736 |
| E2 | Direto | 27,7108 ± 3,1877 | 30,5539 ± 3,4942 |
| E2 | Hierárquico | 22,8916 ± 3,1877 | 26,5492 ± 2,4032 |
| E2 | Oracle | 48,5944 ± 2,7824 | 49,0189 ± 2,1088 |
| E3 | Direto | 28,1124 ± 4,8692 | 29,2682 ± 5,6794 |
| E3 | Hierárquico | 26,9076 ± 2,5080 | 31,0090 ± 3,2789 |
| E3 | Oracle | 53,4137 ± 5,5648 | 53,5613 ± 4,0415 |
| E4 | Direto | 29,7189 ± 3,6808 | 31,9669 ± 4,0536 |
| E4 | Hierárquico | 29,3173 ± 1,8404 | 33,7052 ± 2,7265 |
| E4 | Oracle | 59,4378 ± 3,6808 | 60,8166 ± 3,3601 |

O ganho descritivo abaixo é Oracle menos direto em cada semente, resumido pela média e pelo DP amostral das três diferenças. Os valores se referem a A original.

| Modelo | Ganho em acurácia (p.p.) | Ganho em F1 macro (p.p.) |
|---|---:|---:|
| E1 | 22,0884 ± 3,6808 | 18,3376 ± 4,5370 |
| E2 | 20,8835 ± 3,4780 | 18,4650 ± 3,0720 |
| E3 | 25,3012 ± 7,9005 | 24,2931 ± 7,4336 |
| E4 | 29,7189 ± 1,3912 | 28,8497 ± 3,9360 |

No cenário A, um acerto líquido equivale a 100/83 ≈ 1,20 p.p. de acurácia. Dois e três acertos equivalem a 2,41 e 3,61 p.p. A variação de F1 macro depende dos rótulos envolvidos. As três sementes usam o mesmo teste. O DP descreve a variabilidade entre treinamentos. Ele não fornece um intervalo de confiança para diferenças entre modelos.

## Comparação com o recorte sem grupos unitários

A auditoria manteve as previsões originais das mesmas 77 imagens nos três modos. O Oracle passou de seis para **zero acertos automáticos** por execução. As tabelas mostram média ± DP amostral das sementes 42, 123 e 2026. A última coluna resume as três diferenças pareadas, calculadas antes do arredondamento. [Métricas](../scientific_results/auditoria_oracle_A/medias_dp.csv) · [Ganhos por semente](../scientific_results/auditoria_oracle_A/ganhos_oracle_direto.csv) · [Ganhos agregados](../scientific_results/auditoria_oracle_A/ganhos_oracle_direto_medias_dp.csv)

### F1 macro filtrado

| Modelo | Direto (%) | Hierárquico (%) | Oracle (%) | Oracle − direto (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 32,4679 ± 2,4046 | 27,3523 ± 1,7214 | 47,1744 ± 2,7209 | +14,7065 ± 4,9516 |
| E2 | 27,6707 ± 3,7562 | 24,4468 ± 2,5125 | 43,9208 ± 2,3197 | +16,2500 ± 2,9129 |
| E3 | 26,5612 ± 7,4916 | 29,2540 ± 3,3196 | 48,9174 ± 4,4457 | +22,3562 ± 8,9461 |
| E4 | 29,1588 ± 3,0862 | 32,3705 ± 2,5319 | 56,8983 ± 3,6961 | +27,7395 ± 2,0354 |

![F1 macro de E1 a E4 nos três modos antes e depois da exclusão das seis imagens de abóbora. As barras mostram ±1 DP amostral.](../scientific_results/revisao_cientifica/fig08_oracle_A_dp.svg)

### Acurácia filtrada

| Modelo | Direto (%) | Hierárquico (%) | Oracle (%) | Oracle − direto (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 28,5714 ± 2,2494 | 23,8095 ± 1,9838 | 47,1861 ± 1,9838 | +18,6147 ± 3,9676 |
| E2 | 25,5411 ± 2,9992 | 21,6450 ± 2,9992 | 44,5887 ± 2,9992 | +19,0476 ± 2,9992 |
| E3 | 25,9740 ± 6,4935 | 25,9740 ± 2,2494 | 49,7835 ± 5,9984 | +23,8095 ± 8,8401 |
| E4 | 27,2727 ± 3,4360 | 28,5714 ± 1,2987 | 56,2771 ± 3,9676 | +29,0043 ± 0,7498 |

### Interpretação

O Oracle superou o direto em F1 macro nas 12 combinações de modelo e semente após o filtro. No E4, por exemplo, o ganho médio passou de 28,8497 para 27,7395 p.p. Ainda que se excluam os acertos automáticos, conhecer o grupo verdadeiro restringe as condições candidatas. Esse cenário idealizado não demonstra superioridade estatística nem estima o ganho de um sistema que precisa identificar a planta. No modo hierárquico, que usa o E5, o F1 médio filtrado ficou abaixo do direto em E1 e E2 e acima em E3 e E4.

A exclusão muda a composição das classes. A média macro passou de 11 para 10 rótulos verdadeiros, com peso igual para cada um. Para cada classe, o F1 é `2 × verdadeiros positivos / (suporte + total previsto)`. Retirar uma imagem pode remover um falso positivo de outra classe. Por isso, recalculamos o F1 a partir das previsões retidas, inclusive quando a saída ficou fora dos dez rótulos de referência. A variação do F1 macro não é diretamente decomponível pelo número de imagens excluídas. Subtrair 7,2289 p.p. do F1 original ou apenas descartar a linha de abóbora da média original produziria uma estimativa inadequada para a comparação dos modos.

## Verificação e reprodução local

O [script](../src/auditar_oracle_cenario_a.py) conferiu o [SHA-256 histórico do manifesto](../scientific_results/e4_encerramento_seed42/proveniencia.json), os 83 IDs e caminhos distintos e a correspondência de cada previsão com o ID, o caminho e o rótulo do manifesto. Nas 12 execuções, verificou também a classe prevista e o número de candidatas para o grupo verdadeiro e o previsto pelo E5. Antes de filtrar, reproduziu as [36 métricas originais por execução e modo](../scientific_results/metricas_hierarquicas/metricas_individuais.csv) com tolerância absoluta de 10⁻¹² para acurácia e F1 macro.

As [sete saídas científicas](../scientific_results/auditoria_oracle_A/) contêm apenas resultados agregados e metadados. O manifesto e as previsões por imagem ficam fora da publicação. Para conferir as cópias e executar os testes sintéticos, use Python 3.11 ou posterior na raiz do projeto.

```bash
(cd scientific_results/auditoria_oracle_A && sha256sum -c SHA256SUMS)
python3 -m unittest discover -s tests -p 'test_auditar_oracle_cenario_a.py' -v
```

Para repetir o cálculo em CPU com as duas entradas originais locais, defina `ENTRADA` como o diretório que contém os dois CSVs. O script exige um destino novo e interrompe a execução se houver divergência nas referências. O último comando compara as sete saídas com os hashes publicados.

```bash
(
  set -e
  : "${ENTRADA:?Informe o diretório local das entradas originais}"
  mkdir -p results
  saida=$(mktemp -d results/oracle_A_reproducao.XXXXXXXX)
  python3 src/auditar_oracle_cenario_a.py \
    --manifesto "$ENTRADA/externo_A.csv" \
    --predicoes "$ENTRADA/predicoes_hierarquicas.csv" \
    --saida "$saida/auditoria"
  (cd "$saida/auditoria" && sha256sum -c ../../../scientific_results/auditoria_oracle_A/SHA256SUMS)
)
```

| Arquivo na saída | Conteúdo |
|---|---|
| `auditoria.json` | Hashes das quatro entradas, total original, número e percentual de imagens unitárias, total retido e número de avaliações reproduzidas |
| `composicao.csv` | Uma linha por grupo, tamanho do espaço candidato, suporte único, percentual e imagens retidas |
| `validacao_original.csv` | 36 comparações de acurácia e F1 publicados e reproduzidos, antes do filtro |
| `individuais.csv` | 72 linhas nos dois recortes, com suporte, classes, acertos, acurácia, F1 macro e acertos automáticos para o Oracle |
| `medias_dp.csv` | A original e A filtrado por modelo e modo, média e DP amostral das três sementes |
| `ganhos_oracle_direto.csv` e `ganhos_oracle_direto_medias_dp.csv` | Diferenças Oracle − direto nos dois recortes, individuais e agregadas, em p.p. |

Os três [testes sintéticos](../tests/test_auditar_oracle_cenario_a.py) passaram. A mensagem de 80 imagens retidas durante os testes corresponde ao exemplo sintético com três exclusões. Com os dados originais, a reprodução local reteve 77 imagens e confirmou os sete arquivos byte a byte. O [gerador da figura 08](../src/gerar_figuras_revisao.py) usa apenas as tabelas públicas e as fichas do projeto. Consulte o [guia de reprodução](REPRODUCAO.md).

As colunas de acurácia e F1 nos CSVs usam frações de 0 a 1. Multiplique a média e o DP por 100 para apresentá-los em porcentagem. Os ganhos já estão em pontos percentuais.
