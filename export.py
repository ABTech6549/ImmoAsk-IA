import psycopg2
import csv

try:
    conn = psycopg2.connect(
        dbname="immoask_db", 
        user="postgres", 
        password="VOTRE_MOT_DE_PASSE", 
        host="localhost"
    )
    cur = conn.cursor()
    cur.execute("SELECT titre, prix, lieu FROM annonces")
    rows = cur.fetchall()
    
    with open('data_ia.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['titre', 'prix', 'lieu'])
        writer.writerows(rows)
    print("✅ Exportation réussie dans data_ia.csv")
    conn.close()
except Exception as e:
    print(f"Erreur : {e}")
