# Manifestos experimentais

Os manifestos registram a composição dos conjuntos
de treinamento, validação e teste do AgroVision AI.

O pacote de reprodução contém:

- Manifestos para a classificação de doenças e folhas saudáveis.
- Manifestos de identificação vegetal.
- Manifestos de avaliação interna e externa.
- Agrupamentos de imagens do PlantVillage.
- Exclusões de duplicatas do PlantDoc.
- Mapeamentos de classes.
- Resultados das auditorias.
- Registro de integridade SHA-256.

O pacote original encontra-se em:

    results/pacote_reproducibilidade/

Para verificar sua integridade:

    cd results/pacote_reproducibilidade
    sha256sum -c SHA256SUMS

Os caminhos relativos preservam a organização
dos arquivos utilizados nos experimentos.

A distribuição pública do pacote depende da revisão
das licenças e dos metadados presentes nos arquivos.

Nenhuma imagem original é incluída no pacote.
