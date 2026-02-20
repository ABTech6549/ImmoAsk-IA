import pandas as pd
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

# 1. Charger les données du fichier
df = pd.read_csv('data_ia.csv')
annonces = df['titre'].tolist()

print("Chargement du modèle d'IA...")
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

# 2. Transformer les titres en vecteurs
print("Analyse sémantique des annonces...")
embeddings = model.encode(annonces)

# 3. Créer l'index de recherche
dimension = embeddings.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(np.array(embeddings).astype('float32'))

# 4. TEST DE RECHERCHE
requete = "Je cherche une grande maison pour ma famille à Lomé"
print(f"\n🔍 RECHERCHE : '{requete}'")

req_v = model.encode([requete])
D, I = index.search(np.array(req_v).astype('float32'), k=3)

print("\n--- RÉSULTATS IA ---")
for i in I[0]:
    row = df.iloc[i]
    print(f"⭐ {row['titre']} | {row['prix']} FCFA | {row['lieu']}")
