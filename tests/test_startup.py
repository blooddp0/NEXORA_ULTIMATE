"""Tests de démarrage — Phase 1 (Requirements 2.2, 11.1)"""
import pytest
from app import create_app
from database import get_db, init_db

EXPECTED_TABLES = {
    "notes", "tags", "note_tags", "links",
    "note_embeddings", "config", "plugins", "schema_migrations"
}


class TestAppStartup:
    def test_create_app_returns_flask_app(self, app):
        """create_app() doit retourner une instance Flask valide."""
        from flask import Flask
        assert isinstance(app, Flask)

    def test_app_is_in_testing_mode(self, app):
        """L'app de test doit avoir TESTING=True."""
        assert app.config["TESTING"] is True

    def test_health_endpoint_returns_200(self, client):
        """GET /api/health doit retourner 200 et status=ok."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "ok"
        assert data["version"] == "4.0.0"


    def test_homepage_returns_200(self, client):
        """GET / doit retourner HTTP 200 et contenir le mot NEXORA."""
        response = client.get("/")
        assert response.status_code == 200
        assert b"NEXORA" in response.data


class TestDatabaseInit:
    def test_all_tables_created(self, app):
        """init_db() doit créer toutes les tables attendues."""
        with app.app_context():
            db = get_db()
            cur = db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = {row["name"] for row in cur.fetchall()}
            db.close()
        assert EXPECTED_TABLES.issubset(tables), (
            f"Tables manquantes : {EXPECTED_TABLES - tables}"
        )

    def test_foreign_keys_enabled(self, app):
        """PRAGMA foreign_keys doit être activé."""
        with app.app_context():
            db = get_db()
            cur = db.execute("PRAGMA foreign_keys")
            enabled = cur.fetchone()[0]
            db.close()
        assert enabled == 1

    def test_migrations_table_exists(self, app):
        """La table schema_migrations doit exister."""
        with app.app_context():
            db = get_db()
            cur = db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
            )
            row = cur.fetchone()
            db.close()
        assert row is not None

    def test_run_migrations_is_idempotent(self, app):
        """Appeler run_migrations() deux fois ne doit pas lever d'exception."""
        from database import run_migrations
        with app.app_context():
            db = get_db()
            run_migrations(db)  # deuxième appel
            db.close()

class TestDatabaseBehavior:
    """Tests supplementaires couvrant les comportements SQLite identifies lors de l audit."""

    def test_transaction_rollback(self, app):
        """Un rollback dans transaction() ne doit pas modifier la DB."""
        from database import get_db, transaction
        with app.app_context():
            db = get_db()
            count_before = db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            try:
                with transaction(db):
                    db.execute("INSERT INTO notes (title, content) VALUES (?,?)",
                               ("Rollback test", "x"))
                    raise ValueError("erreur simulee")
            except ValueError:
                pass
            count_after = db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        assert count_before == count_after, (
            f"Le rollback n a pas fonctionne : {count_before} -> {count_after}"
        )

    def test_delete_cascade(self, app):
        """Supprimer une note doit supprimer ses note_tags et ses liens en cascade."""
        from database import get_db, transaction
        with app.app_context():
            db = get_db()
            with transaction(db):
                db.execute("INSERT INTO notes (title, content) VALUES (?,?)", ("Note A", "contenu A"))
                db.execute("INSERT INTO notes (title, content) VALUES (?,?)", ("Note B", "contenu B"))
            id_a = db.execute("SELECT id FROM notes WHERE title='Note A'").fetchone()[0]
            id_b = db.execute("SELECT id FROM notes WHERE title='Note B'").fetchone()[0]
            with transaction(db):
                db.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", ("cascade-test",))
                tag_id = db.execute("SELECT id FROM tags WHERE name='cascade-test'").fetchone()[0]
                db.execute("INSERT INTO note_tags (note_id, tag_id) VALUES (?,?)", (id_a, tag_id))
                db.execute("INSERT INTO links (note_a, note_b) VALUES (?,?)", (id_a, id_b))
            with transaction(db):
                db.execute("DELETE FROM notes WHERE id=?", (id_a,))
            nt = db.execute("SELECT COUNT(*) FROM note_tags WHERE note_id=?", (id_a,)).fetchone()[0]
            lk = db.execute(
                "SELECT COUNT(*) FROM links WHERE note_a=? OR note_b=?", (id_a, id_a)
            ).fetchone()[0]
        assert nt == 0, f"note_tags non supprimes ({nt} restants)"
        assert lk == 0, f"links non supprimes ({lk} restants)"

    def test_title_length_constraint(self, app):
        """Un titre de plus de 200 caracteres doit etre rejete par SQLite."""
        import sqlite3
        from database import get_db, transaction
        with app.app_context():
            db = get_db()
            with pytest.raises((sqlite3.IntegrityError, sqlite3.OperationalError)):
                with transaction(db):
                    db.execute(
                        "INSERT INTO notes (title, content) VALUES (?,?)",
                        ("x" * 201, "contenu")
                    )

    def test_unknown_route_returns_404(self, client):
        """Une route inexistante doit retourner HTTP 404."""
        response = client.get("/cette-page-nexiste-pas")
        assert response.status_code == 404