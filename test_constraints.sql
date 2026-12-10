-- Демонстраційні дані та перевірка обмежень. Кожен «негативний» тест має завершитися помилкою.
\set ON_ERROR_STOP 0
\set VERBOSITY terse

INSERT INTO category VALUES ('004', 'Інформатика', NULL), ('004.65', 'Бази даних', '004');
INSERT INTO book VALUES ('9786170000001', 'Бази даних', 2023, 'Видавництво А', 320, 'uk', '004.65');
INSERT INTO author (full_name, birth_year) VALUES ('Іваненко Іван', 1975), ('Петренко Петро', NULL);
INSERT INTO book_author VALUES ('9786170000001', 1, 1), ('9786170000001', 2, 2);
INSERT INTO copy (inv_no, isbn, shelf) VALUES ('INV-000001', '9786170000001', 'Б-3-12'),
                                              ('INV-000002', '9786170000001', 'Б-3-12');
INSERT INTO reader (card_no, full_name, category, group_or_dept, email)
VALUES ('R-000001', 'Коваль Олена', 'студент', 'ІПЗ-41', 'olena@college.edu.ua');
INSERT INTO loan (inv_no, card_no, issued_on, due_on) VALUES ('INV-000001', 'R-000001', '2026-12-01', '2026-12-15');
SELECT 'дані завантажено' AS ok;

\echo '--- T1 NOT NULL: видання без рубрики'
INSERT INTO book (isbn, title, pub_year, publisher) VALUES ('9786170000002', 'Без рубрики', 2020, 'В');
\echo '--- T2 FK: примірник неіснуючого видання'
INSERT INTO copy (inv_no, isbn, shelf) VALUES ('INV-000009', '9999999999999', 'А-1-1');
\echo '--- T3 RESTRICT: видалити рубрику, до якої належать книги'
DELETE FROM category WHERE code = '004.65';
\echo '--- T4 RESTRICT: видалити батьківську рубрику з підрубриками'
DELETE FROM category WHERE code = '004';
\echo '--- T5 RESTRICT: видалити читача з історією видач'
DELETE FROM reader WHERE card_no = 'R-000001';
\echo '--- T6 UNIQUE: другий читач з тим самим e-mail'
INSERT INTO reader (card_no, full_name, category, group_or_dept, email)
VALUES ('R-000002', 'Інша', 'студент', 'ІПЗ-42', 'olena@college.edu.ua');
\echo '--- T7 CHECK: строк повернення раніше дати видачі'
INSERT INTO loan (inv_no, card_no, issued_on, due_on) VALUES ('INV-000002', 'R-000001', '2026-12-10', '2026-12-01');
\echo '--- T8 частковий UNIQUE: видати примірник, що вже на руках'
INSERT INTO loan (inv_no, card_no, issued_on, due_on) VALUES ('INV-000001', 'R-000001', '2026-12-05', '2026-12-19');
\echo '--- T9 UNIQUE: той самий порядок двох авторів однієї книги'
INSERT INTO author (full_name) VALUES ('Третій Автор');
INSERT INTO book_author VALUES ('9786170000001', 3, 1);
\echo '--- T10 CHECK: недопустимий стан примірника'
UPDATE copy SET state = 'загублено' WHERE inv_no = 'INV-000002';
\echo '--- T11 CHECK: бронювання «готове» без відкладеного примірника'
INSERT INTO reservation (isbn, card_no, status) VALUES ('9786170000001', 'R-000001', 'готове');
\echo '--- T12 CHECK: дата оплати штрафу без штрафу'
UPDATE loan SET fine_paid_on = '2026-12-20' WHERE inv_no = 'INV-000001';
\echo '--- T13 CHECK: ISBN неправильного формату'
INSERT INTO book VALUES ('978-617', 'X', 2020, 'В', NULL, 'uk', '004');

\echo '=== Позитивні перевірки ==='
\echo '--- P1 повернення книги дозволяє видати її знову'
UPDATE loan SET returned_on = '2026-12-14' WHERE inv_no = 'INV-000001' AND returned_on IS NULL;
INSERT INTO loan (inv_no, card_no, issued_on, due_on) VALUES ('INV-000001', 'R-000001', '2026-12-16', '2026-12-30');
SELECT inv_no, issued_on, returned_on FROM loan ORDER BY loan_id;
\echo '--- P2 значення за замовчуванням'
SELECT state, received_on = CURRENT_DATE AS received_today FROM copy WHERE inv_no = 'INV-000002';
SELECT status FROM reader WHERE card_no = 'R-000001';
\echo '--- P3 ON UPDATE CASCADE: зміна коду рубрики переноситься в book і підрубрики'
UPDATE category SET code = '004.6' WHERE code = '004.65';
SELECT isbn, category_code FROM book;
\echo '--- P4 ON DELETE SET NULL: відкладений примірник видалено -> held_inv_no стає NULL'
INSERT INTO copy (inv_no, isbn, shelf) VALUES ('INV-000003', '9786170000001', 'Б-3-12');
INSERT INTO reservation (isbn, card_no, status, held_inv_no) VALUES ('9786170000001', 'R-000001', 'очікує', 'INV-000003');
DELETE FROM copy WHERE inv_no = 'INV-000003';
SELECT res_id, status, held_inv_no FROM reservation;
\echo '--- P5 ON DELETE CASCADE: видалення видання прибирає авторства (на окремій книзі без примірників)'
INSERT INTO book VALUES ('9786170000003', 'Чернетка', 2024, 'В', NULL, 'uk', '004');
INSERT INTO book_author VALUES ('9786170000003', 2, 1);
DELETE FROM book WHERE isbn = '9786170000003';
SELECT count(*) AS authorships_of_deleted_book FROM book_author WHERE isbn = '9786170000003';
