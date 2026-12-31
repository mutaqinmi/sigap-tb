from core.databases.engine import SessionLocal
from core.databases.models.labor import GuidelineChunk
from sqlalchemy import select
from sqlalchemy.orm import Session


def search_guidelines(query: str, top_k: int = 4, db: Session | None = None) -> list[dict]:
    """Cari chunk pedoman TB yang cocok berdasarkan teks."""
    if db is None:
        with SessionLocal() as session:
            return search_guidelines(query, top_k, session)
    stmt = (
        select(
            GuidelineChunk.content,
            GuidelineChunk.citation,
        )
        .where(GuidelineChunk.content.icontains(query, autoescape=True))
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
    return results
