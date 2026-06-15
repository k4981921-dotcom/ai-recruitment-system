from vectorstore.store import get_collection


def search_resumes(query: str, n_results: int = 5) -> list:
    """Search CVs by semantic similarity."""
    collection = get_collection()
    if collection.count() == 0:
        return []
    n = min(n_results, collection.count())
    results = collection.query(query_texts=[query], n_results=n)
    output = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        output.append({
            "filename": meta.get("filename", f"CV_{i+1}"),
            "filepath": meta.get("filepath", ""),
            "text": doc
        })
    return output


def get_all_resumes() -> list:
    """Return all indexed CVs from the vector store."""
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return []
    results = collection.get(limit=total)
    output = []
    seen = set()
    for i, doc in enumerate(results["documents"]):
        meta = results["metadatas"][i]
        fname = meta.get("filename", f"CV_{i+1}")
        if fname not in seen:
            seen.add(fname)
            output.append({
                "filename": fname,
                "filepath": meta.get("filepath", ""),
                "text": doc
            })
    return output