# Docker

La conteneurisation actuelle vise à simplifier le démarrage de l'API tout en
laissant Ollama sur la machine hôte.

## Pourquoi Ollama reste hors de l'image ?

Les modèles LLM sont volumineux et leur cycle de vie est différent de celui
de l'application Python. L'image AnsibleBot reste ainsi centrée sur :

- FastAPI ;
- le code RAG ;
- les dépendances Python ;
- l'accès à ChromaDB.

Ollama fournit les modèles depuis l'hôte :

```text
conteneur AnsibleBot -> localhost:11434 via réseau host -> Ollama hôte
```

Le `network_mode: host` du Compose cible Linux/WSL2. Il simplifie l'accès à
une installation Ollama qui écoute déjà sur `localhost`.

## Dockerfile

`docker/Dockerfile` suit les étapes suivantes :

1. partir de `python:3.12-slim` ;
2. désactiver les fichiers `.pyc` et le buffer stdout ;
3. copier `requirements.txt` ;
4. installer les dépendances ;
5. copier `api/` et `rag/` ;
6. créer l'utilisateur non-root `appuser` ;
7. préparer `/data/chroma` ;
8. exposer le port `8000` ;
9. lancer Uvicorn.

Le Dockerfile contient aussi un healthcheck HTTP sur `/health`.

Les fichiers `ansible/` ne sont pas copiés dans l'image. Ils sont montés par
Compose, ce qui permet de modifier les sources sans reconstruire l'image.

## Compose

Le service `app` est défini dans `docker-compose.yml`.

### Variables injectées

| Variable conteneur | Valeur par défaut |
| --- | --- |
| `OLLAMA_BASE_URL` | `http://localhost:11434` |
| `LLM_MODEL` | `mistral:7b` |
| `EMBEDDING_MODEL` | `nomic-embed-text` |
| `CHROMA_PATH` | `/data/chroma` |
| `ANSIBLE_DIR` | `/app/ansible` |

`OLLAMA_BASE_URL_DOCKER` peut remplacer l'adresse par défaut au lancement :

```bash
OLLAMA_BASE_URL_DOCKER=http://127.0.0.1:11434 docker compose up -d
```

### Volumes

Le Compose utilise :

```text
chroma_data -> /data/chroma
./ansible   -> /app/ansible:ro
```

Le volume `chroma_data` survit à `docker compose down`. Il est supprimé avec
`docker compose down -v`.

## Cycle de démarrage

```bash
ollama serve
curl http://127.0.0.1:8000/health
```

La commande d'ingestion est volontairement séparée du démarrage API. Cela
évite de recalculer les embeddings à chaque redémarrage du conteneur.

## Commandes utiles

Construire l'image :

```bash
docker compose build
```

Démarrer en arrière-plan :

```bash
docker compose up -d
```

Suivre les logs :

```bash
docker compose logs -f app
```

Lancer l'ingestion :

```bash
docker compose exec app python -m rag.ingest
```

Arrêter sans supprimer ChromaDB :

```bash
docker compose down
```

Arrêter et supprimer ChromaDB :

```bash
docker compose down -v
```

## Limite de portabilité

Le réseau host est pratique sur Linux/WSL2 mais n'est pas équivalent sur
Docker Desktop macOS ou Windows. Une évolution pourra proposer un profil
bridge avec `host.docker.internal`, ou un service Ollama séparé dans Compose.
