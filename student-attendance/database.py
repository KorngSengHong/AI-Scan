from contextlib import contextmanager
import os
import sqlite3

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(PROJECT_DIR, "attendance.db")
USE_SUPABASE = bool(os.environ.get("VERCEL"))
_supabase_client = None


@contextmanager
def _sqlite_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def _client():
    global _supabase_client
    if _supabase_client is None:
        supabase_url = os.environ.get("SUPABASE_URL")
        service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not supabase_url or not service_key:
            raise RuntimeError(
                "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in the "
                "Vercel project environment variables."
            )
        from supabase import create_client

        _supabase_client = create_client(supabase_url, service_key)
    return _supabase_client


def init_db():
    if USE_SUPABASE:
        return
    with _sqlite_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS attendance (
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('present', 'absent')),
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (student_id, attendance_date)
            )
            """
        )


def list_students():
    if USE_SUPABASE:
        response = (
            _client().table("students").select("id,name,class_name")
            .order("class_name").order("name").execute()
        )
        return response.data
    with _sqlite_connection() as connection:
        rows = connection.execute(
            "SELECT id, name, class_name FROM students ORDER BY class_name, name"
        ).fetchall()
        return [dict(row) for row in rows]


def add_student(name, class_name):
    if USE_SUPABASE:
        response = (
            _client().table("students")
            .insert({"name": name, "class_name": class_name})
            .execute()
        )
        return response.data[0]
    with _sqlite_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO students (name, class_name) VALUES (?, ?)",
            (name, class_name),
        )
        return {
            "id": cursor.lastrowid,
            "name": name,
            "class_name": class_name,
        }


def attendance_for_date(attendance_date):
    if USE_SUPABASE:
        records = (
            _client().table("attendance")
            .select("student_id,attendance_date,status")
            .eq("attendance_date", attendance_date.isoformat())
            .execute()
        ).data
        return {str(item["student_id"]): item["status"] for item in records}
    with _sqlite_connection() as connection:
        rows = connection.execute(
            "SELECT student_id, status FROM attendance WHERE attendance_date = ?",
            (attendance_date.isoformat(),),
        ).fetchall()
        return {str(row["student_id"]): row["status"] for row in rows}


def save_attendance(attendance_date, records):
    if USE_SUPABASE:
        if records:
            _client().table("attendance").upsert(
                [
                    {
                        "student_id": item["student_id"],
                        "attendance_date": attendance_date.isoformat(),
                        "status": item["status"],
                    }
                    for item in records
                ],
                on_conflict="student_id,attendance_date",
            ).execute()
        return
    with _sqlite_connection() as connection:
        connection.executemany(
            """
            INSERT INTO attendance (student_id, attendance_date, status)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, attendance_date)
            DO UPDATE SET status = excluded.status,
                          updated_at = CURRENT_TIMESTAMP
            """,
            [
                (item["student_id"], attendance_date.isoformat(), item["status"])
                for item in records
            ],
        )


def attendance_records(attendance_date):
    students = list_students()
    statuses = attendance_for_date(attendance_date)
    return [
        {
            "name": student["name"],
            "class_name": student["class_name"],
            "status": statuses.get(str(student["id"]), "not marked"),
        }
        for student in students
    ]
