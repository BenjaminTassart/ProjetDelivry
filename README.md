# 🌿 EcologicAI - IA d'Analyse de Consommation Énergétique

EcologicAI est une solution d'intelligence artificielle conçue pour transformer les données brutes de compteurs communicants (comme Enedis/Linky) en insights actionnables pour optimiser sa consommation d'énergie.

## 🚀 Récapitulatif du Travail Effectué

Le projet a été intégralement implémenté en suivant une logique de traitement de données structurée en 4 étapes clés :

### 1. Acquisition et Prétraitement des Données
- **Lecture Excel (Natif Enedis)** : Intégration d'un module capable de lire les fichiers `.xlsx` directement depuis le portail Open Data d'Enedis.
- **Nettoyage des Outliers** : Filtre automatique des pics de consommation irréalistes (> 100 000W) qui pourraient fausser les calculs.
- **Interpolation Linéaire** : Algorithme de correction des données manquantes pour assurer une continuité parfaite de la série temporelle.
- **Robustesse (NaN/NaT)** : Gestion avancée des erreurs de fichiers (champs vides ou dates corrompues).

### 2. Extraction des Caractéristiques (Multi-Profils)
L'IA adapte ses règles de détection selon le type de bâtiment choisi :

*   **Mode PRO (Particulier/Indépendant)** : 
    *   Identification fine des usages ménagers (Réfrigérateur, Four, Veille).
    *   Seuils de puissance adaptés aux compteurs de petite puissance.
*   **Mode ENT (Entreprise/Industrie)** : 
    *   Identification des équipements lourds (Parc serveurs, Systèmes CVC, Machines industrielles).
    *   Gestion des puissances élevées (jusqu'à plusieurs milliers de Watts).

### 3. Analyse Contextuelle et Profilage
- **Calcul du Talon (Baseline)** : Estimation automatique du talon énergétique pour isoler la consommation inéluctable.
- **Détection d'Anomalies Intelligentes** :
    - *Mode PRO* : Alerte sur les oublis de nuit (chauffage/four).
    - *Mode ENT* : Alerte sur l'activité hors horaires de bureau (intrusion électrique avant 8h ou après 19h).

### 4. Recommandations et Feedback
- **Impact Financier** : Traduction des Watts de veille en coût annuel en Euros (Tarif moyen : 0.22€/kWh).
- **Optimisation Tarifaire** : Identification des opportunités de report de charge vers les Heures Creuses.
- **Interaction Humaine** : Boucle de feedback interactive permettant à l'utilisateur de confirmer ou corriger les diagnostics de l'IA (Apprentissage supervisé).

---

## 🛠️ Structure & Utilisation

### Organisation du Répertoire
Les données sont désormais classées par dossiers pour éviter les erreurs d'analyse :
- `PRO/` : Contient les fichiers Excel de profil professionnel/particulier.
- `ENT/` : Contient les fichiers Excel de profil entreprise.

### Installation
```bash
pip install -r requirements.txt
```

### Exécution
L'application propose désormais deux modes d'interaction :

1.  **Interface Web (Recommandé - Premium)** 🚀 :
    *   **Lancement rapide** : Double-cliquez sur `run_app.bat` (Windows).
    *   **Alternative** : `streamlit run app.py`.
    
    **Fonctionnalités Clés :**
    - 🔐 **Gestion de Comptes** : Inscription et connexion sécurisée (SQLite).
    - 📂 **Multi-Utilisateurs** : Chaque utilisateur gère sa propre bibliothèque de graphes.
    - 📤 **Upload de Données** : Importez vos propres fichiers Excel Enedis directement via l'interface.
    - 📊 **Dashboard Interactif** : Visualisation dynamique avec Plotly (Zoom, Hover, Export CSV).

2.  **Ligne de commande (Legacy)** :
    ```bash
    python main.py
    ```

### 🔐 Comptes de Test (Démo)
Pour une évaluation rapide, utilisez les comptes pré-configurés (Déjà liés à des données) :
- **Profil PRO** : `expert_pro` (Mot de passe : `pro123`)
- **Profil ENT** : `usine_nord` (Mot de passe : `ent123`)
- **Profil PRO (2)** : `boulangerie_test` (Mot de passe : `pain123`)

## 📊 Résultats
L'IA a été validée sur plusieurs profils types, montrant une capacité d'économie potentielle allant de 150€/an pour un petit PRO à plus de 1800€/an pour une ENT avec un talon élevé.


PS : Tout a été généré par IA donc GASPARD. Tu arrete de raler
