# AgroVision AI

Projeto da disciplina de Aprendizado Profundo da Escola de Ciências e Tecnologia da UFRN, semestre 2026.2. Autor: Luiz Fernando Pereira Trajano. Professor: Helton Maia. Responda sempre em português brasileiro.

## Objetivo e restrições

Investigar a generalização de redes profundas treinadas com imagens controladas do PlantVillage e avaliadas com imagens mais heterogêneas do PlantDoc. O aplicativo é um protótipo acadêmico de auxílio à interpretação. Grad-CAM indica regiões relevantes para a predição e tem finalidade explicativa. Preserve o caráter experimental das conclusões sobre diagnóstico e uso em campo.

- Trabalhe somente dentro deste repositório. Preserve integralmente os resultados existentes, incluindo tabelas, gráficos, logs, configurações e checkpoints históricos, quando disponíveis. Use destinos exclusivos para novos experimentos e interrompa a execução se houver colisão.
- Cite a origem dos valores e diferencie observações, hipóteses e resultados planejados. Registre alterações, limitações, entradas ausentes e verificações efetuadas.
- Use somente dados de desenvolvimento para selecionar checkpoints, arquiteturas, transformações, hiperparâmetros, calibração e limiares. Mantenha os testes interno e externo reservados para avaliação de protocolos congelados.
- Preserve E1–E5 e os complementos de 20 épocas como referências independentes. Mantenha os modelos carregados pela aplicação até haver autorização explícita para troca.
- Prepare jobs Slurm para submissão manual pelo usuário. É proibido acessar o NPAD por SSH, automatizar comandos remotos, acessar credenciais, tokens ou chaves privadas ou publicar alterações automaticamente no GitHub.
- A fase científica está encerrada. Preserve as execuções e os artefatos publicados. O escopo atual é documentação, reprodução verificável e manutenção do repositório.

## Dados e protocolo histórico

O PlantVillage tem 54.305 imagens, 38 condições foliares e 14 grupos vegetais. A divisão contém 38.005 imagens de treino, 8.156 de validação e 8.144 de teste interno. Preserve a divisão e os agrupamentos de imagens relacionadas à mesma folha. A auditoria abrange integridade, duplicatas exatas e perceptuais, conflitos de rótulo e equivalências entre datasets. O agrupamento por folha é incompleto. Preserve as decisões de auditoria e o ordenamento das classes nos checkpoints.

O PlantDoc tem 222 imagens de teste após auditoria das 236 originais. E1–E4 usam o cenário externo A (83 imagens, 11 classes, correspondências diretas) como avaliação principal. B (113 imagens, 15 classes) e C (222 imagens, 27 classes) são complementares. Há ainda recortes exploratórios sem texto identificado. Compare cada cenário externo com o subconjunto interno de classes correspondentes ao calcular o gap. E5 avalia os 14 grupos no teste interno completo e 13 grupos presentes nas 222 imagens externas. O grupo laranja está ausente do teste externo. Consulte [proveniência e hashes](docs/DATASETS.md) e [manifestos](docs/MANIFESTOS.md).

| Experimento | Tarefa | Aumento de dados | Ajuste fino |
|---|---|---|---|
| E1 | Condições foliares, 38 classes | Ausente | Só classificador |
| E2 | Condições foliares, 38 classes | Presente | Só classificador |
| E3 | Condições foliares, 38 classes | Ausente | Dois últimos módulos do backbone |
| E4 | Condições foliares, 38 classes | Presente | Dois últimos módulos do backbone |
| E5 | Identificação vegetal, 14 grupos | Presente | Dois últimos módulos do backbone |

A referência é EfficientNet-B0 inicializada com pesos ImageNet, entradas de 224 × 224, batch 32, Adam e CrossEntropyLoss. A taxa é 0,001 para o classificador e 0,0001 para os módulos descongelados. E4 e E5 treinam `features[7:]` desde a primeira época e mantêm os módulos anteriores em modo de avaliação durante o treino. O aumento atual combina recorte aleatório, inversão horizontal, rotação e variação de cor. A validação e a inferência usam redimensionamento para 256, recorte central para 224 e normalização ImageNet.

O protocolo principal tem 10 épocas, sementes 42, 123 e 2026 e seleção pelo maior F1 macro na validação. São 15 modelos de referência e três complementos independentes de 20 épocas (E1, E4 e E5, semente 42), iniciados novamente a partir dos pesos ImageNet. A sumarização histórica reporta média e desvio-padrão amostral por semente.

## Organização do código

- `src/` contém a preparação e auditoria de dados, os loaders `dados_38_classes.py` e `dados_14_plantas.py`, os treinadores, a geração de predições e probabilidades, a avaliação direta e hierárquica, as análises de erro e calibração e a geração de gráficos. Os treinadores históricos usam scripts separados para 10 e 20 épocas. Confira o destino de escrita antes de chamar qualquer script, inclusive consolidações.
- Os quatro Slurm da raiz treinam E1–E4 e `slurm/avaliar_modelos.slurm` avalia os classificadores foliares. Esses scripts usam caminho de projeto e ambiente Conda específicos do NPAD. `jobs/` contém arrays para E5, probabilidades completas e o complemento de 20 épocas, além de sua avaliação. Usa o diretório de submissão e, conforme o script, `E5_PYTHON` ou `AGROVISION_PYTHON`. O ambiente histórico foi Python 3.11.4, PyTorch 2.0.1, torchvision 0.15.2, CUDA 11.7 e Tesla V100.
- `app/interface.py` é a interface Streamlit com comparação, Grad-CAM e exportação PDF. `app/api.py` expõe via FastAPI `/health`, `/modelos`, `/plantas`, `/diagnostico`, `/comparacao` e `/gradcam`. A lógica compartilhada fica em `inferencia.py`, `diagnostico.py`, `identificacao_vegetal.py` e `diagnostico_hierarquico.py`, com fichas em `knowledge/doencas.json`. Há classificação direta, seleção manual do grupo e seleção automática por E5. O modo hierárquico restringe as classes candidatas e pode sinalizar uma resposta inconclusiva.
- `mobile/` é um cliente Flutter Android. A tela em `lib/screens/` usa o cliente HTTP de `lib/services/`; os painéis de comparação e Grad-CAM ficam em `lib/widgets/`. O endereço atual é `http://127.0.0.1:8893`, usado com redirecionamento de porta em desenvolvimento. A execução depende da API e o empacotamento Android usa a configuração Gradle do projeto. O README mobile ainda é o texto padrão do Flutter.
- `scientific_results/` contém consolidações de treino, avaliação, gaps, efeitos pareados, matrizes de confusão, resultados por classe, calibração, análise de erros, hierarquia e gráficos, além da comparação de épocas e das avaliações E5 por semente.

## Resultados de referência

| Modelo | F1 macro interno A | F1 macro externo A | Gap (p.p.) | Hierárquico A | Oracle A |
|---|---:|---:|---:|---:|---:|
| E1 | 96,46% | 33,64% | 62,82 | 29,16% | 51,98% |
| E2 | 95,07% | 30,55% | 64,52 | 26,55% | 49,02% |
| E3 | 98,06% | 29,27% | 68,79 | 31,01% | 53,56% |
| E4 | 97,73% | 31,97% | 65,76 | 33,71% | 60,82% |

Médias de três sementes. Oracle condiciona a predição ao grupo verdadeiro. O F1 global inclui candidatos sinalizados como inconclusivos. No E4 hierárquico externo A, a cobertura média foi de 57,43% e a acurácia entre respostas aceitas foi de 34,88%. E5 teve F1 macro de 99,47% interno e 47,86% externo, com top-3 externo de 80,93%. Fontes: [métricas de avaliação](scientific_results/metricas_avaliacao), [hierarquia](scientific_results/metricas_hierarquicas) e [avaliações E5](scientific_results/avaliacao_identificacao_vegetal).

Na semente 42, o F1 macro externo de 10 para 20 épocas passou de 32,98% para 29,96% no E1 e de 36,44% para 34,03% no E4 (cenário A). No E5 passou de 47,72% para 50,69% no PlantDoc completo. O ECE de 10 intervalos no cenário A subiu de 46,81% para 55,58% no E1 e de 48,21% para 52,15% no E4. A combinação E4-20 + E5-20 chegou a 42,05% de F1 macro global no cenário A, com cobertura de 46,99%. A combinação E4-10 + E5-20 aceitou 18 acertos, frente a 16 do par de 20 épocas. Esses resultados são exploratórios devido à semente única, ao tamanho da amostra, à incerteza de rótulos e ao uso de um teste externo já analisado. Fonte: [comparação de 10 e 20 épocas](docs/EXPERIMENTO_20_EPOCAS.md).

## Reprodução nesta cópia

- Faltam `datasets/plantvillage/raw/color/` e `datasets/plantdoc/{train,test}/`, os manifestos CSV e o pacote de reprodução em `results/pacote_reproducibilidade/`. Também faltam os demais artefatos intermediários de `results/`, incluindo previsões e probabilidades usadas nas consolidações.
- Faltam os checkpoints `melhor_modelo.pth` e metadados associados em `results/experimentos/` e `results/experimentos_20_epocas/`. E5 também depende de `configuracao.json` e `resumo.json` para a aplicação. Use somente checkpoints confiáveis e valide classes, configuração e hashes quando os artefatos forem disponibilizados.
- Na inspeção local, o Python no PATH era 3.14.4, diferente do 3.11.4 histórico. Entre os módulos ausentes nesse interpretador estavam PyTorch, torchvision, NumPy, pandas, SciPy, scikit-learn, PyArrow, OpenCV, matplotlib, Plotly, Streamlit, FastAPI, Uvicorn, python-multipart, ReportLab e tqdm. Flutter, Java e Slurm não foram encontrados no PATH. A resolução dos pins de `requirements.txt` e o build Android ainda precisam ser validados em ambientes compatíveis.
- `docs/DATASETS.md` começa com caracteres de controle de terminal. `docs/EXPERIMENTO_20_EPOCAS.md` mantém uma conclusão preliminar anterior às tabelas e à conclusão final. Consulte os resultados consolidados para interpretar o estado atual.

A etapa final do E4 utilizou a semente 42 e dois braços contínuos de 50 épocas, com origem comum na época 20. Os resultados e hashes estão em [scientific_results/e4_encerramento_seed42](scientific_results/e4_encerramento_seed42/). Consulte o [protocolo final](docs/E4_FINAL_50_EPOCAS.md) e as [instruções de reprodução](docs/REPRODUCAO.md).
