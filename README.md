# NEXORA ULTIMATE 4.0

Application personnelle de gestion intelligente des connaissances.
Interface web locale — toutes les données restent sur votre machine.

## Prérequis

- Windows 11
- Python 3.11 ou supérieur
- pip

## Installation

```bash
pip install -r requirements.txt
```

## Démarrage

```bash
python app.py
```

Ouvrez ensuite http://localhost:5000 dans votre navigateur.

## Structure du projet

```
nexora_ultimate/
├── app.py          # Point d'entrée du serveur Flask
├── config.py       # Configuration (chemins, clé secrète, port)
├── database.py     # Base de données SQLite + migrations
├── routes/         # Routes Flask (une section par fichier)
├── services/       # Logique métier (testable sans Flask)
├── models/         # Classes de données Python
├── static/         # CSS, JS, bibliothèques (Vis.js, Chart.js)
├── templates/      # Pages HTML (Jinja2)
├── plugins/        # Plugins utilisateur
├── data/           # Base de données et sauvegardes (non versionné)
└── tests/          # Tests automatisés (pytest)
```

## Tests

```bash
pytest tests/ -v
pytest --cov=. --cov-report=html tests/   # avec rapport de couverture
```

## Phases de développement

| Phase | Contenu | Statut |
|-------|---------|--------|
| 1 | Socle (Flask + SQLite + tests) | ✅ |
| 2 | Gestion des notes (CRUD) | 🔜 |
| 3 | Recherche intelligente | 🔜 |
| 4 | Graphe de connaissances | 🔜 |
| 5 | Assistant IA local | 🔜 |
| 6 | Tableau de bord analytique | 🔜 |
| 7 | Sauvegarde et sécurité | 🔜 |
| 8 | Plugins et finalisation | 🔜 |
