"""Журнал действий: события на моих досках и мои собственные действия."""
from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog, Board, User
from ..schemas import AuditOut
from ..security import get_current_user

router = APIRouter(tags=["audit"])


@router.get("/audit", response_model=list[AuditOut])
def get_audit(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    my_boards = select(Board.id).where(Board.owner_id == user.id)
    rows = db.execute(
        select(AuditLog, User.login)
        .outerjoin(User, AuditLog.user_id == User.id)
        .where(or_(AuditLog.board_id.in_(my_boards), AuditLog.user_id == user.id))
        .order_by(AuditLog.id.desc()).limit(200)).all()
    return [AuditOut(id=r.id, login=login, board_id=r.board_id, action=r.action,
                     details=r.details, created_at=r.created_at) for r, login in rows]
