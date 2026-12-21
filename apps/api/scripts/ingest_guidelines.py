import os
import sys
from pathlib import Path
import time

sys.path.append(str(Path(__file__).resolve().parent.parent))

from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_google_genai._common import GoogleGenerativeAIError
from sqlalchemy import delete

from app.core.databases.engine import SessionLocal
from app.core.databases.models.guideline import GuidelineChunk

EMBEDDING_MODEL = "models/gemini-embedding-2"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

FILES_TO_INGEST = [
    # ("pnpk_tb.pdf", "PNPK Tata Laksana TB - Kemenkes RI"),
    # ("juknis_tb_komorbid.pdf", "Juknis TB dengan Komorbid - Kemenkes RI"),
    ("who_module4_treatment.pdf", "WHO Guidelines Module 4: TB Treatment"),
]


def ingest():
    embeddings = GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        task_type="RETRIEVAL_DOCUMENT",
        output_dimensionality=768
    )
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
    )

    with SessionLocal() as db:
        for filename, source_label in FILES_TO_INGEST:
            pdf_path = DATA_DIR / filename
            if not pdf_path.exists():
                print(f"[SKIP] File not found: {pdf_path}")
                continue

            print(f"[1/4] Reading {filename}...")
            reader = PdfReader(str(pdf_path))
            chunks_to_insert = []

            for page_num, page in enumerate(reader.pages, start=1):
                raw_text = page.extract_text() or ""
                if not raw_text.strip():
                    continue

                for chunk_text in splitter.split_text(raw_text):
                    chunks_to_insert.append((page_num, chunk_text))

            print(f"[2/4] Total {len(chunks_to_insert)} chunk. Deleting old data for '{source_label}'...")
            db.execute(delete(GuidelineChunk).where(GuidelineChunk.source == source_label))

            print(f"[3/4] Creating embeddings via Gemini (per batch)...")
            batch_size = 20
            for i in range(0, len(chunks_to_insert), batch_size):
                batch = chunks_to_insert[i : i + batch_size]
                texts = [item[1] for item in batch]

                while True:
                    try:
                        vectors = embeddings.embed_documents(texts)
                        break
                    except GoogleGenerativeAIError as e:
                        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                            print("   [Rate Limit] 429 Error, waiting for 45 seconds...")
                            time.sleep(45)
                        else:
                            raise

                rows = [
                    GuidelineChunk(
                        source=source_label,
                        content=text,
                        metadata_={"file": filename, "page": page_num},
                        embedding=vec,
                    )
                    for (page_num, text), vec in zip(batch, vectors)
                ]
                db.add_all(rows)
                db.commit()
                print(f"   -> Saved {min(i + batch_size, len(chunks_to_insert))}/{len(chunks_to_insert)} chunk")

                if i + batch_size < len(chunks_to_insert):
                    time.sleep(15)

            print(f"[4/4] Done: {source_label}\n")


if __name__ == "__main__":
    ingest()