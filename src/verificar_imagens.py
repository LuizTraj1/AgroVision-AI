
from pathlib import Path
from PIL import Image

pasta_dataset = Path("datasets/plantdoc")

extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

total = 0
validas = 0
corrompidas = 0

for divisao in ["train", "test"]:

    print("\n" + "=" * 55)
    print(f"VERIFICANDO: {divisao.upper()}")
    print("=" * 55)

    pasta = pasta_dataset / divisao

    for classe in sorted(pasta.iterdir()):

        if not classe.is_dir():
            continue

        arquivos = [
            arquivo for arquivo in classe.iterdir()
            if arquivo.suffix.lower() in extensoes
        ]

        erros = 0

        for arquivo in arquivos:
            total += 1

            try:
                with Image.open(arquivo) as imagem:
                    imagem.verify()

                validas += 1

            except Exception:
                corrompidas += 1
                erros += 1
                print(f"Imagem com problema: {arquivo}")

        print(f"{classe.name}: {len(arquivos)} imagens | {erros} com problema")

print("\n" + "=" * 55)
print("RESULTADO FINAL")
print("=" * 55)

print(f"Total de imagens: {total}")
print(f"Imagens válidas: {validas}")
print(f"Imagens com problema: {corrompidas}")
