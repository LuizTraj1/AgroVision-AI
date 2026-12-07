import pandas as pd

mapeamento = pd.read_csv("results/mapeamento_classes.csv")
manifesto = pd.read_csv("results/manifesto_teste_externo_limpo.csv")

classes_teste = set(manifesto["classe"])
classes_mapeadas = set(mapeamento["classe_plantdoc"])

mapeadas_presentes = classes_teste & classes_mapeadas
sem_mapeamento = classes_teste - classes_mapeadas

print("=" * 55)
print("AUDITORIA DO MAPEAMENTO DE CLASSES")
print("=" * 55)

print(f"Classes no teste externo: {len(classes_teste)}")
print(f"Classes com mapeamento: {len(mapeadas_presentes)}")
print(f"Classes sem mapeamento: {len(sem_mapeamento)}")

print("\nCLASSES SEM MAPEAMENTO:")

for classe in sorted(sem_mapeamento):
    print("-", classe)

print("\nCONTAGEM ATUALIZADA DAS CLASSES MAPEADAS:")

contagens = manifesto["classe"].value_counts()

for classe in sorted(mapeadas_presentes):
    print(f"{classe}: {contagens[classe]}")