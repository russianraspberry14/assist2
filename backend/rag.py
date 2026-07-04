"""
RAG pipeline for the UMD RA Assistant.
The ingestion (PDF → chunks → MongoDB) lives in rarag.py (Colab).
This module handles query-time retrieval + Gemini generation.
"""

import asyncio
import os

from dotenv import load_dotenv
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from pymongo import MongoClient
from sentence_transformers import CrossEncoder

load_dotenv()

EMBED_MODEL_ID = "BAAI/bge-small-en-v1.5"
BGE_PREFIX = "Represent this sentence for searching relevant passages: "

SYSTEM_PROMPT = """You are an official AI assistant for Resident Assistants (RAs) at the University of Maryland.
Your answers are grounded exclusively in the RA Duty Manual provided to you as context.

Rules:
- Answer ONLY from the provided context excerpts — do not use outside knowledge
- Be clear, concise, and actionable — RAs may be handling a live situation right now
- If the answer is not found in the context, say exactly: "I don't have that in the RA Duty Manual. Please contact your Hall Director or supervisor."
- Never invent policies, phone numbers, or procedures
- Cite the relevant section or heading when it helps clarify your answer
"""

# Module-level singletons, built once at server startup via init()
_dense_retriever = None
_bm25_retriever = None
_cross_encoder = None
_llm = None


def init():
    """Call once at startup to build retrievers and LLM."""
    global _dense_retriever, _bm25_retriever, _cross_encoder, _llm
    mongo_uri = os.environ["MONGODB_URI"]
    gemini_key = os.environ["GEMINI_API_KEY"]

    embed_model = HuggingFaceEmbeddings(
        model_name=EMBED_MODEL_ID,
        encode_kwargs={"normalize_embeddings": True},
    )

    client = MongoClient(mongo_uri)
    collection = client["ra_assistant"]["duty_manual_chunks"]

    vectorstore = MongoDBAtlasVectorSearch(
        collection=collection,
        embedding=embed_model,
        index_name="vector_index",
        text_key="text",
        embedding_key="embedding",
    )
    _dense_retriever = vectorstore.as_retriever(search_kwargs={"k": 15})

    cursor = collection.find({}, {"text": 1, "headings": 1, "pages": 1, "chunk_id": 1})
    bm25_docs = [
        Document(
            page_content=doc["text"],
            metadata={
                "headings": doc.get("headings", ""),
                "pages": doc.get("pages", ""),
                "chunk_id": doc.get("chunk_id", 0),
            },
        )
        for doc in cursor
    ]
    _bm25_retriever = BM25Retriever.from_documents(bm25_docs, k=15)

    # Cross-encoder for re-ranking — much better precision than RRF alone
    _cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", max_length=512)

    _llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=gemini_key,
        temperature=0.1,
    )


async def _expand_query(question: str) -> list[str]:
    """Rephrase the question using formal policy language to improve recall.

    Users often speak colloquially ("drunk resident", "locked out at 2am") while
    the manual uses formal terms ("alcohol intoxication", "lockout procedure").
    Generating alternative phrasings before retrieval bridges this gap.
    """
    prompt = (
        "Rewrite the following question as 3 short keyword-style search queries "
        "using formal residential-life / university housing policy language. "
        "Return ONLY the 3 queries, one per line, no numbering or explanation.\n\n"
        f"Question: {question}\nQueries:"
    )
    response = await _llm.ainvoke(prompt)
    lines = [l.strip() for l in response.content.strip().splitlines() if l.strip()]
    # Always keep the original question so we don't lose literal matches
    return [question] + lines[:3]


def _deduplicate(docs: list[Document]) -> list[Document]:
    seen: set[str] = set()
    unique = []
    for doc in docs:
        key = doc.page_content[:120]
        if key not in seen:
            seen.add(key)
            unique.append(doc)
    return unique


def _rerank(question: str, docs: list[Document], top_n: int = 8) -> list[Document]:
    """Score every (question, chunk) pair with a cross-encoder, return top_n."""
    pairs = [(question, doc.page_content) for doc in docs]
    scores = _cross_encoder.predict(pairs)
    ranked = sorted(zip(scores, docs), key=lambda x: x[0], reverse=True)
    return [doc for _, doc in ranked[:top_n]]


def _format_context(docs: list) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        heading = doc.metadata.get("headings", "")
        pages = doc.metadata.get("pages", "")
        parts.append(f"[{i}] {heading} (p. {pages})\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def _build_sources(docs: list) -> list[dict]:
    sources = []
    for doc in docs:
        heading = doc.metadata.get("headings", "").strip()
        pages = doc.metadata.get("pages", "")
        excerpt = doc.page_content[:180].strip()
        if excerpt and len(excerpt) == 180:
            excerpt += "…"
        sources.append({"heading": heading, "pages": str(pages), "excerpt": excerpt})
    return sources


async def answer(question: str, history: list[dict]) -> tuple[str, list[dict]]:
    """Run a full RAG query. Returns (answer_text, sources)."""

    # 1. Expand the query into multiple phrasings in parallel with retrieval prep
    queries = await _expand_query(question)

    # 2. Retrieve candidates for every query variant, then deduplicate
    all_docs: list[Document] = []
    for q in queries:
        all_docs.extend(_dense_retriever.invoke(BGE_PREFIX + q))
        all_docs.extend(_bm25_retriever.invoke(q))
    candidates = _deduplicate(all_docs)

    # 3. Re-rank with cross-encoder (CPU-bound — run off the event loop)
    loop = asyncio.get_event_loop()
    docs = await loop.run_in_executor(None, _rerank, question, candidates)

    context = _format_context(docs)
    sources = _build_sources(docs)

    history_str = ""
    for turn in history[-6:]:
        role = "RA" if turn["role"] == "user" else "Assistant"
        history_str += f"{role}: {turn['content']}\n"

    prompt = f"""{SYSTEM_PROMPT}

--- Context from RA Duty Manual ---
{context}
--- End of Context ---
{"" if not history_str else chr(10) + "Conversation so far:" + chr(10) + history_str}
RA question: {question}

Answer:"""

    response = await _llm.ainvoke(prompt)
    return response.content, sources
