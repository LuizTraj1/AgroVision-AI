# Reprodução dos experimentos — AgroVision AI

## 1. Ambiente experimental

Os experimentos foram realizados no NPAD/UFRN.

- Python 3.11.4
- PyTorch 2.0.1
- Torchvision 0.15.2
- CUDA 11.7
- GPU NVIDIA Tesla V100
- Slurm

As versões das dependências estão registradas no
arquivo requirements.txt.

A instalação em um ambiente independente ainda
precisa ser validada.

## 2. Obtenção dos datasets

PlantVillage:

https://github.com/spMohanty/PlantVillage-Dataset

PlantDoc:

https://github.com/pratikkayal/PlantDoc-Dataset

Estrutura esperada:

    datasets/
    ├── plantvillage/
    │   └── raw/
    │       └── color/
    └── plantdoc/
        ├── train/
        └── test/

Os datasets não estão incluídos no repositório.

## 3. Preparação dos dados

O diretório src/ contém os scripts utilizados para:

- Verificação da integridade das imagens.
- Auditoria de duplicatas exatas e perceptuais.
- Investigação de conflitos entre rótulos.
- Agrupamento das imagens do PlantVillage.
- Construção das divisões experimentais.
- Mapeamento das classes.
- Construção dos manifestos internos e externos.

A reprodução das divisões originais depende dos
manifestos, mapeamentos e decisões de auditoria
utilizados durante o projeto.

## 4. Treinamento

Foram executados cinco experimentos:

| Código | Script principal |
|---|---|
| E1 | src/treinar_baseline_38_classes.py |
| E2 | src/treinar_augmentation_38_classes.py |
| E3 | src/treinar_finetuning_38_classes.py |
| E4 | src/treinar_augmentation_finetuning_38_classes.py |
| E5 | src/treinar_identificacao_vegetal.py |

O protocolo principal tem 10 épocas e três sementes por configuração:

- 42
- 123
- 2026

Os arquivos Slurm registram as configurações
utilizadas no ambiente computacional original.

Os caminhos específicos do NPAD precisam ser
adaptados para outros ambientes.

## 5. Avaliação

Os principais scripts de avaliação são:

    src/avaliar_modelos.py
    src/avaliar_identificacao_vegetal.py
    src/avaliar_probabilidades_completas.py
    src/calcular_metricas_avaliacao.py

A análise hierárquica utiliza as previsões
e probabilidades previamente geradas.

    python -m src.consolidar_diagnostico_hierarquico
    python -m src.calcular_metricas_hierarquicas

Esses comandos exigem os arquivos intermediários
produzidos pelas etapas anteriores.

### Auditoria do Oracle no cenário A

A [auditoria de 10 épocas](AUDITORIA_ORACLE_A.md) reproduziu as 36 avaliações originais e recalculou os três modos nas 77 imagens retidas. O cálculo por imagem exige o manifesto e as previsões originais, mantidos fora da publicação. Para conferir os sete arquivos, executar os testes sintéticos e reproduzir as figuras 05, 06 e 08, bastam os arquivos públicos e a biblioteca padrão do Python 3.11 ou posterior.

```bash
(
  set -e
  (cd scientific_results/auditoria_oracle_A && sha256sum -c SHA256SUMS)
  python3 -m unittest discover -s tests -p 'test_auditar_oracle_cenario_a.py' -v
  mkdir -p results
  pasta=$(mktemp -d results/revisao.XXXXXXXX)
  python3 src/gerar_figuras_revisao.py --saida "$pasta/figuras"
  (cd "$pasta/figuras" && sha256sum -c ../../../scientific_results/revisao_cientifica/SHA256SUMS)
)
```

### Reprodução da etapa final do E4

A etapa de otimização está encerrada. As referências aqui registram os comandos usados para reproduzir suas etapas em um ambiente autorizado. A R02 fornece o [treinador recuperável](TREINAMENTO_E4_OTIMIZADO.md). A [R03](OTIMIZACAO_E4_R03.md) fornece as ablações e a extensão contínua. Os perfis disponíveis incluem hipóteses que não foram executadas. O [contraste final](E4_FINAL_50_EPOCAS.md) documenta a origem comum, a transição na época 21 e a [avaliação final](AVALIACAO_FINAL_E4.md).

Os scripts Slurm recentes são executados a partir da raiz do projeto. Ative o ambiente histórico antes de submeter. O job usa `python` do ambiente ativo ou o interpretador selecionado por `AGROVISION_PYTHON`. Informe a partição aprovada pelo ambiente de execução nas opções de `sbatch`, quando necessário.

Para conferir os resultados publicados e rodar os testes automatizados sem acessar o acervo experimental:

```bash
(cd scientific_results/e4_encerramento_seed42 && sha256sum -c SHA256SUMS)
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m unittest discover -s tests -v
```

Os testes de integração sintética usam PyTorch, NumPy, torchvision e Pillow. O teste de gráficos usa matplotlib. Para reproduzir as predições, são necessários os checkpoints e dados listados no guia da avaliação final. Os CSVs públicos permitem conferir as métricas agregadas sem executar inferência.

## 6. Execução da aplicação Web

A interface foi desenvolvida com Streamlit.

Com as dependências, configurações e checkpoints
disponíveis, execute na raiz do projeto:

    python -m streamlit run app/interface.py

O navegador poderá acessar a interface pelo endereço
informado pelo Streamlit.

## 7. Execução da API

A API foi desenvolvida com FastAPI.

A variável de ambiente AGROVISION_API_KEY deve
conter uma chave privada definida pelo responsável
pela execução.

Para execução local em CPU:

    export AGROVISION_DEVICE=cpu

    python -m uvicorn app.api:app \
        --host 127.0.0.1 \
        --port 8893 \
        --workers 1

Principais endpoints:

- GET /health
- GET /modelos
- GET /plantas
- POST /diagnostico
- POST /comparacao
- POST /gradcam

A chave de acesso não deve ser publicada.

## 8. Aplicativo Android

O aplicativo foi desenvolvido utilizando Flutter.

O APK de desenvolvimento foi compilado com:

    flutter build apk --debug

O aplicativo depende da disponibilidade da API.

Na configuração experimental, foi utilizado
um emulador Android com redirecionamento de porta:

    adb reverse tcp:8893 tcp:8893

A utilização em um dispositivo físico depende
da configuração de acesso ao servidor.

## 9. Resultados científicos

As tabelas e os gráficos selecionados estão
disponíveis no diretório scientific_results/.

Os resultados experimentais completos, checkpoints
e datasets permanecem armazenados separadamente.

## 10. Limitações de reprodução

A reprodução integral exige acesso aos mesmos dados,
divisões experimentais, decisões de auditoria,
dependências e configurações de treinamento.

Diferenças de hardware e bibliotecas podem produzir
variações numéricas nos resultados.

O projeto representa um protótipo acadêmico
experimental, não um sistema agronômico validado.
