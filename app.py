import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from main import EcologicAI
import os
import sqlite3
import hashlib
from datetime import datetime
import shutil

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="EcologicAI - Votre Assistant Énergétique",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- STYLE CSS (Aesthetics) ---
st.markdown("""
    <style>
    .stApp {
        background: radial-gradient(circle at top right, #1a2a44, #0f172a);
    }
    .css-1d391kg {
        background-color: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 15px;
    }
    h1, h2, h3 {
        color: #00f2fe;
        font-family: 'Inter', sans-serif;
    }
    .stButton>button {
        background: linear-gradient(45deg, #00c6ff, #0072ff);
        color: white;
        border: none;
        padding: 10px 24px;
        border-radius: 8px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: scale(1.05);
        box-shadow: 0 4px 15px rgba(0, 198, 255, 0.4);
    }
    .card {
        background: rgba(255, 255, 255, 0.05);
        padding: 20px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        margin-bottom: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- GESTION DE LA BASE DE DONNÉES UTILISATEURS ---
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, provider_linked BOOLEAN, profile_type TEXT)''')
    conn.commit()
    conn.close()

def make_hashes(password):
	return hashlib.sha256(str.encode(password)).hexdigest()

def check_hashes(password, hashed_text):
	if make_hashes(password) == hashed_text:
		return hashed_text
	return False

def add_user(username, password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('INSERT INTO users (username, password, provider_linked, profile_type) VALUES (?, ?, ?, ?)', 
              (username, make_hashes(password), False, 'PRO'))
    conn.commit()
    conn.close()
    ensure_user_dir(username, 'PRO')

def update_user_provider(username, linked=True, profile_type='PRO'):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('UPDATE users SET provider_linked = ?, profile_type = ? WHERE username = ?', (linked, profile_type, username))
    conn.commit()
    conn.close()
    ensure_user_dir(username, profile_type)

def get_user_data(username):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ?', (username,))
    data = c.fetchone()
    conn.close()
    return data

def ensure_user_dir(username, profile_type):
    # Chemin : data/<PRO_or_ENT>/<username>/
    user_path = os.path.join("data", profile_type, username)
    if not os.path.exists(user_path):
        os.makedirs(user_path)
    return user_path

# Initialisation des dossiers de données
if not os.path.exists("data"):
    os.makedirs("data/PRO")
    os.makedirs("data/ENT")

init_db()

# --- INTERFACE UTILISATEUR ---

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['username'] = None

def login_page():
    st.title("🌿 EcologicAI")
    st.subheader("Connectez-vous pour optimiser votre énergie")
    
    # Message pour test
    st.sidebar.info("**Comptes de test (Mot de passe en parenthèses) :**\n- expert_pro (pro123)\n- usine_nord (ent123)\n- boulangerie_test (pain123)")

    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.write("### Connexion")
        username = st.text_input("Nom d'utilisateur", key="login_user")
        password = st.text_input("Mot de passe", type='password', key="login_pass")
        if st.button("Se connecter"):
            user_data = get_user_data(username)
            if user_data and check_hashes(password, user_data[1]):
                st.session_state['logged_in'] = True
                st.session_state['username'] = username
                st.success(f"Bienvenue, {username} !")
                st.rerun()
            else:
                st.error("Identifiants incorrects")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.write("### Créer un compte")
        new_user = st.text_input("Nouvel utilisateur", key="reg_user")
        new_pass = st.text_input("Nouveau mot de passe", type='password', key="reg_pass")
        if st.button("S'inscrire"):
            if get_user_data(new_user):
                st.warning("Cet utilisateur existe déjà.")
            else:
                add_user(new_user, new_pass)
                st.success("Compte créé avec succès ! Connectez-vous.")
        st.markdown('</div>', unsafe_allow_html=True)

def dashboard_page():
    user_info = get_user_data(st.session_state['username'])
    st.sidebar.title(f"👤 {st.session_state['username']}")
    st.sidebar.write(f"Type : {user_info[3]}")
    
    if st.sidebar.button("Se déconnecter"):
        st.session_state['logged_in'] = False
        st.session_state['username'] = None
        st.rerun()

    menu = st.sidebar.radio("Navigation", ["Tableau de Bord", "Mes Graphes (Upload)", "Mon Profil"])

    user_path = ensure_user_dir(st.session_state['username'], user_info[3])

    # S'il n'y a pas de fichiers pour les fakes users, on en copie un par défaut du dossier source
    available_files = [f for f in os.listdir(user_path) if f.endswith('.xlsx')]
    if not available_files:
        source_dir = user_info[3] # 'PRO' ou 'ENT'
        if os.path.exists(source_dir):
            sources = [f for f in os.listdir(source_dir) if f.endswith('.xlsx')]
            if sources:
                shutil.copy(os.path.join(source_dir, sources[0]), os.path.join(user_path, sources[0]))
                available_files = [sources[0]]

    if menu == "Tableau de Bord":
        st.title("📊 Tableau de Bord Énergétique")
        
        if not available_files:
            st.warning("⚠️ Vous n'avez aucun graphe importé. Allez dans l'onglet 'Mes Graphes' pour uploader un fichier Excel Enedis.")
        else:
            selected_file = st.selectbox("Choisissez un graphe à analyser", available_files)
            file_path = os.path.join(user_path, selected_file)
            
            ai = EcologicAI(profile_type=user_info[3])
            ai.load_from_excel(file_path)
            ai.clean_outliers()
            ai.handle_missing_data()
            
            df = pd.DataFrame(ai.raw_data, columns=['Horodate', 'Puissance (W)'])
            
            # Calculs
            baseline = ai.calculate_baseline()
            total_kwh = df['Puissance (W)'].sum() / 1000
            cost = total_kwh * 0.22
            
            # Graphe Principal
            fig = px.line(df, x='Horodate', y='Puissance (W)', title=f"Consommation : {selected_file}")
            fig.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, width='stretch')
            
            # Indicateurs
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Consommation de Base", f"{baseline:.1f} W", delta_color="inverse")
            with col2:
                st.metric("Consommation Totale (kWh)", f"{total_kwh:.2f} kWh")
            with col3:
                st.metric("Estimation Coût", f"{cost:.2f} €", delta_color="inverse")

            st.write("---")
            st.write("### 🤖 Diagnostic EcologicAI")
            recos = ai.generate_recommendations()
            for r in recos:
                st.info(r)

    elif menu == "Mes Graphes (Upload)":
        st.title("📂 Gestion de vos Graphes")
        st.write("Importez vos données au format Excel Enedis (.xlsx) pour les lier à votre compte.")
        
        uploaded_file = st.file_uploader("Choisissez un fichier Excel", type="xlsx")
        if uploaded_file is not None:
            save_path = os.path.join(user_path, uploaded_file.name)
            with open(save_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.success(f"Fichier '{uploaded_file.name}' lié à votre compte avec succès !")
            st.balloons()
            
        st.write("---")
        st.write("### 📁 Vos fichiers enregistrés :")
        for f in available_files:
            col1, col2 = st.columns([4, 1])
            col1.write(f"- {f}")
            if col2.button("Supprimer", key=f):
                os.remove(os.path.join(user_path, f))
                st.rerun()

    elif menu == "Mon Profil":
        st.title("👤 Paramètres du Profil")
        st.markdown(f"**Utilisateur** : {st.session_state['username']}")
        st.markdown(f"**Type de Bâtiment** : {user_info[3]}")
        st.write("---")
        new_type = st.radio("Changer de type de profil :", ["PRO (Professionnel/Particulier)", "ENT (Entreprise/Industrie)"])
        if st.button("Mettre à jour le profil"):
            actual_type = "PRO" if "PRO" in new_type else "ENT"
            update_user_provider(st.session_state['username'], user_info[2], actual_type)
            st.success("Profil mis à jour !")
            st.rerun()

# --- MAIN LOOP ---
if st.session_state['logged_in']:
    dashboard_page()
else:
    login_page()
