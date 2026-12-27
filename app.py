import io, os, re, unicodedata
import streamlit as st
from pypdf import PdfReader
from rag import CHUNKERS, Index

st.set_page_config(page_title="Hỏi đáp quy chế", page_icon="🎓", layout="centered")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;800&display=swap');
html, body, p, h1, h2, h3, label, input, button {font-family:'Be Vietnam Pro',sans-serif !important}
.stApp {background:linear-gradient(135deg,#eef2ff 0%,#fdf2f8 55%,#ecfeff 100%)}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#e0e7ff,#fae8ff)}
.hero {background:linear-gradient(120deg,#4f46e5,#db2777);border-radius:18px;padding:26px 28px;margin-bottom:18px;box-shadow:0 10px 25px #4f46e533}
.hero h1, .hero p {color:#fff !important;margin:0;padding:0}
.hero h1 {font-size:30px;font-weight:800}
[data-testid="stExpander"] {background:#fff;border-radius:14px;border-left:6px solid #4f46e5}
</style><div class="hero"><h1>🎓 Hỏi đáp quy chế (RAG)</h1>
<p>Hỏi bằng tiếng Việt, xem ngay đoạn gốc trong văn bản</p></div>""", unsafe_allow_html=True)

def split_articles(text):
    """Bỏ số trang, xuống dòng trước mỗi 'Điều N.' theo thứ tự tăng dần (tránh mục lục, viện dẫn)."""
    text = re.sub(r"Trang\s+\d+\s*/\s*\d+", " ", unicodedata.normalize("NFC", text))
    text = " ".join(text.split())
    heads = [(m.start(), int(m.group(1))) for m in re.finditer(r"Điều\s+(\d+)\s*[.:]\s", text)]
    best = []
    for i, (_, n) in enumerate(heads):
        if n != 1:
            continue
        run = []
        for pos, num in heads[i:]:
            if num == len(run) + 1:
                run.append(pos)
        if len(run) >= len(best):  # bằng nhau thì lấy phần sau (thân bài, không phải mục lục)
            best = run
    cuts = [0] + best + [len(text)]
    return "\n".join(p for p in (text[a:b].strip() for a, b in zip(cuts, cuts[1:])) if p), len(best)

@st.cache_data(show_spinner="Đang đọc văn bản...")
def read_file(name, data):
    if name.lower().endswith(".pdf"):
        raw = " ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    else:
        raw = data.decode("utf-8", errors="ignore")
    return split_articles(raw)

@st.cache_resource(show_spinner="Đang lập chỉ mục...", max_entries=6)
def get_index(chunker, dense, docs):
    return Index(chunker, dense, list(docs) if docs else None)

def get_secret_or_env(name, default=None):
    val = os.getenv(name)
    if val:
        return val.strip()
    try:
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return default

def generate_rag_answer(api_key, model, context_docs, question):
    from google import genai

    ctx = "\n\n".join(f"[{i}] {d}" for i, d in enumerate(context_docs, 1))
    prompt = (
        "Chỉ trả lời dựa trên ngữ cảnh, trích số [n]. Nếu không có thông tin, "
        f"nói không tìm thấy.\n\nNgữ cảnh:\n{ctx}\n\nCâu hỏi: {question}"
    )
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(model=model, contents=prompt)
    text = getattr(resp, "text", None)
    if not text:
        raise RuntimeError("Gemini trả về phản hồi rỗng.")
    return text

with st.sidebar:
    st.header("📄 Văn bản")
    up = st.file_uploader("Tải quy chế khác (PDF hoặc TXT)", type=["pdf", "txt"])
    st.header("⚙️ Cấu hình")
    dense = st.checkbox("Dùng embedding (dense/hybrid)")
    chunker = st.selectbox("Chunking", list(CHUNKERS), index=2)
    method = st.selectbox("Retrieval", ["hybrid", "bm25", "dense"] if dense else ["bm25"])
    k = st.slider("Top-k", 1, 5, 3)

docs = None
if up:
    text, n = read_file(up.name, up.getvalue())
    if len(text.split()) < 50:
        st.error("Không đọc được chữ. Có thể đây là PDF scan (ảnh), cần OCR trước.")
        st.stop()
    docs = (text,)
    st.success(f"Đang hỏi trên **{up.name}** ({n} Điều)")
    if n < 3 and chunker == "article":
        chunker = "sentence"
        st.info("Văn bản không chia theo Điều nên tự chuyển sang chia theo câu.")
else:
    st.caption("Đang dùng: Quy chế đào tạo 790/QĐ-ĐHCNTT (2022)")

q = st.text_input("💬 Câu hỏi của bạn", placeholder="Ví dụ: Bao nhiêu điểm thì qua môn?")
if q:
    found = get_index(chunker, dense, docs).search(q, method, k)
    key = get_secret_or_env("GEMINI_API_KEY")
    model = get_secret_or_env("GEMINI_MODEL", "gemini-3.5-flash-lite")
    if key:
        try:
            with st.spinner("Đang soạn câu trả lời..."):
                answer = generate_rag_answer(key, model, found, q)
            st.subheader("✨ Câu trả lời")
            st.write(answer)
        except Exception as e:
            err_msg = str(e).replace(key, "***")
            st.warning(f"Chưa sinh được câu trả lời ({type(e).__name__}: {err_msg}). Xem đoạn nguồn bên dưới.")
    else:
        st.info("Chưa cấu hình `GEMINI_API_KEY` (env hoặc Streamlit Secrets). Đang hiển thị đoạn nguồn.")
    st.subheader("📚 Đoạn nguồn")
    for i, d in enumerate(found, 1):
        with st.expander(f"[{i}] {d[:70]}…", expanded=i == 1):
            st.write(d)
