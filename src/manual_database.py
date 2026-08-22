

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


DATABASE_PATH = Path("data/aeroassist.db")
DOCUMENTS_ROOT = Path("documents/manuals")


def get_connection() -> sqlite3.Connection:


    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.row_factory = sqlite3.Row

    return connection


def create_manual_database() -> None:


    with closing(get_connection()) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS manuals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                file_name TEXT NOT NULL,
                relative_path TEXT NOT NULL UNIQUE,

                manual_type TEXT NOT NULL
                    DEFAULT 'Unclassified',

                aircraft_model TEXT,
                revision TEXT,

                file_hash TEXT NOT NULL,
                file_size INTEGER NOT NULL,

                page_count INTEGER,

                processing_status TEXT NOT NULL
                    DEFAULT 'discovered',

                error_message TEXT,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            );


            CREATE TABLE IF NOT EXISTS manual_pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                manual_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,

                raw_text TEXT,
                text_length INTEGER NOT NULL
                    DEFAULT 0,

                has_text INTEGER NOT NULL
                    DEFAULT 0,

                manual_type TEXT NOT NULL
                    DEFAULT 'Unclassified',

                ata_chapter TEXT,
                ata_code TEXT,

                system_name TEXT NOT NULL
                    DEFAULT 'Unclassified',

                section_type TEXT NOT NULL
                    DEFAULT 'Unclassified',

                section_title TEXT,

                classification_confidence REAL NOT NULL
                    DEFAULT 0.0,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (manual_id)
                    REFERENCES manuals(id)
                    ON DELETE CASCADE,

                UNIQUE (
                    manual_id,
                    page_number
                )
            );


            CREATE TABLE IF NOT EXISTS manual_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                manual_id INTEGER NOT NULL,
                page_id INTEGER,

                chunk_index INTEGER NOT NULL,

                page_start INTEGER,
                page_end INTEGER,

                manual_type TEXT NOT NULL
                    DEFAULT 'Unclassified',

                ata_chapter TEXT,
                ata_code TEXT,

                system_name TEXT NOT NULL
                    DEFAULT 'Unclassified',

                section_type TEXT NOT NULL
                    DEFAULT 'Unclassified',

                section_title TEXT,

                chunk_text TEXT NOT NULL,
                word_count INTEGER NOT NULL,

                embedding TEXT,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (manual_id)
                    REFERENCES manuals(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (page_id)
                    REFERENCES manual_pages(id)
                    ON DELETE SET NULL,

                UNIQUE (
                    manual_id,
                    chunk_index
                )
            );


            CREATE INDEX IF NOT EXISTS
                idx_manuals_manual_type
            ON manuals (
                manual_type
            );


            CREATE INDEX IF NOT EXISTS
                idx_manuals_file_hash
            ON manuals (
                file_hash
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_pages_manual_id
            ON manual_pages (
                manual_id
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_pages_ata
            ON manual_pages (
                ata_chapter,
                ata_code
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_pages_system
            ON manual_pages (
                system_name
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_chunks_manual_id
            ON manual_chunks (
                manual_id
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_chunks_ata
            ON manual_chunks (
                ata_chapter,
                ata_code
            );


            CREATE INDEX IF NOT EXISTS
                idx_manual_chunks_system
            ON manual_chunks (
                system_name
            );
            """
        )

        connection.commit()


def calculate_file_hash(
    file_path: str | Path,
    block_size: int = 1024 * 1024,
) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Dosya bulunamadı: {path}"
        )

    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        while True:
            data_block = file.read(block_size)

            if not data_block:
                break

            sha256.update(data_block)

    return sha256.hexdigest()


def create_relative_manual_path(
    file_path: str | Path,
) -> str:


    path = Path(file_path).resolve()
    root = DOCUMENTS_ROOT.resolve()

    try:
        relative_path = path.relative_to(root)

    except ValueError as error:
        raise ValueError(
            "Manuel dosyası documents/manuals "
            "klasörünün içinde olmalıdır."
        ) from error

    return relative_path.as_posix()


def register_manual(
    file_path: str | Path,
    manual_type: str = "Unclassified",
    aircraft_model: str | None = None,
    revision: str | None = None,
) -> int:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Manuel bulunamadı: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"Verilen yol bir dosya değil: {path}"
        )

    relative_path = create_relative_manual_path(path)
    file_hash = calculate_file_hash(path)
    file_size = path.stat().st_size

    with closing(get_connection()) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO manuals (
                file_name,
                relative_path,
                manual_type,
                aircraft_model,
                revision,
                file_hash,
                file_size,
                processing_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(relative_path)
            DO UPDATE SET
                file_name = excluded.file_name,
                manual_type = excluded.manual_type,
                aircraft_model = excluded.aircraft_model,
                revision = excluded.revision,
                file_hash = excluded.file_hash,
                file_size = excluded.file_size,
                processing_status = 'discovered',
                error_message = NULL,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                path.name,
                relative_path,
                manual_type,
                aircraft_model,
                revision,
                file_hash,
                file_size,
                "discovered",
            ),
        )

        connection.commit()

        cursor.execute(
            """
            SELECT id
            FROM manuals
            WHERE relative_path = ?
            """,
            (relative_path,),
        )

        record = cursor.fetchone()

        if record is None:
            raise RuntimeError(
                "Manuel kaydı oluşturuldu ancak "
                "veritabanından geri okunamadı."
            )

        return int(record["id"])


def update_manual_status(
    manual_id: int,
    processing_status: str,
    page_count: int | None = None,
    error_message: str | None = None,
) -> None:

    allowed_statuses = {
        "discovered",
        "reading",
        "classified",
        "embedding",
        "completed",
        "failed",
        "ocr_required",
    }

    if processing_status not in allowed_statuses:
        raise ValueError(
            f"Geçersiz durum: {processing_status}"
        )

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE manuals
            SET
                processing_status = ?,
                page_count = COALESCE(?, page_count),
                error_message = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                processing_status,
                page_count,
                error_message,
                manual_id,
            ),
        )

        connection.commit()


def get_manual_by_id(
    manual_id: int,
) -> dict[str, Any] | None:

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT *
            FROM manuals
            WHERE id = ?
            """,
            (manual_id,),
        )

        record = cursor.fetchone()

        if record is None:
            return None

        return dict(record)


def get_manual_by_relative_path(
    relative_path: str,
) -> dict[str, Any] | None:

    normalized_path = (
        relative_path
        .replace("\\", "/")
        .strip()
    )

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT *
            FROM manuals
            WHERE relative_path = ?
            """,
            (normalized_path,),
        )

        record = cursor.fetchone()

        if record is None:
            return None

        return dict(record)


def get_manual_counts() -> dict[str, int]:


    with closing(get_connection()) as connection:
        manual_count = connection.execute(
            "SELECT COUNT(*) FROM manuals"
        ).fetchone()[0]

        page_count = connection.execute(
            "SELECT COUNT(*) FROM manual_pages"
        ).fetchone()[0]

        chunk_count = connection.execute(
            "SELECT COUNT(*) FROM manual_chunks"
        ).fetchone()[0]

    return {
        "manuals": int(manual_count),
        "pages": int(page_count),
        "chunks": int(chunk_count),
    }


def delete_manual_content(
    manual_id: int,
) -> None:

    with closing(get_connection()) as connection:
        connection.execute(
            """
            DELETE FROM manual_chunks
            WHERE manual_id = ?
            """,
            (manual_id,),
        )

        connection.execute(
            """
            DELETE FROM manual_pages
            WHERE manual_id = ?
            """,
            (manual_id,),
        )

        connection.commit()

def upsert_manual_page(
    manual_id: int,
    page_number: int,
    raw_text: str,
    manual_type: str,
    ata_chapter: str | None,
    ata_code: str | None,
    system_name: str,
    section_type: str,
    section_title: str | None,
    classification_confidence: float,
) -> int:


    cleaned_text = raw_text.strip()
    text_length = len(cleaned_text)
    has_text = 1 if cleaned_text else 0

    with closing(get_connection()) as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO manual_pages (
                manual_id,
                page_number,
                raw_text,
                text_length,
                has_text,
                manual_type,
                ata_chapter,
                ata_code,
                system_name,
                section_type,
                section_title,
                classification_confidence
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT (
                manual_id,
                page_number
            )
            DO UPDATE SET
                raw_text = excluded.raw_text,
                text_length = excluded.text_length,
                has_text = excluded.has_text,
                manual_type = excluded.manual_type,
                ata_chapter = excluded.ata_chapter,
                ata_code = excluded.ata_code,
                system_name = excluded.system_name,
                section_type = excluded.section_type,
                section_title = excluded.section_title,
                classification_confidence =
                    excluded.classification_confidence
            """,
            (
                manual_id,
                page_number,
                cleaned_text,
                text_length,
                has_text,
                manual_type,
                ata_chapter,
                ata_code,
                system_name,
                section_type,
                section_title,
                classification_confidence,
            ),
        )

        connection.commit()

        cursor.execute(
            """
            SELECT id
            FROM manual_pages
            WHERE manual_id = ?
              AND page_number = ?
            """,
            (
                manual_id,
                page_number,
            ),
        )

        record = cursor.fetchone()

        if record is None:
            raise RuntimeError(
                "Sayfa kaydedildi ancak yeniden okunamadı."
            )

        return int(record["id"])


def get_manual_pages(
    manual_id: int,
) -> list[dict[str, Any]]:


    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT *
            FROM manual_pages
            WHERE manual_id = ?
            ORDER BY page_number
            """,
            (manual_id,),
        )

        return [
            dict(record)
            for record in cursor.fetchall()
        ]


def update_manual_type(
    manual_id: int,
    manual_type: str,
) -> None:


    if not manual_type.strip():
        return

    with closing(get_connection()) as connection:
        connection.execute(
            """
            UPDATE manuals
            SET
                manual_type = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                manual_type,
                manual_id,
            ),
        )

        connection.commit()
def get_all_manuals() -> list[dict[str, Any]]:

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            SELECT *
            FROM manuals
            ORDER BY id
            """
        )

        return [
            dict(record)
            for record in cursor.fetchall()
        ]


def delete_manual_chunks(
    manual_id: int,
) -> int:

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            DELETE FROM manual_chunks
            WHERE manual_id = ?
            """,
            (manual_id,),
        )

        deleted_count = cursor.rowcount
        connection.commit()

    return deleted_count


def insert_manual_chunks(
    chunk_records: list[dict[str, Any]],
) -> int:

    if not chunk_records:
        return 0

    with closing(get_connection()) as connection:
        connection.executemany(
            """
            INSERT INTO manual_chunks (
                manual_id,
                page_id,
                chunk_index,
                page_start,
                page_end,
                manual_type,
                ata_chapter,
                ata_code,
                system_name,
                section_type,
                section_title,
                chunk_text,
                word_count,
                embedding
            )
            VALUES (
                :manual_id,
                :page_id,
                :chunk_index,
                :page_start,
                :page_end,
                :manual_type,
                :ata_chapter,
                :ata_code,
                :system_name,
                :section_type,
                :section_title,
                :chunk_text,
                :word_count,
                :embedding
            )

            ON CONFLICT (
                manual_id,
                chunk_index
            )
            DO UPDATE SET
                page_id = excluded.page_id,
                page_start = excluded.page_start,
                page_end = excluded.page_end,
                manual_type = excluded.manual_type,
                ata_chapter = excluded.ata_chapter,
                ata_code = excluded.ata_code,
                system_name = excluded.system_name,
                section_type = excluded.section_type,
                section_title = excluded.section_title,
                chunk_text = excluded.chunk_text,
                word_count = excluded.word_count,
                embedding = excluded.embedding
            """,
            chunk_records,
        )

        connection.commit()

    return len(chunk_records)


def get_manual_chunks(
    manual_id: int,
    limit: int | None = None,
) -> list[dict[str, Any]]:

    sql = """
        SELECT *
        FROM manual_chunks
        WHERE manual_id = ?
        ORDER BY chunk_index
    """

    parameters: list[Any] = [
        manual_id
    ]

    if limit is not None:
        sql += " LIMIT ?"
        parameters.append(limit)

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            sql,
            parameters,
        )

        return [
            dict(record)
            for record in cursor.fetchall()
        ]

def get_searchable_manual_chunks(
    manual_type: str | None = None,
    ata_chapter: str | None = None,
    system_name: str | None = None,
) -> list[dict[str, Any]]:

    conditions = [
        "mc.embedding IS NOT NULL",
        "TRIM(mc.embedding) <> ''",
        "m.processing_status = 'completed'",
        "mc.word_count >= 12",
        """
        UPPER(mc.chunk_text)
        NOT LIKE '%INTENTIONALLY LEFT BLANK%'
        """,
    ]

    parameters: list[Any] = []

    if (
        manual_type
        and manual_type != "Tüm Manueller"
    ):
        conditions.append(
            """
            (
                mc.manual_type = ?
                OR m.manual_type = ?
            )
            """
        )

        parameters.extend([
            manual_type,
            manual_type,
        ])

    if ata_chapter:
        normalized_ata = (
            ata_chapter
            .upper()
            .replace("ATA", "")
            .strip()
        )

        conditions.append(
            "mc.ata_chapter = ?"
        )

        parameters.append(normalized_ata)

    if (
        system_name
        and system_name != "Tüm Sistemler"
    ):
        conditions.append(
            "mc.system_name = ?"
        )

        parameters.append(system_name)

    where_clause = " AND ".join(
        conditions
    )

    sql = f"""
        SELECT
            mc.id AS chunk_id,
            mc.manual_id,
            m.file_name,
            m.relative_path,

            COALESCE(
                NULLIF(
                    mc.manual_type,
                    'Unclassified'
                ),
                m.manual_type
            ) AS effective_manual_type,

            m.aircraft_model,
            m.revision,

            mc.chunk_index,
            mc.page_start,
            mc.page_end,

            mc.ata_chapter,
            mc.ata_code,
            mc.system_name,
            mc.section_type,
            mc.section_title,

            mc.chunk_text,
            mc.word_count,
            mc.embedding

        FROM manual_chunks AS mc

        INNER JOIN manuals AS m
            ON m.id = mc.manual_id

        WHERE {where_clause}

        ORDER BY
            m.id,
            mc.chunk_index
    """

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            sql,
            parameters,
        )

        return [
            dict(record)
            for record in cursor.fetchall()
        ]

if __name__ == "__main__":
    create_manual_database()

    counts = get_manual_counts()

    print("Genel manuel veritabanı hazır.")
    print(f"Manuel sayısı: {counts['manuals']}")
    print(f"Sayfa sayısı: {counts['pages']}")
    print(f"Chunk sayısı: {counts['chunks']}")