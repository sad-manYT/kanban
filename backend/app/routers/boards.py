"""Доски: список, создание, просмотр, удаление."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..access import require_board_role
from ..auditing import log_action
from ..database import get_db
from ..models import Board, BoardPermission, User
from ..schemas import BoardCreate, BoardDetail, BoardList, BoardOut, ColumnOut
from ..security import get_current_user

router = APIRouter(prefix="/boards", tags=["boards"])


def _board_out(board: Board, role: str) -> BoardOut:
    return BoardOut(id=board.id, title=board.title, description=board.description,
                    owner_login=board.owner.login, role=role)


@router.get("", response_model=BoardList)
def list_boards(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned = db.scalars(select(Board).where(Board.owner_id == user.id).order_by(Board.id.desc())).all()
    shared = db.execute(
        select(Board, BoardPermission.access_level)
        .join(BoardPermission, BoardPermission.board_id == Board.id)
        .where(BoardPermission.user_id == user.id)
        .order_by(Board.id.desc())).all()
    return BoardList(owned=[_board_out(b, "owner") for b in owned],
                     shared=[_board_out(b, level) for b, level in shared])


@router.post("", response_model=BoardOut, status_code=201)
def create_board(data: BoardCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    board = Board(title=data.title, description=data.description, owner_id=user.id)
    db.add(board)
    db.flush()
    log_action(db, user, board.id, "board_created", board.title)
    db.commit()
    return _board_out(board, "owner")


@router.get("/{board_id}", response_model=BoardDetail)
def get_board(board_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    board, role = require_board_role(db, board_id, user, "read")
    return BoardDetail(**_board_out(board, role).model_dump(),
                       columns=[ColumnOut.model_validate(c) for c in board.columns])


@router.delete("/{board_id}", status_code=204)
def delete_board(board_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    board, _ = require_board_role(db, board_id, user, "owner")
    log_action(db, user, board.id, "board_deleted", board.title)
    db.delete(board)
    db.commit()
