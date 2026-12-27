import os
import streamlit as st
from rag import CHUNKERS, Index

st.set_page_config(
    page_title="Hỏi đáp quy chế đào tạo (RAG)",
    layout="wide"
)

st.title("Hỏi đáp quy chế đào tạo (RAG)")

# ==============================
# 1. CAU HINH SIDEBAR
# ==============================

dense = st.sidebar.checkbox(
    "Dùng embedding (dense/hybrid)"
)

chunker = st.sidebar.selectbox(
    "Chunking",
    list(CHUNKERS)
)

method = st.sidebar.selectbox(
    "Retrieval",
    ["bm25", "dense", "hybrid"] if dense else ["bm25"]
)

k = st.sidebar.slider(
    "Top-k",
    1,
    5,
    3
)


# ==============================
# 2. DOC CAU HINH GEMINI
# ==============================

def get_config(name):
    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name)
    except Exception:
        return None


# ==============================
# 3. KHOI TAO RAG INDEX
# ==============================

@st.cache_resource
def load_index(chunker, dense):
    return Index(chunker, dense)


# ==============================
# 4. NHAP CAU HOI
# ==============================

q = st.text_input("Câu hỏi")

if q:

    # Truy xuat tai lieu
    try:
        with st.spinner("Đang tìm kiếm tài liệu..."):
            docs = load_index(
                chunker,
                dense
            ).search(q, method, k)

    except Exception as e:
        st.error(f"Lỗi truy xuất tài liệu: {e}")
        st.stop()

    # Lay cau hinh Gemini
    key = get_config("GEMINI_API_KEY")
    model = get_config("GEMINI_MODEL")

    # ==============================
    # 5. GOI GEMINI API
    # ==============================

    if key and model:

        from google import genai

        ctx = "\n\n".join(
            f"[{i}] {d}"
            for i, d in enumerate(docs, 1)
        )

        prompt = (
            "Chỉ trả lời dựa trên ngữ cảnh được cung cấp. "
            "Trích dẫn nguồn bằng số [n]. "
            "Nếu không có thông tin trong ngữ cảnh, "
            "hãy nói không tìm thấy thông tin.\n\n"
            f"Ngữ cảnh:\n{ctx}\n\n"
            f"Câu hỏi: {q}"
        )

        try:
            with st.spinner("Gemini đang tạo câu trả lời..."):

                with genai.Client(api_key=key) as client:

                    response = client.models.generate_content(
                        model=model,
                        contents=prompt
                    )

                    answer = response.text

            st.subheader("Câu trả lời")

            if answer:
                st.write(answer)
            else:
                st.warning(
                    "Gemini không trả về nội dung."
                )

        except Exception as e:

            st.error(
                "Không thể tạo câu trả lời bằng Gemini."
            )

            st.warning(
                f"Chi tiết lỗi: {type(e).__name__}: {e}"
            )

    else:

        st.warning(
            "Chưa cấu hình GEMINI_API_KEY hoặc GEMINI_MODEL."
        )

    # ==============================
    # 6. HIEN THI TAI LIEU TRUY XUAT
    # ==============================

    st.subheader("Tài liệu tham khảo")

    if docs:

        for i, d in enumerate(docs, 1):

            st.info(f"[{i}] {d}")

    else:

        st.warning(
            "Không tìm thấy tài liệu phù hợp."
        )
