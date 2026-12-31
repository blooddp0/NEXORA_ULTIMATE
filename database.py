"""
database.py — Couche d'accès SQLite pour NEXORA ULTIMATE 4.0.

Fournit :
- get_db()          : ouvre une connexion SQLite configurée
- transaction(conn) : gestionnaire de contexte transactionnel
- init_db()         : crée le schéma complet (toutes les tables)
- run_migrations()  : applique les migrations de schéma manquantes
"""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import config

logger = logging.getLogger("nexora.database")


# ---------------------------------------------------------------------------
# Connexion
# ---------------------------------------------------------------------------

def get_db(db_path: str | None = None) -> sqlite3.Connection:
    """Retourne une connexion SQLite.

    Parameters
    ----------
    db_path : str, optional
        Chemin vers le fichier SQLite, ``":memory:"`` pour une base en mémoire,
        ou ``None`` pour utiliser ``config.DATABASE_PATH``.

    Paramètres appliqués :
    - row_factory = sqlite3.Row  : accès aux colonnes par nom
    - PRAGMA foreign_keys = ON   : intégrité référentielle active

    En mode `:memory:` dans un contexte Flask, la connexion est mise en cache
    dans ``app.extensions["_nexora_db"]`` afin d'éviter la perte du schéma
    entre deux appels (une base SQLite en mémoire est détruite dès que toutes
    ses connexions sont fermées).
    """
    path = db_path if db_path is not None else config.DATABASE_PATH

    # En mode :memory: à l'intérieur d'un contexte Flask, réutilise
    # la même connexion stockée dans app.extensions pour toute la durée
    # de vie de l'application de test.
    if str(path) == ":memory:":
        try:
            from flask import current_app
            ext = current_app.extensions
            if "_nexora_db" not in ext:
                conn = sqlite3.connect(":memory:", check_same_thread=False)
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                ext["_nexora_db"] = conn
            return ext["_nexora_db"]
        except RuntimeError:
            # Pas de contexte Flask actif (ex. : test unitaire hors Flask)
            pass

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Gestionnaire de contexte transactionnel
# ---------------------------------------------------------------------------

@contextmanager
def transaction(conn: sqlite3.Connection):
    """Gestionnaire de contexte transactionnel avec support des transactions imbriquees.

    Usage :
        with transaction(conn):
            conn.execute(...)

    Comportement :
    - Si aucune transaction n'est active (in_transaction=False) : BEGIN / COMMIT ou ROLLBACK.
    - Si une transaction est deja active : SAVEPOINT sp_N / RELEASE ou ROLLBACK TO sp_N.
      Cela permet les transactions imbriquees sans lever "cannot start a transaction
      within a transaction".
    - En cas d'exception : annulation + log, puis re-leve l'exception.
    """
    import uuid
    if conn.in_transaction:
        sp = f"sp_{uuid.uuid4().hex[:8]}"
        conn.execute(f"SAVEPOINT {sp}")
        try:
            yield conn
        except Exception as exc:
            conn.execute(f"ROLLBACK TO {sp}")
            conn.execute(f"RELEASE {sp}")
            logger.error("Savepoint %s annule suite a une erreur : %s", sp, exc, exc_info=True)
            raise
        else:
            conn.execute(f"RELEASE {sp}")
    else:
        conn.execute("BEGIN")
        try:
            yield conn
        except Exception as exc:
            conn.execute("ROLLBACK")
            logger.error("Transaction annulee suite a une erreur : %s", exc, exc_info=True)
            raise
        else:
            conn.execute("COMMIT")


# ---------------------------------------------------------------------------
# Initialisation du schéma
# ---------------------------------------------------------------------------

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL CHECK(length(title) <= 200),
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tags (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT    NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS note_tags (
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (note_id, tag_id)
);

CREATE TABLE IF NOT EXISTS links (
    note_a INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    note_b INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    CHECK(note_a < note_b),
    PRIMARY KEY (note_a, note_b)
);

CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title,
    content,
    content='notes',
    content_rowid='id'
);

CREATE TABLE IF NOT EXISTS note_embeddings (
    note_id   INTEGER PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
    embedding BLOB    NOT NULL,
    model_ver TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS config (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plugins (
    id      TEXT    PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 1,
    version TEXT
);

CREATE TABLE IF NOT EXISTS schema_migrations (
    version    INTEGER PRIMARY KEY,
    applied_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


def init_db(db_path: str | None = None) -> sqlite3.Connection:
    """Crée toutes les tables du schéma si elles n'existent pas encore.

    Parameters
    ----------
    db_path : str, optional
        Chemin vers le fichier SQLite, ou ``":memory:"`` pour une base en
        mémoire.  Si ``None``, utilise ``config.DATABASE_PATH``.

    Utilise executescript() qui gère sa propre transaction implicite.
    Le fichier SQLite (et ses répertoires parents) est créé si nécessaire.

    Returns
    -------
    sqlite3.Connection
        Connexion ouverte après l'initialisation du schéma.
        En mode :memory: dans un contexte Flask, retourne la connexion
        partagée stockée dans flask.g (ne pas la fermer manuellement).
    """
    path = db_path if db_path is not None else config.DATABASE_PATH

    # S'assurer que le répertoire de la base existe (sauf pour :memory:)
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = get_db(db_path=db_path)
    conn.executescript(_SCHEMA_SQL)
    logger.info("Schéma de base de données initialisé : %s", path)
    return conn


# ---------------------------------------------------------------------------
# Migrations de schéma
# ---------------------------------------------------------------------------

# Liste ordonnée des migrations futures.
# Chaque entrée est un tuple (version: int, sql: str).
# Exemple :
#   (1, "ALTER TABLE notes ADD COLUMN summary TEXT;")
MIGRATIONS: list[tuple[int, str]] = [
    (1, """
CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL DEFAULT 'Nouvelle conversation',
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT    NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content         TEXT    NOT NULL,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_messages_conv
    ON messages(conversation_id, created_at);
"""),
]


def run_migrations(conn: sqlite3.Connection) -> None:
    """Applique les migrations de schéma manquantes dans l'ordre.

    Lit la version maximale déjà appliquée depuis la table
    schema_migrations (0 si la table est vide), puis exécute dans
    l'ordre toutes les migrations dont le numéro de version est
    supérieur à la version courante.

    Chaque migration est exécutée dans sa propre transaction ; en cas
    d'échec, la transaction est annulée et l'exception est propagée.
    """
    cur = conn.execute("SELECT MAX(version) FROM schema_migrations")
    row = cur.fetchone()
    current = row[0] if row[0] is not None else 0

    for version, sql in MIGRATIONS:
        if version > current:
            logger.info("Application de la migration v%d…", version)
            # executescript() émet un COMMIT implicite avant d'exécuter le SQL,
            # ce qui est incompatible avec un BEGIN explicite de transaction().
            # On l'appelle donc hors de transaction(), puis on enregistre la version
            # dans une transaction séparée.
            conn.executescript(sql)
            with transaction(conn):
                conn.execute(
                    "INSERT INTO schema_migrations (version) VALUES (?)", (version,)
                )
            logger.info("Migration v%d appliquée avec succès.", version)
