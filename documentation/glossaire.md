# Glossaire

## Ansible

Outil d'automatisation et de configuration. Dans ce projet, les playbooks,
rôles, handlers, variables et inventaires constituent les sources interrogées.

## Chunk

Fragment d'un document indexé. AnsibleBot crée principalement un chunk par
tâche `- name:` afin de ne pas séparer une tâche de ses paramètres.

## ChromaDB

Base de données vectorielle utilisée pour stocker les chunks, leurs vecteurs
et leurs métadonnées. Le stockage est local dans `rag/vector/` ou dans le
volume Docker `/data/chroma`.

## Embedding

Représentation numérique d'un texte. Deux textes sémantiquement proches ont
des vecteurs proches, ce qui permet la recherche par similarité.

## FastAPI

Framework Python utilisé pour exposer le service RAG par HTTP.

## LCEL

LangChain Expression Language. Syntaxe de composition de composants
LangChain, par exemple :

```python
prompt | llm | StrOutputParser()
```

## LLM

Large Language Model, ou grand modèle de langage. AnsibleBot utilise
`mistral:7b` via Ollama pour générer les réponses.

## Métadonnées

Informations attachées à un chunk : chemin, tâche, lignes et type. Elles
permettent de produire les citations sans demander au modèle de deviner leur
emplacement.

## Ollama

Runtime local qui sert les modèles d'embeddings et de génération via une API
HTTP locale.

## Playbook

Fichier YAML décrivant une suite de plays et de tâches Ansible.

## RAG

Retrieval-Augmented Generation. Technique qui consiste à rechercher du
contexte pertinent avant de demander au LLM de générer une réponse.

## Retriever

Composant qui reçoit une question et retourne les documents les plus
pertinents. Ici, `DocumentRetriever` utilise ChromaDB.

## SourceRef

Contrat représentant une citation : chemin, nom de tâche et intervalle de
lignes.

## Vector store

Base de stockage et de recherche de vecteurs. Dans ce projet, il s'agit de
ChromaDB initialisé avec des embeddings Ollama.
