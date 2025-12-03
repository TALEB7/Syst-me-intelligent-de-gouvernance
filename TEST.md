# Guide de Test CDDTS

## Test rapide après installation

### 1. Lancer l'application

```bash
python run.py
```

Vous devriez voir :
```
============================================================
  CDDTS - Lancement de l'application
============================================================

[1/5] Vérification de Docker...
✓ Docker est actif

[2/5] Vérification de la configuration...
✓ Configuration trouvée
   Mode: Ollama (Local)

[3/5] Démarrage des services Docker...
✓ Services Docker démarrés

[4/5] Initialisation de la base de données...
✓ Base de données initialisée

[5/5] Démarrage de l'API Backend...
============================================================
  APPLICATION DÉMARRÉE!
============================================================
```

### 2. Accéder au Dashboard

Le navigateur devrait s'ouvrir automatiquement sur http://localhost:3000

Vous devriez voir :
- Un dashboard avec des statistiques
- Un graphique de distribution de sensibilité
- Plusieurs onglets (Dashboard, Upload, My Files, Test LLM, Audit)
- Badge vert "🟢 Online" en haut à droite

### 3. Tester via le Dashboard Web

#### Test 1 : Classification de texte (Test LLM)

1. Cliquer sur l'onglet "Test LLM"
2. Entrer ce texte dans la zone de texte :
   ```
   My SSN is 123-45-6789 and my email is john@example.com
   ```
3. Cliquer sur "Classify"

**Résultat attendu :**
- Badge rouge "RESTRICTED"
- Risk Score: 95/100
- Catégories détectées : PII

#### Test 2 : Upload de fichier

1. Cliquer sur l'onglet "Upload & Classify"
2. Créer un fichier `test.txt` avec du contenu sensible :
   ```
   Patient Name: John Doe
   SSN: 123-45-6789
   Diagnosis: Diabetes Type 2
   Prescription: Metformin 500mg
   ```
3. Uploader le fichier
4. Attendre la classification automatique

**Résultat attendu :**
- Message de succès
- Classification affichée (RESTRICTED ou CONFIDENTIAL)
- Fichier déplacé automatiquement dans le vault approprié
- Upload apparaît dans l'historique

#### Test 3 : Voir les fichiers

1. Cliquer sur l'onglet "My Files"
2. Voir la liste des fichiers uploadés
3. Cliquer sur "View" pour un fichier

**Résultat attendu :**
- Modal avec détails complets du fichier
- Classification, risk score, catégories
- Informations de stockage

#### Test 4 : Vérifier le Dashboard

1. Retourner à l'onglet "Dashboard"
2. Vérifier que les statistiques ont été mises à jour

**Résultat attendu :**
- Total Files incrémenté
- Graphique mis à jour
- Recent Classifications affichées

### 4. Tester l'API directement (optionnel)

Si vous voulez tester l'API directement : http://localhost:8000/docs

#### Test 1 : Classification de texte

1. Aller sur l'endpoint `/classify`
2. Cliquer sur "Try it out"
3. Entrer ce texte :
   ```json
   {
     "text": "My SSN is 123-45-6789 and my email is john@example.com"
   }
   ```
4. Cliquer "Execute"

**Résultat attendu :**
```json
{
  "sensitivity_level": "restricted",
  "categories": ["PII"],
  "risk_score": 95,
  "reason": "Contains SSN and email"
}
```

#### Test 2 : Upload de fichier

1. Créer un fichier texte `test.txt` avec du contenu
2. Aller sur `/upload`
3. Choisir le fichier
4. Cliquer "Execute"

**Résultat attendu :**
```json
{
  "message": "file uploaded",
  "file_id": "uuid-...",
  "file_key": "test.txt",
  "bucket": "staging",
  "size": 123
}
```

#### Test 3 : Analyser le fichier

1. Copier le `file_id` du test précédent
2. Aller sur `/files/{file_id}/analyze`
3. Coller le `file_id`
4. Cliquer "Execute"

**Résultat attendu :**
Classification complète du fichier avec policies appliquées

### 3. Vérifier MinIO

1. Ouvrir http://localhost:9001
2. Se connecter :
   - Username: `minioadmin`
   - Password: `minioadmin123`
3. Vérifier que le bucket `staging` existe
4. Vérifier que le fichier uploadé est présent

### 4. Arrêter l'application

Dans le terminal où tourne `run.py`, appuyer sur `CTRL+C`

Vous devriez voir :
```
============================================================
  Arrêt de l'application...
============================================================

Arrêt des services Docker...
✓ Services arrêtés

Au revoir!
```

## Troubleshooting

### "Docker n'est pas en cours d'exécution"
- Démarrer Docker Desktop
- Attendre qu'il soit complètement démarré
- Relancer `python run.py`

### "Cannot connect to Ollama"
**Si vous utilisez Ollama local :**
```bash
ollama serve
```

**Si vous voulez utiliser OpenRouter :**
Créer `.env` avec :
```
USE_OPENROUTER=true
OPENROUTER_API_KEY=sk-or-v1-votre-cle
```

### "Port already in use"
Arrêter les services qui utilisent les ports 8000, 9000, 9001, ou 5432

### Erreur de connexion PostgreSQL
```bash
# Attendre 10 secondes et réessayer
python init_db.py
```

## Commandes utiles

### Voir les logs Docker
```bash
docker-compose logs -f
```

### Redémarrer les services Docker
```bash
docker-compose restart
```

### Nettoyer complètement
```bash
docker-compose down -v
```
⚠️ **ATTENTION** : Supprime toutes les données !

### Tester le classifier seul
```bash
cd Backend/src/llm
python classifier.py
```
