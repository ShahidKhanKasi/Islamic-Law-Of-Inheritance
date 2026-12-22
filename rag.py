import json
import faiss
import numpy as np
import streamlit as st
from sentence_transformers import SentenceTransformer
from config import EMBED_MODEL, INDEX_PATH, CHUNKS_PATH, TOP_K, MIN_SCORE

@st.cache_resource
def load_rag_assets():
    model = SentenceTransformer(EMBED_MODEL)
    index = faiss.read_index(INDEX_PATH)
    with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    return model, index, chunks

def search_docs(query: str, top_k: int = TOP_K):
    model, index, chunks = load_rag_assets()
    q_emb = model.encode([query], normalize_embeddings=True)
    q_emb = np.array(q_emb, dtype="float32")
    scores, indices = index.search(q_emb, top_k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1 or float(score) < MIN_SCORE:
            continue
        item = chunks[idx]
        results.append({
            "text": item["text"],
            "source": item["source"],
            "page": item["page"],
            "score": float(score)
        })
    return results
