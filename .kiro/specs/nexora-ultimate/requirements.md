# Requirements Document

## Introduction

NEXORA ULTIMATE 4.0 est une application Python personnelle de gestion intelligente des connaissances. Elle s'adresse à un utilisateur débutant en programmation souhaitant capturer, organiser, rechercher et analyser ses notes, idées et documents sur Windows 11. L'interface est une interface web locale accessible via le navigateur. Toutes les données restent sur la machine de l'utilisateur.

## Glossary

| Terme | Définition |
|---|---|
| **Application** | NEXORA ULTIMATE 4.0 dans sa totalité |
| **Note** | Unité de connaissance saisie par l'utilisateur (texte, titre, tags, date) |
| **Tag** | Étiquette courte associée à une Note pour la catégoriser |
| **Graphe de connaissances** | Représentation visuelle des liens entre Notes |
| **Lien** | Association bidirectionnelle entre deux Notes |
| **Assistante IA** | Module de traitement du langage naturel intégré localement |
| **Mémoire persistante** | Base de données SQLite stockant toutes les données entre les sessions |
| **Index de recherche** | Structure de données permettant la recherche plein texte dans les Notes |
| **Tableau de bord** | Vue synthétique présentant des statistiques sur la base de connaissances |
| **Plugin** | Module tiers chargeable dynamiquement par l'Application |
| **Sauvegarde** | Copie exportée de la Mémoire persistante sous forme de fichier |
| **Restauration** | Remplacement de la Mémoire persistante par une Sauvegarde |
| **Utilisateur** | La personne qui utilise l'Application sur son poste local |
| **Serveur local** | Processus Python servant l'interface web sur localhost |
| **Interface web** | Pages HTML/CSS/JS servies par le Serveur local et affichées dans le navigateur |

---

## Requirements

### Requirement 1: Gestion des notes

**User Story:** En tant qu'utilisateur, je veux créer, lire, modifier et supprimer des notes avec un titre, un contenu et des tags, afin de capturer et organiser mes connaissances.

#### Acceptance Criteria

1.1 THE Application SHALL afficher un formulaire permettant de saisir un titre (obligatoire, max 200 caractères), un contenu (obligatoire) et zéro ou plusieurs tags (séparés par des virgules).

1.2 WHEN l'Utilisateur soumet le formulaire de création avec un titre et un contenu valides, THE Application SHALL enregistrer la Note dans la Mémoire persistante et afficher un message de confirmation.

1.3 WHEN l'Utilisateur soumet le formulaire de création avec un titre manquant ou vide, THE Application SHALL afficher un message d'erreur et ne pas enregistrer la Note.

1.4 WHEN l'Utilisateur ouvre une Note existante, THE Application SHALL afficher son titre, son contenu, ses tags et sa date de dernière modification.

1.5 WHEN l'Utilisateur modifie une Note et sauvegarde, THE Application SHALL mettre à jour la Note dans la Mémoire persistante et enregistrer la nouvelle date de modification.

1.6 WHEN l'Utilisateur demande la suppression d'une Note, THE Application SHALL demander une confirmation avant de supprimer définitivement la Note et tous ses Liens associés.

1.7 IF la Mémoire persistante est inaccessible en écriture, THEN THE Application SHALL afficher un message d'erreur explicite et ne pas perdre les données saisies.

---

### Requirement 2: Mémoire persistante SQLite

**User Story:** En tant qu'utilisateur, je veux que toutes mes données soient conservées entre les sessions, afin de ne jamais perdre mon travail.

#### Acceptance Criteria

2.1 THE Application SHALL stocker toutes les Notes, Tags et Liens dans un fichier SQLite unique dont le chemin est configurable.

2.2 WHEN l'Application démarre pour la première fois, THE Application SHALL créer le fichier SQLite et initialiser le schéma de base de données si celui-ci n'existe pas.

2.3 WHEN l'Application démarre avec un fichier SQLite existant, THE Application SHALL appliquer les migrations de schéma manquantes sans perte de données.

2.4 THE Application SHALL utiliser des transactions SQLite pour toute opération d'écriture groupée afin de garantir l'intégrité des données.

2.5 IF une opération d'écriture SQLite échoue, THEN THE Application SHALL annuler la transaction et enregistrer l'erreur dans le journal de l'Application.

---

### Requirement 3: Recherche intelligente

**User Story:** En tant qu'utilisateur, je veux rechercher mes notes par mots-clés, tags ou similarité de contenu, afin de retrouver rapidement l'information dont j'ai besoin.

#### Acceptance Criteria

3.1 WHEN l'Utilisateur saisit un ou plusieurs mots dans la barre de recherche et valide, THE Application SHALL retourner la liste des Notes dont le titre ou le contenu contient au moins un de ces mots, triée par pertinence décroissante.

3.2 WHEN l'Utilisateur filtre par un tag, THE Application SHALL retourner uniquement les Notes associées à ce tag.

3.3 WHEN la recherche ne retourne aucun résultat, THE Application SHALL afficher le message « Aucune note trouvée pour cette recherche. »

3.4 THE Application SHALL mettre à jour l'Index de recherche à chaque création, modification ou suppression de Note.

3.5 WHEN l'Utilisateur effectue une recherche, THE Application SHALL retourner les résultats en moins de 2 secondes pour une base contenant jusqu'à 10 000 Notes.

---

### Requirement 4: Graphe de connaissances

**User Story:** En tant qu'utilisateur, je veux visualiser et créer des liens entre mes notes, afin de faire apparaître les connexions entre mes idées.

#### Acceptance Criteria

4.1 WHEN l'Utilisateur visualise le graphe, THE Application SHALL afficher chaque Note sous forme de nœud et chaque Lien sous forme d'arête dans une vue interactive.

4.2 WHEN l'Utilisateur crée un Lien entre deux Notes depuis l'interface, THE Application SHALL enregistrer ce Lien dans la Mémoire persistante et le faire apparaître immédiatement dans le graphe.

4.3 WHEN l'Utilisateur supprime un Lien, THE Application SHALL supprimer ce Lien de la Mémoire persistante et mettre à jour le graphe.

4.4 WHEN l'Utilisateur clique sur un nœud du graphe, THE Application SHALL afficher le titre et le début du contenu de la Note correspondante.

4.5 IF le graphe contient plus de 500 nœuds, THE Application SHALL n'afficher que les nœuds connectés à la Note sélectionnée et ses voisins directs, afin de maintenir la lisibilité.

---

### Requirement 5: Assistant IA local

**User Story:** En tant qu'utilisateur, je veux poser des questions en langage naturel sur mes notes et recevoir des réponses synthétisées, afin de tirer parti de mes connaissances sans les parcourir manuellement.

#### Acceptance Criteria

5.1 WHEN l'Utilisateur pose une question en langage naturel dans l'interface de l'Assistante IA, THE Application SHALL chercher les Notes les plus pertinentes et générer une réponse synthétisée basée uniquement sur le contenu de ces Notes.

5.2 THE Application SHALL faire fonctionner l'Assistante IA entièrement en local, sans envoyer de données à un service tiers, à moins que l'Utilisateur n'ait explicitement activé une option de connexion externe.

5.3 WHEN l'Assistante IA génère une réponse, THE Application SHALL citer les Notes sources utilisées pour construire cette réponse.

5.4 IF aucune Note pertinente n'est trouvée pour répondre à la question, THEN THE Application SHALL indiquer clairement qu'elle n'a pas trouvé de réponse dans la base de connaissances.

5.5 WHILE l'Assistante IA génère une réponse, THE Application SHALL afficher un indicateur de chargement.

---

### Requirement 6: Tableau de bord analytique

**User Story:** En tant qu'utilisateur, je veux consulter des statistiques sur ma base de connaissances, afin de comprendre comment elle évolue et quels sujets dominent.

#### Acceptance Criteria

6.1 THE Application SHALL afficher sur le Tableau de bord le nombre total de Notes, de Tags distincts et de Liens.

6.2 THE Application SHALL afficher sur le Tableau de bord les 10 tags les plus fréquents sous forme de liste ou de graphique.

6.3 THE Application SHALL afficher sur le Tableau de bord le nombre de Notes créées par semaine sur les 12 dernières semaines sous forme de graphique en barres.

6.4 WHEN l'Utilisateur navigue vers le Tableau de bord, THE Application SHALL calculer et afficher les statistiques actualisées en moins de 3 secondes.

6.5 THE Application SHALL afficher les 5 Notes les plus récemment modifiées sur le Tableau de bord.

---

### Requirement 7: Sauvegarde et restauration

**User Story:** En tant qu'utilisateur, je veux exporter et importer mes données, afin de les protéger et de les transférer si nécessaire.

#### Acceptance Criteria

7.1 WHEN l'Utilisateur déclenche une sauvegarde, THE Application SHALL créer un fichier de Sauvegarde horodaté contenant l'intégralité de la Mémoire persistante dans un répertoire choisi par l'Utilisateur.

7.2 THE Application SHALL conserver automatiquement les 10 dernières Sauvegardes et supprimer les plus anciennes.

7.3 WHEN l'Utilisateur déclenche une restauration en sélectionnant un fichier de Sauvegarde, THE Application SHALL demander une confirmation, remplacer la Mémoire persistante par la Sauvegarde sélectionnée, puis redémarrer le Serveur local.

7.4 IF le fichier de Sauvegarde sélectionné est corrompu ou incompatible, THEN THE Application SHALL afficher un message d'erreur et ne pas modifier la Mémoire persistante en cours.

7.5 THE Application SHALL permettre de planifier des sauvegardes automatiques à une fréquence choisie par l'Utilisateur (quotidienne, hebdomadaire ou désactivée).

---

### Requirement 8: Protection des données

**User Story:** En tant qu'utilisateur, je veux que mes données restent privées et sécurisées, afin d'éviter tout accès non autorisé.

#### Acceptance Criteria

8.1 THE Application SHALL restreindre l'accès à l'Interface web à l'adresse localhost uniquement, sans exposition sur le réseau local ou internet.

8.2 WHERE l'Utilisateur a activé la protection par mot de passe, THE Application SHALL exiger la saisie du mot de passe au démarrage de chaque session dans le navigateur.

8.3 WHERE l'Utilisateur a activé le chiffrement, THE Application SHALL chiffrer le fichier SQLite au repos en utilisant SQLCipher ou une alternative équivalente.

8.4 THE Application SHALL ne jamais enregistrer le mot de passe en clair dans la Mémoire persistante ou dans les fichiers de configuration.

8.5 IF la session de l'Utilisateur est inactive depuis plus de 30 minutes, THEN THE Application SHALL invalider la session et demander une nouvelle authentification.

---

### Requirement 9: Interface web moderne

**User Story:** En tant qu'utilisateur, je veux une interface claire, réactive et facile à utiliser, afin de me concentrer sur mes connaissances plutôt que sur l'outil.

#### Acceptance Criteria

9.1 THE Application SHALL fournir une navigation par menu latéral donnant accès aux sections Notes, Recherche, Graphe, Assistante IA, Tableau de bord, Plugins et Paramètres.

9.2 THE Application SHALL être utilisable sur une résolution d'écran minimale de 1280 × 720 pixels sans barre de défilement horizontale.

9.3 WHEN une opération prend plus de 500 ms, THE Application SHALL afficher un indicateur visuel de chargement.

9.4 THE Application SHALL proposer un thème clair et un thème sombre, mémorisés entre les sessions.

9.5 WHEN l'Utilisateur effectue une action destructrice (suppression, restauration), THE Application SHALL afficher une boîte de dialogue de confirmation avant d'exécuter l'action.

---

### Requirement 10: Architecture de plugins sécurisée

**User Story:** En tant qu'utilisateur, je veux pouvoir étendre l'Application avec des plugins sans compromettre sa stabilité ou sa sécurité, afin d'adapter l'outil à mes besoins futurs.

#### Acceptance Criteria

10.1 THE Application SHALL définir une interface de plugin documentée que tout module Python peut implémenter pour s'enregistrer.

10.2 WHEN l'Utilisateur installe un plugin en déposant son fichier dans le répertoire dédié, THE Application SHALL charger ce plugin au prochain démarrage et l'afficher dans la section Plugins de l'Interface web.

10.3 IF un plugin lève une exception non gérée lors de son chargement ou de son exécution, THEN THE Application SHALL désactiver ce plugin, enregistrer l'erreur dans le journal et continuer à fonctionner normalement.

10.4 THE Application SHALL isoler chaque plugin dans son propre espace de noms afin qu'il ne puisse pas accéder directement aux données internes de l'Application sans passer par l'interface de plugin.

10.5 WHEN l'Utilisateur désactive un plugin depuis l'Interface web, THE Application SHALL décharger ce plugin immédiatement sans redémarrage.

---

### Requirement 11: Tests automatisés

**User Story:** En tant que développeur, je veux un ensemble de tests automatisés couvrant les fonctionnalités principales, afin de détecter les régressions à chaque modification du code.

#### Acceptance Criteria

11.1 THE Application SHALL inclure des tests unitaires couvrant chaque fonction de la couche de données (création, lecture, mise à jour, suppression de Notes, Tags et Liens).

11.2 THE Application SHALL inclure des tests d'intégration vérifiant que les routes HTTP de l'Interface web retournent les codes de statut et les corps de réponse attendus.

11.3 THE Application SHALL inclure des tests vérifiant le bon fonctionnement de la sauvegarde et de la restauration, y compris le cas d'un fichier de Sauvegarde corrompu.

11.4 WHEN la suite de tests est exécutée, THE Application SHALL produire un rapport de couverture de code indiquant le pourcentage de lignes couvertes.

11.5 THE Application SHALL atteindre une couverture de tests d'au moins 70 % sur la couche de données et les routes HTTP.
