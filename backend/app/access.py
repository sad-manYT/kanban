"""Модуль контроля доступа: реализация дискреционной модели.

Роль пользователя на доске: owner (владелец), write, read или None (доступа нет).
Все проверки прав выполняются здесь, на сервере.
"""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Board, BoardPermission, User

RANK = {"read": 1, "write": 2, "owner": 3}


def get_role(db: Session, board: Board, user: User) -> str | None:
    if board.owner_id == user.id:
        return "owner"
    perm = db.scalar(select(BoardPermission).where(
        BoardPermission.board_id == board.id, BoardPermission.user_id == user.id))
    return perm.access_level if perm else None


def require_board_role(db: Session, board_id: int, user: User, minimum: str = "read") -> tuple[Board, str]:
    """Возвращает доску и роль пользователя или прерывает запрос с ошибкой.

    404 – доски нет или у пользователя нет к ней доступа (существование доски не раскрывается);
    403 – доступ есть, но прав недостаточно для действия.
    """
    board = db.get(Board, board_id)
    role = get_role(db, board, user) if board else None
    if role is None:
        raise HTTPException(404, "Доска не найдена")
    if RANK[role] < RANK[minimum]:
        raise HTTPException(403, "Недостаточно прав для этого действия")
    return board, role
