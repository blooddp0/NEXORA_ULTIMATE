# Requirements Document

## Introduction

La Phase 2 — AI Core — ajoute un assistant conversationnel intelligent à NEXORA ULTIMATE 4.0. L'assistant fonctionne entièrement en local via Ollama, sans aucune API payante ni envoi de données vers des services tiers. Toutes les conversations sont persistées en SQLite. Quand aucun modèle n'est disponible, l'interface l'indique clairement plutôt que de simuler une réponse. Cette phase s'intègre dans l'architecture Flask + SQLite de la Phase 1 sans modifier aucune fonctionnalité existante.

## Glossary

| Terme | Définition |
|---|---|
| **Conversation** | Séquence de messages échangés entre l'Utilisateur et l'Assistant dans une session identifiée |
| **Message** | Unité élémentaire d'une Conversation : texte, rôle (user/assistant), horodatage |
| **Contexte conversationnel** | Sous-ensemble des Messages récents fourni au modèle IA pour maintenir la cohérence |
| **Ollama** | Serveur local open-source exécutant des modèles LLM sur la machine de l'Utilisateur |
| **Modèle IA** | LLM téléchargé et géré par Ollama (ex. `llama3.2`, `mistral`) |
| **Assistant** | Module logiciel de NEXORA qui interroge Ollama et retourne les réponses |
| **Mémoire persistante** | Base de données SQLite stockant les Conversations et Messages entre les sessions |
| **Statut Ollama** | Indication en temps réel de la disponibilité du serveur Ollama et des modèles installés |
| **Mode dégradé** | Comportement de l'Assistant quand Ollama est absent ou sans modèle installé |

---

## Requirements

### Requirement 1: Assistant conversationnel

**User Story:** En tant qu'utilisateur, je veux converser avec un assistant IA en langage naturel via une interface de chat, afin d'obtenir des réponses contextualisées à mes questions.

#### Acceptance Criteria

1.1 WHEN l'Utilisateur envoie un message dans l'interface de chat, THE Application SHALL transmettre ce message au modèle IA configuré et afficher la réponse dans la même interface.

1.2 WHEN l'Assistant génère une réponse, THE Application SHALL l'afficher de façon progressive (streaming) ou après un délai maximal de 30 secondes.

1.3 WHILE l'Assistant génère une réponse, THE Application SHALL afficher un indicateur de chargement et désactiver le bouton d'envoi.

1.4 WHEN l'Utilisateur envoie un message vide ou composé uniquement d'espaces, THE Application SHALL refuser l'envoi et afficher un message d'erreur dans l'interface.

1.5 THE Application SHALL conserver l'historique visuel de toute la Conversation dans la fenêtre de chat, avec distinction visuelle entre les messages de l'Utilisateur et ceux de l'Assistant.

---

### Requirement 2: Intégration Ollama locale

**User Story:** En tant qu'utilisateur, je veux que l'assistant utilise un modèle IA installé localement via Ollama, afin de préserver la confidentialité de mes données sans dépendre d'un service payant.

#### Acceptance Criteria

2.1 THE Application SHALL communiquer avec Ollama exclusivement via son API HTTP locale (`http://localhost:11434`), sans aucun appel vers un service externe.

2.2 WHEN l'Application démarre, THE Application SHALL vérifier la disponibilité du serveur Ollama et l'existence d'au moins un modèle installé, et stocker ce statut.

2.3 WHEN Ollama est disponible et qu'un modèle est sélectionné, THE Application SHALL envoyer les requêtes au format attendu par l'API Ollama (`/api/chat`).

2.4 THE Application SHALL permettre à l'Utilisateur de configurer l'URL du serveur Ollama (défaut : `http://localhost:11434`) et le modèle à utiliser parmi les modèles disponibles.

2.5 IF Ollama répond avec une erreur HTTP ou un timeout, THEN THE Application SHALL capturer l'erreur, l'enregistrer dans le journal, et retourner un message d'erreur explicite à l'Utilisateur sans planter.

---

### Requirement 3: Mode dégradé honnête

**User Story:** En tant qu'utilisateur, je veux que l'application m'informe clairement quand l'IA est indisponible, afin de ne jamais croire à tort qu'une réponse IA a été générée.

#### Acceptance Criteria

3.1 IF Ollama n'est pas démarré ou inaccessible, THEN THE Application SHALL afficher un message d'état explicite dans l'interface de chat indiquant qu'Ollama n'est pas disponible, et désactiver l'envoi de messages.

3.2 IF Ollama est accessible mais qu'aucun modèle n'est installé, THEN THE Application SHALL afficher un message distinct indiquant qu'aucun modèle n'est installé, avec les instructions pour en installer un (`ollama pull llama3.2`).

3.3 THE Application SHALL NEVER générer une réponse simulée ou fictive prétendant provenir d'un modèle IA quand aucun modèle n'est disponible.

3.4 WHEN l'Utilisateur navigue vers la page de chat alors qu'Ollama est indisponible, THE Application SHALL afficher clairement le statut d'indisponibilité sans redirection ni page d'erreur HTTP 500.

3.5 THE Application SHALL exposer un endpoint `GET /api/ai/status` retournant l'état courant d'Ollama (`{"available": bool, "models": list, "selected_model": str|null}`).

---

### Requirement 4: Mémoire persistante des conversations

**User Story:** En tant qu'utilisateur, je veux que mes conversations soient sauvegardées automatiquement, afin de retrouver mes échanges passés entre les sessions.

#### Acceptance Criteria

4.1 WHEN l'Utilisateur envoie un message, THE Application SHALL enregistrer ce message dans la Mémoire persistante avant de contacter Ollama.

4.2 WHEN l'Assistant retourne une réponse, THE Application SHALL enregistrer ce message de réponse dans la Mémoire persistante immédiatement.

4.3 WHEN l'Utilisateur ouvre une Conversation existante, THE Application SHALL charger et afficher l'intégralité de son historique depuis la Mémoire persistante.

4.4 THE Application SHALL associer chaque Message à une Conversation identifiée par un identifiant unique, un titre optionnel et une date de création.

4.5 IF une écriture en base de données échoue lors de l'enregistrement d'un Message, THEN THE Application SHALL enregistrer l'erreur dans le journal et informer l'Utilisateur sans interrompre l'affichage de la réponse déjà reçue.

---

### Requirement 5: Historique et gestion des conversations

**User Story:** En tant qu'utilisateur, je veux gérer mes conversations passées (liste, renommage, suppression), afin de maintenir un historique organisé.

#### Acceptance Criteria

5.1 THE Application SHALL afficher dans la barre latérale ou dans une liste dédiée toutes les Conversations passées, triées par date de dernière activité décroissante.

5.2 WHEN l'Utilisateur clique sur une Conversation dans la liste, THE Application SHALL charger et afficher l'historique complet de cette Conversation.

5.3 WHEN l'Utilisateur crée une nouvelle Conversation, THE Application SHALL créer une entrée en base de données avec un titre automatique basé sur la date et l'heure (`Conversation du JJ/MM/AAAA HH:MM`).

5.4 WHEN l'Utilisateur renomme une Conversation, THE Application SHALL mettre à jour le titre dans la Mémoire persistante.

5.5 WHEN l'Utilisateur supprime une Conversation, THE Application SHALL demander une confirmation, puis supprimer la Conversation et tous ses Messages associés de la Mémoire persistante.

---

### Requirement 6: Gestion du contexte conversationnel

**User Story:** En tant qu'utilisateur, je veux que l'assistant se souvienne du début de notre échange pour répondre de façon cohérente, sans avoir besoin de tout répéter.

#### Acceptance Criteria

6.1 THE Application SHALL inclure dans chaque requête à Ollama les N derniers Messages de la Conversation en cours (N configurable, défaut : 10).

6.2 THE Application SHALL respecter une limite de tokens de contexte configurable (défaut : 4096 tokens estimés) et tronquer les Messages les plus anciens si nécessaire.

6.3 WHEN l'Utilisateur démarre une nouvelle Conversation, THE Application SHALL initialiser un contexte vide sans aucun Message précédent.

6.4 THE Application SHALL permettre à l'Utilisateur de configurer le nombre de Messages de contexte (entre 1 et 50) depuis la page Paramètres.

---

### Requirement 7: Interface de chat moderne

**User Story:** En tant qu'utilisateur, je veux une interface de chat claire et réactive, afin de converser confortablement avec l'assistant.

#### Acceptance Criteria

7.1 THE Application SHALL fournir une page `/ai` avec une zone d'affichage des messages, un champ de saisie et un bouton Envoyer.

7.2 THE Application SHALL distinguer visuellement les messages de l'Utilisateur (alignés à droite, couleur différente) des messages de l'Assistant (alignés à gauche).

7.3 WHEN un nouveau message est ajouté, THE Application SHALL faire défiler automatiquement la zone de chat vers le bas.

7.4 THE Application SHALL permettre l'envoi d'un message par la touche Entrée (sans Shift) et un saut de ligne par Shift+Entrée.

7.5 THE Application SHALL afficher la date et l'heure de chaque message dans l'interface.

7.6 THE Application SHALL afficher un badge de statut Ollama (vert = disponible, rouge = indisponible) visible en permanence dans l'interface de chat.

---

### Requirement 8: Configuration du modèle IA

**User Story:** En tant qu'utilisateur, je veux configurer le modèle IA et les paramètres de l'assistant depuis l'interface, afin d'adapter le comportement à mes besoins.

#### Acceptance Criteria

8.1 THE Application SHALL permettre de sélectionner le modèle actif parmi la liste des modèles Ollama disponibles, depuis une page de configuration accessible via `/ai/config`.

8.2 THE Application SHALL permettre de configurer la température du modèle (valeur entre 0.0 et 2.0, défaut : 0.7) depuis la page de configuration.

8.3 THE Application SHALL permettre de définir un prompt système personnalisé (instruction donnée à l'IA avant chaque conversation) depuis la page de configuration.

8.4 WHEN l'Utilisateur sauvegarde la configuration, THE Application SHALL persister ces paramètres dans la table `config` de la Mémoire persistante.

8.5 WHEN l'Application démarre, THE Application SHALL charger la configuration sauvegardée et l'appliquer automatiquement.

---

### Requirement 9: Tests automatisés de l'AI Core

**User Story:** En tant que développeur, je veux des tests automatisés couvrant le module AI Core, afin de détecter les régressions sans avoir Ollama installé.

#### Acceptance Criteria

9.1 THE Application SHALL inclure des tests unitaires pour le service IA couvrant : envoi de message, persistance, gestion du contexte, et chaque cas du mode dégradé.

9.2 THE Application SHALL tester le service IA avec un mock d'Ollama (sans requête réseau réelle), afin que les tests passent même sans Ollama installé.

9.3 THE Application SHALL inclure des tests d'intégration Flask vérifiant que les routes `/ai`, `/api/ai/status`, `/api/ai/chat`, `/api/ai/conversations` retournent les codes HTTP et structures JSON attendus.

9.4 THE Application SHALL vérifier par test que le mode dégradé retourne un message d'erreur structuré (jamais une simulation de réponse IA) quand Ollama est indisponible.

9.5 WHEN la suite de tests est exécutée, THE Application SHALL maintenir la couverture globale existante (≥ 70 %) et ne faire échouer aucun test de la Phase 1.
