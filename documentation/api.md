# API REST

L'API est définie dans `api/main.py`. Elle expose le `RAGService` existant
sans reproduire sa logique.

## Démarrer le serveur

```bash
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Pour un démarrage accessible depuis un conteneur ou un autre hôte :

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## Cycle de vie

FastAPI utilise un `lifespan` :

```text
startup
  -> get_settings()
  -> RAGService(settings)
  -> app.state.rag_service

requests
  -> app.state.rag_service.ask(question)

shutdown
  -> libération de la référence au service
```

Le service est créé une seule fois par processus API. L'indexation n'est pas
lancée automatiquement au startup.

## `GET /health`

Endpoint de liveness permettant de vérifier que le serveur HTTP répond :

```bash
curl http://127.0.0.1:8000/health
```

Réponse :

```json
{"status":"ok"}
```

Cet endpoint ne vérifie pas encore Ollama ni la présence de documents dans
ChromaDB. Une future route de readiness pourra effectuer ces vérifications.

## `POST /query`

### Requête

```json
{
  "question": "Quelle tâche installe Nginx ?"
}
```

La longueur est limitée à 4000 caractères par `QueryRequest`.

### Exemple cURL

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Quelle tâche installe Nginx ?"}'
```

### Réponse

```json
{
  "answer": "La tâche [Source 1] installe Nginx...",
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

Le champ `answer` est le texte généré par Ollama. Le champ `sources` est
construit à partir des métadonnées des documents retrouvés, indépendamment du
texte généré.

## Codes d'erreur actuels

| Code | Situation |
| --- | --- |
| `400` | question vide ou invalide côté service |
| `422` | corps JSON ou champ `question` invalide |
| `503` | service RAG non initialisé |
| `500` | erreur non convertie provenant d'une dépendance |

Une erreur de connexion à Ollama peut encore remonter comme erreur serveur.
La conversion en `502` ou `503`, avec un message sans détail sensible, fait
partie des améliorations prévues.

## Documentation interactive

FastAPI génère automatiquement OpenAPI :

- Swagger UI : [`/docs`](http://127.0.0.1:8000/docs) ;
- ReDoc : [`/redoc`](http://127.0.0.1:8000/redoc) ;
- schéma JSON : [`/openapi.json`](http://127.0.0.1:8000/openapi.json).

## Tester l'API

Les tests actuels testent principalement le service RAG et le chunking. La
prochaine étape de couverture est d'ajouter des tests HTTP avec `TestClient`
pour :

- `/health` ;
- une question valide ;
- une question vide ;
- un service non prêt ;
- une erreur du retriever ou du modèle.

## Considérations de production

L'API est adaptée à un usage local mais ne doit pas être exposée directement
sur Internet sans :

- authentification ;
- restriction CORS ;
- limitation de débit ;
- logs structurés ;
- timeouts et gestion des erreurs Ollama ;
- éventuellement une file de tâches pour les générations longues.
