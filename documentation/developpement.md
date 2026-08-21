# Développement

Cette page explique comment travailler sur le projet sans perdre la
séparation entre ingestion, retrieval, service et entrées.

## Préparer l'environnement

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Pour travailler sur cette documentation :

```bash
pip install -r requirements-docs.txt
```

## Commandes de validation

Tests unitaires :

```bash
pytest -q
```

Compilation :

```bash
python -m compileall -q rag api tests
```

Vérification des dépendances :

```bash
pip check
```

Documentation en mode développement :

```bash
mkdocs serve
```

Construction stricte :

```bash
mkdocs build --strict
```

## Ajouter une source de test

Les fichiers à indexer doivent être placés sous `ansible/`. Pour tester un
nouveau cas :

1. ajouter un playbook, rôle ou inventaire minimal ;
2. exécuter `python -m rag.ingest` ;
3. poser une question ciblée ;
4. vérifier le chemin et les lignes dans les sources retournées ;
5. ajouter un test de chunking si le format expose un nouveau cas YAML.

## Ajouter un comportement d'ingestion

Le chemin recommandé est :

1. ajouter ou modifier le modèle dans `rag/schemas.py` si le contrat change ;
2. implémenter la lecture dans `rag/loader.py` ;
3. implémenter le découpage dans `rag/chunker.py` ;
4. garder l'indexation Chroma dans `rag/indexer.py` ;
5. laisser `rag/ingestion.py` orchestrer les composants ;
6. garder `rag/ingest.py` comme simple entrée CLI ;
7. écrire un test isolé avant un test Ollama réel.

## Ajouter un comportement RAG

Le retrieval spécifique à Chroma appartient à `rag/retriever.py`. La logique
de construction du contexte et de génération appartient à `rag/service.py`.

Le CLI et l'API doivent appeler `RAGService.ask()` plutôt que recréer leur
propre chaîne LangChain.

Pour rendre un test indépendant d'Ollama, injecter :

- un faux retriever ;
- une fausse chaîne avec une méthode `invoke()`.

## Ajouter un endpoint API

Dans `api/main.py` :

1. définir un modèle Pydantic de requête ;
2. définir un modèle de réponse ou réutiliser `Answer` ;
3. récupérer le service depuis `request.app.state` ;
4. convertir seulement les erreurs attendues en `HTTPException` ;
5. ajouter un test HTTP dédié.

La logique de recherche ou de prompt ne doit pas être ajoutée dans la route.

## Conventions

- lancer les modules depuis la racine avec `python -m ...` ;
- utiliser les variables d'environnement pour les modèles, URLs et chemins ;
- utiliser LCEL pour les chaînes LangChain ;
- préserver les métadonnées de source à chaque étape ;
- éviter les appels réseau au niveau des imports ;
- ne jamais versionner `.env`, `.venv` ou `rag/vector/` ;
- ajouter un test pour chaque comportement métier important.

## Cycle de contribution local

Avant de considérer une modification comme terminée :

```bash
pytest -q
python -m compileall -q rag api tests
mkdocs build --strict
docker compose config -q
```

Pour une modification du pipeline, effectuer aussi une ingestion et une
question réelle avec Ollama.

## Limites connues

- la couverture API est encore à compléter ;
- l'ingestion ne supprime pas encore les fichiers supprimés de l'index ;
- la recherche hybride et le reranking ne sont pas implémentés ;
- l'authentification et les métriques ne sont pas présentes ;
- le Compose cible d'abord Linux/WSL2.
