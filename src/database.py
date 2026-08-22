

import sqlite3
from pathlib import Path


DATABASE_PATH = Path("data/aeroassist.db")


def create_database() -> None:


    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_name TEXT NOT NULL,
                system_name TEXT NOT NULL,
                section_title TEXT,
                page_number INTEGER,
                chunk_text TEXT NOT NULL,
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.commit()


def insert_document_chunk(
    document_name: str,
    system_name: str,
    section_title: str | None,
    page_number: int | None,
    chunk_text: str,
    embedding: str | None = None,
) -> int:


    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO document_chunks (
                document_name,
                system_name,
                section_title,
                page_number,
                chunk_text,
                embedding
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                document_name,
                system_name,
                section_title,
                page_number,
                chunk_text,
                embedding,
            ),
        )

        connection.commit()

        return cursor.lastrowid


def insert_multiple_chunks(
    document_name: str,
    system_name: str,
    chunks: list[str],
    embeddings: list[str],
    section_title: str | None = None,
    page_number: int | None = None,
) -> int:


    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunk sayısı ile embedding sayısı aynı olmalıdır."
        )

    records = [
        (
            document_name,
            system_name,
            section_title,
            page_number,
            chunk,
            embedding,
        )
        for chunk, embedding in zip(chunks, embeddings)
    ]

    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.cursor()

        cursor.executemany(
            """
            INSERT INTO document_chunks (
                document_name,
                system_name,
                section_title,
                page_number,
                chunk_text,
                embedding
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            records,
        )

        connection.commit()

    return len(records)


def get_all_document_chunks() -> list[tuple]:


    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                document_name,
                system_name,
                section_title,
                page_number,
                chunk_text,
                embedding
            FROM document_chunks
            ORDER BY id
            """
        )

        return cursor.fetchall()


def delete_chunks_by_document(document_name: str) -> int:


    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM document_chunks
            WHERE document_name = ?
            """,
            (document_name,),
        )

        deleted_count = cursor.rowcount
        connection.commit()

    return deleted_count


if __name__ == "__main__":
    create_database()
    print(f"Veritabanı hazır: {DATABASE_PATH}")