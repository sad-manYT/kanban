"""Колонки доски. Нужно право write и выше."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..access import require_board_role
from ..auditing import log_action
from ..database import get_db
from ..models import BoardColumn, User
from ..schemas import ColumnCreate, ColumnOut
from ..security import get_current_user

router = APIRouter(tags=["columns"])


def _get_column(db: Session, column_id: int, user: User) -> BoardColumn:
    column = db.get(BoardColumn, column_id)
    if column is None:
        raise HTTPException(404, "Колонка не найдена")
    require_board_role(db, column.board_id, user, "write")  # право проверяется на доске-родителе
    return column


@router.post("/boards/{board_id}/columns", response_model=ColumnOut, status_code=201)
def create_column(board_id: int, data: ColumnCreate, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    board, _ = require_board_role(db, board_id, user, "write")
    last = db.scalar(select(func.max(BoardColumn.position)).where(BoardColumn.board_id == board.id))
    column = BoardColumn(board_id=board.id, title=data.title, position=0 if last is None else last + 1)
    db.add(column)
    log_action(db, user, board.id, "column_created", data.title)
    db.commit()
    return column


@router.put("/columns/{column_id}", response_model=ColumnOut)
def rename_column(column_id: int, data: ColumnCreate, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    column = _get_column(db, column_id, user)
    column.title = data.title
    log_action(db, user, column.board_id, "column_updated", data.title)
    db.commit()
    return column


@router.delete("/columns/{column_id}", status_code=204)
def delete_column(column_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    column = _get_column(db, column_id, user)
    log_action(db, user, column.board_id, "column_deleted", column.title)
    db.delete(column)
    db.commit()
