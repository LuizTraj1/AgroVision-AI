# Avaliação científica final do E4

Esta avaliação pertence à investigação exploratória R02/R03 até 50 épocas. O treinamento está encerrado. O Controle 50 permanece a escolha provisória pelo F1 macro de validação informado pelo autor, 0,9885404706001282 na época 50. O Plateau 50 obteve 0,9875499606132507 na época 45. A avaliação com a semente 42 é descritiva. O PlantDoc é uma comparação externa exploratória e seus resultados não serão usados para trocar o modelo selecionado, ajustar parâmetros ou tomar decisões de implantação.

Os dois checkpoints usam a mesma raiz:

- `results/otimizacao_e4_r03/e4_final_controle50/seed_42/melhor_modelo.pth`
- `results/otimizacao_e4_r03/e4_final_plateau50/seed_42/melhor_modelo.pth`

## Entradas e saídas

A inferência usa o avaliador parametrizável R02, com batch 32, pré-processamento histórico e saída irrestrita de 38 classes. Uma opção acrescenta `probabilidades_json` na mesma ordem e no mesmo formato do exportador histórico. Cada modelo passa uma vez pelo PlantVillage completo e uma vez pelo PlantDoc limpo.

O avaliador armazena as previsões individuais em quatro diretórios exclusivos dentro de `results/avaliacoes_e4_otimizado/`. Para uma futura análise hierárquica, será preciso combinar essas previsões com as do identificador de grupo vegetal para as mesmas imagens.

| Cenário | Imagens internas | Imagens externas | Classes de referência |
|---|---:|---:|---:|
| Completo interno | 8144 | — | 38 |
| A | 1995 | 83 | 11 |
| B | 3131 | 113 | 15 |
| C | 5526 | 222 | 27 |

São usados os sete CSVs correspondentes em `results/manifestos_avaliacao/`. Conservar os manifestos históricos originais. O programa verifica os hashes dos completos contra os metadados de ambos os modelos históricos, verifica a pertinência dos recortes aos completos e registra todos os hashes na consolidação. Os recortes adicionais sem texto identificado ficam fora deste protocolo. A, B e C têm sobreposição e não são replicações independentes.

A comparação usa as avaliações históricas **E4 de 10 e 20 épocas**, ambas semente 42. Ela requer `predicoes_interno.csv`, `predicoes_externo.csv` e `metadados_avaliacao.json` em cada pasta:

- `results/probabilidades_completas/augmentation_finetuning/seed_42/`
- `results/probabilidades_completas_20_epocas/augmentation_finetuning/seed_42/`

A reprodução da inferência exige os arquivos integrais do acervo experimental. As tabelas agregadas não contêm probabilidades suficientes para reconstruir Top-3. Os novos checkpoints, o manifesto de treino original, imagens e arquivos de configuração também precisam estar disponíveis.

A consolidação em `results/avaliacao_final_e4/seed_42/` contém métricas, matrizes 38 × 38 em formato longo, bins de calibração, gaps e diferenças dos modelos finais para cada referência. Acurácia, precisão, recall e F1 seguem o cálculo histórico, com macros sobre os rótulos verdadeiros presentes. Top-3 usa as 38 saídas, com desempate pelo menor índice. O ECE usa 10 bins de largura 0,1, com 1,0 no último bin, e a média das diferenças absolutas ponderada pelo suporte. Os gaps são calculados como interno correspondente menos externo, em pontos percentuais. Valores de métricas são frações. O ECE é descritivo, sem ajuste de temperatura ou limiar.

## Reprodução da avaliação

Com o ambiente histórico ativo, execute os testes e submeta a avaliação. Cada tarefa do array usa uma GPU. O Slurm pode executá-las em paralelo quando houver recursos disponíveis.

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m unittest discover -s tests -p 'test_avaliacao_final_e4.py' -v &&
mkdir -p logs &&
sbatch jobs/avaliar_e4_final.slurm
```

Depois de confirmar que as duas tarefas terminaram com sucesso, execute:

```bash
python -m src.avaliacao_final_e4 consolidar
```

A inferência exige o ambiente histórico com CUDA. A consolidação usa somente a biblioteca padrão do Python 3.11. A avaliação real foi concluída no ambiente histórico. Os dados agregados estão em [scientific_results/e4_encerramento_seed42](../scientific_results/e4_encerramento_seed42/). A auditoria reconciliou métricas e ECE das referências históricas com as tabelas publicadas e conferiu os totais das matrizes, os gaps e as diferenças reportadas.

O destaque de 99,25% corresponde à acurácia interna do Plateau 50, obtida em 8.144 imagens com a semente 42 e o checkpoint da época 45. O F1 macro principal do E4, com 10 épocas e três sementes, foi de 98,1279 ± 0,2794% no teste interno completo. [Métricas do Plateau](../scientific_results/e4_encerramento_seed42/metricas.csv) · [Métricas principais por semente](../scientific_results/metricas_avaliacao/metricas_individuais.csv)

Nas fontes científicas desta cópia, o valor bruto `0.9925098231827112` aparece em três registros do Plateau 50. Consta uma vez no campo `acuracia` de `metricas.csv` (linha 23) e duas no campo `final_valor` de `comparacao_historica.csv`, nas comparações com o E4 de 10 e de 20 épocas (linhas 86 e 128). O pacote local de encerramento contém cópias dessas tabelas. A documentação anterior à revisão não trazia a grafia literal de 99,25%. [Tabela de métricas](../scientific_results/e4_encerramento_seed42/metricas.csv) · [Comparações históricas](../scientific_results/e4_encerramento_seed42/comparacao_historica.csv)

O F1 interno completo chegou a 98,9459% no Controle 50 e 99,0040% no Plateau 50. No cenário B, o Plateau alcançou 36,5059% de F1, frente a 31,6037% no E4 histórico de 10 épocas. Nos cenários A e C ficou abaixo dessa referência. O ECE dos dois braços aumentou nos três cenários externos frente ao E4 histórico de 10 épocas. A otimização final foi feita somente com a semente 42. O PlantDoc já havia sido analisado e seus cenários se sobrepõem. A comparação externa é exploratória e a escolha provisória do Controle 50 continua baseada na validação interna. Os modelos dos aplicativos foram preservados.
