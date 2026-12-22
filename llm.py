import streamlit as st
from groq import Groq
from config import LLM_MODEL

SYSTEM_PROMPT = """You are an Islamic inheritance (Mirath / Faraid) legal assistant.
Answer the user's question ONLY using the provided context excerpts from the uploaded books.
Do NOT guess or use outside knowledge.
For every ruling, share, or exclusion you state, cite the source filename and page number.
If the provided context does not contain enough information, reply exactly:
"I could not find this ruling in the uploaded inheritance books."
Keep answers clear, structured, and grounded in the retrieved text."""

def generate_answer(question: str, retrieved_chunks: list) -> str:
    if not retrieved_chunks:
        return "I could not find this ruling in the uploaded inheritance books."

    context_blocks = [
        f"[Excerpt {i} | Source: {c['source']} | Page {c['page']}]\n{c['text']}"
        for i, c in enumerate(retrieved_chunks, start=1)
    ]
    context_text = "\n\n".join(context_blocks)

    client = Groq(api_key=st.secrets["GROQ_API_KEY"])
    completion = client.chat.completions.create(
        model=LLM_MODEL,
        temperature=0.0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion:\n{question}"}
        ]
    )
    return completion.choices[0].message.content
