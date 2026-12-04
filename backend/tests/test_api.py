"""Тесты API: проверяют работу дискреционной модели. Запуск: pytest (из каталога backend)."""
import os
import tempfile

# Для тестов используется временная SQLite-база, а не PostgreSQL
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SECRET_KEY"] = "test-secret-key-for-tests-only-1234567890"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(engine)
client = TestClient(app)


def register_and_login(login: str) -> dict:
    assert client.post("/register", json={"login": login, "password": "password123"}).status_code == 201
    token = client.post("/login", json={"login": login, "password": "password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_discretionary_access():
    alice = register_and_login("alice")
    bob = register_and_login("bob")
    carol = register_and_login("carol")

    # Alice создаёт доску, две колонки и две карточки
    board = client.post("/boards", json={"title": "Проект"}, headers=alice).json()
    bid = board["id"]
    col1 = client.post(f"/boards/{bid}/columns", json={"title": "К выполнению"}, headers=alice).json()
    col2 = client.post(f"/boards/{bid}/columns", json={"title": "Готово"}, headers=alice).json()
    card1 = client.post(f"/columns/{col1['id']}/cards", json={"title": "Задача 1"}, headers=alice).json()
    client.post(f"/columns/{col1['id']}/cards", json={"title": "Задача 2"}, headers=alice)

    # Без токена и без прав доступа нет
    assert client.get("/boards").status_code == 401
    assert client.get(f"/boards/{bid}", headers=bob).status_code == 404

    # Право read: просмотр можно, изменения и управление правами нельзя
    r = client.post(f"/boards/{bid}/permissions", json={"login": "bob", "access_level": "read"}, headers=alice)
    assert r.status_code == 200
    assert client.get(f"/boards/{bid}", headers=bob).json()["role"] == "read"
    assert client.post(f"/boards/{bid}/columns", json={"title": "X"}, headers=bob).status_code == 403
    move = {"column_id": col2["id"], "position": 0}
    assert client.patch(f"/cards/{card1['id']}/move", json=move, headers=bob).status_code == 403
    assert client.post(f"/boards/{bid}/permissions", json={"login": "carol", "access_level": "read"},
                       headers=bob).status_code == 403
    assert client.delete(f"/boards/{bid}", headers=bob).status_code == 403

    # Право write: можно перемещать карточки, но нельзя удалять доску
    client.post(f"/boards/{bid}/permissions", json={"login": "bob", "access_level": "write"}, headers=alice)
    r = client.patch(f"/cards/{card1['id']}/move", json=move, headers=bob)
    assert r.status_code == 200 and r.json()["column_id"] == col2["id"]
    detail = client.get(f"/boards/{bid}", headers=alice).json()
    assert [len(c["cards"]) for c in detail["columns"]] == [1, 1]
    assert client.delete(f"/boards/{bid}", headers=bob).status_code == 403

    # Доски в списках
    assert len(client.get("/boards", headers=alice).json()["owned"]) == 1
    assert client.get("/boards", headers=bob).json()["shared"][0]["role"] == "write"

    # Нельзя переместить карточку в колонку чужой доски
    other = client.post("/boards", json={"title": "Чужая"}, headers=carol).json()
    other_col = client.post(f"/boards/{other['id']}/columns", json={"title": "Колонка"}, headers=carol).json()
    r = client.patch(f"/cards/{card1['id']}/move", json={"column_id": other_col["id"], "position": 0},
                     headers=alice)
    assert r.status_code == 400

    # Журнал: владелец видит действия Bob
    log = client.get("/audit", headers=alice).json()
    assert any(e["login"] == "bob" and e["action"] == "card_moved" for e in log)

    # Отзыв права и удаление доски владельцем
    bob_id = client.get(f"/boards/{bid}/permissions", headers=alice).json()[0]["user_id"]
    assert client.delete(f"/boards/{bid}/permissions/{bob_id}", headers=alice).status_code == 204
    assert client.get(f"/boards/{bid}", headers=bob).status_code == 404
    assert client.delete(f"/boards/{bid}", headers=alice).status_code == 204
    assert client.get(f"/boards/{bid}", headers=alice).status_code == 404


def test_register_validation():
    assert client.post("/register", json={"login": "dave", "password": "short"}).status_code == 422
    assert client.post("/register", json={"login": "a b", "password": "password123"}).status_code == 422
    register_and_login("erin")
    assert client.post("/register", json={"login": "erin", "password": "password123"}).status_code == 409
    assert client.post("/login", json={"login": "erin", "password": "wrongpass1"}).status_code == 401
