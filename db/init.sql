-- Схема базы данных «Канбан-доски». Запускается на ВМ 3 (PostgreSQL).

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    login         VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE boards (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(100) NOT NULL,
    description TEXT         NOT NULL DEFAULT '',
    owner_id    INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Дискреционные права: владелец доски выдаёт read или write другим пользователям.
-- Владелец (owner) хранится в boards.owner_id и здесь не дублируется.
CREATE TABLE board_permissions (
    id           SERIAL PRIMARY KEY,
    board_id     INTEGER     NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
    user_id      INTEGER     NOT NULL REFERENCES users(id)  ON DELETE CASCADE,
    access_level VARCHAR(5)  NOT NULL CHECK (access_level IN ('read', 'write')),
    UNIQUE (board_id, user_id)
);

CREATE TABLE board_columns (
    id       SERIAL PRIMARY KEY,
    board_id INTEGER      NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
    title    VARCHAR(100) NOT NULL,
    position INTEGER      NOT NULL DEFAULT 0
);

CREATE TABLE cards (
    id          SERIAL PRIMARY KEY,
    column_id   INTEGER      NOT NULL REFERENCES board_columns(id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    description TEXT         NOT NULL DEFAULT '',
    position    INTEGER      NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- board_id без внешнего ключа: записи журнала сохраняются после удаления доски.
CREATE TABLE audit_log (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    board_id   INTEGER,
    action     VARCHAR(100) NOT NULL,
    details    TEXT         NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX idx_permissions_user ON board_permissions(user_id);
CREATE INDEX idx_columns_board    ON board_columns(board_id);
CREATE INDEX idx_cards_column     ON cards(column_id);
CREATE INDEX idx_audit_board      ON audit_log(board_id);
