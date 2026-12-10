-- Практична робота №4. Реляційна схема «Бібліотека коледжу» (PostgreSQL 16)
-- Дишлюк Анастасія, ІПЗ-41

CREATE TABLE category (
    code        VARCHAR(10)  PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    parent_code VARCHAR(10)  REFERENCES category (code)
                             ON UPDATE CASCADE ON DELETE RESTRICT,
    CHECK (parent_code <> code)
);

CREATE TABLE book (
    isbn          CHAR(13)     PRIMARY KEY CHECK (isbn ~ '^[0-9]{13}$'),
    title         VARCHAR(200) NOT NULL,
    pub_year      SMALLINT     NOT NULL CHECK (pub_year BETWEEN 1450 AND 2100),
    publisher     VARCHAR(100) NOT NULL,
    pages         INTEGER      CHECK (pages > 0),
    language      CHAR(2)      NOT NULL DEFAULT 'uk' CHECK (language ~ '^[a-z]{2}$'),
    category_code VARCHAR(10)  NOT NULL REFERENCES category (code)
                               ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE author (
    author_id  INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name  VARCHAR(150) NOT NULL,
    birth_year SMALLINT     CHECK (birth_year BETWEEN 1000 AND 2100)
);

-- M:N Автор — Видання
CREATE TABLE book_author (
    isbn         CHAR(13) NOT NULL REFERENCES book (isbn)
                          ON UPDATE CASCADE ON DELETE CASCADE,
    author_id    INTEGER  NOT NULL REFERENCES author (author_id)
                          ON DELETE RESTRICT,
    author_order SMALLINT NOT NULL CHECK (author_order >= 1),
    PRIMARY KEY (isbn, author_id),
    UNIQUE (isbn, author_order)
);

CREATE TABLE copy (
    inv_no      VARCHAR(12) PRIMARY KEY CHECK (inv_no ~ '^INV-[0-9]{6}$'),
    isbn        CHAR(13)    NOT NULL REFERENCES book (isbn)
                            ON UPDATE CASCADE ON DELETE RESTRICT,
    received_on DATE        NOT NULL DEFAULT CURRENT_DATE,
    shelf       VARCHAR(20) NOT NULL,
    state       VARCHAR(12) NOT NULL DEFAULT 'на полиці'
                CHECK (state IN ('на полиці', 'видано', 'заброньовано', 'списано'))
);

CREATE TABLE reader (
    card_no       VARCHAR(10)  PRIMARY KEY CHECK (card_no ~ '^R-[0-9]{6}$'),
    full_name     VARCHAR(150) NOT NULL,
    category      VARCHAR(10)  NOT NULL CHECK (category IN ('студент', 'викладач')),
    group_or_dept VARCHAR(50)  NOT NULL,
    phone         VARCHAR(13)  CHECK (phone ~ '^\+380[0-9]{9}$'),
    email         VARCHAR(100) NOT NULL UNIQUE CHECK (email LIKE '_%@_%._%'),
    registered_on DATE         NOT NULL DEFAULT CURRENT_DATE,
    status        VARCHAR(12)  NOT NULL DEFAULT 'активний'
                  CHECK (status IN ('активний', 'заблокований'))
);

-- M:N Читач — Примірник
CREATE TABLE loan (
    loan_id      INTEGER      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inv_no       VARCHAR(12)  NOT NULL REFERENCES copy (inv_no)
                              ON UPDATE CASCADE ON DELETE RESTRICT,
    card_no      VARCHAR(10)  NOT NULL REFERENCES reader (card_no)
                              ON UPDATE CASCADE ON DELETE RESTRICT,
    issued_on    DATE         NOT NULL DEFAULT CURRENT_DATE,
    due_on       DATE         NOT NULL,
    returned_on  DATE,
    fine_amount  NUMERIC(8,2) CHECK (fine_amount >= 0),
    fine_paid_on DATE,
    UNIQUE (inv_no, issued_on),
    CHECK (due_on >= issued_on),
    CHECK (returned_on >= issued_on),
    CHECK (fine_paid_on IS NULL OR fine_amount IS NOT NULL)
);
-- примірник може бути на руках лише в одного читача
CREATE UNIQUE INDEX loan_one_open_per_copy ON loan (inv_no) WHERE returned_on IS NULL;

-- M:N Читач — Видання (+ 1:N Примірник — Бронювання «відкладає»)
CREATE TABLE reservation (
    res_id      INTEGER     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    isbn        CHAR(13)    NOT NULL REFERENCES book (isbn)
                            ON UPDATE CASCADE ON DELETE RESTRICT,
    card_no     VARCHAR(10) NOT NULL REFERENCES reader (card_no)
                            ON UPDATE CASCADE ON DELETE RESTRICT,
    created_at  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status      VARCHAR(10) NOT NULL DEFAULT 'очікує'
                CHECK (status IN ('очікує', 'готове', 'виконане', 'скасоване')),
    held_inv_no VARCHAR(12) REFERENCES copy (inv_no)
                            ON UPDATE CASCADE ON DELETE SET NULL,
    CHECK (status <> 'готове' OR held_inv_no IS NOT NULL)
);
-- одне активне бронювання читача на видання
CREATE UNIQUE INDEX reservation_one_active ON reservation (isbn, card_no)
    WHERE status IN ('очікує', 'готове');
