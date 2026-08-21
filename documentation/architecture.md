# Architecture

## Principes

L'architecture repose sur quatre principes :

1. séparer les entrées du système de la logique métier ;
2. préserver la structure et les métadonnées des fichiers Ansible ;
3. partager le même service RAG entre le CLI et l'API ;
4. garder les dépendances externes configurables par l'environnement.

## Arborescence

```text
AnsibleBot/
├── ansible/                 # Sources Ansible à indexer
├── api/
│   └── main.py              # Entrée HTTP FastAPI
├── docker/
│   └── Dockerfile           # Image applicative
├── documentation/           # Sources MkDocs
├── rag/
│   ├── chunker.py           # Découpage YAML/INI
│   ├── config.py            # Settings Pydantic
│   ├── indexer.py           # Écriture ChromaDB
│   ├── ingestion.py         # Orchestration de l'ingestion
│   ├── ingest.py            # CLI ingestion
│   ├── loader.py            # Lecture des sources
│   ├── query.py             # CLI questions
│   ├── retriever.py         # Recherche vectorielle
│   ├── schemas.py           # Contrats de données
│   ├── service.py           # Service RAG
│   └── vector_store.py      # Factories Ollama/Chroma
├── tests/                   # Tests unitaires
├── .env                    # Configuration locale non versionnée
├── docker-compose.yml       # Démarrage conteneurisé
├── mkdocs.yml              # Configuration de cette documentation
└── requirements.txt        # Dépendances applicatives
```

## Les couches

### Sources

Le dossier `ansible/` est la source de vérité. AnsibleBot ne modifie pas ces
fichiers : il les lit et les transforme en documents recherchables.

### Ingestion

La couche d'ingestion transforme les fichiers en chunks structurés, calcule
leurs embeddings et les stocke dans ChromaDB. Elle est déclenchée par une
commande séparée et n'est pas exécutée au démarrage de l'API.

### Application RAG

`RAGService` coordonne une question :

1. validation de la question ;
2. retrieval des documents proches ;
3. formatage du contexte et attribution des identifiants de sources ;
4. exécution de la chaîne LCEL ;
5. construction de `Answer`.

### Entrées

Le CLI et l'API sont des adaptateurs :

- `rag/query.py` transforme une entrée terminal en appel à `RAGService.ask()` ;
- `api/main.py` transforme une requête HTTP en appel au même service.

Ils ne connaissent pas les détails du chunking ou de ChromaDB.

## Flux d'ingestion

```text
python -m rag.ingest
        |
        v
IngestionService.run()
        |
        +--> AnsibleLoader.load()
        |       -> list[SourceFile]
        |
        +--> AnsibleChunker.chunk()
        |       -> list[DocumentChunk]
        |
        +--> ChromaIndexer.replace_source()
                -> embeddings Ollama
                -> ChromaDB
```

## Flux d'une question

```text
question
   |
   v
DocumentRetriever.retrieve()
   |
   v
Documents ChromaDB
   |
   v
format_documents()
   |
   v
ChatPromptTemplate | ChatOllama | StrOutputParser
   |
   v
Answer(answer, sources)
```

## Initialisation de l'API

FastAPI utilise son `lifespan` pour construire une instance de
`RAGService`. Cela évite de recréer le client Chroma, le retriever et le
client Ollama à chaque requête.

L'ingestion reste volontairement hors du lifespan : elle peut être lente,
elle modifie l'index et elle constitue une opération explicite.

## Configuration

`rag/config.py` utilise `pydantic-settings`. Les valeurs sont lues depuis le
`.env` situé à la racine du projet puis validées.

| Variable | Rôle |
| --- | --- |
| `OLLAMA_BASE_URL` | Adresse du serveur Ollama |
| `LLM_MODEL` | Modèle de génération |
| `EMBEDDING_MODEL` | Modèle d'embeddings |
| `CHROMA_PATH` | Répertoire de persistance Chroma |
| `ANSIBLE_DIR` | Répertoire des sources Ansible |
| `CHROMA_COLLECTION` | Nom optionnel de la collection |
| `RETRIEVAL_K` | Nombre de documents récupérés, 4 par défaut |
| `TEMPERATURE` | Température du modèle, 0 par défaut |

Les chemins relatifs sont convertis en chemins absolus depuis `PROJECT_ROOT`.

## Choix et limites actuels

- ChromaDB est local et persistant, ce qui correspond à l'objectif local mais
  limite le partage entre plusieurs instances.
- Le retrieval est actuellement basé sur la similarité vectorielle, sans
  reranker ni recherche hybride.
- L'API n'a pas encore d'authentification.
- Le `health` vérifie la disponibilité du processus HTTP, pas la disponibilité
  réelle d'Ollama.
- Le Compose actuel cible Linux/WSL2 avec le réseau de l'hôte.
