from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Message:
    id: int
    conversation_id: int
    role: str          # "user" | "assistant" | "system"
    content: str
    created_at: str    # ISO string, ex. "2024-01-15 14:30:00"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at,
        }


@dataclass
class Conversation:
    id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "message_count": self.message_count,
        }
