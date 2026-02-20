import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import sys

# Configuration pour éviter les erreurs d'affichage sur Windows
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def collecter_donnees():
    # URL de la catégorie Immobilier au Togo
    url = "https://tg.coinafrique.com" 
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    try:
        print("Connexion a CoinAfrique...")
        reponse = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(reponse.text, 'html.parser')
        
        # On cherche les conteneurs de cartes d'annonces
        cartes = soup.find_all('div', class_='col s6 m4 l3')
        
        donnees = []
        for ad in cartes:
            titre_el = ad.find('p', class_='ad__card-description')
            if not titre_el: continue
            
            titre = titre_el.get_text(strip=True)
            
            # Filtrage : On ne garde que l'immobilier
            mots_cles = ["villa", "terrain", "appartement", "location", "vente", "chambre", "salon", "parcelle"]
            if any(m in titre.lower() for m in mots_cles):
                
                # Extraction du prix (uniquement les chiffres)
                prix_raw = ad.find('p', class_='ad__card-price')
                prix = re.sub(r'\D', '', prix_raw.get_text(strip=True)) if prix_raw else "0"
                
                # Extraction du lieu (nettoyage de l'icone location_on)
                lieu_el = ad.find('p', class_='ad__card-location')
                lieu = lieu_el.get_text(strip=True).replace("location_on", "").strip() if lieu_el else "Lome, Togo"
                
                # Extraction de l'image
                img_el = ad.find('img', class_='ad__card-img')
                image_url = img_el['src'] if img_el else "https://via.placeholder.com"
                
                # Extraction du lien de l'annonce
                link_el = ad.find('a', class_='card-image')
                lien = "https://tg.coinafrique.com" + link_el['href'] if link_el else "#"
                
                donnees.append({
                    "titre": titre,
                    "prix": prix,
                    "lieu": lieu,
                    "image": image_url,
                    "lien": lien
                })

        if donnees:
            # Sauvegarde dans le CSV avec encodage spécial Windows (utf-8-sig)
            df = pd.DataFrame(donnees)
            df.to_csv('data_ia.csv', index=False, encoding='utf-8-sig')
            print(f"SUCCES : {len(donnees)} annonces enregistrees dans data_ia.csv")
        else:
            print("ERREUR : Aucune annonce extraite. Verifiez la structure du site.")

    except Exception as e:
        print(f"ERREUR LORS DE LA COLLECTE : {str(e)}")

if __name__ == "__main__":
    collecter_donnees()
