"""So sánh chunking x retrieval cho RAG tiếng Việt. Chạy: python rag.py [--dense]"""
import csv, glob, re, sys, unicodedata
from functools import lru_cache
import numpy as np
from rank_bm25 import BM25Okapi

def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).lower().split())

def tok(s):
    w = re.findall(r"\w+", norm(s))
    return w + [a + "_" + b for a, b in zip(w, w[1:])]  # unigram + bigram

def load():
    return [open(f, encoding="utf-8").read() for f in sorted(glob.glob("data/*.txt"))]

# ---- Chunking ----
def fixed(text, size=80, overlap=20):
    w = text.split()
    return [" ".join(w[i:i + size]) for i in range(0, max(len(w) - overlap, 1), size - overlap)]

def sentence(text, size=80):
    out, cur = [], ""
    for s in re.split(r"(?<=[.!?;])\s+|\n+", text):
        if cur and len((cur + " " + s).split()) > size:
            out.append(cur)
            cur = ""
        cur = (cur + " " + s).strip()
    return out + [cur] if cur else out

def by_article(text):
    return [p.strip() for p in re.split(r"(?m)^(?=Điều \d+)", text) if p.strip()]

CHUNKERS = {"fixed": fixed, "sentence": sentence, "article": by_article}

# ---- Retrieval ----
@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("intfloat/multilingual-e5-small")

class Index:
    def __init__(self, chunker, dense=False, docs=None):
        self.chunks = [c for d in (docs or load()) for c in CHUNKERS[chunker](d)]
        self.bm25 = BM25Okapi([tok(c) for c in self.chunks])
        self.vec = None
        if dense:
            self.vec = embedder().encode(["passage: " + c for c in self.chunks], normalize_embeddings=True)

    def search(self, q, method="bm25", k=3):
        ranks = []
        if method in ("bm25", "hybrid"):
            ranks.append(np.argsort(-self.bm25.get_scores(tok(q))))
        if method in ("dense", "hybrid"):
            v = embedder().encode("query: " + q, normalize_embeddings=True)
            ranks.append(np.argsort(-(self.vec @ v)))
        score = {}
        for r in ranks:  # Reciprocal Rank Fusion
            for pos, i in enumerate(r):
                score[i] = score.get(i, 0) + 1 / (60 + pos + 1)
        return [self.chunks[i] for i in sorted(score, key=score.get, reverse=True)[:k]]

# ---- Đánh giá ----
def evaluate(dense=False, k=3):
    qs = list(csv.DictReader(open("data/questions.csv", encoding="utf-8")))
    rows = []
    for c in CHUNKERS:
        ix = Index(c, dense)
        for m in ["bm25", "dense", "hybrid"] if dense else ["bm25"]:
            hit1 = hitk = mrr = 0
            for q in qs:
                got = ix.search(q["question"], m, k)
                r = next((n for n, t in enumerate(got, 1) if norm(q["evidence"]) in norm(t)), 0)
                hit1 += r == 1
                hitk += r > 0
                mrr += 1 / r if r else 0
            n = len(qs)
            rows.append(dict(chunking=c, retrieval=m, chunks=len(ix.chunks), hit1=round(hit1 / n, 3),
                             hit_k=round(hitk / n, 3), mrr=round(mrr / n, 3)))
    return rows

if __name__ == "__main__":
    rows = evaluate("--dense" in sys.argv)
    for r in rows:
        print(r)
    with open("results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
