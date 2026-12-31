"""
services/ai_service.py — Module IA de NEXORA ULTIMATE 4.0.

Architecture :
  OllamaClient   : client HTTP vers le serveur Ollama local
  ContextManager : construit la fenêtre de contexte conversationnel
  AIService      : point d'entrée unique, orchestre les deux classes ci-dessus
"""
from __future__ import annotations

import logging
import requests

logger = logging.getLogger("nexora.ai")

DEFAULT_OLLAMA_URL   = "http://localhost:11434"
DEFAULT_MODEL        = "qwen2.5:3b"
DEFAULT_TIMEOUT      = 30          # secondes


class OllamaClient:
    """Client HTTP vers le serveur Ollama local.

    Toutes les méthodes retournent des valeurs sûres (jamais d'exception
    non gérée) : les erreurs réseau sont attrapées et loguées.
    """

    def __init__(self, base_url: str = DEFAULT_OLLAMA_URL, timeout: int = DEFAULT_TIMEOUT) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout  = timeout

    def is_available(self) -> bool:
        """Vérifie que le serveur Ollama répond.

        Fait un GET /api/tags avec un timeout court (3 s).
        Retourne False sur toute exception (ConnectionError, Timeout, etc.).
        Ne lève jamais d'exception.
        """
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """Retourne la liste des noms de modèles installés dans Ollama.

        Retourne une liste vide si Ollama est indisponible ou si aucun
        modèle n'est installé.
        """
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception as exc:
            logger.warning("Impossible de lister les modèles Ollama : %s", exc)
            return []

    def chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> str:
        """Envoie une conversation à Ollama et retourne la réponse texte.

        Parameters
        ----------
        model       : nom du modèle Ollama (ex. "qwen2.5:3b")
        messages    : liste de dicts {"role": str, "content": str}
        temperature : créativité du modèle (0.0 = déterministe, 2.0 = très créatif)

        Returns
        -------
        str : contenu de la réponse de l'assistant.

        Raises
        ------
        requests.ConnectionError  si Ollama n'est pas démarré
        requests.Timeout          si Ollama ne répond pas dans le délai
        requests.HTTPError        si Ollama retourne une erreur HTTP
        ValueError                si la réponse JSON est inattendue
        """
        payload = {
            "model":    model,
            "messages": messages,
            "stream":   False,
            "options":  {"temperature": temperature},
        }
        r = requests.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        # Format Ollama : {"message": {"role": "assistant", "content": "..."}}
        content = data.get("message", {}).get("content", "")
        if not content:
            raise ValueError(f"Réponse Ollama inattendue : {data}")
        return content


class ContextManager:
    """Construit la fenêtre de contexte conversationnel à envoyer à Ollama.

    Stratégie :
    1. Prépend le message système si défini.
    2. Prend les MAX_MESSAGES derniers messages (hors système).
    3. Si l'estimation de tokens dépasse MAX_TOKENS_ESTIMATE, supprime
       les messages les plus anciens jusqu'à rentrer dans la limite.
    4. Retourne la liste au format Ollama : [{"role": str, "content": str}, ...]

    Estimation de tokens : 4 caractères ≈ 1 token (heuristique conservative).
    """

    MAX_MESSAGES: int        = 10
    MAX_TOKENS_ESTIMATE: int = 4096
    CHARS_PER_TOKEN: int     = 4

    def build(
        self,
        history: list,
        system_prompt: str = "",
    ) -> list[dict]:
        """Construit la liste de messages pour l'API Ollama.

        Parameters
        ----------
        history       : liste complète des Message de la conversation
        system_prompt : instruction système optionnelle (ex. "Réponds en français")

        Returns
        -------
        list[dict] : [{"role": str, "content": str}, ...]
                     Le message système est en première position si défini.
        """
        # 1. Fenêtre glissante : N derniers messages (hors système)
        window = list(history)[-self.MAX_MESSAGES:]

        # 2. Troncature par tokens estimés
        max_chars = self.MAX_TOKENS_ESTIMATE * self.CHARS_PER_TOKEN
        total_chars = sum(len(m.content) for m in window)

        while window and total_chars > max_chars:
            removed = window.pop(0)
            total_chars -= len(removed.content)

        # 3. Conversion au format Ollama
        result: list[dict] = []

        if system_prompt and system_prompt.strip():
            result.append({"role": "system", "content": system_prompt.strip()})

        for msg in window:
            result.append({"role": msg.role, "content": msg.content})

        return result


class AIService:
    """Point d'entrée unique du module IA de NEXORA ULTIMATE.

    Orchestre OllamaClient (accès réseau) et ContextManager (fenêtre
    de contexte) et persiste toutes les données en SQLite.

    Parameters
    ----------
    db      : connexion SQLite ouverte (injectée, facilite les tests)
    ollama  : instance OllamaClient (injectée pour les mocks de test)
    ctx_mgr : instance ContextManager (injectée pour les mocks de test)
    """

    def __init__(
        self,
        db: "sqlite3.Connection",
        ollama: OllamaClient | None = None,
        ctx_mgr: ContextManager | None = None,
    ) -> None:
        import sqlite3 as _sqlite3  # import local pour éviter le cycle
        self.db      = db
        self.ollama  = ollama  or OllamaClient()
        self.ctx_mgr = ctx_mgr or ContextManager()

    # ------------------------------------------------------------------
    # Statut Ollama
    # ------------------------------------------------------------------

    def get_status(self) -> dict:
        """Retourne le statut courant d'Ollama.

        Returns
        -------
        dict avec :
          available      (bool)  : Ollama est-il joignable ?
          models         (list)  : noms des modèles installés
          selected_model (str)   : modèle actuellement configuré (peut être "")
        """
        available = self.ollama.is_available()
        models    = self.ollama.list_models() if available else []
        cfg       = self.get_config()
        return {
            "available":      available,
            "models":         models,
            "selected_model": cfg.get("model", ""),
        }

    # ------------------------------------------------------------------
    # Configuration IA
    # ------------------------------------------------------------------

    def get_config(self) -> dict:
        """Lit la configuration IA depuis la table config SQLite.

        Clés gérées : ai_ollama_url, ai_selected_model, ai_temperature,
        ai_system_prompt, ai_context_size.
        """
        defaults = {
            "ollama_url":    DEFAULT_OLLAMA_URL,
            "model":         DEFAULT_MODEL,
            "temperature":   0.7,
            "system_prompt": "",
            "context_size":  10,
        }
        try:
            cur = self.db.execute(
                "SELECT key, value FROM config WHERE key LIKE 'ai_%'"
            )
            rows = cur.fetchall()
        except Exception:
            return defaults

        for row in rows:
            key, value = row["key"], row["value"]
            if key == "ai_ollama_url":
                defaults["ollama_url"] = value
            elif key == "ai_selected_model":
                defaults["model"] = value
            elif key == "ai_temperature":
                try:
                    defaults["temperature"] = float(value)
                except ValueError:
                    pass
            elif key == "ai_system_prompt":
                defaults["system_prompt"] = value
            elif key == "ai_context_size":
                try:
                    defaults["context_size"] = int(value)
                except ValueError:
                    pass
        return defaults

    def save_config(
        self,
        model: str,
        temperature: float,
        system_prompt: str,
        context_size: int,
        ollama_url: str = DEFAULT_OLLAMA_URL,
    ) -> None:
        """Persiste la configuration IA dans la table config SQLite."""
        entries = {
            "ai_ollama_url":     ollama_url,
            "ai_selected_model": model,
            "ai_temperature":    str(temperature),
            "ai_system_prompt":  system_prompt,
            "ai_context_size":   str(context_size),
        }
        from database import transaction
        with transaction(self.db):
            for key, value in entries.items():
                self.db.execute(
                    "INSERT INTO config (key, value) VALUES (?, ?)"
                    " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (key, value),
                )
        # Mettre à jour l'URL Ollama si elle a changé
        if ollama_url != self.ollama.base_url:
            self.ollama.base_url = ollama_url.rstrip("/")

    # ------------------------------------------------------------------
    # Gestion des conversations
    # ------------------------------------------------------------------

    def list_conversations(self) -> list:
        """Retourne toutes les conversations triées par dernière activité."""
        from models.conversation import Conversation
        cur = self.db.execute("""
            SELECT c.id, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """)
        rows = cur.fetchall()
        return [
            Conversation(
                id=r["id"],
                title=r["title"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
                message_count=r["message_count"],
            )
            for r in rows
        ]

    def create_conversation(self, title: str | None = None) -> "Conversation":
        """Crée une nouvelle conversation et retourne l'objet Conversation."""
        from models.conversation import Conversation
        from database import transaction
        import datetime

        if not title:
            now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
            title = f"Conversation du {now}"

        with transaction(self.db):
            cur = self.db.execute(
                "INSERT INTO conversations (title) VALUES (?)", (title,)
            )
            conv_id = cur.lastrowid

        row = self.db.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conv_id,),
        ).fetchone()

        return Conversation(
            id=row["id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            message_count=0,
        )

    def get_conversation(self, conv_id: int) -> "Conversation | None":
        """Retourne une Conversation par son ID, ou None si inexistante."""
        from models.conversation import Conversation
        row = self.db.execute(
            """
            SELECT c.id, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            WHERE c.id = ?
            GROUP BY c.id
            """,
            (conv_id,),
        ).fetchone()
        if row is None:
            return None
        return Conversation(
            id=row["id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            message_count=row["message_count"],
        )

    def rename_conversation(self, conv_id: int, title: str) -> None:
        """Renomme une conversation. Lève ValueError si titre vide."""
        if not title or not title.strip():
            raise ValueError("Le titre ne peut pas être vide.")
        from database import transaction
        with transaction(self.db):
            self.db.execute(
                "UPDATE conversations SET title = ?, updated_at = datetime('now') WHERE id = ?",
                (title.strip(), conv_id),
            )

    def delete_conversation(self, conv_id: int) -> None:
        """Supprime une conversation et tous ses messages (CASCADE)."""
        from database import transaction
        with transaction(self.db):
            self.db.execute(
                "DELETE FROM conversations WHERE id = ?", (conv_id,)
            )

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    def get_messages(self, conv_id: int) -> list:
        """Retourne tous les messages d'une conversation, triés par date."""
        from models.conversation import Message
        cur = self.db.execute(
            "SELECT id, conversation_id, role, content, created_at"
            " FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conv_id,),
        )
        rows = cur.fetchall()
        return [
            Message(
                id=r["id"],
                conversation_id=r["conversation_id"],
                role=r["role"],
                content=r["content"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def _persist_message(self, conv_id: int, role: str, content: str) -> "Message":
        """Enregistre un message en base et met à jour updated_at de la conversation."""
        from models.conversation import Message
        from database import transaction
        with transaction(self.db):
            cur = self.db.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
                (conv_id, role, content),
            )
            msg_id = cur.lastrowid
            self.db.execute(
                "UPDATE conversations SET updated_at = datetime('now') WHERE id = ?",
                (conv_id,),
            )
        row = self.db.execute(
            "SELECT id, conversation_id, role, content, created_at FROM messages WHERE id = ?",
            (msg_id,),
        ).fetchone()
        return Message(
            id=row["id"],
            conversation_id=row["conversation_id"],
            role=row["role"],
            content=row["content"],
            created_at=row["created_at"],
        )

    # ------------------------------------------------------------------
    # Envoi de message — point central, inclut le mode dégradé
    # ------------------------------------------------------------------

    def send_message(self, conv_id: int, user_text: str) -> dict:
        """Envoie un message utilisateur et retourne la réponse de l'assistant.

        Flux :
        1. Valide user_text (non vide).
        2. Persiste le message utilisateur EN PREMIER (avant tout appel réseau).
        3. Vérifie la disponibilité d'Ollama → mode dégradé si absent.
        4. Construit le contexte via ContextManager.
        5. Appelle OllamaClient.chat().
        6. Persiste la réponse de l'assistant.
        7. Retourne le dict résultat.

        Mode dégradé (RÈGLE ABSOLUE) :
        --------------------------------
        Cette méthode ne retourne JAMAIS une réponse simulée prétendant
        provenir d'un modèle IA. Si Ollama est absent ou sans modèle,
        elle retourne un dict avec error=True et un message d'erreur
        structuré. Aucune exception à cette règle.

        Returns
        -------
        dict :
          role    (str)  : "assistant"
          content (str)  : réponse de l'IA, ou "" en cas d'erreur
          error   (bool) : True si une erreur s'est produite
          code    (str)  : code d'erreur ("" si succès)
                           "empty_message"       — message vide
                           "ollama_unavailable"  — Ollama non démarré
                           "no_model_installed"  — Ollama actif, 0 modèle
                           "ollama_timeout"      — dépassement du délai
                           "ollama_error"        — erreur HTTP ou autre
        """
        # --- 1. Validation ---
        if not user_text or not user_text.strip():
            return {
                "role":    "assistant",
                "content": "",
                "error":   True,
                "code":    "empty_message",
            }

        # --- 2. Persister le message utilisateur EN PREMIER ---
        try:
            self._persist_message(conv_id, "user", user_text.strip())
        except Exception as exc:
            logger.error("Échec persistance message utilisateur : %s", exc)
            # On continue malgré tout : ne pas bloquer l'utilisateur

        # --- 3. Vérifier la disponibilité d'Ollama ---
        if not self.ollama.is_available():
            logger.warning("Ollama indisponible — mode dégradé activé")
            return {
                "role":    "assistant",
                "content": "",
                "error":   True,
                "code":    "ollama_unavailable",
            }

        models = self.ollama.list_models()
        if not models:
            logger.warning("Aucun modèle Ollama installé — mode dégradé activé")
            return {
                "role":    "assistant",
                "content": "",
                "error":   True,
                "code":    "no_model_installed",
            }

        # --- 4. Construire le contexte ---
        cfg           = self.get_config()
        model         = cfg.get("model") or DEFAULT_MODEL
        temperature   = float(cfg.get("temperature", 0.7))
        system_prompt = cfg.get("system_prompt", "")
        context_size  = int(cfg.get("context_size", 10))

        # Adapter la taille du contexte à la config
        self.ctx_mgr.MAX_MESSAGES = context_size

        history  = self.get_messages(conv_id)
        messages = self.ctx_mgr.build(history, system_prompt)

        # --- 5. Appeler Ollama ---
        try:
            assistant_text = self.ollama.chat(
                model=model,
                messages=messages,
                temperature=temperature,
            )
        except requests.Timeout:
            logger.error("Timeout Ollama après %d s", self.ollama.timeout)
            return {
                "role":    "assistant",
                "content": "",
                "error":   True,
                "code":    "ollama_timeout",
            }
        except Exception as exc:
            logger.error("Erreur Ollama : %s", exc)
            return {
                "role":    "assistant",
                "content": "",
                "error":   True,
                "code":    "ollama_error",
            }

        # --- 6. Persister la réponse ---
        try:
            self._persist_message(conv_id, "assistant", assistant_text)
        except Exception as exc:
            logger.error("Échec persistance réponse assistant : %s", exc)
            # La réponse est quand même retournée à l'utilisateur

        # --- 7. Retourner le résultat ---
        return {
            "role":    "assistant",
            "content": assistant_text,
            "error":   False,
            "code":    "",
        }
