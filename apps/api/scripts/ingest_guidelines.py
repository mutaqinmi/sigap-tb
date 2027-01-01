"""Import selected PDFs sequentially. Each file commits as one inactive version."""

import argparse
import hashlib
import sys
import time
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR / "app"))

from core.agent.retriever import EMBEDDING_MODEL, embedder
from core.databases.engine import SessionLocal
from core.databases.models import GuidelineChunk, GuidelineDocument
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_google_genai._common import GoogleGenerativeAIError
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlalchemy import select

DATA_DIR = API_DIR / "data" / "raw"
BATCH_SIZE = 20

# Comment out any PDF to skip it. Existing database entries are left alone.
FILES_TO_INGEST = [
    # ("pnpk_tb.pdf", "PNPK Tata Laksana TB - Kemenkes RI"),
    # ("juknis_tb_komorbid.pdf", "Juknis TB dengan Komorbid - Kemenkes RI"),
    ("who_module4_treatment.pdf", "WHO Guidelines Module 4: TB Treatment"),
]


def embed_batch(model: GoogleGenerativeAIEmbeddings, texts: list[str]):
    for attempt in range(6):
        try:
            vectors = model.embed_documents(texts)
            if len(vectors) != len(texts) or any(len(vec) != 768 for vec in vectors):
                raise ValueError("Expected one 768-dimensional Google embedding per chunk")
            return vectors
        except GoogleGenerativeAIError as exc:
            if attempt == 5 or not any(s in str(exc) for s in ("429", "RESOURCE_EXHAUSTED")):
                raise
            print("[Rate limit] Retrying in 45 seconds...", flush=True)
            time.sleep(45)


class DuplicateVersion(ValueError):
    pass


def ingest(db, path, title, version, *, vectors=False):
    existing = db.scalar(
        select(GuidelineDocument.id).where(
            GuidelineDocument.source_code == path.name, GuidelineDocument.version == version
        )
    )
    if existing is not None:
        raise DuplicateVersion(f"{path.name} ({version}) already exists")

    print(f"[1/4] Reading {path.name}...", flush=True)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = [
        (page_number, text)
        for page_number, page in enumerate(PdfReader(path).pages, 1)
        for text in splitter.split_text(page.extract_text() or "")
        if text.strip()
    ]
    if not chunks:
        raise ValueError(f"No readable text in {path.name}")
    print(f"[2/4] {len(chunks)} chunks, version {version}")
    doc = GuidelineDocument(title=title, source_code=path.name, version=version, is_active=False)
    db.add(doc)
    db.flush()

    # The retriever provides the same Gemini model and dimension for document and query vectors.
    model = embedder("RETRIEVAL_DOCUMENT") if vectors else None
    print(f"[3/4] Embedding with Google {EMBEDDING_MODEL}" if model else "[3/4] Text only")
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        embeddings = (
            embed_batch(model, [text for _, text in batch]) if model else [None] * len(batch)
        )
        for n, ((page, text), vec) in enumerate(zip(batch, embeddings, strict=True), start + 1):
            db.add(GuidelineChunk(
                document_id=doc.id, chunk_number=n, page=page, content=text,
                citation=f"{title} ({version}), hal. {page}, #{n}", embedding=vec,
            ))
        db.flush()
        end = start + len(batch)
        print(f"  Prepared {end}/{len(chunks)} chunks", flush=True)
        if model and end < len(chunks):
            time.sleep(15)
    return doc.id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", help="Override FILES_TO_INGEST for one PDF")
    parser.add_argument("--title")
    parser.add_argument("--version", help="Defaults to a fingerprint of the PDF")
    parser.add_argument("--vectors", action=argparse.BooleanOptionalAction, default=True,
                        help="Generate Google Gemini embeddings (default enabled)")
    args = parser.parse_args()
    if not args.path and (args.title or args.version):
        parser.error("--title and --version require a single PDF path")
    files = (
        [(args.path, args.title or args.path.stem)]
        if args.path else [(DATA_DIR / name, title) for name, title in FILES_TO_INGEST]
    )
    for path, title in files:
        if not path.is_file():
            if args.path:
                parser.error(f"File not found: {path}")
            print(f"[SKIP] File not found: {path}")
            continue
        version = args.version or hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        try:
            with SessionLocal.begin() as db:
                key = ingest(db, path, title, version, vectors=args.vectors)
        except DuplicateVersion as exc:
            print(f"[SKIP] {exc}")
            continue
        print(f"[4/4] Saved {path.name}. Inactive pending review: {key}", flush=True)


if __name__ == "__main__":
    main()
