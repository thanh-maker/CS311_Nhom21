# Đánh giá chiến lược Chunking và Retrieval cho RAG hỏi đáp quy chế đào tạo tiếng Việt
CS311.G11: Hồ Đức Thành (26210079), Hồ Đức Diên (26210010)

## Chạy
    pip install -r requirements.txt
    python rag.py            # BM25
    python rag.py --dense    # thêm dense + hybrid (tải model lần đầu)
    streamlit run app.py
Muốn sinh câu trả lời: đặt biến môi trường GEMINI_API_KEY và GEMINI_MODEL.

## Dữ liệu
`data/quy_che_mau.txt` chỉ là dữ liệu mẫu. Thay bằng quy chế thật (.txt UTF-8, mỗi "Điều N" đầu dòng)
và viết 50-100 câu hỏi trong `data/questions.csv` (cột evidence: cụm từ nguyên văn chứa đáp án).

## Phạm vi
3 chunking x 3 retrieval; chỉ số Hit@1, Hit@3, MRR. Chưa đánh giá chất lượng câu trả lời của LLM.
