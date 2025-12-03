# Confidential Data Discovery Tagging System (CDDTS)

Système intelligent de gouvernance cloud privé qui découvre, classifie et applique des politiques sur vos fichiers automatiquement.

## 🚀 Lancement rapide

```bash
python run.py
```

C'est tout ! Le script va :
- ✓ Vérifier Docker
- ✓ Démarrer MinIO + PostgreSQL
- ✓ Initialiser la base de données
- ✓ Lancer le Frontend sur http://localhost:3000
- ✓ Lancer l'API Backend sur http://localhost:8000
- ✓ Ouvrir l'interface web dans votre navigateur

## 📋 Prérequis

- Docker Desktop (en cours d'exécution)
- Python 3.8+
- Ollama (optionnel, pour LLM local) OU clé OpenRouter

## 🔧 Installation

1. **Cloner le projet**
   ```bash
   git clone https://github.com/3iO-OiE/CDDTS.git
   cd CDDTS
   ```

2. **Installer les dépendances Python**
   ```bash
   cd Backend
   pip install -r requirements.txt
   cd ..
   ```

3. **Configurer le classifier (choisir une option)**

   ### Option A : Ollama Local (Gratuit, Recommandé)
   ```bash
   # Installer Ollama : https://ollama.ai
   ollama pull mistral:7b
   
   # Démarrer Ollama
   ollama serve
   ```
   
   ### Option B : OpenRouter Cloud (Payant)
   ```bash
   # Créer .env
   echo USE_OPENROUTER=true >> .env
   echo OPENROUTER_API_KEY=sk-or-v1-votre-cle >> .env
   ```

4. **Lancer l'application**
   ```bash
   python run.py
   ```

## 🌐 Accès aux services

- **Frontend Web (Dashboard)** : http://localhost:3000
- **API Backend** : http://localhost:8000
- **API Documentation (Swagger)** : http://localhost:8000/docs
- **Console MinIO** : http://localhost:9001 (minioadmin / minioadmin123)
- **PostgreSQL** : localhost:5432 (admin / postgres123)

## ✨ Fonctionnalités du Dashboard

L'interface web propose :
- 📊 **Dashboard** : Statistiques en temps réel et graphiques
- 📤 **Upload & Classify** : Upload de fichiers avec classification automatique
- 📁 **My Files** : Liste de tous les fichiers classifiés
- 🤖 **Test LLM** : Tester la classification sur du texte brut
- 📋 **Audit Log** : Historique complet des opérations

## ⚙️ Configuration

Le système détecte automatiquement si Ollama est disponible localement, sinon il utilise OpenRouter.

### Forcer OpenRouter

Créer un fichier `.env` :
```env
USE_OPENROUTER=true
OPENROUTER_API_KEY=sk-or-v1-votre-cle-ici
```

### Forcer Ollama Local

Le mode local est activé par défaut. Assurez-vous juste qu'Ollama tourne :
```bash
ollama serve
```

## 🛑 Arrêt

Appuyez sur `CTRL+C` dans le terminal où tourne `run.py`.

Les services Docker seront automatiquement arrêtés.