# Design Document — NEXORA ULTIMATE 4.0

## Overview

NEXORA ULTIMATE 4.0 est une application web locale de gestion intelligente des connaissances. Elle tourne entièrement sur la machine de l'utilisateur : un serveur Flask répond sur `localhost:5000`, une base SQLite stocke toutes les données, et le navigateur sert d'interface.

### Décisions architecturales clés

| Décision | Choix retenu | Pourquoi |
|---|---|---|
| Serveur backend | Flask (Python) | Léger, facile à apprendre, excellent écosystème, parfait pour une app locale |
| Base de données | SQLite 3 | Aucun serveur à installer, un seul fichier, robuste, intégré à Python |
| Recherche plein texte | SQLite FTS5 | Extension native SQLite, rapide, zéro dépendance externe |
| Recherche sémantique | sentence-transformers (MiniLM) | Modèle compact (~80 Mo), 100 % local, qualité correcte pour des notes personnelles |
| Graphe de connaissances | Vis.js (bibliothèque JS) | Rendu interactif dans le navigateur, aucune installation côté serveur |
| Graphiques tableau de bord | Chart.js | Simple, léger, bonne documentation, pas de serveur nécessaire |
| Chiffrement base de données | pycryptodome (AES-256 sur export) | SQLCipher nécessite une compilation C difficile sous Windows ; on chiffre les sauvegardes |
| Hashage mot de passe | bcrypt | Standard de l'industrie, résistant aux attaques par force brute |
| Gestion des sessions | Flask-Session (fichier local) | Pas de dépendance réseau, session stockée côté serveur |
| Tests | pytest + pytest-cov | Standard Python, rapport de couverture intégré |
| Scheduler sauvegarde | APScheduler | Scheduler en mémoire, pas de démon système à configurer |

---

## Architecture

L'application suit une architecture en couches : chaque couche ne connaît que la couche immédiatement en dessous.

```mermaid
graph TD
    Browser["🌐 Navigateur<br/>(HTML / CSS / JS)"]
    Flask["⚙️ Flask — Serveur local<br/>localhost:5000"]
    Services["🧠 Couche Services<br/>notes · recherche · graphe · IA · backup · plugins"]
    DB["🗄️ Couche Données<br/>SQLite (database.py)"]
    Files["📁 Système de fichiers<br/>sauvegardes · plugins · logs"]

    Browser -->|"HTTP REST / JSON"| Flask
    Flask --> Services
    Services --> DB
    Services --> Files
```

### Structure des répertoires du projet

```
nexora_ultimate/
├── app.py                  # Point d'entrée : crée l'app Flask, enregistre les blueprints
├── config.py               # Paramètres de l'application (chemins, clés, options)
├── database.py             # Connexion SQLite, migrations, transactions
│
├── routes/                 # Blueprints Flask — un fichier par section
│   ├── notes.py            # CRUD notes
│   ├── search.py           # Recherche plein texte + sémantique
│   ├── graph.py            # Nœuds et liens du graphe
│   ├── ai.py               # Questions/réponses IA
│   ├── dashboard.py        # Statistiques
│   ├── backup.py           # Sauvegarde et restauration
│   ├── auth.py             # Authentification et sessions
│   └── plugins.py          # Gestion des plugins
│
├── services/               # Logique métier — testable indépendamment de Flask
│   ├── note_service.py     # Création, modification, suppression des notes
│   ├── search_service.py   # FTS5 + embeddings sémantiques
│   ├── graph_service.py    # Liens entre notes
│   ├── ai_service.py       # RAG local (récupération + génération)
│   ├── dashboard_service.py# Calcul des statistiques
│   ├── backup_service.py   # Export/import/rotation/planification
│   ├── auth_service.py     # Hashage, vérification mot de passe, sessions
│   └── plugin_service.py   # Chargement/déchargement/isolation des plugins
│
├── models/                 # Classes de données Python (dataclasses)
│   ├── note.py
│   ├── tag.py
│   ├── link.py
│   └── plugin_manifest.py
│
├── plugins/                # Répertoire des plugins utilisateur
│   └── example_plugin/
│       ├── plugin.py       # Implémente l'interface NexoraPlugin
│       └── manifest.json
│
├── static/                 # Fichiers servis directement au navigateur
│   ├── css/
│   │   └── main.css        # Thème clair / sombre via variables CSS
│   ├── js/
│   │   ├── api.js          # Appels fetch vers l'API Flask
│   │   ├── graph.js        # Rendu Vis.js
│   │   ├── dashboard.js    # Rendu Chart.js
│   │   └── ui.js           # Indicateurs de chargement, confirmations, thème
│   └── vendor/             # Vis.js, Chart.js (copiés localement, pas de CDN)
│
├── templates/              # Pages HTML servies par Flask (Jinja2)
│   ├── base.html           # Layout principal avec menu latéral
│   ├── notes.html
│   ├── search.html
│   ├── graph.html
│   ├── ai.html
│   ├── dashboard.html
│   ├── backup.html
│   ├── plugins.html
│   ├── settings.html
│   └── login.html
│
├── data/                   # Données générées à l'exécution (non versionnées)
│   ├── nexora.db           # Base SQLite principale
│   ├── backups/            # Fichiers de sauvegarde horodatés
│   └── logs/
│       └── nexora.log
│
└── tests/                  # Suite de tests pytest
    ├── conftest.py         # Fixtures partagées (app de test, DB en mémoire)
    ├── test_notes.py
    ├── test_search.py
    ├── test_graph.py
    ├── test_ai.py
    ├── test_backup.py
    ├── test_auth.py
    └── test_plugins.py
```

---

## Components and Interfaces

### 1. Point d'entrée — `app.py`

Crée l'application Flask, configure les extensions (session, scheduler), enregistre tous les blueprints, démarre APScheduler si les sauvegardes automatiques sont actives.

```python
# Signature clé
def create_app(config_path: str = "config.py") -> Flask: ...
```

### 2. Base de données — `database.py`

Gère l'unique connexion SQLite. Expose un gestionnaire de contexte pour les transactions.

```python
def get_db() -> sqlite3.Connection: ...
def init_db() -> None: ...          # Crée les tables si absentes
def run_migrations() -> None: ...   # Applique les migrations manquantes
```

**Pourquoi un seul fichier SQLite ?** C'est l'approche la plus simple pour un débutant : pas de serveur à démarrer, sauvegarde = copie du fichier.

### 3. Services métier

Chaque service est une classe Python sans état qui reçoit une connexion DB via injection de dépendance. Cela les rend testables sans Flask.

```python
class NoteService:
    def create(self, title: str, content: str, tags: list[str]) -> Note: ...
    def update(self, note_id: int, title: str, content: str, tags: list[str]) -> Note: ...
    def delete(self, note_id: int) -> None: ...
    def get(self, note_id: int) -> Note | None: ...
    def list_all(self) -> list[Note]: ...

class SearchService:
    def fulltext_search(self, query: str) -> list[Note]: ...
    def filter_by_tag(self, tag: str) -> list[Note]: ...
    def semantic_search(self, query: str, top_k: int = 5) -> list[Note]: ...
    def rebuild_index(self) -> None: ...

class GraphService:
    def add_link(self, note_a: int, note_b: int) -> None: ...
    def remove_link(self, note_a: int, note_b: int) -> None: ...
    def get_neighbors(self, note_id: int) -> list[int]: ...
    def get_full_graph(self) -> dict: ...       # {"nodes": [...], "edges": [...]}
    def get_local_graph(self, note_id: int) -> dict: ...  # Voisins directs uniquement

class AIService:
    def answer(self, question: str) -> dict: ...
    # Retourne {"answer": str, "sources": list[Note], "found": bool}

class DashboardService:
    def get_stats(self) -> dict: ...
    # Retourne totaux, top tags, activité hebdo, notes récentes

class BackupService:
    def create_backup(self, dest_dir: str) -> str: ...      # Chemin du fichier créé
    def restore_backup(self, backup_path: str) -> None: ...
    def list_backups(self, dest_dir: str) -> list[str]: ...
    def rotate_backups(self, dest_dir: str, keep: int = 10) -> None: ...

class AuthService:
    def set_password(self, password: str) -> None: ...
    def verify_password(self, password: str) -> bool: ...
    def is_session_valid(self, session: dict) -> bool: ...

class PluginService:
    def discover(self, plugin_dir: str) -> list[PluginManifest]: ...
    def load(self, manifest: PluginManifest) -> bool: ...
    def unload(self, plugin_id: str) -> None: ...
    def get_loaded(self) -> list[str]: ...
```

### 4. Interface Plugin — `NexoraPlugin`

Chaque plugin doit implémenter cette classe abstraite. C'est le contrat entre NEXORA et les extensions.

```python
class NexoraPlugin(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...          # Nom affiché dans l'UI

    @property
    @abstractmethod
    def version(self) -> str: ...       # Ex. "1.0.0"

    @abstractmethod
    def on_load(self, api: NexoraAPI) -> None: ...    # Appelé au chargement
    def on_unload(self) -> None: ...                  # Appelé à la désactivation

class NexoraAPI:
    """Seule façon pour un plugin d'accéder aux données."""
    def search_notes(self, query: str) -> list[dict]: ...
    def get_note(self, note_id: int) -> dict | None: ...
    def create_note(self, title: str, content: str, tags: list[str]) -> dict: ...
```

**Pourquoi cette isolation ?** Le plugin ne reçoit jamais la connexion SQLite directe ni l'objet Flask. Il passe obligatoirement par `NexoraAPI`, ce qui limite ce qu'un plugin malveillant peut faire.

---

## Data Models

### Schéma SQLite

```sql
-- Notes
CREATE TABLE notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL CHECK(length(title) <= 200),
    content     TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Tags
CREATE TABLE tags (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT    NOT NULL UNIQUE COLLATE NOCASE
);

-- Association note ↔ tag
CREATE TABLE note_tags (
    note_id  INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    tag_id   INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (note_id, tag_id)
);

-- Liens entre notes (graphe)
CREATE TABLE links (
    note_a  INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    note_b  INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    CHECK(note_a < note_b),   -- évite les doublons miroirs
    PRIMARY KEY (note_a, note_b)
);

-- Index plein texte FTS5 (recherche rapide)
CREATE VIRTUAL TABLE notes_fts USING fts5(
    title,
    content,
    content='notes',
    content_rowid='id'
);

-- Vecteurs sémantiques (embeddings 384 dimensions, stockés en BLOB)
CREATE TABLE note_embeddings (
    note_id    INTEGER PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
    embedding  BLOB    NOT NULL,
    model_ver  TEXT    NOT NULL
);

-- Configuration de l'application
CREATE TABLE config (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);

-- État des plugins
CREATE TABLE plugins (
    id       TEXT    PRIMARY KEY,
    enabled  INTEGER NOT NULL DEFAULT 1,
    version  TEXT
);

-- Table de migrations
CREATE TABLE schema_migrations (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
```

### Dataclasses Python

```python
@dataclass
class Note:
    id: int
    title: str
    content: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime

@dataclass
class Link:
    note_a: int
    note_b: int

@dataclass
class PluginManifest:
    id: str
    name: str
    version: str
    entry_point: str   # "example_plugin.plugin:MyPlugin"
    enabled: bool
```

---

## Routes HTTP (API REST)

Toutes les routes JSON retournent `{"status": "ok", "data": ...}` en succès et `{"status": "error", "message": "..."}` en erreur.

| Méthode | Route | Description | Exigence |
|---|---|---|---|
| GET | `/` | Redirige vers `/notes` | 9.1 |
| GET/POST | `/login` | Formulaire d'authentification | 8.2 |
| POST | `/logout` | Invalide la session | 8.5 |
| GET | `/notes` | Liste toutes les notes | 1.4 |
| POST | `/api/notes` | Crée une note | 1.2 |
| GET | `/api/notes/<id>` | Lit une note | 1.4 |
| PUT | `/api/notes/<id>` | Modifie une note | 1.5 |
| DELETE | `/api/notes/<id>` | Supprime une note | 1.6 |
| GET | `/api/search?q=...&tag=...` | Recherche plein texte + tag | 3.1, 3.2 |
| GET | `/api/search/semantic?q=...` | Recherche sémantique | 3.1 |
| GET | `/graph` | Page graphe | 4.1 |
| GET | `/api/graph` | Données graphe (JSON) | 4.1 |
| POST | `/api/graph/links` | Crée un lien | 4.2 |
| DELETE | `/api/graph/links` | Supprime un lien | 4.3 |
| GET | `/ai` | Page assistant IA | 5.1 |
| POST | `/api/ai/ask` | Pose une question | 5.1 |
| GET | `/dashboard` | Page tableau de bord | 6.1 |
| GET | `/api/dashboard/stats` | Données statistiques (JSON) | 6.1–6.5 |
| GET | `/backup` | Page sauvegarde | 7.1 |
| POST | `/api/backup/create` | Lance une sauvegarde | 7.1 |
| POST | `/api/backup/restore` | Lance une restauration | 7.3 |
| GET | `/api/backup/list` | Liste les sauvegardes | 7.2 |
| GET | `/plugins` | Page plugins | 10.2 |
| POST | `/api/plugins/<id>/enable` | Active un plugin | 10.2 |
| POST | `/api/plugins/<id>/disable` | Désactive un plugin | 10.5 |
| GET | `/settings` | Page paramètres | 9.1 |
| POST | `/api/settings` | Enregistre les paramètres | 8.2–8.5 |

---

## Gestion de la sécurité

### Authentification

1. L'utilisateur définit un mot de passe lors du premier démarrage.
2. `AuthService.set_password()` hache le mot de passe avec **bcrypt** (coût 12) et stocke le hash dans la table `config`.
3. À chaque connexion, `AuthService.verify_password()` compare le hash stocké.
4. Flask génère un cookie de session signé (clé secrète aléatoire 32 octets générée au premier démarrage).
5. Un décorateur `@login_required` vérifie la session sur chaque route protégée.
6. Après 30 minutes d'inactivité, la session est invalidée côté serveur (timestamp dans la session).

### Chiffrement des sauvegardes

Le fichier SQLite principal n'est pas chiffré (SQLCipher nécessite une compilation C difficile sous Windows). En revanche, **chaque fichier de sauvegarde est chiffré avec AES-256-GCM** via `pycryptodome` :

```
Sauvegarde = AES-256-GCM( contenu_sqlite_brut )
Clé = dérivée du mot de passe avec PBKDF2-HMAC-SHA256 (100 000 itérations)
```

Ainsi, même si quelqu'un vole le répertoire de sauvegardes, il ne peut pas lire les données sans le mot de passe.

### Isolation réseau

Flask démarre avec `host="127.0.0.1"` uniquement. Cette seule ligne garantit que le serveur n'écoute pas sur l'interface réseau de la machine.

---

## Module Assistant IA — Architecture RAG

L'assistant utilise une architecture **RAG (Retrieval-Augmented Generation)** entièrement locale. Il ne génère pas de texte ex nihilo : il cherche les notes pertinentes et les présente à un modèle de langage local.

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant AI as AIService
    participant SE as SearchService
    participant LLM as LLM local (optionnel)

    U->>AI: Question en langage naturel
    AI->>SE: semantic_search(question, top_k=5)
    SE-->>AI: Liste des 5 notes les plus proches
    AI->>AI: Si notes trouvées : construit le contexte
    alt LLM local activé (Ollama)
        AI->>LLM: Prompt = contexte + question
        LLM-->>AI: Réponse générée
    else Mode basique (défaut)
        AI->>AI: Résume les extraits pertinents
    end
    AI-->>U: Réponse + sources citées
```

**Deux modes de fonctionnement :**

- **Mode basique (défaut, sans installation)** : L'IA extrait et affiche les passages les plus pertinents des notes trouvées. Pas de génération de texte, 100 % fonctionnel dès l'installation.
- **Mode LLM local (optionnel)** : Si l'utilisateur installe [Ollama](https://ollama.com) et télécharge un modèle (ex. `llama3.2`), NEXORA peut lui envoyer le contexte et obtenir une réponse rédigée. L'activation se fait dans les Paramètres.

**Pourquoi cette approche progressive ?** Un débutant peut utiliser l'assistant immédiatement sans rien installer de supplémentaire. L'option LLM reste disponible quand il est prêt.

### Recherche sémantique

Le modèle `all-MiniLM-L6-v2` de `sentence-transformers` encode chaque note en un vecteur de 384 nombres. La similarité entre deux notes se mesure avec le **cosinus** :

```
similarité = (vecteur_question · vecteur_note) / (||vecteur_question|| × ||vecteur_note||)
```

Les vecteurs sont calculés une fois à la création/modification de la note et stockés dans `note_embeddings`. La recherche compare le vecteur de la question à tous les vecteurs stockés (calcul numpy, rapide jusqu'à ~10 000 notes).

---

## Error Handling

| Situation | Comportement |
|---|---|
| Titre de note vide | Validation côté serveur, HTTP 400, message d'erreur dans l'UI |
| DB inaccessible en écriture | Transaction annulée, erreur loguée, message affiché à l'utilisateur |
| Plugin qui plante | Exception attrapée dans `PluginService.load()`, plugin désactivé, erreur dans le log |
| Fichier de sauvegarde corrompu | Vérification d'intégrité SQLite avant remplacement, HTTP 400 si invalide |
| Session expirée | Redirection vers `/login` avec message explicatif |
| Route inconnue | Handler Flask 404, page d'erreur cohérente avec le design |
| Erreur inattendue | Handler Flask 500, traceback dans le log, message générique à l'utilisateur |

Toutes les erreurs sont enregistrées dans `data/logs/nexora.log` avec horodatage, niveau (`ERROR`/`WARNING`) et traceback complet.

---

## Interface web — Décisions de design

### Pas de framework JS lourd

L'interface utilise du **JavaScript natif (Vanilla JS)** avec `fetch()` pour appeler l'API. Pas de React, Vue ou Angular — ils auraient ajouté une étape de compilation inaccessible à un débutant. Toute la logique UI tient en trois fichiers JS simples.

### Thème clair / sombre

Implémenté avec des **variables CSS** sur `:root`. Le thème est stocké dans `localStorage` (côté navigateur) et dans la table `config` (pour persistance multi-navigateur).

```css
:root[data-theme="light"] { --bg: #ffffff; --text: #1a1a2e; ... }
:root[data-theme="dark"]  { --bg: #1a1a2e; --text: #e8e8f0; ... }
```

### Indicateurs de chargement

Chaque appel `fetch()` passe par un wrapper `api.js` qui affiche/masque automatiquement un spinner. L'utilisateur ne voit jamais une interface figée sans retour visuel.

---

## Testing Strategy

### Organisation

```
tests/
├── conftest.py          # App Flask de test + DB SQLite en mémoire (:memory:)
├── test_notes.py        # Tests unitaires NoteService (CRUD complet)
├── test_search.py       # Tests SearchService (FTS5 + sémantique)
├── test_graph.py        # Tests GraphService (liens, voisins, contraintes)
├── test_ai.py           # Tests AIService (réponses, sources, cas sans résultat)
├── test_backup.py       # Tests BackupService (création, restauration, corruption)
├── test_auth.py         # Tests AuthService (hash, vérification, expiration session)
└── test_plugins.py      # Tests PluginService (chargement, isolation, erreur plugin)
```

### Principe d'isolation

Chaque test reçoit une base SQLite **en mémoire** (`sqlite:///:memory:`) via la fixture `conftest.py`. La base est recréée à chaque test : pas d'état partagé, tests rapides, pas de fichier temporaire à nettoyer.

```python
# conftest.py (extrait)
@pytest.fixture
def app():
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    with app.app_context():
        init_db()
        yield app

@pytest.fixture
def client(app):
    return app.test_client()
```

### Couverture visée

| Module | Couverture cible |
|---|---|
| `services/note_service.py` | ≥ 90 % |
| `services/search_service.py` | ≥ 80 % |
| `services/backup_service.py` | ≥ 85 % |
| `services/auth_service.py` | ≥ 90 % |
| `routes/*.py` (HTTP) | ≥ 70 % |
| Moyenne globale | ≥ 70 % |

Commande d'exécution :
```bash
pytest --cov=. --cov-report=html tests/
```

---

## Correctness Properties

Les comportements suivants se prêtent à une vérification par test de propriété (`hypothesis`) car ils doivent tenir pour toute entrée valide.

### Property 1: Idempotence de la création/suppression

Créer une note puis la supprimer ne doit pas modifier le nombre total de notes.

**Validates: Requirements 1.2, 1.6**

```python
# Propriété : count_after == count_before
for any valid (title, content, tags):
    count_before = len(note_service.list_all())
    note = note_service.create(title, content, tags)
    note_service.delete(note.id)
    assert len(note_service.list_all()) == count_before
```

### Property 2: Cohérence de l'index de recherche

Toute note créée doit être retrouvable par son titre dans les résultats de recherche.

**Validates: Requirements 3.1, 3.4**

```python
# Propriété : note créée avec titre T → search(T) contient note
for any valid (title, content):
    note = note_service.create(title, content, [])
    results = search_service.fulltext_search(title)
    assert any(r.id == note.id for r in results)
```

### Property 3: Intégrité référentielle des liens

Supprimer une note doit supprimer tous ses liens associés.

**Validates: Requirements 1.6, 4.3**

```python
# Propriété : after delete(note_a), no link references note_a
for any pair (note_a, note_b):
    graph_service.add_link(note_a.id, note_b.id)
    note_service.delete(note_a.id)
    graph = graph_service.get_full_graph()
    assert note_a.id not in [e["from"] for e in graph["edges"]]
    assert note_a.id not in [e["to"]   for e in graph["edges"]]
```

### Property 4: Rotation des sauvegardes

Après N créations de sauvegarde avec `keep=10`, le nombre de fichiers conservés ne dépasse jamais 10.

**Validates: Requirements 7.2**

```python
# Propriété : len(list_backups()) <= 10 après N > 10 créations
for N in range(11, 25):
    for _ in range(N):
        backup_service.create_backup(dest)
    backup_service.rotate_backups(dest, keep=10)
    assert len(backup_service.list_backups(dest)) <= 10
```

### Property 5: Le hash du mot de passe n'est jamais le mot de passe

Le hash stocké doit toujours être différent du mot de passe original.

**Validates: Requirements 8.4**

```python
# Propriété : stored_hash != password
for any non-empty password string:
    auth_service.set_password(password)
    stored = config_table.get("password_hash")
    assert stored != password
```
