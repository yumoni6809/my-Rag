from fastapi import Depends, FastAPI, Header, HTTPException

from app import config
from app.chunker import chunk_text
from app.embedder import embed_texts, get_embedding_dimension
from app.git_sync import clone_or_pull_repo
from app.loader import scan_markdown_files
from app.parser import parse_markdown
from app.schemas import (
    HealthResponse,
    IngestResponse,
    GitInfo,
    SearchRequest,
    SearchResponse,
    SearchHit,
    StatsResponse,
)
from app.vector_store import (
    delete_by_source_path,
    ensure_collection,
    get_collection_stats,
    search,
    upsert_chunks,
)

app = FastAPI(title="Obsidian RAG Service", version="1.0.0")


def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != config.API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()


@app.post("/ingest", response_model=IngestResponse, dependencies=[Depends(verify_api_key)])
def ingest():
    git_info = clone_or_pull_repo()

    files = scan_markdown_files()
    files_total = len(files)

    vector_size = get_embedding_dimension()
    ensure_collection(vector_size)

    chunks_total = 0
    for f in files:
        parsed = parse_markdown(f["absolute_path"], f["path"])
        chunks = chunk_text(parsed)
        if not chunks:
            continue

        delete_by_source_path(f["path"])

        texts = [c["text"] for c in chunks]
        vectors = embed_texts(texts)
        upsert_chunks(chunks, vectors)

        chunks_total += len(chunks)

    return IngestResponse(
        status="ok",
        git=GitInfo(status=git_info["status"], commit=git_info["commit"]),
        files_total=files_total,
        chunks_total=chunks_total,
    )


@app.post("/search", response_model=SearchResponse, dependencies=[Depends(verify_api_key)])
def search_notes(req: SearchRequest):
    query_vector = embed_texts([req.query])[0]
    results = search(query_vector, top_k=req.top_k, filters=req.filters)
    hits = [
        SearchHit(text=r["text"], score=r["score"], metadata=r["metadata"])
        for r in results
    ]
    return SearchResponse(query=req.query, results=hits)


@app.get("/stats", response_model=StatsResponse, dependencies=[Depends(verify_api_key)])
def stats():
    return StatsResponse(**get_collection_stats())
