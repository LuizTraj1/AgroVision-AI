
from pathlib import Path

dataset_path = Path("datasets/plantdoc")

extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

total_geral = 0

for divisao in ["train", "test"]:

    pasta = dataset_path / divisao

    print(f"\n{'=' * 60}")
    print(f"ANÁLISE DO CONJUNTO: {divisao.upper()}")
    print("=" * 60)

    total_divisao = 0

    for classe in sorted(pasta.iterdir()):

        if classe.is_dir():

            imagens = [
                arquivo for arquivo in classe.iterdir()
                if arquivo.is_file()
                and arquivo.suffix.lower() in extensoes
            ]

            quantidade = len(imagens)

            total_divisao += quantidade

            print(f"{classe.name:<45} {quantidade:>5}")

    print("-" * 60)
    print(f"Total de imagens em {divisao}: {total_divisao}")

    total_geral += total_divisao

print("\nTOTAL GERAL DO PLANTDOC:", total_geral)
