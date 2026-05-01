from pydantic import BaseModel


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    filters: dict | None = None


class SearchHit(BaseModel):
    text: str
    score: float
    metadata: dict


class SearchResponse(BaseModel):
    query: str
    results: list[SearchHit]


class GitInfo(BaseModel):
    status: str
    commit: str


class IngestResponse(BaseModel):
    status: str
    git: GitInfo
    files_total: int
    chunks_total: int


class HealthResponse(BaseModel):
    status: str = "ok"


class StatsResponse(BaseModel):
    collection: str
    points_count: int
