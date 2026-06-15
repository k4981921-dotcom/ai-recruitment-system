import sys
import os
sys.path.insert(0, os.path.abspath("."))

from src.ingestion.resume_loader import load_resumes
from src.processing.chunker import simple_chunk
from src.embeddings.embedder import get_embedding
from src.retrieval.faiss_search import FAISSIndex
from src.scoring.scorer import score_candidate
from src.llm.reasoner import analyze_candidate


def run_pipeline(resume_dir: str, job_description: str, top_k: int = 5):
    results = []

    # Step 1: Load resumes
    resumes = load_resumes(resume_dir)
    if not resumes:
        return []

    # Store full resume text by ID
    full_texts = {r["id"]: r["text"] for r in resumes}

    # Step 2: Chunk + embed
    all_chunks = []
    metadata = []

    for r in resumes:
        chunks = simple_chunk(r["text"])
        for c in chunks:
            all_chunks.append(c)
            metadata.append({"id": r["id"], "text": c})

    embeddings = [get_embedding(c) for c in all_chunks]

    # Step 3: Build FAISS index
    dim = len(embeddings[0])
    faiss_db = FAISSIndex(dim)
    faiss_db.add(embeddings, metadata)

    # Step 4: Search
    query_vector = get_embedding(job_description)
    search_results = faiss_db.search(query_vector, top_k=top_k * 3)

    # Step 5: Score + LLM (one per candidate)
    seen = set()

    for r in search_results:
        cid = r["id"]
        if cid in seen:
            continue
        seen.add(cid)

        # ✅ Use FULL resume text for scoring and LLM
        full_text = full_texts.get(cid, r["text"])
        score = score_candidate(full_text, job_description)
        ai = analyze_candidate(job_description, full_text[:1500], score)

        # ai is already a dict now (fixed in reasoner.py)
        results.append({
            "name": cid,
            "score": score,
            "recommendation": ai.get("recommendation", "N/A"),
            "strengths": ai.get("strengths", []),
            "weaknesses": ai.get("weaknesses", []),
            "reasoning": ai.get("reason", "")
        })

        if len(seen) >= top_k:
            break

    results.sort(key=lambda x: x["score"], reverse=True)
    return results