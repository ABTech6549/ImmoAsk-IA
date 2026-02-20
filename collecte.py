import requests
from bs4 import BeautifulSoup
import re
import psycopg2 # Le connecteur PostgreSQL

# 1. Connexion à PostgreSQL (Ajustez 'user' et 'password' selon votre config)
conn = psycopg2.connect(
    dbname="immoask_db",
    user="postgres", 
    password="MonNouveauMot123",
    host="localhost",
    port="5432"
)
cur = conn.cursor()

# 2. Création de la table si elle n'existe pas
cur.execute('''
    CREATE TABLE IF NOT EXISTS annonces (
        id SERIAL PRIMARY KEY,
        titre TEXT,
        prix BIGINT,
        lieu TEXT,
        date_collecte TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')
conn.commit()

# --- VOTRE CODE DE COLLECTE PRÉCÉDENT ---
url = "https://tg.coinafrique.com" 
headers = {'User-Agent': 'Mozilla/5.0'}
reponse = requests.get(url, headers=headers)
soup = BeautifulSoup(reponse.text, 'html.parser')
cartes = soup.find_all('div', class_='ad__card-content')

print(f"--- Injection de {len(cartes)} annonces dans PostgreSQL ---")

for carte in cartes:
    titre = carte.find('p', class_='ad__card-description').get_text(strip=True)
    
    # Filtrage immobilier
    mots_cles = ["villa", "terrain", "appartement", "location", "vente", "pièces", "parcelle"]
    if not any(mot in titre.lower() for mot in mots_cles):
        continue

    # Nettoyage prix et lieu
    prix_raw = carte.find('p', class_='ad__card-price').get_text(strip=True)
    prix_chiffre = int(re.sub(r'\D', '', prix_raw)) if re.sub(r'\D', '', prix_raw) else 0
    
    lieu_raw = carte.find('p', class_='ad__card-location').get_text(strip=True)
    lieu_propre = lieu_raw.replace("location_on", "").strip()

    # 3. Insertion dans la base de données
    cur.execute(
        "INSERT INTO annonces (titre, prix, lieu) VALUES (%s, %s, %s)",
        (titre, prix_chiffre, lieu_propre)
    )

conn.commit() # On valide l'enregistrement
cur.close()
conn.close()

print("✅ Données sauvegardées avec succès dans PostgreSQL !")
