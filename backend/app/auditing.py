"""Запись действий пользователей в журнал (audit_log)."""
from sqlalchemy.orm import Session

from .models import AuditLog, User


def log_action(db: Session, user: User, board_id: int | None, action: str, details: str = "") -> None:
    # Коммит выполняет вызывающий код: действие и запись в журнале сохраняются вместе.
    db.add(AuditLog(user_id=user.id, board_id=board_id, action=action, details=details))
