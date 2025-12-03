import psycopg

try:
    conn = psycopg.connect(
        "postgresql://admin:admin123@127.0.0.1:5432/governance_db"
    )
    print("Connexion OK")
    conn.close()
except Exception as e:
    print(" ERREUR :", repr(e))
