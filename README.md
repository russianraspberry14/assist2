# Assist^2

An AI-powered chatbot for Resident Assistants at the University of Maryland, grounded exclusively in the official RA Duty Manual. Built with a multi-stage RAG pipeline, hybrid retrieval, and a Next.js frontend deployed on Vercel.

Being a resident assistant for your peers is not an easy job. Although you are equipped with the skills and training for the job, your brain ends up choking in very serious situations due to a lack of experience. If you are on duty at a college campus, you are guaranteed to run into cases of alcohol poisoning, assaults amongst kids and substance abuse on Friday nights. I had a choking scare while running into a case of alcohol poisoning and forgot the procedure I had to follow. There wasn't enough time to go through the manual so I had to improvise. At that moment, I felt like I needed a resource that was quick and accurate because sometimes, assistants need assistance too!
---

## Demo

> ![App Screenshot](..\frontend\images\home.png)
> ![App Screenshot](..\frontend\images\correct.png)
> ![App Screenshot](..\frontend\images\accountability.png)

Live: [resassist-gray.vercel.app](https://resassist-gray.vercel.app)

---

## Architecture

```
User (browser)
     │
     ▼
Next.js Frontend (Vercel)
     │  /api/chat  (server-side proxy route)
     ▼
FastAPI Backend (Python)
     │
     ├─► Query Expansion (Gemini 2.5 Flash)
     │        └─ rewrites question into 3 policy-language variants
     │
     ├─► Dense Retrieval (MongoDB Atlas Vector Search)
     │        └─ BAAI/bge-small-en-v1.5 embeddings, k=15 per query
     │
     ├─► Sparse Retrieval (BM25)
     │        └─ exact keyword matching, k=15 per query
     │
     ├─► Deduplication + Cross-Encoder Re-ranking
     │        └─ ms-marco-MiniLM-L-6-v2, scores every (question, chunk) pair
     │
     └─► Generation (Gemini 2.5 Flash)
              └─ top 8 chunks as context, returns answer + citations
```

---

## Tech Stack

| Layer | Tech |
|---|---|
| Frontend | Next.js 16, React 19, Tailwind CSS 4 |
| Backend | FastAPI, Python, Uvicorn |
| LLM | Google Gemini 2.5 Flash |
| Vector DB | MongoDB Atlas Vector Search |
| Embeddings | BAAI/bge-small-en-v1.5 (HuggingFace) |
| Sparse Retrieval | BM25 (rank-bm25) |
| Re-ranking | cross-encoder/ms-marco-MiniLM-L-6-v2 (sentence-transformers) |
| Ingestion | Python (Google Colab), LangChain, PyMuPDF |
| Deployment | Vercel (frontend) |

---

## RAG Pipeline

This was the core engineering challenge. A naive RAG setup: embed the PDF, store chunks, retrieve on cosine similarity, produced poor results because RAs ask questions in everyday language while the duty manual uses formal policy language. "Someone is drunk on my floor" doesn't lexically match "alcohol intoxication response protocol."

The pipeline has three stages designed to close that gap.

### Stage 1: Query Expansion

Before any retrieval happens, the user's question is sent to Gemini with a prompt that asks for 3 alternative phrasings in formal residential-life language. The original question is always kept to preserve exact matches.

```
User:    "what do i do if someone is drunk"
Queries: ["what do i do if someone is drunk",        ← original
          "alcohol intoxication resident response",   ← expansion 1
          "substance use policy RA duty protocol",    ← expansion 2
          "intoxicated student housing procedure"]    ← expansion 3
```

All 4 queries are run through both retrievers independently, giving the system 4× the surface area to find relevant chunks.

### Stage 2: Hybrid Retrieval + Deduplication

Each query hits two retrievers in parallel, returning up to 15 results each:

- **Dense (semantic):** MongoDB Atlas Vector Search using `bge-small-en-v1.5` embeddings. Good at conceptual similarity — "lockout" and "key access" score well together even with no shared words.
- **Sparse (BM25):** In-memory BM25 over all chunks loaded at startup. Good at exact keyword precision — catches specific policy terms, section names, and jargon the manual uses verbatim.

After retrieving across all 4 query variants from both retrievers (~120 candidates total), duplicates are removed by comparing the first 120 characters of each chunk's content.

### Stage 3: Cross-Encoder Re-ranking

The remaining candidates are passed to `cross-encoder/ms-marco-MiniLM-L-6-v2`, a model that reads the **original user question and each chunk together** in a single forward pass. Unlike embeddings, which score the question and chunk independently and then compare, a cross-encoder sees the full pair — so it can reason about relevance, not just similarity.

Each pair gets a scalar score. The top 8 by score are passed to the LLM as context.

This stage is CPU-bound, so it runs in a thread pool executor to avoid blocking the async event loop.

### Generation

The top 8 chunks are formatted with their section heading and page number, then passed to Gemini 2.5 Flash with a strict system prompt: answer only from the provided context, never invent policies or phone numbers, and if the answer isn't there, say so and escalate to the Hall Director. The response includes citations back to the source chunks, which the frontend renders as an expandable sources panel.

---

## Data Ingestion

The ingestion pipeline lives in `rarag.py` and was run as a Google Colab notebook. High-level steps:

1. Parse the RA Duty Manual PDF with PyMuPDF
2. Chunk the text with LangChain's text splitter
3. Embed each chunk with `bge-small-en-v1.5`
4. Store chunks + embeddings in MongoDB Atlas, with metadata: `heading`, `pages`, `chunk_id`
5. Create a Vector Search index in the Atlas UI on the `embedding` field

---

## What I Learned

**On retrieval:** The hardest part wasn't generation — it was retrieval. A language model can only answer as well as the chunks it receives. Early versions failed when users paraphrased questions because BM25 requires exact keyword overlap and cosine similarity alone isn't enough for short, colloquial queries. The combination of query expansion, hybrid retrieval, and cross-encoder re-ranking addressed this systematically rather than by tuning individual hyperparameters.

**On hallucination control:** Constraining the model to only answer from the provided context required both a strict system prompt and accepting that sometimes the right answer is "I don't know — contact your Hall Director." For a tool RAs might use during a live duty situation, a confident wrong answer is worse than an honest non-answer.


