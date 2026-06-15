from sentence_transformers import SentenceTransformer

# load model once (important)
model = SentenceTransformer("all-MiniLM-L6-v2")


def get_embedding(text):
    return model.encode(text)


def embed_chunks(chunks):
    return [model.encode(c) for c in chunks]