# Implementation Plan

## Overview

Le développement est découpé en 8 phases, chacune livrant une version fonctionnelle et testable. Chaque phase s'appuie sur la précédente. Ne commencez jamais la phase N+1 avant que les tests de la phase N passent.

---

## Tasks

### Phase 1 — Socle du projet

- [x] 1.1 Créer la structure de répertoires du projet (`app.py`, `config.py`, `database.py`, `routes/`, `services/`, `models/`, `static/`, `templates/`, `data/`, `tests/`)
  _Requirements: 2.1_

- [x] 1.2 Créer `config.py` avec les chemins par défaut (DB, sauvegardes, logs, plugins) et une clé secrète Flask générée aléatoirement au premier démarrage
  _Requirements: 2.1, 8.1_

- [x] 1.3 Créer `database.py` : connexion SQLite, gestionnaire de contexte transactionnel, fonction `init_db()` créant toutes les tables (notes, tags, note_tags, links, notes_fts, note_embeddings, config, plugins, schema_migrations)
  _Requirements: 2.1, 2.2, 2.4_

- [x] 1.4 Implémenter `run_migrations()` dans `database.py` : lire la version courante depuis `schema_migrations`, appliquer les migrations manquantes dans l'ordre
  _Requirements: 2.3_

- [x] 1.5 Créer `app.py` avec la factory `create_app()`, enregistrer un blueprint vide de test, lancer le serveur sur `127.0.0.1:5000`
  _Requirements: 8.1_

- [x] 1.6 Créer `tests/conftest.py` avec les fixtures `app` (DB en mémoire) et `client` (client de test Flask)
  _Requirements: 11.1_

- [x] 1.7 Écrire un test de démarrage vérifiant que `create_app()` réussit et que `init_db()` crée bien toutes les tables attendues
  _Requirements: 2.2, 11.1_

**✅ Checkpoint 1 : `pytest tests/` passe, l'app démarre sur localhost:5000**

---

### Phase 2 — Gestion des notes (CRUD)

- [~] 2.1 Créer `models/note.py` et `models/tag.py` (dataclasses `Note`, `Tag`)
  _Requirements: 1.1_

- [~] 2.2 Implémenter `services/note_service.py` : méthodes `create`, `get`, `update`, `delete`, `list_all` avec validation (titre obligatoire, max 200 caractères)
  _Requirements: 1.2, 1.3, 1.4, 1.5, 1.6_

- [~] 2.3 Créer `routes/notes.py` (blueprint `/notes`, `/api/notes`) : routes GET liste, POST création, GET détail, PUT modification, DELETE suppression ; retourner JSON `{"status": "ok/error", ...}`
  _Requirements: 1.2, 1.3, 1.4, 1.5, 1.6, 1.7_

- [~] 2.4 Créer `templates/base.html` avec menu latéral (liens vers toutes les sections) et support thème clair/sombre via variables CSS
  _Requirements: 9.1, 9.4_

- [~] 2.5 Créer `templates/notes.html` : liste des notes + formulaire de création/modification + boîte de dialogue de confirmation de suppression
  _Requirements: 1.1, 9.5_

- [~] 2.6 Créer `static/js/api.js` : wrapper `fetch()` avec affichage automatique du spinner pour toute opération > 500 ms, et `static/js/ui.js` : toggle thème clair/sombre, lecture/écriture dans `localStorage`, appel `POST /api/settings` pour persister le choix côté serveur
  _Requirements: 9.3, 9.4_

- [~] 2.7 Créer `static/css/main.css` : variables CSS `--bg`, `--text`, `--accent` pour thème clair (`[data-theme="light"]`) et sombre (`[data-theme="dark"]`), layout flexbox avec menu latéral fixe, contenu principal sans défilement horizontal à 1280 × 720 px
  _Requirements: 9.2, 9.4_

- [~] 2.8 Écrire `tests/test_notes.py` : tests unitaires `NoteService` (create valide, create titre vide, get inexistant, update, delete, list_all), tests routes HTTP (codes 200/201/400/404)
  _Requirements: 1.2, 1.3, 1.4, 1.5, 1.6, 11.1, 11.2_

- [~] 2.9 Écrire le test de propriété Property 1 (idempotence create/delete) avec `hypothesis`
  _Requirements: 1.2, 1.6_

**✅ Checkpoint 2 : CRUD notes fonctionnel dans le navigateur, tous les tests passent**

---

### Phase 3 — Recherche intelligente

- [~] 3.1 Implémenter `services/search_service.py` méthode `fulltext_search` : requête FTS5 sur `notes_fts`, tri BM25, retour liste de `Note`
  _Requirements: 3.1, 3.5_

- [~] 3.2 Implémenter `rebuild_index()` dans `SearchService` : resynchroniser `notes_fts` depuis la table `notes`
  _Requirements: 3.4_

- [~] 3.3 Appeler `rebuild_index()` depuis `NoteService` après chaque création, modification et suppression
  _Requirements: 3.4_

- [~] 3.4 Implémenter `filter_by_tag()` dans `SearchService` : jointure `notes → note_tags → tags`
  _Requirements: 3.2_

- [~] 3.5 Implémenter `semantic_search()` dans `SearchService` : encoder la requête avec `sentence-transformers/all-MiniLM-L6-v2`, calculer la similarité cosinus avec numpy contre tous les embeddings stockés, retourner top-k
  _Requirements: 3.1_

- [~] 3.6 Calculer et stocker l'embedding dans `note_embeddings` lors de chaque création/modification de note
  _Requirements: 3.4_

- [~] 3.7 Créer `routes/search.py` : route GET `/api/search?q=...&tag=...` (plein texte + filtre tag) et GET `/api/search/semantic?q=...`
  _Requirements: 3.1, 3.2_

- [~] 3.8 Créer `templates/search.html` : barre de recherche, filtre par tag, liste de résultats, message « Aucune note trouvée » si vide
  _Requirements: 3.3_

- [~] 3.9 Écrire `tests/test_search.py` : recherche qui trouve, recherche sans résultat, filtre par tag, recherche sémantique sur données connues, performance (< 2 s sur 1 000 notes générées)
  _Requirements: 3.1, 3.2, 3.3, 3.5, 11.1_

- [~] 3.10 Écrire le test de propriété Property 2 (toute note créée est retrouvable par son titre)
  _Requirements: 3.1, 3.4_

**✅ Checkpoint 3 : La recherche retourne des résultats pertinents dans le navigateur**

---

### Phase 4 — Graphe de connaissances

- [~] 4.1 Créer `models/link.py` (dataclass `Link`)
  _Requirements: 4.2_

- [~] 4.2 Implémenter `services/graph_service.py` : `add_link`, `remove_link`, `get_neighbors`, `get_full_graph`, `get_local_graph` (voisins directs quand > 500 nœuds)
  _Requirements: 4.2, 4.3, 4.5_

- [~] 4.3 Créer `routes/graph.py` : GET `/api/graph` (JSON `{nodes, edges}`), POST `/api/graph/links`, DELETE `/api/graph/links`
  _Requirements: 4.1, 4.2, 4.3_

- [~] 4.4 Copier Vis.js dans `static/vendor/` et créer `static/js/graph.js` : initialiser le réseau Vis.js, gérer le clic sur un nœud (afficher titre + début contenu), appeler l'API pour créer/supprimer des liens
  _Requirements: 4.1, 4.4_

- [~] 4.5 Créer `templates/graph.html` intégrant la vue Vis.js
  _Requirements: 4.1_

- [~] 4.6 Écrire `tests/test_graph.py` : add_link, remove_link, contrainte note_a < note_b, get_neighbors, get_local_graph (limite 500 nœuds), tests routes HTTP
  _Requirements: 4.2, 4.3, 4.5, 11.1, 11.2_

- [~] 4.7 Écrire le test de propriété Property 3 (intégrité référentielle : supprimer une note supprime ses liens)
  _Requirements: 1.6, 4.3_

**✅ Checkpoint 4 : Le graphe s'affiche et les liens se créent dans le navigateur**

---

### Phase 5 — Assistant IA local

- [~] 5.1 Implémenter `services/ai_service.py` méthode `answer` en mode basique : appeler `SearchService.semantic_search`, construire un résumé des extraits pertinents, retourner `{"answer": str, "sources": list[Note], "found": bool}`
  _Requirements: 5.1, 5.3, 5.4_

- [~] 5.2 Ajouter dans `AIService` la détection du mode LLM Ollama : si l'URL Ollama est configurée, envoyer le contexte + la question au modèle local et retourner la réponse générée
  _Requirements: 5.2_

- [~] 5.3 Créer `routes/ai.py` : POST `/api/ai/ask` retournant `{"answer", "sources", "found"}`
  _Requirements: 5.1_

- [~] 5.4 Créer `templates/ai.html` : zone de saisie, bouton Envoyer, zone de réponse avec sources citées en liens cliquables, spinner pendant la génération (utilise `api.js` existant)
  _Requirements: 5.3, 5.5_

- [~] 5.5 Écrire `tests/test_ai.py` : réponse trouvée avec sources, cas sans résultat (réponse `found: false`), réponse avec Ollama désactivé
  _Requirements: 5.1, 5.4, 11.1_

**✅ Checkpoint 5 : L'assistant répond aux questions et cite les notes sources**

---

### Phase 6 — Tableau de bord analytique

- [~] 6.1 Implémenter `services/dashboard_service.py` : `get_stats()` retournant totaux (notes, tags, liens), top 10 tags, activité par semaine sur 12 semaines, 5 notes récentes
  _Requirements: 6.1, 6.2, 6.3, 6.5_

- [~] 6.2 Créer `routes/dashboard.py` : GET `/api/dashboard/stats` (JSON)
  _Requirements: 6.4_

- [~] 6.3 Copier Chart.js dans `static/vendor/` et créer `static/js/dashboard.js` : graphique en barres (activité hebdo) et liste top tags avec Chart.js
  _Requirements: 6.2, 6.3_

- [~] 6.4 Créer `templates/dashboard.html` : compteurs, graphiques, liste des notes récentes
  _Requirements: 6.1, 6.5_

- [~] 6.5 Écrire des tests vérifiant que `get_stats()` retourne les bonnes valeurs sur un jeu de données connu et que la route répond en < 3 s sur 1 000 notes
  _Requirements: 6.4, 11.1_

**✅ Checkpoint 6 : Le tableau de bord affiche des statistiques correctes**

---

### Phase 7 — Sauvegarde, restauration et sécurité

- [~] 7.1 Implémenter `services/backup_service.py` : `create_backup` (copie SQLite + chiffrement AES-256-GCM avec pycryptodome), `restore_backup` (vérification intégrité SQLite avant remplacement), `list_backups`, `rotate_backups` (garder les 10 plus récentes)
  _Requirements: 7.1, 7.2, 7.4_

- [~] 7.2 Ajouter dans `BackupService` la planification APScheduler pour sauvegardes automatiques quotidiennes/hebdomadaires/désactivées, configurables depuis la table `config`
  _Requirements: 7.5_

- [~] 7.3 Créer `routes/backup.py` : POST `/api/backup/create`, POST `/api/backup/restore`, GET `/api/backup/list`
  _Requirements: 7.3_

- [~] 7.4 Créer `templates/backup.html` : liste des sauvegardes disponibles, bouton Créer, bouton Restaurer avec confirmation obligatoire, sélecteur de fréquence automatique
  _Requirements: 7.1, 7.3, 9.5_

- [~] 7.5 Implémenter `services/auth_service.py` : `set_password` (hash bcrypt coût 12), `verify_password`, `is_session_valid` (expiration 30 min), décorateur `@login_required`
  _Requirements: 8.2, 8.4, 8.5_

- [~] 7.6 Créer `routes/auth.py` : GET/POST `/login`, POST `/logout`, appliquer `@login_required` sur toutes les routes existantes
  _Requirements: 8.2, 8.5_

- [~] 7.7 Créer `templates/login.html` et `templates/settings.html` : formulaire mot de passe, options chiffrement, sélecteur de thème, fréquence de sauvegarde
  _Requirements: 8.2, 9.4_

- [~] 7.8 Écrire `tests/test_backup.py` : create_backup, restore_backup, rotation (Property 4), fichier corrompu → erreur sans modification de la DB, chiffrement/déchiffrement cohérent
  _Requirements: 7.1, 7.2, 7.4, 11.3_

- [~] 7.9 Écrire `tests/test_auth.py` : set_password, verify_password (bon/mauvais), hash ≠ mot de passe (Property 5), expiration session, routes protégées redirigent vers login
  _Requirements: 8.2, 8.4, 8.5, 11.1_

- [~] 7.10 Écrire le test de propriété Property 4 (rotation sauvegardes ≤ 10) avec `hypothesis`
  _Requirements: 7.2_

- [~] 7.11 Écrire le test de propriété Property 5 (hash ≠ mot de passe) avec `hypothesis`
  _Requirements: 8.4_

**✅ Checkpoint 7 : Sauvegarde, restauration et authentification fonctionnels**

---

### Phase 8 — Plugins, polish et tests finaux

- [~] 8.1 Créer `models/plugin_manifest.py` et l'interface abstraite `NexoraPlugin` + `NexoraAPI` dans `services/plugin_service.py`
  _Requirements: 10.1, 10.4_

- [~] 8.2 Implémenter `PluginService` : `discover` (scan `plugins/` pour `manifest.json`), `load` (import dynamique isolé dans son propre espace de noms, `on_load` dans try/except), `unload` (`on_unload` + retrait du registre)
  _Requirements: 10.2, 10.3, 10.5_

- [~] 8.3 Créer `routes/plugins.py` : GET `/plugins`, POST `/api/plugins/<id>/enable`, POST `/api/plugins/<id>/disable`
  _Requirements: 10.2, 10.5_

- [~] 8.4 Créer `templates/plugins.html` : liste des plugins avec statut activé/désactivé, bouton activer/désactiver
  _Requirements: 10.2, 10.5_

- [~] 8.5 Créer un plugin d'exemple dans `plugins/example_plugin/` implémentant `NexoraPlugin` (affiche un message dans les logs)
  _Requirements: 10.1_

- [~] 8.6 Écrire `tests/test_plugins.py` : discover trouve les plugins, load réussit sur un plugin valide, plugin qui plante → désactivé + erreur loguée + app continue, unload retire le plugin du registre
  _Requirements: 10.2, 10.3, 10.5, 11.1_

- [~] 8.7 Créer `requirements.txt` listant toutes les dépendances avec leurs versions minimales : `flask`, `flask-session`, `sentence-transformers`, `numpy`, `pycryptodome`, `bcrypt`, `apscheduler`, `pytest`, `pytest-cov`, `hypothesis`
  _Requirements: 2.2_

- [~] 8.8 Écrire un test CSS/layout vérifiant que chaque page HTML générée ne contient pas de style `overflow-x: scroll` ni d'éléments avec une largeur fixe > 1280 px ; ajouter ce test à `tests/test_ui.py`
  _Requirements: 9.2_

- [~] 8.9 Ajouter un gestionnaire Flask 404 et 500 retournant des pages d'erreur cohérentes avec le design
  _Requirements: 9.1_

- [~] 8.10 Exécuter `pytest --cov=. --cov-report=html tests/` et vérifier que la couverture globale atteint ≥ 70 % sur les services et les routes
  _Requirements: 11.4, 11.5_

- [~] 8.11 Créer `README.md` à la racine : instructions d'installation (`pip install -r requirements.txt`), démarrage (`python app.py`), structure du projet expliquée en termes simples pour un débutant
  _Requirements: 2.2_

**✅ Checkpoint 8 final : Toutes les fonctionnalités opérationnelles, couverture ≥ 70 %, README présent**

---

## Notes

- Chaque phase doit être entièrement verte (tous les tests passent) avant de passer à la suivante.
- Les phases 3 et 4 (Recherche + Graphe) peuvent être développées en parallèle si deux sessions de travail sont disponibles ; sinon, faites-les en séquence.
- Les phases 5 et 6 (IA + Tableau de bord) peuvent également être parallélisées.
- Pour installer les dépendances après création du `requirements.txt` (tâche 8.7) : `pip install -r requirements.txt`. Pour une installation immédiate dès la phase 1 : `pip install flask flask-session sentence-transformers numpy pycryptodome bcrypt apscheduler pytest pytest-cov hypothesis`.
- Le modèle `all-MiniLM-L6-v2` (~80 Mo) est téléchargé automatiquement par `sentence-transformers` lors du premier démarrage. Une connexion internet est nécessaire une seule fois.
- Pour démarrer l'application : `python app.py` puis ouvrir `http://localhost:5000` dans le navigateur.
- Pour exécuter uniquement les tests de propriété : `pytest tests/ -k "property" --hypothesis-seed=0`.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0,  "tasks": ["1.1", "1.2"] },
    { "id": 1,  "tasks": ["1.3", "1.4"] },
    { "id": 2,  "tasks": ["1.5", "1.6"] },
    { "id": 3,  "tasks": ["1.7"] },
    { "id": 4,  "tasks": ["2.1", "2.2"] },
    { "id": 5,  "tasks": ["2.3", "2.4", "2.5"] },
    { "id": 6,  "tasks": ["2.6", "2.7"] },
    { "id": 7,  "tasks": ["2.8", "2.9"] },
    { "id": 8,  "tasks": ["3.1", "3.2", "4.1", "4.2"] },
    { "id": 9,  "tasks": ["3.3", "3.4", "4.3", "4.4"] },
    { "id": 10, "tasks": ["3.5", "3.6", "4.5"] },
    { "id": 11, "tasks": ["3.7", "3.8", "4.6", "4.7"] },
    { "id": 12, "tasks": ["3.9", "3.10"] },
    { "id": 13, "tasks": ["5.1", "6.1"] },
    { "id": 14, "tasks": ["5.2", "6.2", "6.3"] },
    { "id": 15, "tasks": ["5.3", "5.4", "6.4"] },
    { "id": 16, "tasks": ["5.5", "6.5"] },
    { "id": 17, "tasks": ["7.1", "7.2"] },
    { "id": 18, "tasks": ["7.3", "7.4", "7.5"] },
    { "id": 19, "tasks": ["7.6", "7.7"] },
    { "id": 20, "tasks": ["7.8", "7.9"] },
    { "id": 21, "tasks": ["7.10", "7.11"] },
    { "id": 22, "tasks": ["8.1", "8.2"] },
    { "id": 23, "tasks": ["8.3", "8.4", "8.5"] },
    { "id": 24, "tasks": ["8.6", "8.7", "8.8"] },
    { "id": 25, "tasks": ["8.9", "8.10", "8.11"] }
  ]
}
```
