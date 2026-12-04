"""Управление правами доступа к доске. Только владелец."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..access import require_board_role
from ..auditing import log_action
from ..database import get_db
from ..models import BoardPermission, User
from ..schemas import PermissionCreate, PermissionOut
from ..security import get_current_user

router = APIRouter(prefix="/boards/{board_id}/permissions", tags=["permissions"])


def _out(perm: BoardPermission) -> PermissionOut:
    return PermissionOut(user_id=perm.user_id, login=perm.user.login, access_level=perm.access_level)


@router.get("", response_model=list[PermissionOut])
def list_permissions(board_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    board, _ = require_board_role(db, board_id, user, "owner")
    perms = db.scalars(select(BoardPermission).where(BoardPermission.board_id == board.id)
                       .order_by(BoardPermission.id)).all()
    return [_out(p) for p in perms]


@router.post("", response_model=PermissionOut)
def grant_permission(board_id: int, data: PermissionCreate, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    board, _ = require_board_role(db, board_id, user, "owner")
    target = db.scalar(select(User).where(User.login == data.login))
    if target is None:
        raise HTTPException(404, "Пользователь не найден")
    if target.id == board.owner_id:
        raise HTTPException(400, "Владельцу доски права выдавать не нужно")
    perm = db.scalar(select(BoardPermission).where(
        BoardPermission.board_id == board.id, BoardPermission.user_id == target.id))
    if perm is None:
        perm = BoardPermission(board_id=board.id, user_id=target.id, access_level=data.access_level)
        db.add(perm)
    else:
        perm.access_level = data.access_level  # повторная выдача меняет уровень права
    log_action(db, user, board.id, "permission_granted", f"{target.login}: {data.access_level}")
    db.commit()
    return _out(perm)


@router.delete("/{user_id}", status_code=204)
def revoke_permission(board_id: int, user_id: int, db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    board, _ = require_board_role(db, board_id, user, "owner")
    perm = db.scalar(select(BoardPermission).where(
        BoardPermission.board_id == board.id, BoardPermission.user_id == user_id))
    if perm is None:
        raise HTTPException(404, "У пользователя нет прав на эту доску")
    log_action(db, user, board.id, "permission_revoked", perm.user.login)
    db.delete(perm)
    db.commit()
