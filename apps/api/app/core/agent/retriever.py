import os
import re

from core.databases.engine import SessionLocal
from core.databases.models import GuidelineChunk as Chunk
from core.databases.models import GuidelineDocument as Document
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

EMBEDDING_MODEL = "gemini-embedding-2"


def embedder(task):
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        task_type=task,
        output_dimensionality=768,
        request_options={"timeout": 10},
    )


def search_guidelines(
    query: str, top_k: int = 4, db: Session | None = None, *, intake=False
) -> list[dict]:
    """Active documents only. Ranking is a retrieval signal, never clinical confidence."""
    if db is None:
        with SessionLocal() as session:
            return search_guidelines(query, top_k, session, intake=intake)
    tokens = re.findall(r"\w{2,}", query[:2000].lower())[:24]
    if not tokens:
        return []
    # Only a user-supplied guideline question or a fixed topic may reach the embedder.
    stmt = select(Chunk, Document).join(Document).where(Document.is_active)
    terms = func.plainto_tsquery("simple", " ".join(tokens))
    priority = []
    if intake:
        terms = func.to_tsquery("simple", " | ".join(tokens))
        priority = [
            case((Document.source_code.in_(["pnpk_tb.pdf", "juknis_tb_komorbid.pdf"]), 0), else_=1)
        ]
    vector = func.to_tsvector("simple", Chunk.content)
    rank = func.ts_rank(vector, terms)
    limit = min(10, max(1, top_k))
    rows = db.execute(
        stmt.add_columns(rank)
        .where(vector.op("@@")(terms))
        .order_by(*priority, rank.desc(), Chunk.id)
        .limit(limit)
    ).all()
    if intake:
        # Do not send arbitrary patient text to the embedding provider.
        query = " ".join(
            t
            for t in tokens
            if t
            in {
                "batuk",
                "obat",
                "demam",
                "dahak",
                "mual",
                "jadwal",
                "sesak",
                "tcm",
                "pusing",
                "darah",
            }
        )
    if not rows and query and os.getenv("CLINICAL_VECTOR_SEARCH") == "1":
        try:
            embedding = embedder("RETRIEVAL_QUERY").embed_query(query[:2000])
            distance = Chunk.embedding.cosine_distance(embedding)
            with db.begin_nested():
                rows = db.execute(
                    stmt.add_columns(1 - distance)
                    .where(Chunk.embedding.is_not(None))
                    .order_by(*priority, distance, Chunk.id)
                    .limit(limit)
                ).all()
        except Exception:  # noqa: BLE001 - fail closed at the provider boundary
            # Never manufacture a match on embedding failure.
            return []
    return [
        {
            "id": str(chunk.id),
            "source": chunk.citation,
            "content": chunk.content,
            "page": chunk.page,
            "file": doc.source_code,
            "score": float(score),
            "version": doc.version,
        }
        for chunk, doc, score in rows
    ]
