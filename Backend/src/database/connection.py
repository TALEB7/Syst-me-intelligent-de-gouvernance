# src/database/connection.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# URL de connexion à PostgreSQL (doit matcher docker-compose)
# user: admin / password: admin123 / host: localhost / port: 5432 / db: governance_db

DATABASE_URL = "postgresql+psycopg2://admin:admin123@127.0.0.1:5432/governance_db"

# Engine = objet qui gère la connexion à la base
engine = create_engine(DATABASE_URL, echo=False)

# SessionLocal = fabriquant de sessions pour parler à la DB
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Base = classe de base pour tous les modèles SQLAlchemy
Base = declarative_base()
