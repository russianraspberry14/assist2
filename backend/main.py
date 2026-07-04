from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import rag


@asynccontextmanager
async def lifespan(app: FastAPI):
    rag.init()
    yield


app = FastAPI(title="UMD RA Assistant API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["*"],
)


class Message(BaseModel):
    role: str   # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[Message] = []


class Source(BaseModel):
    heading: str
    pages: str
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = []


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        history = [{"role": m.role, "content": m.content} for m in req.history]
        text, sources = await rag.answer(req.message, history)
        return ChatResponse(answer=text, sources=[Source(**s) for s in sources])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "ok"}
