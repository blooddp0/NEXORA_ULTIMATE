# Implementation Plan

## Overview

La Phase 2 — AI Core — s'implémente en 5 vagues séquentielles. Chaque vague produit quelque chose de testable avant de passer à la suivante. Aucune modification des fichiers Phase 1 n'est effectuée sauf trois ajouts minimes (migration dans `database.py`, enregistrement blueprint dans `app.py`, styles CSS dans `main.css`).

---

## Tasks

### Vague 1 — Fondations données et modèles

- [x] 1.1 Créer `models/conversation.py` : dataclasses `Message` (id, conversation_id, role, content, created_at) et `Conversation` (id, title, created_at, updated_at, message_count)
  _Requirements: 4.4_

- [x] 1.2 Ajouter la migration SQLite version 1 dans `MIGRATIONS` de `database.py` : tables `conversations` et `messages` avec contrainte `role IN ('user','assistant','system')`, clé étrangère CASCADE, et index `idx_messages_conv`
  _Requirements: 4.1, 4.2, 4.4_

- [x] 1.3 Vérifier qu'aucun test Phase 1 ne régresse après l'ajout de la migration en exécutant `pytest tests/test_startup.py -v` et en corrigeant tout échec
  _Requirements: 9.5_

**✅ Checkpoint 1 : migration appliquée, 12 tests Phase 1 toujours verts**

---

### Vague 2 — Service IA et client Ollama

- [x] 2.1 Créer `services/ai_service.py` — classe `OllamaClient` : `__init__(base_url, timeout)`, `is_available() -> bool` (GET `/api/tags`, retourne False sur toute exception réseau), `list_models() -> list[str]`, `chat(model, messages, temperature) -> str`
  _Requirements: 2.1, 2.3, 2.5_

- [x] 2.2 Créer `ContextManager` dans `services/ai_service.py` : `build(history, system_prompt) -> list[dict]` — fenêtre glissante `MAX_MESSAGES` (défaut 10), estimation tokens (4 chars = 1 token), troncature si dépassement `MAX_TOKENS_ESTIMATE` (défaut 4096)
  _Requirements: 6.1, 6.2, 6.3_

- [x] 2.3 Créer `AIService` dans `services/ai_service.py` avec toutes les méthodes publiques : `get_status()`, `get_config()`, `save_config()`, `list_conversations()`, `create_conversation()`, `get_conversation()`, `rename_conversation()`, `delete_conversation()`, `get_messages()`, `send_message()`
  _Requirements: 2.2, 3.5, 4.1, 4.2, 4.5, 5.1, 5.3, 5.4, 5.5, 8.4, 8.5_

- [ ] 2.4 Implémenter le mode dégradé dans `AIService.send_message()` : Ollama absent → `{"error": True, "code": "ollama_unavailable", "content": ""}` ; aucun modèle → `{"error": True, "code": "no_model_installed", "content": ""}` ; ne jamais simuler une réponse IA
  _Requirements: 3.1, 3.2, 3.3, 3.4_

**✅ Checkpoint 2 : service IA complet avec mode dégradé implémenté**

---

### Vague 3 — Tests automatisés sans Ollama

- [ ] 3.1 Créer `tests/test_ai.py` — classe `TestOllamaClient` (3 tests avec `monkeypatch`) : `test_is_available_true`, `test_is_available_false_on_connection_error`, `test_list_models_returns_names`
  _Requirements: 9.1, 9.2_

- [ ] 3.2 Ajouter dans `tests/test_ai.py` — classe `TestContextManager` (3 tests) : `test_build_respects_max_messages`, `test_system_prompt_prepended`, `test_token_truncation`
  _Requirements: 9.1, 9.2_

- [ ] 3.3 Ajouter dans `tests/test_ai.py` — classe `TestAIService` (5 tests) : `test_create_and_list_conversation`, `test_delete_conversation_cascades_messages`, `test_send_message_persists_user_message`, `test_send_message_degraded_ollama_unavailable`, `test_send_message_degraded_no_model`
  _Requirements: 9.1, 9.2, 9.4_

- [ ] 3.4 Exécuter `pytest tests/ -v` et vérifier 0 échec sur l'ensemble (12 tests Phase 1 + 11 tests Phase 2)
  _Requirements: 9.5_

**✅ Checkpoint 3 : 23 tests passent sans Ollama installé**

---

### Vague 4 — Routes Flask et intégration

- [ ] 4.1 Créer `routes/ai.py` — blueprint `ai_bp` avec toutes les routes : `GET /ai`, `GET /api/ai/status`, `GET/POST /api/ai/conversations`, `GET/PUT/DELETE /api/ai/conversations/<id>`, `POST /api/ai/chat`, `GET/POST /ai/config`
  _Requirements: 2.2, 3.5, 5.1, 5.2, 5.3, 5.4, 5.5, 7.1, 8.1_

- [ ] 4.2 Enregistrer `ai_bp` dans `app.py` : ajouter `from routes.ai import ai_bp` et `app.register_blueprint(ai_bp)` juste après le blueprint `health_bp` existant, sans supprimer aucune route Phase 1
  _Requirements: 7.1_

- [ ] 4.3 Ajouter dans `tests/test_ai.py` — classe `TestAIRoutes` (4 tests) : `test_ai_page_returns_200`, `test_status_endpoint_structure`, `test_chat_endpoint_degraded_returns_error_json`, `test_create_conversation_returns_id`
  _Requirements: 9.3, 9.4_

- [ ] 4.4 Exécuter `pytest tests/ -v` et vérifier 0 régression Phase 1 sur 27 tests au total
  _Requirements: 9.5_

**✅ Checkpoint 4 : toutes les routes répondent, 27 tests verts**

---

### Vague 5 — Interface utilisateur

- [ ] 5.1 Créer `templates/ai.html` : étend `base.html`, zone d'historique des messages avec défilement automatique, champ de saisie (Entrée = envoyer, Shift+Entrée = saut de ligne), bouton Envoyer, badge statut Ollama (vert/rouge), liste des conversations en panneau latéral, titre de conversation modifiable
  _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_

- [ ] 5.2 Créer `templates/ai_config.html` : étend `base.html`, sélecteur de modèle peuplé depuis `/api/ai/status`, curseur température (0.0–2.0, pas 0.1), champ prompt système, sélecteur contexte (1–50 messages), bouton Sauvegarder
  _Requirements: 8.1, 8.2, 8.3_

- [ ] 5.3 Créer `static/js/ai.js` : `fetchStatus()` (polling 30 s, met à jour badge), `loadConversations()`, `selectConversation(id)`, `sendMessage()` (POST, désactive bouton, scroll bas), `renderMessage(role, content, ts)`, `handleEnterKey()`, `showDegradedBanner(code)`
  _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 3.1, 3.2, 7.2, 7.3, 7.4, 7.5, 7.6_

- [ ] 5.4 Ajouter les styles chat dans `static/css/main.css` : `.chat-container`, `.chat-history`, `.bubble-user`, `.bubble-assistant`, `.bubble-timestamp`, `.status-badge`, `.degraded-banner`, `.chat-input-area`
  _Requirements: 7.2, 7.5, 7.6_

- [ ] 5.5 Mettre à jour `templates/base.html` : remplacer `href="#"` du lien « Assistant IA » dans le menu latéral par `href="/ai"`
  _Requirements: 7.1_

- [ ] 5.6 Exécuter `pytest tests/ -v` une dernière fois et confirmer 0 régression
  _Requirements: 9.5_

**✅ Checkpoint 5 final : interface complète, 27 tests verts, Phase 1 intacte**

---

## Notes

- Ne jamais modifier `tests/test_startup.py` ni `tests/conftest.py` — toute fixture partagée de test IA est définie dans `tests/test_ai.py`.
- Les tests Phase 2 réutilisent les fixtures `app` et `client` de `conftest.py` et ajoutent `mock_ollama_available` et `mock_ollama_unavailable` localement dans `test_ai.py`.
- Ollama n'a pas besoin d'être installé pour que les tests passent — tous les appels réseau sont mockés avec `monkeypatch`.
- Pour tester avec un vrai modèle : installer Ollama depuis https://ollama.com, puis `ollama pull llama3.2`.
- Les routes suivent la convention Phase 1 : `{"status": "ok", "data": ...}` / `{"status": "error", "message": "...", "code": "..."}`.
- Clés de config IA dans la table `config` SQLite : `ai_ollama_url`, `ai_selected_model`, `ai_temperature`, `ai_system_prompt`, `ai_context_size`.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0,  "tasks": ["1.1", "1.2"] },
    { "id": 1,  "tasks": ["1.3"] },
    { "id": 2,  "tasks": ["2.1", "2.2"] },
    { "id": 3,  "tasks": ["2.3"] },
    { "id": 4,  "tasks": ["2.4"] },
    { "id": 5,  "tasks": ["3.1", "3.2"] },
    { "id": 6,  "tasks": ["3.3"] },
    { "id": 7,  "tasks": ["3.4"] },
    { "id": 8,  "tasks": ["4.1"] },
    { "id": 9,  "tasks": ["4.2", "4.3"] },
    { "id": 10, "tasks": ["4.4"] },
    { "id": 11, "tasks": ["5.1", "5.2"] },
    { "id": 12, "tasks": ["5.3", "5.4"] },
    { "id": 13, "tasks": ["5.5"] },
    { "id": 14, "tasks": ["5.6"] }
  ]
}
```
