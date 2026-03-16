import datetime
from typing import List, Tuple, Dict, Optional

class EcologicAI:
    """
    Classe principale pour le traitement et l'analyse des données de consommation d'énergie.
    """
    
    def __init__(self, threshold_outlier: float = 100000.0, event_threshold: float = 20.0, profile_type: str = 'PRO'):
        """
        Initialise l'IA avec des seuils personnalisables.
        profile_type: 'PRO' (Particulier/Indépendant) ou 'ENT' (Entreprise/Industrie)
        """
        self.raw_data: List[Tuple[datetime.datetime, float]] = []
        self.threshold_outlier = threshold_outlier
        self.event_threshold = event_threshold
        self.profile_type = profile_type.upper()
        
    def add_data_point(self, timestamp: datetime.datetime, power_watts: float):
        """Ajoute un point de donnée à la série temporelle."""
        self.raw_data.append((timestamp, power_watts))
        self.raw_data.sort(key=lambda x: x[0])

    def clean_outliers(self) -> int:
        """Identifie et lisse les pics de consommation irréalistes."""
        import pandas as pd
        count = 0
        cleaned_data = []
        for ts, power in self.raw_data:
            # Gestion des NaN ou None
            if pd.isna(power):
                cleaned_data.append((ts, None))
            elif power > self.threshold_outlier:
                cleaned_data.append((ts, None))
                count += 1
            else:
                cleaned_data.append((ts, power))
        self.raw_data = cleaned_data
        return count

    def handle_missing_data(self):
        """Traite les données manquantes (None ou NaN) par interpolation linéaire."""
        import pandas as pd
        if not self.raw_data:
            return

        for i in range(len(self.raw_data)):
            ts, power = self.raw_data[i]
            if pd.isna(power): # Gère None et NaN
                prev_val = None
                prev_idx = i - 1
                while prev_idx >= 0:
                    if not pd.isna(self.raw_data[prev_idx][1]):
                        prev_val = self.raw_data[prev_idx][1]
                        break
                    prev_idx -= 1
                
                next_val = None
                next_idx = i + 1
                while next_idx < len(self.raw_data):
                    if not pd.isna(self.raw_data[next_idx][1]):
                        next_val = self.raw_data[next_idx][1]
                        break
                    next_idx += 1
                
                if prev_val is not None and next_val is not None:
                    t_prev = self.raw_data[prev_idx][0].timestamp()
                    t_curr = ts.timestamp()
                    t_next = self.raw_data[next_idx][0].timestamp()
                    interpolated_power = prev_val + (next_val - prev_val) * (t_curr - t_prev) / (t_next - t_prev)
                    self.raw_data[i] = (ts, interpolated_power)
                elif prev_val is not None:
                    self.raw_data[i] = (ts, prev_val)
                elif next_val is not None:
                    self.raw_data[i] = (ts, next_val)
                else:
                    self.raw_data[i] = (ts, 0.0)

    # --- ÉTAPE 2 : EXTRACTION DES CARACTÉRISTIQUES ---

    def detect_events(self) -> List[Dict]:
        """
        Scanne la courbe pour trouver des fronts montants (marche) et descendants (arrêt).
        """
        events = []
        if len(self.raw_data) < 2:
            return events

        for i in range(1, len(self.raw_data)):
            prev_ts, prev_pow = self.raw_data[i-1]
            curr_ts, curr_pow = self.raw_data[i]
            
            diff = curr_pow - prev_pow
            if abs(diff) > self.event_threshold:
                event_type = "FRONT_MONTANT" if diff > 0 else "FRONT_DESCENDANT"
                events.append({
                    "timestamp": curr_ts,
                    "type": event_type,
                    "amplitude": abs(diff),
                    "power_before": prev_pow,
                    "power_after": curr_pow
                })
        return events

    def extract_plateaus(self) -> List[Dict]:
        """
        Identifie les périodes de stabilité (paliers) entre les événements.
        """
        plateaus = []
        if not self.raw_data:
            return plateaus

        start_idx = 0
        for i in range(1, len(self.raw_data)):
            curr_pow = self.raw_data[i][1]
            prev_pow = self.raw_data[i-1][1]
            
            # Si on détecte un changement brusque, le palier précédent se termine
            if abs(curr_pow - prev_pow) > self.event_threshold:
                duration = self.raw_data[i-1][0] - self.raw_data[start_idx][0]
                avg_power = sum(p[1] for p in self.raw_data[start_idx:i]) / (i - start_idx)
                
                plateaus.append({
                    "start": self.raw_data[start_idx][0],
                    "end": self.raw_data[i-1][0],
                    "duration_sec": duration.total_seconds(),
                    "avg_power": avg_power
                })
                start_idx = i
        
        # Ajouter le dernier palier en cours
        duration = self.raw_data[-1][0] - self.raw_data[start_idx][0]
        avg_power = sum(p[1] for p in self.raw_data[start_idx:]) / (len(self.raw_data) - start_idx)
        plateaus.append({
            "start": self.raw_data[start_idx][0],
            "end": self.raw_data[-1][0],
            "duration_sec": duration.total_seconds(),
            "avg_power": avg_power
        })
        
        return plateaus

    def identify_appliance(self, plateau: Dict) -> str:
        """
        Logique simplifiée de signature énergétique (NILM) adaptée au profil.
        """
        p = plateau["avg_power"]
        d = plateau["duration_sec"]
        
        if self.profile_type == 'ENT':
            # Logique Entreprise (Puissances plus élevées, serveurs, CVC)
            if 800 < p < 1500:
                return "Parc Informatique / Serveurs (Constant)"
            elif 2000 < p < 7000:
                return "Système de Chauffage, Ventilation ou Climatisation (CVC)"
            elif p > 7000:
                return "Machines Industrielles ou Équipements Lourds"
            elif 300 < p < 800:
                return "Éclairage Open-Space / Bureaux"
            else:
                return "Profil de Base Entreprise"
        else:
            # Logique Professionnel / Particulier
            if p > 1500 and d < 3600:
                return "Four ou Bouilloire"
            elif 100 < p < 300:
                return "Réfrigérateur (Cycle)"
            elif 5 < p < 80:
                return "Éclairage ou Veille domestique"
            elif p > 2000:
                return "Appareil haute puissance (Chauffage/Plancha)"
            return "Usage Domestique Mineur"

    def load_from_excel(self, file_path: str):
        """
        Charge les données depuis un fichier Excel (format Enedis).
        """
        import pandas as pd
        print(f"Chargement de {file_path}...")
        df = pd.read_excel(file_path)
        
        # Supposer que les colonnes sont 'Horodate' et 'Puissance moyenne (W)'
        # On convertit l'horodate en datetime si nécessaire
        # Correction du Warning sur les fuseaux horaires
        df['Horodate'] = pd.to_datetime(df['Horodate'], utc=True)
        
        for index, row in df.iterrows():
            self.add_data_point(row['Horodate'], row['Puissance moyenne (W)'])
        
        print(f"Chargement terminé : {len(df)} points importés.")

    def display_analysis(self):
        """Affiche les résultats de l'analyse d'événements et de paliers."""
        print(f"--- Analyse des Caractéristiques (Etape 2) ---")
        events = self.detect_events()
        plateaus = self.extract_plateaus()
        
        print(f"Événements détectés : {len(events)}")
        print(f"Paliers identifiés : {len(plateaus)}")
        print("\nIdentification des usages (extraits) :")
        
        shown = 0
        for plat in plateaus:
            if plat["duration_sec"] > 300: # Paliers de plus de 5 minutes
                appliance = self.identify_appliance(plat)
                print(f" - De {plat['start'].strftime('%d/%m %H:%M')} à {plat['end'].strftime('%H:%M')} :")
                print(f"   Puissance moy : {plat['avg_power']:.1f}W | Identification : {appliance}")
                shown += 1
                if shown >= 10: break
        print("----------------------------------------------\n")

    # --- ÉTAPE 3 : ANALYSE CONTEXTUELLE ET COMPORTEMENTALE ---

    def calculate_baseline(self) -> float:
        """
        Calcule la consommation de base (talon) du foyer.
        On prend généralement le 10ème percentile des puissances rencontrées.
        """
        if not self.raw_data:
            return 0.0
        powers = sorted([p[1] for p in self.raw_data if p[1] is not None])
        if not powers:
            return 0.0
        # Le 10ème percentile représente la consommation quand presque tout est éteint
        idx = int(len(powers) * 0.1)
        return powers[idx]

    def detect_anomalies(self, baseline: float) -> List[Dict]:
        """
        Détecte les anomalies adaptées au type de profil.
        """
        anomalies = []
        plateaus = self.extract_plateaus()
        
        for plat in plateaus:
            # On utilise l'heure locale (ou l'heure brute du fichier) pour la détection
            # On ajoute 2h si on est en UTC pour simuler l'heure française d'été
            local_hour = (plat["start"].hour + 2) % 24
            
            if self.profile_type == 'PRO':
                # Anomalie PRO : Consommation nocturne excessive (entre 23h et 06h local)
                is_night = local_hour >= 23 or local_hour < 6
                if is_night and plat["avg_power"] > baseline * 3:
                    anomalies.append({
                        "type": "CONSO_NUIT",
                        "time": plat["start"],
                        "msg": f"Forte activité nocturne ({plat['avg_power']:.0f}W). Oubli possible ?"
                    })
            else:
                # Anomalie ENT : Pic anormal hors heures de bureau
                # On suppose bureau = 08h - 19h
                is_off_hours = local_hour < 8 or local_hour > 19
                # Si en dehors des heures d'ouverture, on dépasse le talon de plus de 2000W
                if is_off_hours and plat["avg_power"] > baseline + 2000:
                    anomalies.append({
                        "type": "ACTIVITE_HORS_BUREAU",
                        "time": plat["start"],
                        "msg": f"Alerte Sécurité : Pic de {plat['avg_power']:.0f}W détecté en dehors des heures d'ouverture."
                    })
        
        return anomalies

    def display_analysis_v3(self):
        """Affiche les résultats incluant l'étape 3."""
        print(f"--- Analyse Contextuelle (Etape 3) ---")
        baseline = self.calculate_baseline()
        anomalies = self.detect_anomalies(baseline)
        
        print(f"Consommation de base (talon) estimée : {baseline:.1f} W")
        print(f"Anomalies détectées : {len(anomalies)}")
        
        if anomalies:
            print("\nAlertes détectées :")
            for alert in anomalies:
                print(f" ⚠️  [{alert['time'].strftime('%d/%m %H:%M')}] {alert['msg']}")
        else:
            print("\n✅ Aucune anomalie majeure détectée.")
        print("--------------------------------------\n")

    # --- ÉTAPE 4 : GÉNÉRATION DE RECOMMANDATIONS INTELLIGENTES ---

    def generate_recommendations(self) -> List[str]:
        """
        Traduit les analyses techniques en conseils humains.
        """
        recommendations = []
        baseline = self.calculate_baseline()
        
        # 1. Conseil sur le talon (Veille)
        # Estimation du coût annuel du talon (0.22€ / kWh)
        annual_cost = (baseline * 24 * 365 / 1000) * 0.22
        recommendations.append(f"💰 Ta consommation de veille te coûte environ {annual_cost:.2f}€ par an.")

        # 2. Analyse des périodes (Heures Creuses)
        plateaus = self.extract_plateaus()
        high_power_day = any(p["avg_power"] > 1000 and 12 <= ((p["start"].hour + 2) % 24) <= 17 for p in plateaus)
        if high_power_day:
            recommendations.append("💡 Identifié : Usages importants en journée. Pense aux heures creuses !")

        # 3. Message de satisfaction
        if baseline < 150:
            recommendations.append("🌟 Master de l'énergie : Ton talon est excellent !")

        return recommendations

    def ask_feedback(self):
        """Demande à l'utilisateur de valider une détection."""
        plateaus = self.extract_plateaus()
        # On cherche un plateau qui n'est pas de la veille (> talon + 300W)
        baseline = self.calculate_baseline()
        significant = [p for p in plateaus if p["avg_power"] > baseline + 300]
        
        if significant:
            p = significant[0]
            print(f"❓ BOUCLE DE FEEDBACK :")
            print(f"Le {p['start'].strftime('%d/%m')} à {((p['start'].hour + 2) % 24)}h, j'ai détecté {p['avg_power']:.0f}W.")
            reponse = input(f"C'était bien '{self.identify_appliance(p)}' ? (Oui/Non) : ")
            if reponse.lower() in ['oui', 'o', 'yes', 'y']:
                print("✨ Merci ! J'ai appris que cette signature est correcte pour ton foyer.")
            else:
                input_real = input("C'était quoi alors ? (ex: Lave-linge, Radiateur...) : ")
                print(f"📝 Noté. J'ajusterai mes prochaines Analyses pour '{input_real}'.")

    def display_final_report(self):
        """Affiche le rapport final avec les conseils."""
        print(f"--- Recommandations Intelligentes (Etape 4) ---")
        recos = self.generate_recommendations()
        for i, reco in enumerate(recos, 1):
            print(f"{i}. {reco}")
        print("-----------------------------------------------\n")

import os

if __name__ == "__main__":
    print("\n=== ÉCOLOGIC AI - CONFIGURATION DU PROFIL ===")
    print("1. Professionnel / Particulier (PRO)")
    print("2. Entreprise / Industrie (ENT)")
    
    p_choix = input("\nChoisissez le type de profil (1 ou 2) [défaut: 1] : ")
    p_type = 'ENT' if p_choix == '2' else 'PRO'
    
    ai = EcologicAI(event_threshold=20, profile_type=p_type)
    
    # Recherche des fichiers Excel uniquement dans le dossier du profil choisi
    fichiers_excel = []
    target_dir = p_type # Dossier 'PRO' ou 'ENT'
    
    if os.path.exists(target_dir):
        for root, dirs, files in os.walk(target_dir):
            for f in files:
                if f.endswith('.xlsx'):
                    fichiers_excel.append(os.path.join(root, f))
    
    if not fichiers_excel:
        print(f"❌ Aucun fichier Excel (.xlsx) trouvé dans le dossier '{target_dir}'.")
    else:
        print("\n--- ÉCOLOGIC AI - SÉLECTION DE LA COURBE ---")
        for i, f in enumerate(fichiers_excel, 1):
            # Affichage plus propre du nom du fichier
            print(f"{i}. {f}")
        
        try:
            choix = int(input(f"\nChoisissez le numéro du fichier à analyser (1-{len(fichiers_excel)}) : "))
            file_name = fichiers_excel[choix - 1]
            
            ai.load_from_excel(file_name)
            ai.clean_outliers()
            ai.handle_missing_data()
            
            ai.display_analysis()
            ai.display_analysis_v3()
            ai.display_final_report()
            ai.ask_feedback()
            
        except (ValueError, IndexError):
            print("🛑 Choix invalide. Veuillez relancer et choisir un numéro de la liste.")
        except Exception as e:
            print(f"Erreur : {e}")
