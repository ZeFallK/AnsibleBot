# Pipeline d'ingestion

L'ingestion est le processus qui transforme les fichiers Ansible en documents
indexés dans ChromaDB.

## Pourquoi une ingestion séparée ?

Les embeddings nécessitent un appel au modèle `nomic-embed-text`. L'opération
peut être lente et doit être relancée seulement quand les sources changent.
L'API ne déclenche donc pas automatiquement l'ingestion au démarrage.

La commande principale est :

```bash
python -m rag.ingest
```

## Étape 1 : chargement

`rag/loader.py` contient `AnsibleLoader`.

```python
files = AnsibleLoader(settings.ansible_root).load()
```

Le loader :

- parcourt le répertoire récursivement ;
- trie les chemins pour obtenir un ordre déterministe ;
- accepte `.yml`, `.yaml` et `.ini` ;
- ignore les fichiers vides ;
- lit le contenu en UTF-8 ;
- conserve le chemin absolu et le chemin relatif.

Le résultat est un `SourceFile` :

```text
SourceFile
├── path            chemin absolu
├── relative_path   chemin relatif à ansible/
└── content         texte original complet
```

Le texte original est conservé afin de pouvoir générer des citations fiables.

## Étape 2 : chunking YAML

`rag/chunker.py` contient `AnsibleChunker`.

Un découpage par nombre de caractères serait mauvais pour Ansible : il
pourrait séparer le nom d'une tâche de son module ou de ses paramètres. Le
chunker utilise donc l'arbre YAML et les positions de lignes fournies par
PyYAML.

### Playbook

Pour un playbook comme :

```yaml
- name: Configurer le serveur web
  hosts: web
  tasks:
    - name: Installer nginx
      ansible.builtin.apt:
        name: nginx
        state: present
    - name: Démarrer nginx
      ansible.builtin.service:
        name: nginx
        state: started
```

Le chunker produit deux chunks :

```text
Chunk 1 -> Installer nginx
Chunk 2 -> Démarrer nginx
```

Les listes reconnues sont `tasks`, `pre_tasks`, `post_tasks`, `handlers`,
`block`, `rescue` et `always`.

### Fichier de tâches de rôle

Un fichier de rôle est souvent une séquence de tâches à la racine :

```yaml
- name: Installer un paquet
  ansible.builtin.apt:
    name: curl
```

Le chunker détecte cette forme et traite chaque élément comme une tâche.

### Fichier YAML sans tâches

Un fichier de variables valide mais sans liste de tâches est conservé comme
un seul chunk de type `file`. Cela permet de rechercher une variable sans
inventer une granularité qui n'existe pas.

## Étape 3 : chunking d'inventaire

Les fichiers `.ini` sont découpés par sections :

```ini
[web]
web-01 ansible_host=10.0.0.1

[db]
db-01 ansible_host=10.0.0.2
```

Chaque section devient un chunk de type `inventory`, dont le nom de section
est conservé comme `task_name` pour réutiliser le même contrat de source.

## Métadonnées d'un chunk

`DocumentChunk` contient :

| Champ | Description |
| --- | --- |
| `chunk_id` | Identifiant déterministe calculé par SHA-256 |
| `content` | Texte exact du fragment |
| `source` | Chemin relatif dans `ansible/` |
| `task_name` | Nom de tâche ou section |
| `line_start` | Première ligne du fragment |
| `line_end` | Dernière ligne du fragment |
| `kind` | `task`, `file` ou `inventory` |

Ces métadonnées deviennent les métadonnées du `Document` LangChain puis sont
enregistrées dans ChromaDB.

## Étape 4 : indexation

`ChromaIndexer.replace_source()` indexe les chunks d'un fichier.

Le processus est :

1. rechercher les anciens identifiants portant le même `source` ;
2. ajouter les nouveaux documents et leurs embeddings ;
3. supprimer les anciens identifiants qui ne sont plus présents.

L'identifiant inclut le chemin, les lignes et le contenu. Un contenu modifié
produit donc un nouvel identifiant, tandis qu'un chunk inchangé garde le même
identifiant.

Cette stratégie évite les anciennes versions lors de la réindexation d'un
fichier. Une amélioration future devra aussi supprimer les sources dont le
fichier a complètement été supprimé du répertoire.

## Rapport d'exécution

`IngestionService.run()` retourne un `IngestionReport` :

```text
files_seen       nombre de fichiers lus
files_indexed    nombre de fichiers traités avec succès
chunks_indexed   nombre total de chunks ajoutés
failed_files     erreurs associées à chaque fichier en échec
```

Une erreur de parsing dans un fichier n'empêche pas les autres fichiers
d'être traités. La commande retourne toutefois un code de sortie non nul si
des fichiers ont échoué.

## Dépannage ingestion

### YAML invalide

Le fichier est signalé dans `failed_files`. Corriger la syntaxe puis relancer
la commande.

### Aucun fichier vu

Vérifier `ANSIBLE_DIR` ou utiliser :

```bash
python -m rag.ingest --ansible-dir /chemin/vers/ansible
```

### Ollama indisponible

La phase de chunking peut être correcte mais l'ajout à Chroma échouera au
moment du calcul des embeddings. Vérifier `OLLAMA_BASE_URL` et le modèle
`nomic-embed-text`.
