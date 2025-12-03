from typing import List, Literal, Optional
from uuid import UUID
from io import BytesIO
import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File as FastAPIFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Charger le fichier .env a la racine du projet
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Imports relatifs car main.py est dans Backend/src/
from .llm.classifier import DocumentClassifier
from .storage.json_storage import ClassificationStorage
from .policies.policy_engine import PolicyEngine

from .database.connection import SessionLocal
from .database.models import File as FileModel, Classification, AuditLog

from minio import Minio
from minio.commonconfig import CopySource

# ---------------------------------------------------------
# Initialisation FastAPI
# ---------------------------------------------------------

app = FastAPI(title="Data Governance API")

# CORS (pour dashboard Sprint 5 / front)
app.add_middleware(
    CORSMiddleware,
    # allow_origins=["http://localhost:3000", "http://localhost:9000", "http://localhost:9001","http://localhost:8000"],
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# LLM / Storage JSON / Policy engine (pour endpoints existants)
# Utiliser OpenRouter si USE_OPENROUTER=true dans .env
use_openrouter = os.getenv("USE_OPENROUTER", "false").lower() == "true"
print(f"[INIT] USE_OPENROUTER={use_openrouter} (depuis .env)")

try:
    classifier = DocumentClassifier(use_local=not use_openrouter)
    print(f"[INIT] DocumentClassifier initialise (mode: {'OpenRouter' if use_openrouter else 'Ollama local'})")
except Exception as e:
    print(f"[ERREUR] Echec initialisation classifier: {e}")
    raise

storage = ClassificationStorage()
policy_engine = PolicyEngine()

# MinIO client (Docker compose : port 9000, user/pass minioadmin)
minio_client = Minio(
    "127.0.0.1:9000",
    access_key="minioadmin",
    secret_key="minioadmin123",
    secure=False,  # HTTP et non HTTPS en local
)

STAGING_BUCKET = "staging"


# ---------------------------------------------------------
# Dépendance DB
# ---------------------------------------------------------

def get_db():
    """
    Fournit une session SQLAlchemy à chaque requête,
    et la ferme automatiquement à la fin.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------
# Schemas I/O pour /classify (texte simple)
# ---------------------------------------------------------

class ClassifyRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Texte à classifier")


class ClassifyResponse(BaseModel):
    sensitivity_level: Literal["public", "internal", "confidential", "restricted"]
    categories: List[str]
    risk_score: int = Field(..., ge=0, le=100)
    reason: Optional[str] = None


# ---------------------------------------------------------
# Health check
# ---------------------------------------------------------

@app.get("/health")
def health():
    """Health check basique."""
    return {"status": "ok"}


# ---------------------------------------------------------
# Endpoint : classifier du texte brut (démo / test)
# ---------------------------------------------------------

@app.post("/classify", response_model=ClassifyResponse)
def classify_text(payload: ClassifyRequest):
    """
    Classifie un texte brut (sans fichier). Sert de test du LLM.
    """
    raw = classifier.classify(payload.text)

    if raw is None:
        raise HTTPException(status_code=502, detail="Classifier unavailable or invalid response")

    try:
        return ClassifyResponse(
            sensitivity_level=str(raw["sensitivity_level"]).lower(),
            categories=[str(c) for c in raw.get("categories", [])],
            risk_score=int(raw["risk_score"]),
            reason=raw.get("reason"),
        )
    except Exception:
        raise HTTPException(status_code=500, detail="Malformed classifier output")


# =========================================================
# 🚩 PARTIE SPRINT 4 : FICHIERS + DB + MINIO + CLASSIFICATION
# =========================================================

@app.post("/upload")
async def upload_file(
    file: UploadFile = FastAPIFile(...),
    db=Depends(get_db)
):
    """
    1) Reçoit un fichier via HTTP.
    2) Le stocke dans MinIO (bucket 'staging').
    3) Crée un enregistrement dans la table 'files' (PostgreSQL).
    """

    # Lecture du contenu en mémoire
    content = await file.read()
    size = len(content)

    if size == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    # S'assure que le bucket existe
    if not minio_client.bucket_exists(STAGING_BUCKET):
        minio_client.make_bucket(STAGING_BUCKET)

    # Génère un nom d'objet unique pour MinIO
    base_filename = file.filename or "unnamed_file"
    object_name = base_filename
    
    # Vérifie si le file_key existe déjà en base
    existing_file = db.query(FileModel).filter(FileModel.file_key == object_name).first()
    
    if existing_file:
        # Ajoute un timestamp pour rendre le nom unique
        timestamp = int(time.time() * 1000)  # millisecondes
        name_parts = base_filename.rsplit('.', 1)
        if len(name_parts) == 2:
            object_name = f"{name_parts[0]}_{timestamp}.{name_parts[1]}"
        else:
            object_name = f"{base_filename}_{timestamp}"
        
        print(f"[UPLOAD] Fichier duplique detecte. Renomme: {base_filename} -> {object_name}")

    # Envoi vers MinIO
    data_stream = BytesIO(content)
    minio_client.put_object(
        bucket_name=STAGING_BUCKET,
        object_name=object_name,
        data=data_stream,
        length=size,
        content_type=file.content_type or "application/octet-stream",
    )

    # Création du record en DB
    db_file = FileModel(
        file_key=object_name,
        bucket=STAGING_BUCKET,
        size=size,
    )

    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return {
        "message": "file uploaded",
        "file_id": str(db_file.id),
        "file_key": db_file.file_key,
        "bucket": db_file.bucket,
        "size": db_file.size,
    }


@app.get("/files")
def list_files(db=Depends(get_db)):
    """
    Liste les fichiers connus en base (table 'files').
    Limité aux 50 plus récents.
    """
    files = (
        db.query(FileModel)
        .order_by(FileModel.created_at.desc())
        .limit(50)
        .all()
    )

    return [
        {
            "id": str(f.id),
            "file_key": f.file_key,
            "bucket": f.bucket,
            "size": f.size,
            "created_at": f.created_at,
        }
        for f in files
    ]


@app.get("/files/{file_id}")
def get_file_details(file_id: str, db=Depends(get_db)):
    """
    Détail d'un fichier :
    - métadonnées du fichier (table 'files')
    - classifications associées (table 'classifications')
    """
    try:
        file_uuid = UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file_id")

    db_file = (
        db.query(FileModel)
        .filter(FileModel.id == file_uuid)
        .first()
    )

    if db_file is None:
        raise HTTPException(status_code=404, detail="File not found")

    classifications = (
        db.query(Classification)
        .filter(Classification.file_id == db_file.id)
        .order_by(Classification.created_at.desc())
        .all()
    )

    return {
        "file": {
            "id": str(db_file.id),
            "file_key": db_file.file_key,
            "bucket": db_file.bucket,
            "size": db_file.size,
            "created_at": db_file.created_at,
        },
        "classifications": [
            {
                "id": str(c.id),
                "sensitivity": c.sensitivity,
                "risk_score": c.risk_score,
                "llm_response": c.llm_response,
                "policy_result": c.policy_result,
                "created_at": c.created_at,
            }
            for c in classifications
        ],
    }


@app.post("/files/{file_id}/analyze")
def analyze_file(file_id: str, db=Depends(get_db)):
    """
    Analyse un fichier déjà uploadé :
    1) Récupère le fichier depuis MinIO.
    2) Classifie son contenu avec le LLM.
    3) Applique les policies.
    4) Stocke le résultat dans 'classifications' + 'audit_log'.
    """

    # 1) Récupération du fichier en DB
    try:
        file_uuid = UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file_id")

    db_file = (
        db.query(FileModel)
        .filter(FileModel.id == file_uuid)
        .first()
    )

    if db_file is None:
        raise HTTPException(status_code=404, detail="File not found")

    # 2) Lecture depuis MinIO et sauvegarde temporaire
    import tempfile
    try:
        response = minio_client.get_object(db_file.bucket, db_file.file_key)
        content = response.read()
        response.close()
        response.release_conn()
        
        # Sauvegarde temporaire pour extraction de texte
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(db_file.file_key)[1])
        temp_file.write(content)
        temp_file.close()
        temp_path = temp_file.name
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading file from MinIO: {repr(e)}")

    # 3) Extraction du texte avec la fonction utilitaire
    from .utils.text_extraction import extract_text
    
    try:
        text = extract_text(temp_path)
        # Nettoie le fichier temporaire
        os.unlink(temp_path)
        
        if not text or not text.strip():
            raise HTTPException(status_code=400, detail="No text could be extracted from file")
            
    except ValueError as ve:
        os.unlink(temp_path)
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        raise HTTPException(status_code=500, detail=f"Error extracting text: {repr(e)}")

    # 4) Classification via LLM
    raw = classifier.classify(text)
    if raw is None:
        raise HTTPException(status_code=502, detail="Classifier unavailable or invalid response")

    # 5) Application des policies (simplifié)
    try:
        policy_result = policy_engine.apply_policies(raw)
        
    except Exception as e:
        # si ton PolicyEngine a une autre interface, adapte ici
        raise HTTPException(status_code=500, detail=f"Policy engine error: {repr(e)}")

    # 6) Sauvegarde en DB : Classification
    db_classification = Classification(
        file_id=db_file.id,
        sensitivity=str(raw.get("sensitivity_level", "")).lower(),
        risk_score=int(raw.get("risk_score", 0)),
        llm_response=raw,
        policy_result=policy_result,
    )
    db.add(db_classification)

    # 7) Sauvegarde en DB : AuditLog
    db_audit = AuditLog(
        event_type="CLASSIFICATION",
        file_id=db_file.id,
        details={
            "sensitivity": db_classification.sensitivity,
            "risk_score": db_classification.risk_score,
            "policy_result": policy_result,
        },
    )
    db.add(db_audit)

    db.commit()
    db.refresh(db_classification)

    return {
        "file_id": str(db_file.id),
        "file_key": db_file.file_key,
        "classification": {
            "id": str(db_classification.id),
            "sensitivity": db_classification.sensitivity,
            "risk_score": db_classification.risk_score,
            "llm_response": db_classification.llm_response,
            "policy_result": db_classification.policy_result,
            "created_at": db_classification.created_at,
        },
    }


# =========================================================
# ENDPOINTS JSON STORAGE EXISTANTS (API RESULTS / STATS)
# =========================================================
@app.get("/api/results")
def get_results(sensitivity: Optional[str] = None, db=Depends(get_db)):
    """
    Get all classifications from DATABASE, optionally filtered by sensitivity level.
    """
    query = db.query(Classification)
    
    if sensitivity:
        valid_levels = {"public", "internal", "confidential", "restricted"}
        if sensitivity.lower() not in valid_levels:
            raise HTTPException(status_code=400, detail=f"Invalid sensitivity level: {sensitivity}")
        
        query = query.filter(Classification.sensitivity == sensitivity.lower())
    
    classifications = query.order_by(Classification.created_at.desc()).all()
    
    return [
        {
            "file_id": str(c.file_id),
            "sensitivity": c.sensitivity,
            "risk_score": c.risk_score,
            "llm_response": c.llm_response,
            "policy_result": c.policy_result,
            "created_at": c.created_at,
        }
        for c in classifications
    ]

@app.get("/api/stats")
def get_stats(db=Depends(get_db)):
    """
    Get summary statistics about all classifications from DATABASE.
    """
    classifications = db.query(Classification).all()

    if not classifications:
        return {
            "total_files": 0,
            "by_sensitivity": {
                "public": 0,
                "internal": 0,
                "confidential": 0,
                "restricted": 0
            },
            "avg_risk_score": 0.0,
            "files_by_action": {}
        }

    by_sensitivity = {
        "public": 0,
        "internal": 0,
        "confidential": 0,
        "restricted": 0
    }

    actions_count = {}
    risk_scores = []

    for c in classifications:
        sens = c.sensitivity
        if sens in by_sensitivity:
            by_sensitivity[sens] += 1

        policy_result = c.policy_result or {}
        for action in policy_result.get("actions", []):
            actions_count[action] = actions_count.get(action, 0) + 1

        risk_scores.append(c.risk_score)

    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0.0

    return {
        "total_files": len(classifications),
        "by_sensitivity": by_sensitivity,
        "avg_risk_score": round(avg_risk, 2),
        "files_by_action": actions_count,
    }

@app.post("/files/{file_id}/move-to-vault")
def move_to_vault(file_id: str, db=Depends(get_db)):
    """
    Déplace le fichier du staging vers le bucket approprié
    selon sa classification. Supprime l'original du staging.
    """
    try:
        file_uuid = UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file_id")

    db_file = db.query(FileModel).filter(FileModel.id == file_uuid).first()
    if db_file is None:
        raise HTTPException(status_code=404, detail="File not found")

    # Récupère la DERNIÈRE classification
    classification = (
        db.query(Classification)
        .filter(Classification.file_id == db_file.id)
        .order_by(Classification.created_at.desc())
        .first()
    )

    if classification is None:
        raise HTTPException(status_code=400, detail="File not classified yet")

    # Détermine le bucket cible
    sensitivity = classification.sensitivity
    bucket_mapping = {
        "public": "public",
        "internal": "internal",
        "confidential": "confidential",
        "restricted": "restricted"
    }
    target_bucket = bucket_mapping.get(sensitivity, "staging")

    # ✅ Si déjà au bon endroit, retourne directement
    if db_file.bucket == target_bucket:
        return {
            "message": "File already in correct vault",
            "file_id": str(db_file.id),
            "bucket": target_bucket,
            "file_key": db_file.file_key
        }

    try:
        # Crée le bucket s'il n'existe pas
        if not minio_client.bucket_exists(target_bucket):
            minio_client.make_bucket(target_bucket)

        # Copie le fichier
        copy_source = CopySource(db_file.bucket, db_file.file_key)
        minio_client.copy_object(
            target_bucket,
            db_file.file_key,
            copy_source
        )

        # ✅ Supprime l'original
        minio_client.remove_object(db_file.bucket, db_file.file_key)

        # ✅ BUGFIX: Sauvegarde l'ancien bucket AVANT de mettre à jour
        old_bucket = db_file.bucket
        
        # Met à jour la DB
        db_file.bucket = target_bucket
        db.commit()

        return {
            "message": "File moved to vault successfully",
            "file_id": str(db_file.id),
            "old_bucket": old_bucket,
            "new_bucket": target_bucket,
            "file_key": db_file.file_key
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error moving file: {repr(e)}")
    

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)