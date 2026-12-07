import torch
from torch import nn, optim

from torchvision.models import (
    efficientnet_b0,
    EfficientNet_B0_Weights
)

from dados_38_classes import criar_dataloaders


# =====================================================
# CONFIGURACOES
# =====================================================

SEMENTE = 42

torch.manual_seed(SEMENTE)

assert torch.cuda.is_available(), "GPU indisponivel"

dispositivo = torch.device("cuda")

print("=" * 60)
print("TESTE DE TREINAMENTO - EFFICIENTNET-B0")
print("=" * 60)

print("GPU:", torch.cuda.get_device_name(0))


# =====================================================
# CARREGAR DADOS
# =====================================================

loader_treino, _, _, classes = criar_dataloaders(
    usar_aumento=False,
    batch_size=32,
    num_workers=2,
    semente=SEMENTE
)


# =====================================================
# CONFIGURAR MODELO
# =====================================================

modelo = efficientnet_b0(
    weights=EfficientNet_B0_Weights.DEFAULT
)

modelo.requires_grad_(False)

modelo.classifier[1] = nn.Linear(
    1280,
    len(classes)
)

modelo = modelo.to(dispositivo)

modelo.train()

# Manter o backbone congelado, incluindo BatchNorm
modelo.features.eval()


# =====================================================
# FUNCAO DE PERDA E OTIMIZADOR
# =====================================================

criterio = nn.CrossEntropyLoss()

otimizador = optim.Adam(
    modelo.classifier.parameters(),
    lr=0.001
)


# =====================================================
# CARREGAR UM LOTE REAL
# =====================================================

imagens, rotulos = next(iter(loader_treino))

imagens = imagens.to(dispositivo)
rotulos = rotulos.to(dispositivo)

print("\nFormato das imagens:", imagens.shape)
print("Formato dos rotulos:", rotulos.shape)


# =====================================================
# GUARDAR PARAMETROS ANTES DA ATUALIZACAO
# =====================================================

peso_anterior = (
    modelo.classifier[1].weight.detach().clone()
)

backbone_anterior = {
    nome: tensor.detach().clone()
    for nome, tensor in modelo.features.state_dict().items()
}


# =====================================================
# FORWARD PASS
# =====================================================

otimizador.zero_grad()

saidas = modelo(imagens)

perda = criterio(saidas, rotulos)

assert torch.isfinite(perda).item()

print("\nFormato da saida:", saidas.shape)
print("Loss:", perda.item())


# =====================================================
# BACKWARD PASS
# =====================================================

perda.backward()

gradiente = modelo.classifier[1].weight.grad

assert gradiente is not None

assert torch.isfinite(gradiente).all().item()

assert gradiente.abs().sum().item() > 0

print("Gradientes calculados:", True)

print("Norma do gradiente:", gradiente.norm().item())


# =====================================================
# ATUALIZAR PESOS
# =====================================================

otimizador.step()

peso_atual = modelo.classifier[1].weight.detach()

pesos_alterados = not torch.equal(
    peso_anterior,
    peso_atual
)

backbone_preservado = all(
    torch.equal(tensor, backbone_anterior[nome])
    for nome, tensor in modelo.features.state_dict().items()
)

assert pesos_alterados
assert backbone_preservado


# =====================================================
# RESULTADO FINAL
# =====================================================

print("\n" + "=" * 60)
print("RESULTADO FINAL")
print("=" * 60)

print("Forward pass: APROVADO")
print("CrossEntropyLoss: APROVADO")
print("Backward pass: APROVADO")
print("Otimizador Adam: APROVADO")

print("Pesos do classificador alterados:", pesos_alterados)

print("Backbone preservado:", backbone_preservado)

print(
    "Memoria maxima alocada na GPU:",
    round(
        torch.cuda.max_memory_allocated() / 1024**2,
        2
    ),
    "MB"
)

print("\nSTATUS: TESTE DE TREINAMENTO APROVADO")