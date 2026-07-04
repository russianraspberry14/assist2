# -*- coding: utf-8 -*-
"""rarag_eval.ipynb — RAGAS Evaluation for the UMD RA Assistant

Run this notebook AFTER rarag.py has been executed and MongoDB Atlas is populated.
It measures how well the RAG pipeline answers RA questions across three axes:
  - Faithfulness:       Does the answer stay grounded in the retrieved context?
  - Answer Relevancy:   Does the answer actually address the question asked?
  - Context Precision:  Are the retrieved chunks relevant to the question?
"""

# pip install ragas langchain-google-genai langchain-huggingface langchain-mongodb langchain-community pymongo sentence-transformers rank-bm25

# ============================================================
# 1. REBUILD THE PIPELINE
# (mirrors Phases 3-5 of rarag.py — must match exactly)
# ============================================================

# from google.colab import userdata
from pymongo import MongoClient
from langchain_mongodb import MongoDBAtlasVectorSearch
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.retrievers import BM25Retriever
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.documents import Document
import os

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
MONGO_URI      = os.environ["MONGODB_URI"]
EMBED_MODEL_ID = "BAAI/bge-small-en-v1.5"
BGE_PREFIX     = "Represent this sentence for searching relevant passages: "

SYSTEM_PROMPT = """You are an official AI assistant for Resident Assistants (RAs) at the University of Maryland.
Your answers are grounded exclusively in the RA Duty Manual provided to you as context.

Rules:
- Answer ONLY from the provided context excerpts — do not use outside knowledge
- Be clear, concise, and actionable — RAs may be handling a live situation right now
- If the answer is not found in the context, say exactly: "I don't have that in the RA Duty Manual. Please contact your Hall Director or supervisor."
- Never invent policies, phone numbers, or procedures
- Cite the relevant section or heading when it helps clarify your answer
"""

# Embeddings
embed_model = HuggingFaceEmbeddings(
    model_name=EMBED_MODEL_ID,
    encode_kwargs={"normalize_embeddings": True},
)

# MongoDB
client     = MongoClient(MONGO_URI)
collection = client["ra_assistant"]["duty_manual_chunks"]

# Dense retriever
vectorstore = MongoDBAtlasVectorSearch(
    collection=collection,
    embedding=embed_model,
    index_name="vector_index",
    text_key="text",
    embedding_key="embedding",
)
dense_retriever = vectorstore.as_retriever(search_kwargs={"k": 10})

# BM25 retriever
cursor   = collection.find({}, {"text": 1, "headings": 1, "pages": 1, "chunk_id": 1})
bm25_docs = [
    Document(
        page_content=doc["text"],
        metadata={"headings": doc.get("headings", ""), "pages": doc.get("pages", ""), "chunk_id": doc.get("chunk_id", 0)},
    )
    for doc in cursor
]
bm25_retriever = BM25Retriever.from_documents(bm25_docs, k=10)

# LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=GEMINI_API_KEY,
    temperature=0.1,
)

# RRF + formatting (identical to rarag.py)
def reciprocal_rank_fusion(dense_docs, sparse_docs, k=60, top_n=6):
    scores  = {}
    doc_map = {}
    for rank, doc in enumerate(dense_docs):
        key = doc.page_content[:120]
        scores[key]  = scores.get(key, 0) + 1 / (rank + k)
        doc_map[key] = doc
    for rank, doc in enumerate(sparse_docs):
        key = doc.page_content[:120]
        scores[key] = scores.get(key, 0) + 1 / (rank + k)
        doc_map.setdefault(key, doc)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [doc_map[key] for key, _ in ranked[:top_n]]

def format_context(docs):
    parts = []
    for i, doc in enumerate(docs, 1):
        heading = doc.metadata.get("headings", "")
        pages   = doc.metadata.get("pages", "")
        parts.append(f"[{i}] {heading} (p. {pages})\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)

def run_rag(question):
    """Run the full RAG pipeline. Returns (answer, retrieved_context_strings)."""
    dense_docs  = dense_retriever.invoke(BGE_PREFIX + question)
    sparse_docs = bm25_retriever.invoke(question)
    docs        = reciprocal_rank_fusion(dense_docs, sparse_docs)
    context_str = format_context(docs)
    contexts    = [doc.page_content for doc in docs]   # raw strings for RAGAS

    prompt = f"""{SYSTEM_PROMPT}

--- Context from RA Duty Manual ---
{context_str}
--- End of Context ---
RA question: {question}

Answer:"""

    response = llm.invoke(prompt)
    return response.content, contexts

# ============================================================
# 2. TEST DATASET
# ============================================================
# 15 questions covering common RA duty scenarios.
#
# `ground_truth` is the ideal answer you'd find in the manual.
# Fill these in for the Context Recall metric (optional but adds depth).
# Leave as None to skip recall and only compute the three core metrics.
# ============================================================

TEST_CASES = [
    {
        "question": "What should I do if a resident is locked out of their room?",
        "ground_truth": None,
    },
    {
        "question": "How do I handle a noise complaint from a resident?",
        "ground_truth": None,
    },
    {
        "question": "What are my responsibilities when responding to a medical emergency?",
        "ground_truth": None,
    },
    {
        "question": "What should I do if a resident discloses suicidal thoughts to me?",
        "ground_truth": None,
    },
    {
        "question": "How do I respond to a report of a physical altercation between two residents?",
        "ground_truth": None,
    },
    {
        "question": "What do I do if I find evidence of illegal substances in a resident's room?",
        "ground_truth": None,
    },
    {
        "question": "What are the steps to follow when a fire alarm goes off during duty?",
        "ground_truth": None,
    },
    {
        "question": "How do I document an incident that occurred during my duty shift?",
        "ground_truth": None,
    },
    {
        "question": "What should I do if a resident reports a sexual assault?",
        "ground_truth": None,
    },
    {
        "question": "Who do I contact for a maintenance emergency after business hours?",
        "ground_truth": None,
    },
    {
        "question": "What are my mandatory reporter obligations as an RA?",
        "ground_truth": None,
    },
    {
        "question": "How do I handle an intoxicated resident who needs assistance?",
        "ground_truth": None,
    },
    {
        "question": "What is the guest and visitor policy that residents must follow?",
        "ground_truth": None,
    },
    {
        "question": "What should I do if a resident's behavior is disrupting the floor community?",
        "ground_truth": None,
    },
    {
        "question": "How do I conduct duty rounds and what am I looking for?",
        "ground_truth": None,
    },
]

# ============================================================
# 3. RUN THE PIPELINE ON ALL TEST QUESTIONS
# ============================================================

from ragas import EvaluationDataset, SingleTurnSample

print("Running RAG pipeline on test questions...")
samples = []
for i, case in enumerate(TEST_CASES):
    print(f"  [{i+1}/{len(TEST_CASES)}] {case['question'][:60]}…")
    answer, contexts = run_rag(case["question"])

    sample_kwargs = {
        "user_input":          case["question"],
        "response":            answer,
        "retrieved_contexts":  contexts,
    }
    if case.get("ground_truth"):
        sample_kwargs["reference"] = case["ground_truth"]

    samples.append(SingleTurnSample(**sample_kwargs))

dataset = EvaluationDataset(samples=samples)
print(f"\nBuilt evaluation dataset with {len(samples)} samples.")

# ============================================================
# 4. RAGAS EVALUATION
# ============================================================
# We use Gemini as the evaluator LLM so we stay in the same
# provider ecosystem and don't need an OpenAI key.
# ============================================================

from ragas import evaluate
from ragas.metrics import Faithfulness, ResponseRelevancy, LLMContextPrecisionWithoutReference
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper

# Separate evaluator LLM — use temperature=0 for deterministic scoring
evaluator_llm = LangchainLLMWrapper(
    ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=GEMINI_API_KEY,
        temperature=0,
    )
)
evaluator_embeddings = LangchainEmbeddingsWrapper(embed_model)

metrics = [
    Faithfulness(llm=evaluator_llm),
    ResponseRelevancy(llm=evaluator_llm, embeddings=evaluator_embeddings),
    LLMContextPrecisionWithoutReference(llm=evaluator_llm),
]

print("Running RAGAS evaluation (this calls Gemini for each metric × sample)…")
results = evaluate(dataset=dataset, metrics=metrics)

# ============================================================
# 5. RESULTS
# ============================================================

import pandas as pd

df = results.to_pandas()

print("\n================================================")
print("  UMD RA Assistant — RAGAS Evaluation Results")
print("================================================")
print(f"  Faithfulness         (no hallucination): {results['faithfulness']:.3f}")
print(f"  Response Relevancy   (on-topic answers): {results['response_relevancy']:.3f}")
print(f"  Context Precision    (retrieval quality): {results['llm_context_precision_without_reference']:.3f}")
print("================================================")
print()
print("Score guide: 1.0 = perfect  |  > 0.8 = strong  |  < 0.6 = needs work")
print()

# Per-question breakdown
print("Per-question breakdown:")
cols = ["user_input", "faithfulness", "response_relevancy", "llm_context_precision_without_reference"]
display_cols = [c for c in cols if c in df.columns]
with pd.option_context("display.max_colwidth", 55, "display.float_format", "{:.3f}".format):
    print(df[display_cols].to_string(index=False))

# Surface the worst-performing questions for targeted improvement
print("\nLowest-faithfulness questions (potential hallucinations):")
if "faithfulness" in df.columns:
    worst = df.nsmallest(3, "faithfulness")[["user_input", "faithfulness"]]
    for _, row in worst.iterrows():
        print(f"  {row['faithfulness']:.3f}  {row['user_input'][:70]}")
