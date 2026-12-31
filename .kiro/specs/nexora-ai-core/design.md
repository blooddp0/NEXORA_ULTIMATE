# Design Document — NEXORA AI Core (Phase 2)

## Overview

La Phase 2 greffe un assistant conversationnel sur l'architecture Flask + SQLite de la Phase 1, sans modifier aucun fichier existant. Elle ajoute cinq fichiers Python (un modèle, un service, deux routes, une migration) et trois fichiers front-end (un template, un JS, une extension CSS). Ollama sert de moteur LLM local ; en son absence, l'interface affiche un état d'indisponibilité clair plutôt que de simuler une réponse.

### Décisions techniques Phase 2

| Décision | Choix | Justification |
|---|---|---|
| Client Ollama | `requests` (HTTP standard) | Pas de SDK spécifique nécessaire, Ollama expose une API REST simple |
| Streaming réponse | Polling SSE ou chunks JSON Ollama | Ollama supporte `stream=true` ; on utilise des Server-Sent Events Flask pour l'afficher progressivement |
| Mock de test | `unittest.mock.patch` sur `requests.post` | Zéro dépendance réseau dans les tests, Ollama n'a pas besoin d'être installé |
| Stockage conversations | Deux nouvelles tables SQLite (`conversations`, `messages`) ajoutées via migration | Cohérent avec la Phase 1, zéro dépendance externe |
| Contexte conversationnel | Fenêtre glissante des N derniers messages | Simple, prévisible, configurable |
| Tokens estimés | 4 caractères ≈ 1 token (heuristique rapide) | Évite de dépendre d'un tokenizer externe |
| Configuration IA | Table `config` SQLite existante (Phase 1) | Réutilise l'infrastructure déjà en place |

---

## Architecture

L'AI Core s'insère dans la couche Services sans toucher aux couches existantes.

```
Navigateur
    │  GET /ai, POST /api/ai/chat, GET /api/ai/status
    ▼
routes/ai.py          ← NOUVEAU blueprint Flask
    │
    ▼
services/ai_service.py ← NOUVEAU service métier
    │                 ├── OllamaClient (requêtes HTTP vers localhost:11434)
    │                 └── ContextManager (fenêtre glissante de messages)
    ▼
database.py           ← INCHANGÉ — on ajoute une migration (version 1)
    │  tables: conversations, messages
    ▼
SQLite nexora.db      ← INCHANGÉ
```

### Nouveaux fichiers

```
nexora_ultimate/
├── models/
│   └── conversation.py          # dataclasses Conversation, Message
├── services/
│   └── ai_service.py            # AIService, OllamaClient, ContextManager
├── routes/
│   └── ai.py                    # Blueprint Flask /ai et /api/ai/*
├── templates/
│   └── ai.html                  # Interface de chat
├── static/
│   └── js/
│       └── ai.js                # Logique chat : envoi, SSE, défilement, statut
└── tests/
    └── test_ai.py               # 15 tests unitaires + intégration
```

### Fichiers modifiés (ajouts minimes)

```
database.py      ← Ajout migration version 1 dans MIGRATIONS[]
app.py           ← Enregistrement du blueprint ai_bp
static/css/main.css ← Ajout styles chat (bulles, statut badge)
```

---

## Components and Interfaces

### 1. Modèles de données — `models/conversation.py`

```python
@dataclass
class Message:
    id: int
    conversation_id: int
    role: str          # "user" | "assistant" | "system"
    content: str
    created_at: datetime

@dataclass
class Conversation:
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0   # calculé à la lecture
```

### 2. Service IA — `services/ai_service.py`

Trois classes collaborantes, toutes injectables avec des mocks pour les tests.

```python
class OllamaClient:
    """Encapsule toutes les requêtes HTTP vers Ollama."""

    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 30):
        ...

    def is_available(self) -> bool:
        """GET /api/tags — retourne True si Ollama répond."""

    def list_models(self) -> list[str]:
        """Retourne la liste des modèles installés (noms)."""

    def chat(self, model: str, messages: list[dict],
             temperature: float = 0.7, stream: bool = False) -> str | Generator:
        """POST /api/chat — retourne la réponse complète ou un générateur SSE."""


class ContextManager:
    """Construit la fenêtre de contexte à envoyer à Ollama."""

    MAX_MESSAGES: int = 10      # configurable
    MAX_TOKENS_ESTIMATE: int = 4096

    def build(self, history: list[Message], system_prompt: str = "") -> list[dict]:
        """
        1. Prépend le message système si défini.
        2. Prend les N derniers messages.
        3. Tronque si l'estimation de tokens dépasse MAX_TOKENS_ESTIMATE.
        4. Retourne la liste au format Ollama : [{"role": str, "content": str}, ...]
        """


class AIService:
    """Point d'entrée unique pour le module IA."""

    def __init__(self, db: sqlite3.Connection,
                 ollama: OllamaClient | None = None,
                 ctx_manager: ContextManager | None = None):
        ...

    def get_status(self) -> dict:
        """Retourne {"available": bool, "models": list[str], "selected_model": str|None}."""

    def list_conversations(self) -> list[Conversation]: ...

    def create_conversation(self, title: str | None = None) -> Conversation: ...

    def get_conversation(self, conv_id: int) -> Conversation | None: ...

    def rename_conversation(self, conv_id: int, title: str) -> None: ...

    def delete_conversation(self, conv_id: int) -> None: ...

    def get_messages(self, conv_id: int) -> list[Message]: ...

    def send_message(self, conv_id: int, user_text: str) -> dict:
        """
        1. Valide user_text non vide.
        2. Persiste le message utilisateur.
        3. Vérifie la disponibilité d'Ollama → mode dégradé si absent.
        4. Construit le contexte via ContextManager.
        5. Appelle OllamaClient.chat().
        6. Persiste la réponse de l'assistant.
        7. Retourne {"role": "assistant", "content": str, "error": bool}.
        """

    def get_config(self) -> dict:
        """Lit les clés ai_* depuis la table config."""

    def save_config(self, model: str, temperature: float,
                    system_prompt: str, context_size: int) -> None: ...
```

### 3. Routes Flask — `routes/ai.py`

```python
ai_bp = Blueprint("ai", __name__)

GET  /ai                         → render_template("ai.html")
GET  /api/ai/status              → AIService.get_status()
GET  /api/ai/conversations       → AIService.list_conversations()
POST /api/ai/conversations       → AIService.create_conversation()
GET  /api/ai/conversations/<id>  → AIService.get_messages(id)
PUT  /api/ai/conversations/<id>  → AIService.rename_conversation(id)
DELETE /api/ai/conversations/<id>→ AIService.delete_conversation(id)
POST /api/ai/chat                → AIService.send_message(conv_id, text)
GET  /ai/config                  → render_template("ai_config.html")
POST /api/ai/config              → AIService.save_config(...)
```

Toutes les routes JSON suivent la convention Phase 1 :
- Succès : `{"status": "ok", "data": ...}`
- Erreur : `{"status": "error", "message": "...", "code": "..."}`

Codes d'erreur métier définis :
- `"ollama_unavailable"` — Ollama non démarré
- `"no_model_installed"` — Ollama actif mais aucun modèle
- `"empty_message"` — message utilisateur vide
- `"conversation_not_found"` — ID inexistant

### 4. Front-end — `static/js/ai.js`

```javascript
// Responsabilités :
// - fetchStatus()       : GET /api/ai/status toutes les 30s, met à jour le badge
// - loadConversations() : GET /api/ai/conversations, peuple la liste latérale
// - sendMessage()       : POST /api/ai/chat, ajoute les bulles, scroll auto
// - handleSSE()         : si streaming activé, lit le ReadableStream
// - renderMessage(role, content, ts) : crée le DOM d'une bulle
// - showDegradedBanner(code) : affiche le bon message selon le code d'erreur
```

---

## Data Models

### Migration SQLite — version 1

Ajoutée dans `MIGRATIONS` de `database.py` :

```sql
-- Conversations
CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL DEFAULT 'Nouvelle conversation',
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Messages
CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT    NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content         TEXT    NOT NULL,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Index pour accélérer la récupération par conversation
CREATE INDEX IF NOT EXISTS idx_messages_conv
    ON messages(conversation_id, created_at);
```

Clés de configuration dans la table `config` existante :

| Clé | Valeur par défaut | Description |
|---|---|---|
| `ai_ollama_url` | `http://localhost:11434` | URL du serveur Ollama |
| `ai_selected_model` | `""` (vide) | Modèle actif |
| `ai_temperature` | `0.7` | Température de génération |
| `ai_system_prompt` | `""` | Prompt système |
| `ai_context_size` | `10` | Nombre de messages dans le contexte |

---

## Error Handling

| Situation | Comportement |
|---|---|
| Ollama non démarré | `OllamaClient.is_available()` retourne `False` → `send_message()` retourne `{"error": true, "code": "ollama_unavailable"}` → UI affiche bannière rouge avec commande de démarrage |
| Ollama démarré, aucun modèle | `list_models()` retourne `[]` → code `"no_model_installed"` → UI affiche commande `ollama pull llama3.2` |
| Message utilisateur vide | Validation avant persistance → HTTP 400, code `"empty_message"` |
| Timeout Ollama (> 30 s) | `requests.Timeout` attrapé → code `"ollama_timeout"` → message d'erreur dans le chat |
| Erreur HTTP Ollama (5xx) | `requests.HTTPError` attrapé → code `"ollama_error"` → message dans le chat + log |
| Conversation introuvable | HTTP 404, code `"conversation_not_found"` |
| Échec écriture SQLite | Log + message utilisateur non bloquant (la réponse déjà reçue reste affichée) |
| Renommage titre vide | HTTP 400, validation côté serveur |

---

## Testing Strategy

### Organisation

```
tests/test_ai.py
├── TestOllamaClient          (3 tests — mock requests)
├── TestContextManager        (3 tests — fenêtre glissante, tokens)
├── TestAIService             (5 tests — CRUD conversations, send_message)
└── TestAIRoutes              (4 tests — HTTP routes, mode dégradé)
```

### Stratégie de mock

Tous les appels réseau vers Ollama sont interceptés avec `unittest.mock.patch("services.ai_service.requests.post")` et `patch("services.ai_service.requests.get")`. Les tests passent sans Ollama installé.

```python
# Exemple fixture mock Ollama disponible
@pytest.fixture
def mock_ollama_available(monkeypatch):
    def fake_get(url, **kw):
        r = Mock(); r.status_code = 200
        r.json.return_value = {"models": [{"name": "llama3.2"}]}
        return r
    def fake_post(url, **kw):
        r = Mock(); r.status_code = 200
        r.json.return_value = {"message": {"role": "assistant", "content": "Réponse test"}}
        return r
    monkeypatch.setattr("services.ai_service.requests.get", fake_get)
    monkeypatch.setattr("services.ai_service.requests.post", fake_post)

@pytest.fixture
def mock_ollama_unavailable(monkeypatch):
    import requests as req
    monkeypatch.setattr("services.ai_service.requests.get",
                        Mock(side_effect=req.ConnectionError))
```

---

## Correctness Properties

### Property 1: Le mode dégradé ne simule jamais une réponse IA

Quand Ollama est indisponible, `send_message()` doit toujours retourner `error=True` et ne jamais retourner un `content` non vide simulant une réponse IA.

**Validates: Requirements 3.3, 3.1**

```python
# Pour toute entrée utilisateur non vide, si Ollama est indisponible :
for any non_empty_text:
    result = ai_service.send_message(conv_id, non_empty_text)
    assert result["error"] is True
    assert result.get("content", "") == "" or result["content"].startswith("[")
    # Le contenu ne doit jamais être une réponse IA générée
```

### Property 2: Tout message envoyé est persisté avant l'appel Ollama

L'ordre garanti est : persistance du message utilisateur → appel Ollama → persistance de la réponse. Si Ollama échoue, le message utilisateur est déjà sauvegardé.

**Validates: Requirements 4.1, 4.2**

```python
# Pour tout (conv_id, text) valide :
count_before = len(ai_service.get_messages(conv_id))
ai_service.send_message(conv_id, text)   # Ollama peut échouer
count_after = len(ai_service.get_messages(conv_id))
assert count_after >= count_before + 1   # au moins le message user est persisté
```

### Property 3: Le contexte ne dépasse jamais la taille configurée

Quelle que soit la longueur de l'historique, `ContextManager.build()` ne retourne jamais plus de `MAX_MESSAGES` messages (hors message système).

**Validates: Requirements 6.1, 6.2**

```python
# Pour tout historique de longueur L > MAX_MESSAGES :
ctx = context_manager.build(history=make_history(L), system_prompt="")
assert len([m for m in ctx if m["role"] != "system"]) <= ContextManager.MAX_MESSAGES
```

### Property 4: La suppression d'une conversation supprime tous ses messages

**Validates: Requirements 5.5, 4.4**

```python
# Pour toute conversation avec N messages :
conv = ai_service.create_conversation()
for _ in range(N): ai_service.send_message(conv.id, "test")
ai_service.delete_conversation(conv.id)
assert ai_service.get_messages(conv.id) == []
assert ai_service.get_conversation(conv.id) is None
```

### Property 5: La configuration sauvegardée est rechargée à l'identique

**Validates: Requirements 8.4, 8.5**

```python
# Pour tout (model, temperature, system_prompt, context_size) valide :
ai_service.save_config(model, temperature, system_prompt, context_size)
loaded = ai_service.get_config()
assert loaded["model"] == model
assert abs(loaded["temperature"] - temperature) < 0.001
assert loaded["system_prompt"] == system_prompt
assert loaded["context_size"] == context_size
```
