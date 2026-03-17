import sqlite3
import hashlib
import os

def make_hashes(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def reset_db():
    db_path = 'users.db'
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Base de données {db_path} supprimée.")

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, provider_linked BOOLEAN, profile_type TEXT)''')
    
    # Ajout d'utilisateurs factices
    users = [
        ('expert_pro', make_hashes('pro123'), True, 'PRO'),
        ('usine_nord', make_hashes('ent123'), True, 'ENT'),
        ('boulangerie_test', make_hashes('pain123'), True, 'PRO')
    ]
    
    c.executemany('INSERT INTO users VALUES (?, ?, ?, ?)', users)
    conn.commit()
    conn.close()
    print("Base de données réinitialisée avec succès avec des comptes de test.")

if __name__ == "__main__":
    reset_db()
