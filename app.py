import os
import streamlit as st
from rag import CHUNKERS, Index

st.title("Hỏi đáp quy chế đào tạo (RAG)")
dense = st.sidebar.checkbox("Dùng embedding (dense/hybrid)")
chunker = st.sidebar.selectbox("Chunking", list(CHUNKERS))
method = st.sidebar.selectbox("Retrieval", ["bm25", "dense", "hybrid"] if dense else ["bm25"])
k = st.sidebar.slider("Top-k", 1, 5, 3)

q = st.text_input("Câu hỏi")
if q:
    docs = st.cache_resource(Index)(chunker, dense).search(q, method, k)
    key, model = os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_MODEL")
    if key and model:
        from google import genai
        ctx = "\n\n".join(f"[{i}] {d}" for i, d in enumerate(docs, 1))
        prompt = ("Chỉ trả lời dựa trên ngữ cảnh, trích số [n]. Nếu không có thông tin, "
                  f"nói không tìm thấy.\n\nNgữ cảnh:\n{ctx}\n\nCâu hỏi: {q}")
        st.write(genai.Client(api_key=key).models.generate_content(model=model, contents=prompt).text)
    for i, d in enumerate(docs, 1):
        st.info(f"[{i}] {d}")
