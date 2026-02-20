import streamlit as st
import pandas as pd
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import speech_recognition as sr
from streamlit_folium import st_folium
import folium
import subprocess # Pour lancer le script de collecte externe

# 1. CONFIGURATION
st.set_page_config(page_title="ImmoAsk IA | Dashboard Complet", page_icon="🏠", layout="wide")

# 2. DESIGN (CSS)
st.markdown("""
    <style>
    .stApp { background-color: #F7F9FC; }
    .main-title { color: #1E3A8A; font-weight: 800; font-size: 2.5rem; text-align: center; margin-bottom:0; }
    .ad-card { background-color: white; border-radius: 15px; padding: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; height: 380px; }
    .price-tag { color: #1E3A8A; font-weight: 700; font-size: 1.2rem; }
    </style>
    """, unsafe_allow_html=True)

# Coordonnées GPS des quartiers de Lomé
QUARTIERS_GPS = {
    "tokoin": [6.1319, 1.2228], "adidogome": [6.1852, 1.1578], "agoe": [6.2442, 1.2111],
    "baguida": [6.1667, 1.3333], "kodjoviakope": [6.1211, 1.2056], "nyekonakpoe": [6.1264, 1.2097],
    "be": [6.1367, 1.2403], "lome": [6.1375, 1.2125]
}

@st.cache_resource
def init_engine():
    df = pd.read_csv('data_ia.csv')
    df['prix'] = pd.to_numeric(df['prix'], errors='coerce').fillna(0).astype(int)
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    embeddings = model.encode(df['titre'].tolist())
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(np.array(embeddings).astype('float32'))
    return df, model, index

# --- VOCAL ---
def start_voice():
    r = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            st.toast("Écoute active...")
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=4)
            return r.recognize_google(audio, language="fr-FR")
    except: return ""

try:
    df, model, index = init_engine()

    # --- SIDEBAR : FILTRES ET AUTOMATISATION ---
    st.sidebar.header("⚙️ Panneau de Contrôle")
    
    # Filtre Budget
    st.sidebar.subheader("💰 Budget")
    max_p = int(df['prix'].max()) if not df.empty else 1000000
    budget_max = st.sidebar.slider("Prix Max (FCFA)", 0, max_p, max_p, step=25000)

    # Automatisation de la collecte
    st.sidebar.divider()
    st.sidebar.write("🔄 **Mise à jour des données**")

    if st.sidebar.button("Lancer la collecte (CoinAfrique)"):
        with st.sidebar.status("Collecte en cours... (Patientez 30s)", expanded=True) as status:
            try:
                # On utilise sys.executable pour être sûr d'utiliser le bon Python
                import sys
                resultat = subprocess.run([sys.executable, "collecte_ia.py"], capture_output=True, text=True)
                if resultat.returncode == 0:
                    status.update(label="✅ Collecte terminée !", state="complete", expanded=False)
                    st.sidebar.success("Données actualisées. Rafraîchissez la page.")
                    # On vide le cache pour forcer le rechargement des données au prochain F5
                    st.cache_resource.clear()
                else:
                    st.sidebar.error(f"Erreur script : {resultat.stderr}")
            except Exception as e:
                st.sidebar.error(f"Erreur système : {e}")

    # --- PAGE PRINCIPALE ---
    st.markdown('<h1 class="main-title">🏠 ImmoAsk IA</h1>', unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#64748B;'>Recherche intelligente hybride : IA + Quartier + Budget</p>", unsafe_allow_html=True)
    
    # RECHERCHE
    c_search, c_mic = st.columns([0.85, 0.15])
    v_q = ""
    with c_mic:
        if st.button("🎤 Parler", key="mic_btn"): v_q = start_voice()
    with c_search:
        query = st.text_input("", value=v_q, placeholder="Ex: chambre salon à Tokoin", label_visibility="collapsed")

    if query:
        req_v = model.encode([query])
        D, I = index.search(np.array(req_v).astype('float32'), k=50)
        
        quartiers_cibles = [q for q in QUARTIERS_GPS.keys() if q in query.lower()]
        
        resultats_quartier = []
        resultats_hors_quartier = []

        for idx in I[0]:
            row = df.iloc[idx]
            titre_lieu = (str(row['titre']) + " " + str(row['lieu'])).lower()
            if row['prix'] <= budget_max:
                if quartiers_cibles:
                    if any(q in titre_lieu for q in quartiers_cibles):
                        resultats_quartier.append(row)
                else:
                    resultats_hors_quartier.append(row)

        final_list = resultats_quartier if quartiers_cibles else resultats_hors_quartier[:9]

        if final_list:
            st.write("### 📍 Carte des opportunités")
            m = folium.Map(location=QUARTIERS_GPS["lome"], zoom_start=12)
            for res in final_list[:12]:
                loc = QUARTIERS_GPS["lome"]
                for q, c in QUARTIERS_GPS.items():
                    if q in str(res['lieu']).lower(): loc = c; break
                folium.Marker(loc, popup=f"{res['prix']:,} FCFA", icon=folium.Icon(color='blue', icon='home')).add_to(m)
            st_folium(m, width=1300, height=350, key="map_unique")

            grid = st.columns(3)
            for idx, row in enumerate(final_list[:12]):
                with grid[idx % 3]:
                    st.markdown(f"""
                    <div class="ad-card">
                        <img src="{row['image']}" style="width:100%; height:180px; object-fit:cover; border-radius:10px;">
                        <div class="price-tag">{int(row['prix']):,} FCFA</div>
                        <p style="font-size:0.95rem; font-weight:600; margin:0; height:45px; overflow:hidden;">{row['titre']}</p>
                        <p style="color:#2563EB; font-weight:bold; font-size:0.85rem;">📍 {row['lieu']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    st.link_button("VOIR L'OFFRE", row['lien'], use_container_width=True)
        else:
            st.warning("📍 Aucun bien ne correspond à vos critères actuels.")
        
except Exception as e:
    st.error(f"Erreur : {e}")

st.markdown("<br><hr><center style='color:#94A3B8; font-size:0.8rem;'>🏠 ImmoAsk IA - Dashboard Piloté</center>", unsafe_allow_html=True)
