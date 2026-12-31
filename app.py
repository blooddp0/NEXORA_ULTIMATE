"""
app.py — Point d'entrée de NEXORA ULTIMATE 4.0.

Fournit :
- create_app(test_config=None) : factory Flask
- Bloc __main__ pour lancer le serveur en direct
"""

import logging
import logging.handlers
from pathlib import Path

from flask import Blueprint, Flask, jsonify, render_template, request

import config
from database import get_db, init_db, run_migrations


def create_app(test_config: dict | None = None) -> Flask:
    """Crée et configure l'application Flask.

    Args:
        test_config: Dictionnaire de configuration optionnel appliqué
                     par-dessus la configuration normale (utile pour les tests).

    Returns:
        Instance Flask configurée et prête à être utilisée.
    """
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["DEBUG"] = config.DEBUG
    app.config["TESTING"] = config.TESTING

    if test_config:
        app.config.update(test_config)

    # ------------------------------------------------------------------
    # Synchroniser config.DATABASE_PATH selon la config Flask courante
    # ------------------------------------------------------------------
    db_setting = app.config.get("DATABASE")
    if db_setting == ":memory:":
        # En mode test avec DB en mémoire, on remplace la variable de module
        # pour que get_db() et init_db() (sans argument) l'utilisent aussi.
        config.DATABASE_PATH = ":memory:"  # type: ignore[assignment]
    elif db_setting:
        config.DATABASE_PATH = Path(db_setting)

    # ------------------------------------------------------------------
    # Logging : handler fichier + handler console
    # ------------------------------------------------------------------
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    # Évite d'ajouter des handlers en double si create_app est appelé plusieurs fois
    if not root_logger.handlers:
        # Fichier log uniquement en mode non-test (pas de :memory:)
        if db_setting != ":memory:":
            log_path: Path = config.LOG_PATH
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.handlers.RotatingFileHandler(
                log_path, maxBytes=5_000_000, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    logger = logging.getLogger("nexora.app")
    logger.info("Démarrage de NEXORA ULTIMATE 4.0")

    # ------------------------------------------------------------------
    # Base de données : initialisation + migrations
    # ------------------------------------------------------------------
    db_path_arg: str | None = db_setting if db_setting else None
    with app.app_context():
        db = init_db(db_path=db_path_arg)
        try:
            run_migrations(db)
        finally:
            # En mode :memory:, la connexion est stockée dans flask.g et
            # ne doit pas être fermée ici — elle serait perdue avec toutes
            # les tables. En mode fichier, on peut la fermer normalement.
            if db_setting != ":memory:":
                db.close()

    # ------------------------------------------------------------------
    # Blueprint healthcheck
    # ------------------------------------------------------------------
    health_bp = Blueprint("health", __name__)

    @health_bp.route("/api/health")
    def health():
        return jsonify({"status": "ok", "version": "4.0.0"})

    app.register_blueprint(health_bp)

    # ------------------------------------------------------------------
    # Blueprint principal — route d'accueil
    # ------------------------------------------------------------------
    main_bp = Blueprint("main", __name__)

    @main_bp.route("/")
    def index():
        return render_template("index.html")

    app.register_blueprint(main_bp)

    return app


# ----------------------------------------------------------------------
# Point d'entrée direct
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app = create_app()
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)

