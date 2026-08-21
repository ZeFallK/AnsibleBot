# Moteur RAG

Cette page suit une question depuis son arrivée jusqu'à la réponse finale.

## Rappel : que signifie RAG ?

RAG signifie **Retrieval-Augmented Generation**.

Au lieu de demander au modèle de langage de répondre uniquement avec ses
connaissances internes, l'application :

1. recherche des documents pertinents dans une base vectorielle ;
2. ajoute ces documents au prompt ;
3. demande au modèle de répondre à partir de ce contexte.

Dans AnsibleBot, cela permet de privilégier le contenu réel des playbooks et
de retourner leurs emplacements exacts.

## Les embeddings

Un embedding est un vecteur numérique représentant le sens d'un texte.

Pendant l'ingestion :

```text
chunk Ansible -> OllamaEmbeddings(nomic-embed-text) -> vecteur -> ChromaDB
```

Pendant une question :

```text
question -> OllamaEmbeddings(nomic-embed-text) -> vecteur de requête
```

Chroma compare le vecteur de requête avec les vecteurs des chunks pour
retrouver les textes les plus proches.

## Création du vector store

`rag/vector_store.py` centralise les factories :

- `create_embeddings(settings)` crée `OllamaEmbeddings` ;
- `create_vector_store(settings)` crée `Chroma` avec le répertoire configuré.

Le répertoire est créé si nécessaire. En local, il correspond généralement à
`rag/vector/`. Dans Docker, il correspond à `/data/chroma` dans un volume
persistant.

## Retrieval

`rag/retriever.py` encapsule Chroma dans `DocumentRetriever`.

```python
self._retriever = vectorstore.as_retriever(
    search_type="similarity",
    search_kwargs={"k": settings.retrieval_k},
)
```

`RETRIEVAL_K` vaut 4 par défaut. Pour chaque question, la méthode
`retrieve()` retourne une liste de `Document` LangChain contenant :

- `page_content` : le YAML ou l'INI du chunk ;
- `metadata` : source, tâche, lignes et type.

Le retrieval ne génère pas encore de score affiché, de seuil de rejet ou de
reranking.

## Formatage du contexte

`format_documents()` dans `rag/service.py` transforme les documents en texte
lisible par le modèle :

```text
[Source 1] playbooks/setup_nginx.yml (lignes 10-15)
- name: Installer le paquet Nginx
  apt:
    name: nginx

[Source 2] playbooks/setup_nginx.yml (lignes 16-19)
- name: Démarrer et activer le service Nginx
  service:
    name: nginx
```

Les sources sont numérotées pour permettre au modèle de produire des
références comme `[Source 1]`. La réponse API contient également les sources
structurées sous forme de `SourceRef`.

## La chaîne LCEL

La chaîne est construite dans `RAGService._build_chain()` :

```text
ChatPromptTemplate
        |
        v
ChatOllama
        |
        v
StrOutputParser
```

En notation LCEL :

```python
chain = prompt | llm | StrOutputParser()
```

Cette syntaxe compose des `Runnable` LangChain sans utiliser les anciennes
abstractions `RetrievalQA` ou `LLMChain`.

## Le prompt

Le prompt système demande au modèle :

- de répondre en français ;
- d'utiliser uniquement le contexte fourni ;
- d'indiquer quand le contexte est insuffisant ;
- de citer les sources ;
- de ne pas inventer de fichier, tâche ou paramètre.

Le prompt réduit les hallucinations mais ne constitue pas une preuve
formelle. Le modèle peut encore citer une source de manière imparfaite ; une
validation automatique des citations est une amélioration future.

## `RAGService.ask()`

Le service expose un contrat simple :

```python
answer = service.ask("Quelle tâche installe Nginx ?")
```

Son comportement est :

1. supprimer les espaces autour de la question ;
2. refuser une question vide ;
3. récupérer les documents ;
4. retourner une réponse explicite si aucun document n'est trouvé ;
5. formater le contexte ;
6. appeler la chaîne LCEL ;
7. retourner `Answer(answer=..., sources=...)`.

## Contrats de données

`rag/schemas.py` contient les modèles Pydantic :

```text
DocumentChunk -> ingestion et indexation
SourceRef     -> citation exposée au client
Answer        -> résultat commun CLI/API
IngestionReport -> résumé d'une ingestion
```

Le même modèle `Answer` est utilisé comme contrat de réponse FastAPI, ce qui
évite d'avoir une structure différente entre le CLI et l'API.

## Tester le service sans Ollama

Le service accepte un retriever et une chaîne injectés par le constructeur.
Les tests utilisent cette possibilité pour fournir :

- un faux retriever qui retourne un `Document` connu ;
- une fausse chaîne qui vérifie le contexte et retourne une réponse fixe.

Cela permet de tester les citations et l'orchestration sans charger un modèle.

## Limites actuelles

- recherche vectorielle seule ;
- `k` fixe pour toutes les questions ;
- pas de reranker ;
- pas de mémoire conversationnelle ;
- pas de filtrage par fichier, rôle ou environnement ;
- appels synchrones et potentiellement longs ;
- citations demandées au modèle mais pas encore vérifiées par le code.
