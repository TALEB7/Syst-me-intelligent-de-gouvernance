# Architecture CDDTS - Vue Complète

## 🏗️ Architecture du Système

```
┌─────────────────────────────────────────────────────────────┐
│                     UTILISATEUR                              │
│                   (Navigateur Web)                           │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ HTTP (Port 3000)
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   FRONTEND WEB                               │
│   - Dashboard (stats, graphiques)                           │
│   - Upload & Classification                                 │
│   - Gestion des fichiers                                    │
│   - Test LLM                                                │
│   - Audit Log                                               │
│   Technologies: HTML, CSS, Bootstrap, Chart.js              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ REST API (Port 8000)
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   BACKEND API                                │
│   - FastAPI + Uvicorn                                       │
│   - Endpoints REST                                          │
│   - Gestion des fichiers                                    │
│   - Classification IA                                       │
│   - Application des politiques                              │
│   Technologies: Python, FastAPI, SQLAlchemy                 │
└──────┬──────────────────┬──────────────────┬────────────────┘
       │                  │                  │
       │                  │                  │
       ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
│   MinIO      │  │ PostgreSQL   │  │ LLM Classifier   │
│  (Stockage)  │  │  (Base de    │  │ - Ollama Local   │
│              │  │   données)   │  │ - OpenRouter API │
│ Port 9000    │  │ Port 5432    │  │                  │
│ Port 9001    │  │              │  │                  │
│ (Console)    │  │              │  │                  │
└──────────────┘  └──────────────┘  └──────────────────┘
```

## 📊 Flux de Données

### 1. Upload & Classification

```
Utilisateur → Upload fichier (Frontend)
    ↓
Frontend → POST /upload (Backend)
    ↓
Backend → Stocke dans MinIO (staging bucket)
    ↓
Backend → Enregistre metadata en PostgreSQL
    ↓
Frontend → POST /files/{id}/analyze (Backend)
    ↓
Backend → Télécharge fichier depuis MinIO
    ↓
Backend → Extrait le texte
    ↓
Backend → Classification via LLM (Ollama ou OpenRouter)
    ↓
Backend → Application des politiques
    ↓
Backend → Sauvegarde classification en PostgreSQL
    ↓
Frontend → POST /files/{id}/move-to-vault (Backend)
    ↓
Backend → Déplace fichier vers vault approprié
    ↓
Frontend ← Affiche résultat complet
```

### 2. Visualisation Dashboard

```
Frontend → GET /api/stats (Backend)
    ↓
Backend → Requête PostgreSQL pour statistiques
    ↓
Backend ← Agrégation des données
    ↓
Frontend ← JSON avec stats
    ↓
Frontend → Génère graphiques avec Chart.js
```

## 🔧 Services et Ports

| Service | Port(s) | URL | Credentials |
|---------|---------|-----|-------------|
| Frontend | 3000 | http://localhost:3000 | - |
| Backend API | 8000 | http://localhost:8000 | - |
| API Docs | 8000 | http://localhost:8000/docs | - |
| MinIO API | 9000 | http://localhost:9000 | minioadmin / minioadmin123 |
| MinIO Console | 9001 | http://localhost:9001 | minioadmin / minioadmin123 |
| PostgreSQL | 5432 | localhost:5432 | admin / postgres123 |
| Ollama (optionnel) | 11434 | http://localhost:11434 | - |

## 🗂️ Structure des Buckets MinIO

```
MinIO
├── staging/           (Fichiers en attente de classification)
├── public/            (Fichiers publics)
├── internal/          (Fichiers internes)
├── confidential/      (Fichiers confidentiels)
└── restricted/        (Fichiers restreints - haute sécurité)
```

## 💾 Structure de la Base de Données

### Table: files
- id (UUID)
- file_key (nom du fichier)
- bucket (emplacement)
- size (taille en bytes)
- created_at (timestamp)

### Table: classifications
- id (UUID)
- file_id (FK → files)
- sensitivity (public/internal/confidential/restricted)
- risk_score (0-100)
- llm_response (JSON - réponse complète du LLM)
- policy_result (JSON - actions appliquées)
- created_at (timestamp)

### Table: audit_log
- id (UUID)
- event_type (type d'événement)
- file_id (FK → files, nullable)
- details (JSON)
- timestamp

## 🤖 Modes de Classification

### Mode Local (Ollama)
```
USE_OPENROUTER=false (ou non défini)
    ↓
Backend utilise http://localhost:11434
    ↓
Nécessite: ollama serve + mistral:7b
    ↓
Avantages: Gratuit, Privé, Pas de limite
```

### Mode Cloud (OpenRouter)
```
USE_OPENROUTER=true
OPENROUTER_API_KEY=sk-or-v1-...
    ↓
Backend utilise https://openrouter.ai/api/v1
    ↓
Nécessite: Clé API + connexion internet
    ↓
Avantages: Pas d'installation, Modèles variés
```

## 🔐 Sécurité et Politiques

### Règles de Classification Automatique

| Sensitivity | Risk Score | Actions |
|-------------|------------|---------|
| Public | 0-30 | Bucket: public, Rétention: 180 jours |
| Internal | 31-60 | Bucket: internal, Rétention: 365 jours |
| Confidential | 61-85 | Bucket: confidential, Rétention: 1825 jours, Alerte |
| Restricted | 86-100 | Bucket: restricted, Rétention: 3650 jours, Encryption, Alerte Admin |

### Déplacement Automatique

Après classification, les fichiers sont automatiquement déplacés :
```
staging/ → [classification] → vault approprié (public/internal/confidential/restricted)
```

## 📝 Logging et Audit

Tous les événements sont tracés :
- Upload de fichier
- Classification
- Déplacement entre buckets
- Accès aux fichiers
- Téléchargements
- Modifications de politiques

## 🚀 Workflow Complet d'Utilisation

1. **Démarrer l'application**
   ```bash
   python run.py
   ```

2. **Accéder au Dashboard**
   - Navigateur s'ouvre sur http://localhost:3000

3. **Uploader un fichier**
   - Onglet "Upload & Classify"
   - Choisir fichier
   - Clic "Upload & Classify"

4. **Classification Automatique**
   - LLM analyse le contenu
   - Détection : PII, données financières, médicales, etc.
   - Attribution d'un score de risque
   - Application des politiques

5. **Déplacement Automatique**
   - Fichier déplacé du staging vers le vault approprié

6. **Visualisation**
   - Dashboard mis à jour
   - Statistiques actualisées
   - Fichier visible dans "My Files"

7. **Audit**
   - Toutes les actions tracées
   - Visible dans "Audit Log"

## 🛠️ Maintenance

### Vérifier les logs

**Backend :**
```bash
# Logs visibles dans le terminal où run.py s'exécute
```

**Docker Services :**
```bash
docker-compose logs -f
docker-compose logs minio
docker-compose logs postgres
```

### Nettoyer les données

**Attention : Supprime tout !**
```bash
docker-compose down -v
```

### Redémarrer un service

```bash
docker-compose restart minio
docker-compose restart postgres
```

## 📈 Performance

- **Frontend** : Rafraîchissement automatique toutes les 5 secondes
- **Classification** : ~2-10 secondes (selon LLM)
  - Ollama local : 5-10s (CPU)
  - OpenRouter : 2-5s (cloud)
- **Upload** : Dépend de la taille du fichier
- **PostgreSQL** : Index sur file_id pour performances

## 🔄 Évolutions Futures

- [ ] Authentification utilisateurs
- [ ] Gestion des permissions par rôle
- [ ] Support multi-tenant
- [ ] Notifications email/Slack
- [ ] Export des rapports PDF
- [ ] Intégration avec Active Directory
- [ ] API Webhooks
- [ ] Worker File Watcher automatique
