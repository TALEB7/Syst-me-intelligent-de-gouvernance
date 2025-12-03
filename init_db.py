# init_db.py (à la racine du projet)

import sys
import os
import time
from sqlalchemy import inspect

# Ajouter la racine du projet au PYTHONPATH
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

# Imports nécessaires
from Backend.src.database.connection import engine, Base
import Backend.src.database.models  

def init_db():
    print("[DB] Initialisation de la base de donnees...")
    print("[DB] ENGINE URL =", engine.url)

    # Vérifier si les tables existent déjà
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    
    if existing_tables:
        print(f"[DB] Tables existantes detectees: {existing_tables}")
        print("[DB] Skipping table creation (persistance activee)")
        return
    
    # Créer les tables si elles n'existent pas
    print("[DB] Aucune table existante, creation en cours...")
    Base.metadata.create_all(bind=engine)
    
    # Vérifier que les tables ont été créées
    existing_tables = inspector.get_table_names()
    print(f"[DB] Tables creees: {existing_tables}")
    print("[OK] Base de donnees initialisee")

def wait_for_minio(max_attempts=30, delay=2):
    """Attend que MinIO soit pret."""
    from minio import Minio
    
    print("[MinIO] Attente de MinIO...")
    for attempt in range(1, max_attempts + 1):
        try:
            client = Minio(
                "127.0.0.1:9000",
                access_key="minioadmin",
                secret_key="minioadmin123",
                secure=False,
            )
            # Test de connexion
            list(client.list_buckets())
            print(f"[OK] MinIO pret (tentative {attempt}/{max_attempts})")
            return client
        except Exception as e:
            print(f"   Tentative {attempt}/{max_attempts}... pas encore pret")
            time.sleep(delay)
    
    raise Exception(f"MinIO n'est pas pret apres {max_attempts} tentatives")

def init_minio_buckets():
    """Cree les buckets MinIO necessaires (avec persistance)."""
    print("[MinIO] Initialisation des buckets...")
    
    # Attendre que MinIO soit prêt
    minio_client = wait_for_minio()
    
    buckets = ["staging", "public", "internal", "confidential", "restricted"]
    
    # Lister les buckets existants
    existing_buckets = [b.name for b in minio_client.list_buckets()]
    print(f"[MinIO] Buckets existants: {existing_buckets}")
    
    # Créer uniquement les buckets manquants
    for bucket in buckets:
        if bucket in existing_buckets:
            print(f"[INFO] Bucket existe deja: {bucket}")
        else:
            minio_client.make_bucket(bucket)
            print(f"[OK] Bucket cree: {bucket}")

if __name__ == "__main__":
    try:
        init_db()
        init_minio_buckets()
        print("\n" + "="*60)
        print("[OK] Initialisation terminee avec succes!")
        print("="*60)
    except Exception as e:
        print(f"\n[ERREUR CRITIQUE] Echec initialisation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

