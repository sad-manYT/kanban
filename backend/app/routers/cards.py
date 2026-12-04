"""Карточки. Нужно право write и выше."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..access import require_board_role
from ..auditing import log_action
from ..database import get_db
from ..models import BoardColumn, Card, User
from ..schemas import CardCreate, CardMove, CardOut, CardUpdate
from ..security import get_current_user

router = APIRouter(tags=["cards"])


def _get_column(db: Session, column_id: int, user: User) -> BoardColumn:
    column = db.get(BoardColumn, column_id)
    if column is None:
        raise HTTPException(404, "Колонка не найдена")
    require_board_role(db, column.board_id, user, "write")
    return column


def _get_card(db: Session, card_id: int, user: User) -> tuple[Card, BoardColumn]:
    card = db.get(Card, card_id)
    if card is None:
        raise HTTPException(404, "Карточка не найдена")
    return card, _get_column(db, card.column_id, user)


def _renumber(cards: list[Card]) -> None:
    for i, c in enumerate(cards):
        c.position = i


@router.post("/columns/{column_id}/cards", response_model=CardOut, status_code=201)
def create_card(column_id: int, data: CardCreate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    column = _get_column(db, column_id, user)
    last = db.scalar(select(func.max(Card.position)).where(Card.column_id == column.id))
    card = Card(column_id=column.id, title=data.title, description=data.description,
                position=0 if last is None else last + 1)
    db.add(card)
    log_action(db, user, column.board_id, "card_created", data.title)
    db.commit()
    return card


@router.put("/cards/{card_id}", response_model=CardOut)
def update_card(card_id: int, data: CardUpdate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    card, column = _get_card(db, card_id, user)
    if data.title is not None:
        card.title = data.title
    if data.description is not None:
        card.description = data.description
    card.updated_at = datetime.now(timezone.utc)
    log_action(db, user, column.board_id, "card_updated", card.title)
    db.commit()
    return card


@router.patch("/cards/{card_id}/move", response_model=CardOut)
def move_card(card_id: int, data: CardMove, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    card, column = _get_card(db, card_id, user)
    target = db.get(BoardColumn, data.column_id)
    if target is None or target.board_id != column.board_id:
        raise HTTPException(400, "Целевая колонка не принадлежит этой доске")

    old_column_id = card.column_id
    target_cards = list(db.scalars(select(Card).where(Card.column_id == target.id, Card.id != card.id)
                                   .order_by(Card.position, Card.id)))
    target_cards.insert(min(data.position, len(target_cards)), card)
    card.column_id = target.id
    _renumber(target_cards)
    if old_column_id != target.id:
        db.flush()
        _renumber(list(db.scalars(select(Card).where(Card.column_id == old_column_id)
                                  .order_by(Card.position, Card.id))))
    log_action(db, user, column.board_id, "card_moved", f"{card.title} → {target.title}")
    db.commit()
    return card


@router.delete("/cards/{card_id}", status_code=204)
def delete_card(card_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    card, column = _get_card(db, card_id, user)
    log_action(db, user, column.board_id, "card_deleted", card.title)
    db.delete(card)
    db.commit()
