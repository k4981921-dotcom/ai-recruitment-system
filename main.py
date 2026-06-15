from src.ingestion.resume_loader import load_resumes
from src.processing.chunker import simple_chunk
from src.embeddings.embedder import get_embedding
from src.retrieval.faiss_search import FAISSIndex
from src.scoring.scorer import score_candidate
from src.llm.reasoner import analyze_candidate

print("🚀 AI RECRUITMENT SYSTEM STARTED")

# Load resumes
resumes = load_resumes("data/resumes")
print("📊 Resumes loaded:", len(resumes))

all_chunks = []
metadata = []

# Step 1: Chunk resumes
for r in resumes:
    chunks = simple_chunk(r["text"])

    for c in chunks:
        all_chunks.append(c)
        metadata.append({
            "id": r["id"],
            "text": c
        })

# Step 2: Embeddings
embeddings = [get_embedding(c) for c in all_chunks]

dim = len(embeddings[0])
faiss_db = FAISSIndex(dim)

faiss_db.add(embeddings, metadata)

print("✅ INDEX READY")

# Step 3: Job query
job = "python sql data analyst machine learning"

query_vector = get_embedding(job)
results = faiss_db.search(query_vector, top_k=5)

print("\n🔥 AI HR DECISIONS:\n")

seen = set()

for r in results:
    cid = r["id"]

    if cid in seen:
        continue

    seen.add(cid)

    text = r["text"]

    # Step 4: scoring
    score = score_candidate(text, job)

    # Step 5: AI reasoning (LLM)
    ai_result = analyze_candidate(job, text, score)

    print("Candidate:", cid)
    print("Score:", score)
    print("AI Result:")
    print(ai_result)
    print("-" * 60)