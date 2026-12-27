from core.databases.models.labor import GuidelineChunk
from sqlalchemy import select
from sqlalchemy.orm import Session
from core.databases.engine import SessionLocal

def search_guidelines(query: str, top_k: int = 4, db: Session | None = None) -> list[dict]:
    """Cari chunk pedoman TB yang cocok berdasarkan teks."""
    owns_session = db is None
    if db is None:
        db = SessionLocal()
    stmt = (
        select(
            GuidelineChunk.content,
            GuidelineChunk.citation,
        )
        .where(GuidelineChunk.content.ilike(f"%{query}%"))
        .order_by(GuidelineChunk.chunk_number)
        .limit(top_k)
    )
    rows = db.execute(stmt).all()

    results = [
        {
            "source": row.citation,
            "content": row.content,
            "page": None,
            "file": None,
            "score": 1.0,
        }
        for row in rows
    ]
    if owns_session:
        db.close()
    return results