from pathlib import Path
import json
from datetime import datetime

from fastmcp import FastMCP

from config import settings
from tools import web_search_raw, read_url_raw
from retriever import search_knowledge_base


mcp = FastMCP("SearchMCP")


@mcp.tool
def web_search(query: str) -> str:
    results = web_search_raw(query)

    lines = []
    for i, item in enumerate(results, start=1):
        lines.append(
            f"{i}. {item['title']}\n"
            f"URL: {item['url']}\n"
            f"Snippet: {item['snippet']}"
        )

    return "\n\n".join(lines)


@mcp.tool
def read_url(url: str) -> str:
    return read_url_raw(url)


@mcp.tool
def knowledge_search(query: str) -> str:
    try:
        result = search_knowledge_base(query)
        return f"[knowledge_search]\n{result}"
    except Exception as e:
        return f"Knowledge search error: {str(e)}"


@mcp.resource("resource://knowledge-base-stats")
def knowledge_base_stats() -> str:
    data_path = Path(settings.data_dir)
    vector_store_path = Path(settings.vector_store_dir)
    chunks_path = vector_store_path / "chunks.json"

    document_count = 0
    if data_path.exists():
        document_count = sum(
            1 for item in data_path.iterdir()
            if item.is_file() and item.suffix.lower() in {".pdf", ".txt", ".md"}
        )

    chunk_count = 0
    if chunks_path.exists():
        try:
            raw_chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
            chunk_count = len(raw_chunks)
        except Exception:
            chunk_count = 0

    last_updated = "unknown"
    if chunks_path.exists():
        ts = chunks_path.stat().st_mtime
        last_updated = datetime.fromtimestamp(ts).isoformat()

    return json.dumps(
        {
            "data_dir": str(data_path.resolve()),
            "vector_store_dir": str(vector_store_path.resolve()),
            "document_count": document_count,
            "chunk_count": chunk_count,
            "last_updated": last_updated,
        },
        ensure_ascii=False,
        indent=2,
    )


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=settings.search_mcp_port)