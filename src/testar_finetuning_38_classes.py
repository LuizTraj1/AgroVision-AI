
import torch

from torch import nn, optim

from torchvision.models import (
    efficientnet_b0,
    EfficientNet_B0_Weights
)

from dados_38_classes import criar_dataloaders


# =====================================================
# 1. CONFIGURACOES
# =====================================================

SEMENTE = 42
NUM_CLASSES = 38
BATCH_SIZE = 32

LR_BACKBONE = 0.0001
LR_CLASSIFICADOR = 0.001

torch.manual_seed(SEMENTE)
torch.cuda.manual_seed_all(SEMENTE)

assert torch.cuda.is_available(), "GPU indisponivel."

dispositivo = torch.device("cuda")

print("GPU:", torch.cuda.get_device_name(0))


# =====================================================
# 2. CARREGAR DADOS
# =====================================================

loader_treino, _, _, classes = criar_dataloaders(
    usar_aumento=False,
    batch_size=BATCH_SIZE,
    num_workers=2,
    semente=SEMENTE
)

assert len(classes) == NUM_CLASSES


# =====================================================
# 3. CONFIGURAR MODELO
# =====================================================

modelo = efficientnet_b0(
    weights=EfficientNet_B0_Weights.DEFAULT
)

modelo.requires_grad_(False)

assert len(modelo.features) == 9

# Descongelar os modulos 7 e 8

modelo.features[7:].requires_grad_(True)

modelo.classifier[1] = nn.Linear(
    1280,
    NUM_CLASSES
)

modelo = modelo.to(dispositivo)


# =====================================================
# 4. CONFERIR PARAMETROS
# =====================================================

print("\nPARAMETROS POR MODULO")
print("=" * 55)

for indice, bloco in enumerate(modelo.features):

    total = sum(
        p.numel()
        for p in bloco.parameters()
    )

    treinaveis = sum(
        p.numel()
        for p in bloco.parameters()
        if p.requires_grad
    )

    print(
        f"Modulo {indice}: "
        f"{treinaveis:,}/{total:,} treinaveis"
    )

    assert all(
        p.requires_grad == (indice >= 7)
        for p in bloco.parameters()
    )

total = sum(
    p.numel()
    for p in modelo.parameters()
)

treinaveis = sum(
    p.numel()
    for p in modelo.parameters()
    if p.requires_grad
)

print("\nTotal:", total)
print("Treinaveis:", treinaveis)
print("Congelados:", total - treinaveis)

print(
    f"Percentual treinavel: "
    f"{100 * treinaveis / total:.2f}%"
)


# =====================================================
# 5. CONFIGURAR OTIMIZADOR
# =====================================================

criterio = nn.CrossEntropyLoss()

otimizador = optim.Adam(
    [
        {
            "params": modelo.features[7:].parameters(),
            "lr": LR_BACKBONE
        },
        {
            "params": modelo.classifier.parameters(),
            "lr": LR_CLASSIFICADOR
        }
    ]
)

ids_otimizador = {
    id(p)
    for grupo in otimizador.param_groups
    for p in grupo["params"]
}

ids_treinaveis = {
    id(p)
    for p in modelo.parameters()
    if p.requires_grad
}

assert ids_otimizador == ids_treinaveis

print("\nTAXAS DE APRENDIZADO")

for indice, grupo in enumerate(otimizador.param_groups):

    print(f"Grupo {indice}: {grupo['lr']}")


# =====================================================
# 6. CONFIGURAR MODO DE TREINAMENTO
# =====================================================

modelo.train()

# Manter os modulos congelados em modo de avaliacao

for bloco in modelo.features[:7]:
    bloco.eval()

# Manter os modulos descongelados em treinamento

for bloco in modelo.features[7:]:
    bloco.train()

# Verificar os modulos congelados

assert all(
    not modulo.training
    for bloco in modelo.features[:7]
    for modulo in bloco.modules()
), "Modulos congelados em modo incorreto."

# Verificar os modulos descongelados

assert all(
    modulo.training
    for bloco in modelo.features[7:]
    for modulo in bloco.modules()
), "Modulos descongelados em modo incorreto."

print("\nModos de treinamento configurados corretamente.")

# =====================================================
# 7. COPIAR ESTADO ORIGINAL
# =====================================================

estado_antes = {
    nome: tensor.detach().clone()
    for nome, tensor in modelo.state_dict().items()
}


# =====================================================
# 8. CARREGAR UM BATCH
# =====================================================

imagens, rotulos = next(iter(loader_treino))

imagens = imagens.to(dispositivo)
rotulos = rotulos.to(dispositivo)

print("\nBATCH CARREGADO")

print("Imagens:", imagens.shape)
print("Rotulos:", rotulos.shape)


# =====================================================
# 9. FORWARD E BACKWARD
# =====================================================

otimizador.zero_grad(set_to_none=True)

saidas = modelo(imagens)

assert saidas.shape == (
    imagens.size(0),
    NUM_CLASSES
)

assert torch.isfinite(saidas).all().item()

perda = criterio(saidas, rotulos)

assert torch.isfinite(perda).item()

perda.backward()

print("\nSAIDA DO MODELO:", saidas.shape)
print("Loss:", perda.item())


# =====================================================
# 10. VERIFICAR GRADIENTES
# =====================================================

gradientes_corretos = True

for nome, parametro in modelo.named_parameters():

    if parametro.requires_grad:

        valido = (
            parametro.grad is not None
            and torch.isfinite(
                parametro.grad
            ).all().item()
        )

        if not valido:

            print("Gradiente invalido:", nome)
            gradientes_corretos = False

    else:

        if parametro.grad is not None:

            print("Gradiente inesperado:", nome)
            gradientes_corretos = False

assert gradientes_corretos

print("\nGradientes corretos:", gradientes_corretos)

otimizador.step()


# =====================================================
# 11. VERIFICAR ATUALIZACAO DOS PESOS
# =====================================================

estado_depois = modelo.state_dict()

congelados_preservados = True

for nome, antes in estado_antes.items():

    if nome.startswith("features."):

        indice = int(nome.split(".")[1])

        if indice < 7:

            if not torch.equal(
                antes,
                estado_depois[nome]
            ):

                print("Estado congelado alterado:", nome)

                congelados_preservados = False


def pesos_alterados(prefixo):

    return any(
        not torch.equal(
            estado_antes[nome],
            parametro.detach()
        )
        for nome, parametro in modelo.named_parameters()
        if nome.startswith(prefixo)
    )


modulo_7_alterado = pesos_alterados("features.7.")
modulo_8_alterado = pesos_alterados("features.8.")
classificador_alterado = pesos_alterados("classifier.")


# =====================================================
# 12. RESULTADO FINAL
# =====================================================

print("\n" + "=" * 55)
print("RESULTADO DO TESTE DE FINE-TUNING")
print("=" * 55)

print("Modulos congelados preservados:",
      congelados_preservados)

print("Pesos do modulo 7 alterados:",
      modulo_7_alterado)

print("Pesos do modulo 8 alterados:",
      modulo_8_alterado)

print("Classificador alterado:",
      classificador_alterado)

print("Gradientes corretos:",
      gradientes_corretos)

print(
    "Memoria maxima GPU (MiB):",
    round(
        torch.cuda.max_memory_allocated()
        / 1024 ** 2,
        2
    )
)

assert congelados_preservados
assert modulo_7_alterado
assert modulo_8_alterado
assert classificador_alterado

print("\nTESTE DE FINE-TUNING APROVADO")
