import os
from pathlib import Path
from uuid import UUID, uuid4
from sqlalchemy import String, create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from models import Category, Note, NoteInput

DB_PATH = Path(os.environ.get("TSV_DB_PATH", "data/notes.db"))
engine = create_engine(URL.create("sqlite+pysqlite", database=str(DB_PATH)))

class Base(DeclarativeBase):
    pass

class NoteRow(Base):
    __tablename__ = "notes"
    # По этому ключу выводим заметки в порядке добавления.
    position: Mapped[int] = mapped_column(primary_key=True)
    id: Mapped[str] = mapped_column(String(36), unique=True)
    title: Mapped[str]
    text: Mapped[str]
    category: Mapped[str]

def open_storage():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)

def close_storage():
    engine.dispose()

def list_notes(category: Category | None) -> list[Note]:
    query = select(NoteRow).order_by(NoteRow.position)
    if category is not None:
        query = query.where(NoteRow.category == category)
    with Session(engine) as session:
        return [Note.model_validate(row, from_attributes=True) for row in session.scalars(query)]

def create_note(data: NoteInput) -> Note:
    note = Note(id=uuid4(), **data.model_dump())
    with Session(engine) as session:
        session.add(NoteRow(**note.model_dump(mode="json")))
        session.commit()
    return note

def replace_note(note_id: UUID, data: NoteInput) -> Note | None:
    with Session(engine) as session:
        row = session.scalar(select(NoteRow).where(NoteRow.id == str(note_id)))
        if row is None:
            return None
        # PUT заменяет все поля заметки, UUID остаётся прежним.
        row.title = data.title
        row.text = data.text
        row.category = data.category
        session.commit()
    return Note(id=note_id, **data.model_dump())

def delete_note(note_id: UUID) -> bool:
    with Session(engine) as session:
        row = session.scalar(select(NoteRow).where(NoteRow.id == str(note_id)))
        if row is None:
            return False
        session.delete(row)
        session.commit()
    return True
