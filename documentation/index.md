# Bienvenue dans AnsibleBot

AnsibleBot est un chatbot **RAG local** dédié aux fichiers d'Infrastructure as
Code Ansible. Il permet de poser une question en langage naturel et d'obtenir
une réponse générée par Ollama, accompagnée des extraits Ansible utilisés.

Le projet est volontairement local :

- les fichiers Ansible restent dans le projet ;
- les embeddings sont produits par Ollama ;
- la recherche vectorielle est stockée dans ChromaDB ;
- le modèle de génération est également exécuté par Ollama ;
- aucune API LLM distante n'est nécessaire.

## Objectifs

AnsibleBot cherche à répondre à trois besoins :

1. retrouver rapidement une tâche ou une configuration dans un ensemble de
   playbooks ;
2. expliquer le rôle d'une tâche avec un modèle de langage local ;
3. conserver la traçabilité grâce au chemin du fichier, au nom de la tâche et
   aux lignes sources.

## Parcours conseillé

Pour découvrir le projet progressivement :

1. suivre le [démarrage local](demarrage.md) ;
2. lire la [vue d'ensemble de l'architecture](architecture.md) ;
3. comprendre le [pipeline d'ingestion](ingestion.md) ;
4. suivre une question dans le [moteur RAG](rag.md) ;
5. tester l'[API REST](api.md) ;
6. découvrir le [démarrage Docker](docker.md) ;
7. consulter le [guide de développement](developpement.md) et le
   [glossaire](glossaire.md).

## Vue rapide du flux

```text
Fichiers Ansible
       |
       v
AnsibleLoader -> AnsibleChunker -> ChromaIndexer -> ChromaDB
                                                        |
Question -> DocumentRetriever --------------------------+
    |
    v
RAGService -> prompt LCEL -> ChatOllama -> Answer + sources
```

Deux points d'entrée utilisent le même `RAGService` :

- `python -m rag.query` pour le terminal ;
- `POST /query` pour l'API FastAPI.

Cette séparation évite de dupliquer la logique RAG dans l'API et dans le CLI.
