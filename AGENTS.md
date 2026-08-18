# AGENTS.md — Directives de Développement pour AnsibleBot

Ce document définit l'architecture, les conventions techniques et les règles de contribution à destination des agents IA et développeurs travaillant sur **AnsibleBot**.

---

## 1. Contexte & Objectif du Projet

**AnsibleBot** est un chatbot RAG (*Retrieval-Augmented Generation*) 100% local permettant d'interroger en langage naturel des fichiers d'Infrastructure as Code (IaC) Ansible (playbooks, rôles, inventaires).

### Objectifs Clés :
- Fournir des réponses précises sourcées directement dans les fichiers YAML du dossier `ansible/`.
- Respecter une exécution locale sans dépendance à des APIs payantes (Ollama + ChromaDB).
- Maintenir une architecture prête pour la conteneurisation et l'exposition REST via FastAPI.

---

## 2. Stack Technique & Environnement

| Composant | Outil / Librairie | Remarque |
| :--- | :--- | :--- |
| **Langage** | Python 3.10+ | Environnement virtuel `.venv` requis |
| **Framework RAG** | LangChain (`langchain`, `langchain-ollama`, `langchain-community`) | Utilisation stricte de la syntaxe **LCEL** |
| **Base Vectorielle** | ChromaDB (`chromadb`) | Stockage local dans `rag/vector/` (ignoré par Git) |
| **LLM & Embeddings** | Ollama local | LLM : `mistral:7b`, Embeddings : `nomic-embed-text` |
| **API REST** | FastAPI + Uvicorn | Validation via Pydantic |
| **IaC / Data** | Ansible Playbooks (YAML) | Situés dans `ansible/` |
| **OS Cible** | Linux / WSL2 (Ubuntu) | Conteneurisation via Docker |

---

## 3. Structure du Projet

```text
AnsibleBot/
├── ansible/             # Source de vérité IaC (playbooks & rôles à indexer)
│   ├── inventory.ini
│   └── playbooks/
├── api/                 # Point d'entrée de l'API FastAPI
│   └── main.py
├── docker/              # Fichiers de conteneurisation
│   └── Dockerfile
├── rag/                 # Logique RAG et stockage vectoriel
│   ├── ingest.py        # Chargement, chunking et indexation dans ChromaDB
│   ├── query.py         # Moteur de recherche vectorielle et chaîne RAG
│   └── vector/          # Base de données ChromaDB locale (gitignored)
├── .env                 # Variables d'environnement locales
├── .gitignore
├── requirements.txt     # Dépendances Python
└── README.md
```
## 4. Règles & Conventions de Code

Toute modification apportée par un agent ou un développeur doit respecter les règles suivantes :

### A. Python & LangChain
Imports et Exécution : Le projet s'exécute depuis la racine (ansiblebot). Préférer l'exécution en module (ex: python -m rag.ingest ou uvicorn api.main:app).

LangChain Expression Language (LCEL) : Toujours privilégier la syntaxe moderne LCEL (prompt | llm | parser) plutôt que les anciennes chaînes dépréciées (RetrievalQA, LLMChain).

Variables d'Environnement : Ne jamais coder d'URLs ou de noms de modèles en dur. Toujours charger via os.getenv() ou pydantic-settings depuis le .env.

### B. Gestion des Fichiers YAML (Ansible)
Les fichiers Ansible sont des sources structurées. Le chunking doit respecter la granularité des tâches (- name:) et ne pas tronquer arbitrairement les blocs YAML.

Conserver les métadonnées (source, chemin de fichier) à chaque étape de l'ingestion pour garantir la traçabilité des réponses.

### C. Gestion des Dépendances & Git
Ne jamais ajouter de clés d'API ou de secrets dans le code.

Le dossier rag/vector/, les fichiers .env et les dossiers __pycache__ / .venv ne doivent jamais être commités.

## 5. Commandes de Référence
Bash
# Activation de l'environnement virtuel
source .venv/bin/activate

# Ingestion et indexation des playbooks dans ChromaDB
python -m rag.ingest

# Test interactif du RAG en ligne de commande
python -m rag.query

# Lancement de l'API FastAPI en mode développement
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000