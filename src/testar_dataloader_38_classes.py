import torch

from dados_38_classes import criar_dataloaders


# =====================================================
# CONFIGURACOES
# =====================================================

dispositivo = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("=" * 60)
print("TESTE DO DATALOADER - 38 CLASSES")
print("=" * 60)

print("Dispositivo:", dispositivo)

if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))


# =====================================================
# CARREGAR DATALOADERS
# =====================================================

loader_treino, loader_val, loader_teste, classes = (
    criar_dataloaders(
        usar_aumento=False,
        batch_size=32,
        num_workers=2,
        semente=42
    )
)

print("\nCONJUNTOS CARREGADOS")

print("Treinamento:", len(loader_treino.dataset))
print("Validacao:", len(loader_val.dataset))
print("Teste interno:", len(loader_teste.dataset))
print("Numero de classes:", len(classes))


# =====================================================
# TESTAR LOTES
# =====================================================

loaders = {
    "Treinamento": loader_treino,
    "Validacao": loader_val,
    "Teste interno": loader_teste
}

for nome, loader in loaders.items():

    imagens, rotulos = next(iter(loader))

    imagens = imagens.to(dispositivo)
    rotulos = rotulos.to(dispositivo)

    print("\n" + "=" * 60)
    print(nome.upper())
    print("=" * 60)

    print("Formato das imagens:", imagens.shape)
    print("Formato dos rotulos:", rotulos.shape)

    print("Tipo das imagens:", imagens.dtype)
    print("Tipo dos rotulos:", rotulos.dtype)

    print("Valor minimo:", imagens.min().item())
    print("Valor maximo:", imagens.max().item())

    print("Rotulos:", rotulos.tolist())

    print("Dispositivo das imagens:", imagens.device)

    assert imagens.shape == (32, 3, 224, 224)

    assert rotulos.shape == (32,)

    assert imagens.dtype == torch.float32

    assert rotulos.dtype == torch.int64

    assert torch.isfinite(imagens).all().item()

    assert rotulos.min().item() >= 0

    assert rotulos.max().item() < 38

    print("STATUS: APROVADO")


print("\n" + "=" * 60)
print("TODOS OS TESTES FORAM APROVADOS")
print("=" * 60)