import json
import os
import sqlite3
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from library.models import Book, BookSelection

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "results.sqlite3"
READ_BOOK_IDS = [6, 8, 13, 26]


def save_results_to_sqlite(results: dict[int, object], db_path: Path = SQLITE_PATH) -> None:
    """Save or update task results in local SQLite database."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                task_no INTEGER PRIMARY KEY,
                result_json TEXT NOT NULL
            )
            """
        )
        for task_no, value in results.items():
            conn.execute(
                """
                INSERT INTO results (task_no, result_json)
                VALUES (?, ?)
                ON CONFLICT(task_no) DO UPDATE SET result_json = excluded.result_json
                """,
                (task_no, json.dumps(value, ensure_ascii=False)),
            )
        conn.commit()


def load_results_from_sqlite(db_path: Path = SQLITE_PATH) -> list[tuple[int, object]]:
    """Read saved task results from local SQLite database."""
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT task_no, result_json FROM results ORDER BY task_no"
        ).fetchall()
    return [(task_no, json.loads(result_json)) for task_no, result_json in rows]


def main() -> None:
    print("Книг в общем каталоге:", Book.objects.count())

    # Задание 1 (вариант 4): книги Карамзина (ID и названия).
    task1_result = list(
        Book.objects.filter(author="Карамзин")
        .order_by("id")
        .values("id", "title")
    )
    print("\n1. Книги Карамзина:")
    for item in task1_result:
        print(f"  {item['id']}: {item['title']}")

    # Задание 2 (вариант 4): пять книг от Я до А (при равном названии — по ID по возрастанию).
    task2_result = list(
        Book.objects.order_by("-title", "id")
        .values("id", "title")[:5]
    )
    print("\n2. Пять книг от Я до А:")
    for item in task2_result:
        print(f"  {item['id']}: {item['title']}")

    # Задание 3 (вариант 1): наличие романов через связь моделей (включая 0 экземпляров).
    novels = Book.objects.filter(genre="роман").select_related("bookcopy").order_by("id")
    task3_result = [
        {
            "id": book.id,
            "title": book.title,
            "available_copies": book.bookcopy.available_copies if hasattr(book, "bookcopy") else 0,
        }
        for book in novels
    ]
    print("\n3. Наличие романов:")
    for item in task3_result:
        print(f"  {item['id']}: {item['title']} — доступно {item['available_copies']}")

    # Задание 4 (вариант 3): количество книг в наличии (available_copies > 0).
    task4_result = Book.objects.filter(bookcopy__available_copies__gt=0).count()
    print("\n4. Книг в наличии:", task4_result)

    # Задание 5 (вариант 2): добавить минимум три прочитанные книги в личную book_selection.
    for book_id in READ_BOOK_IDS:
        BookSelection.objects.get_or_create(book_id=book_id)
    task5_result = list(
        BookSelection.objects.order_by("book_id").values_list("book_id", flat=True)
    )
    print("\n5. Личная подборка (прочитанные книги, ID):", task5_result)

    # Задание 3 (раздел 03): сохранить пять результатов в results.sqlite3 и прочитать заново.
    results = {
        1: task1_result,
        2: task2_result,
        3: task3_result,
        4: task4_result,
        5: task5_result,
    }
    save_results_to_sqlite(results)

    print("\nСохранённые данные из results.sqlite3:")
    for task_no, payload in load_results_from_sqlite():
        print(f"  task_no={task_no}: {payload}")


if __name__ == "__main__":
    main()
