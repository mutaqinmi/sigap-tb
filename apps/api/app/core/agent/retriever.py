from core.databases.models.guideline import GuidelineChunk
from sqlalchemy import select
from sqlalchemy.orm import Session
from core.databases.engine import SessionLocal
from core.agent.models import embedding_model

def search_guidelines(db: Session, query: str, top_k: int = 4) -> list[dict]:
    """Cari top_k chunk pedoman TB paling relevan dari pgvector."""
    query_vector = embedding_model.embed_query(query)

    stmt = (
        select(
            GuidelineChunk.source,
            GuidelineChunk.content,
            GuidelineChunk.metadata_,
            GuidelineChunk.embedding.cosine_distance(query_vector).label("distance"),
        )
        .order_by("distance")
        .limit(top_k)
    )
    rows = db.execute(stmt).all()

    return [
        {
            "source": row.source,
            "content": row.content,
            "page": (row.metadata_ or {}).get("page"),
            "file": (row.metadata_ or {}).get("file"),
            "score": round(1.0 - float(row.distance), 4),
        }
        for row in rows
    ]