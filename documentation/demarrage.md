# Démarrage

Cette page décrit le premier lancement complet, depuis les prérequis jusqu'à
la première réponse sourcée.

## Prérequis

Le développement local nécessite :

- Python 3.10 ou supérieur ;
- un environnement virtuel Python ;
- Ollama ;
- le modèle LLM `mistral:7b` ;
- le modèle d'embeddings `nomic-embed-text`.

Docker est optionnel. Il est documenté dans la page [Docker](docker.md).

## Préparer Ollama

Vérifier qu'Ollama est installé et que son serveur répond :

```bash
ollama list
```

Si le serveur n'est pas lancé :

```bash
ollama serve
```

Installer les modèles si nécessaire :

```bash
ollama pull mistral:7b
ollama pull nomic-embed-text
```

Le modèle d'embeddings et le modèle de génération ont des rôles différents :

- `nomic-embed-text` transforme les textes en vecteurs pour la recherche ;
- `mistral:7b` lit la question et le contexte retrouvé pour produire la
  réponse.

## Installer le projet

Depuis la racine du dépôt :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Le fichier `.env` contient les paramètres utilisés par l'application :

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=mistral:7b
EMBEDDING_MODEL=nomic-embed-text
CHROMA_PATH=rag/vector
ANSIBLE_DIR=ansible
```

Les chemins relatifs sont résolus par rapport à la racine du projet, pas par
rapport au répertoire depuis lequel un sous-module serait importé.

## Indexer les sources

L'index doit être créé avant de poser une question :

```bash
python -m rag.ingest
```

La commande :

1. parcourt `ansible/` ;
2. charge les fichiers `.yml`, `.yaml` et `.ini` ;
3. crée des chunks adaptés à Ansible ;
4. demande à Ollama de calculer les embeddings ;
5. enregistre les documents dans ChromaDB.

Une sortie normale ressemble à ceci :

```text
Files vus: 2 | fichiers indexes: 2 | chunks indexes: 4
```

Le dossier `rag/vector/` est généré localement et ignoré par Git.

Pour indexer un autre répertoire ponctuellement :

```bash
python -m rag.ingest --ansible-dir /chemin/vers/ansible
```

## Poser une question avec le CLI

Une question unique peut être passée en argument :

```bash
python -m rag.query "Quelle tâche installe Nginx ?"
```

Ou démarrer le mode interactif :

```bash
python -m rag.query
```

Utiliser `exit`, `quit` ou `Ctrl-D` pour quitter le mode interactif.

La réponse contient un texte généré et une liste de sources avec :

- le chemin relatif du fichier ;
- le nom de la tâche ou de la section d'inventaire ;
- les lignes couvertes par le chunk.

## Démarrer l'API

Dans un terminal :

```bash
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Dans un second terminal :

```bash
curl http://127.0.0.1:8000/health
```

Réponse attendue :

```json
{"status":"ok"}
```

Poser une question :

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Quelle tâche installe Nginx ?"}'
```

La documentation OpenAPI est disponible sur
[`/docs`](http://127.0.0.1:8000/docs).

## Tester le projet

Lancer les tests unitaires :

```bash
pytest -q
```

Compiler les modules sans les exécuter :

```bash
python -m compileall -q rag api tests
```

## Problèmes fréquents

### `model not found`

Le modèle configuré n'est pas disponible dans Ollama :

```bash
ollama pull mistral:7b
ollama pull nomic-embed-text
```

### `connection refused` vers Ollama

Vérifier que `ollama serve` est actif et que `OLLAMA_BASE_URL` correspond à
l'adresse du serveur.

### La réponse est lente

Le premier appel peut charger `mistral:7b` en mémoire. La génération sur CPU
peut prendre plusieurs minutes.

### Les modifications Ansible ne sont pas visibles

L'API ne relance pas l'ingestion automatiquement. Exécuter à nouveau :

```bash
python -m rag.ingest
```
