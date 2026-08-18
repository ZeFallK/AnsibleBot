# AnsibleBot

Chatbot RAG local pour interroger des playbooks, roles et inventaires Ansible.

## Architecture

```text
ansible/ -> loader -> chunker -> indexer -> ChromaDB
                                      ^
CLI / API -> RAGService -> retriever --+
                         |
                         +-> prompt LCEL -> Ollama -> reponse + sources
```

Le `RAGService` est partage par le CLI et l'API. L'ingestion est une operation
separee et ne se declenche pas au demarrage du serveur.

## Prerequis

- Python 3.10 ou superieur
- Ollama installe et accessible sur `http://localhost:11434`
- Les modeles `mistral:7b` et `nomic-embed-text`

Verifier les modeles disponibles :

```bash
ollama list
```

Si Ollama n'est pas deja demarre :

```bash
ollama serve
```

Installer les modeles si necessaire :

```bash
ollama pull mistral:7b
ollama pull nomic-embed-text
```

## Installation

Depuis la racine du projet :

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Verifier ensuite le fichier `.env` :

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=mistral:7b
EMBEDDING_MODEL=nomic-embed-text
CHROMA_PATH=rag/vector
ANSIBLE_DIR=ansible
```

## Flux de test complet

Executer les etapes suivantes dans cet ordre.

### 1. Indexer les fichiers Ansible

Cette commande lit les fichiers `.yml`, `.yaml` et `.ini`, cree les chunks et
genere les embeddings dans ChromaDB.

```bash
python -m rag.ingest
```

Sortie attendue pour les exemples actuels :

```text
Files vus: 2 | fichiers indexes: 2 | chunks indexes: 4
```

La base locale est creee dans `rag/vector/`. Ce dossier est ignore par Git.
Relancer cette commande apres toute modification des fichiers Ansible.

### 2. Tester le RAG en ligne de commande

Poser une question directement au service RAG :

```bash
python -m rag.query "Quelle tache installe Nginx ?"
```

La reponse doit contenir une section `Sources` avec le chemin du fichier, le
nom de la tache et les lignes utilisees. Le premier appel peut etre plus lent
si le modele LLM doit etre charge par Ollama.

Pour demarrer le mode interactif :

```bash
python -m rag.query
```

Utiliser `exit` ou `Ctrl-D` pour quitter.

### 3. Tester l'API REST

Garder le premier terminal actif et lancer le serveur :

```bash
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Dans un second terminal, apres activation de `.venv`, verifier la sante de
l'API :

```bash
curl http://127.0.0.1:8000/health
```

Reponse attendue :

```json
{"status":"ok"}
```

Envoyer ensuite une question :

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Quelle tache installe Nginx ?"}'
```

La reponse JSON contient `answer` et `sources` :

```json
{
  "answer": "...",
  "sources": [
    {
      "path": "playbooks/setup_nginx.yml",
      "task_name": "Installer le paquet Nginx",
      "line_start": 10,
      "line_end": 15
    }
  ]
}
```

La documentation interactive est disponible sur
`http://127.0.0.1:8000/docs`.

### 4. Executer les tests automatises

```bash
pytest -q
```

Les tests couvrent le chunking YAML, les inventaires, l'orchestration de
l'ingestion et la restitution des sources par le service RAG.

## Documentation technique

La documentation détaillée est générée avec MkDocs depuis le dossier
`documentation/`.

Installer les dépendances de documentation :

```bash
pip install -r requirements-docs.txt
```

Lancer le serveur de documentation en local :

```bash
mkdocs serve
```

Puis ouvrir `http://127.0.0.1:8000` dans un navigateur. Construire le site
statique avec :

```bash
mkdocs build --strict
```

## Demarrage avec Docker

Le Compose demarre l'API AnsibleBot dans un conteneur. Ollama reste installe
sur la machine hote afin d'eviter de telecharger et de gerer les modeles dans
le conteneur applicatif.

Cette premiere configuration cible Linux/WSL2 et utilise le reseau de l'hote
pour permettre au conteneur d'acceder directement a Ollama sur `localhost`.

### 1. Demarrer Ollama

```bash
ollama serve
```

Garder ce terminal ouvert si Ollama n'est pas deja gere par systemd.

Verifier que les modeles sont disponibles :

```bash
ollama list
```

### 2. Construire et demarrer l'API

Depuis la racine du projet :

```bash
docker compose up --build -d
```

Verifier l'etat du conteneur :

```bash
docker compose ps
docker compose logs -f app
```

L'API est disponible sur `http://127.0.0.1:8000` et ChromaDB est conserve
dans le volume Docker `ansiblebot_chroma_data`. Le port `8000` doit etre libre
sur l'hote.

### 3. Indexer les sources dans le conteneur

Lancer l'ingestion une fois le conteneur demarre :

```bash
docker compose exec app python -m rag.ingest
```

Sortie attendue :

```text
Files vus: 2 | fichiers indexes: 2 | chunks indexes: 4
```

Les fichiers du dossier `ansible/` sont montes en lecture seule dans le
conteneur. Relancer l'ingestion apres chaque modification des sources.

### 4. Tester l'API conteneurisee

```bash
curl http://127.0.0.1:8000/health
```

Puis envoyer une question :

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Quelle tache installe Nginx ?"}'
```

Pour arreter l'application sans supprimer les donnees Chroma :

```bash
docker compose down
```

Pour supprimer aussi le volume Chroma et reconstruire l'index :

```bash
docker compose down -v
```

Si Ollama est expose a une autre adresse, definir l'adresse utilisee par le
conteneur avant le demarrage :

```bash
OLLAMA_BASE_URL_DOCKER=http://localhost:11434 docker compose up --build -d
```

## Depannage

- `model not found` : executer `ollama pull mistral:7b` ou `ollama pull nomic-embed-text`.
- `connection refused` vers Ollama : demarrer `ollama serve` et verifier `OLLAMA_BASE_URL`.
- Aucun resultat pertinent : relancer `python -m rag.ingest` apres une modification des sources.
- Reponse API `503` : attendre la fin du demarrage Uvicorn et verifier les logs du serveur.
- Reponse lente : le premier appel charge le modele local et peut prendre plusieurs minutes avec `mistral:7b`.
