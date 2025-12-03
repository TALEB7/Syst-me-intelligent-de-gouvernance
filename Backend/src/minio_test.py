from cloud.minio_client import list_files

if __name__ == "__main__":
    try:
        files = list_files("staging")
        print("Connexion MinIO OK")
        print("Fichiers trouvés dans 'staging' :")
        for f in files:
            print(" -", f)
    except Exception as e:
        print(" Erreur MinIO :", e)
