"""Tải Quy chế 790/QĐ-ĐHCNTT (2022), tách theo Điều và tạo 50 câu hỏi. Chạy: python prep_data.py"""
import csv, io, os, re, unicodedata, urllib.request
from pypdf import PdfReader

URL = "https://student.uit.edu.vn/sites/daa/files/202309/790-qd-dhcntt_28-9-22_quy_che_dao_tao.pdf"
QA = """
Một tiết học dài bao nhiêu phút?|50 phút
Một tín chỉ lý thuyết là bao nhiêu tiết?|15 tiết học lý thuyết
Muốn tiếp thu một tín chỉ thì phải tự học ít nhất bao lâu?|ít nhất 30 giờ chuẩn bị
Một tín chỉ thực tập doanh nghiệp ứng với mấy tuần?|4 tuần đi thực tập
Khóa luận tốt nghiệp bao nhiêu tín chỉ?|tương đương 10 tín chỉ
Môn học được tính là tích lũy khi đạt mấy điểm?|từ 5 điểm trở lên
Học kỳ chính có bao nhiêu tuần thực học?|15 tuần thực học
Học kỳ hè kéo dài tối thiểu bao lâu?|tối thiểu 5 tuần thực học
Một năm có mấy học kỳ chính?|Một năm học có 2 học kỳ chính
Văn bằng 2 đào tạo trong mấy năm?|đến 3 năm học đối với văn bằng 2
Liên thông học mất bao lâu?|đến 2,5 năm học đối với liên thông
Được học trễ tối đa bao nhiêu học kỳ?|tối đa 04 học kỳ chính
Chương trình cử nhân cần tổng bao nhiêu tín chỉ?|tối thiểu là 120 và tối đa là 132
Khối đại cương chủ yếu học trong giai đoạn nào?|4 học kỳ đầu
Ngành phụ gồm bao nhiêu tín chỉ?|từ 15 đến 29 tín
Được bảo lưu kết quả trúng tuyển bao lâu?|không quá 01 năm
Đơn bảo lưu trúng tuyển phải nộp khi nào?|chậm nhất 15 ngày
Lớp môn đại cương cần ít nhất bao nhiêu người để mở?|Tối thiểu là 50 sinh viên
Môn chuyên ngành bắt buộc bao nhiêu người thì mở lớp?|tối thiểu là 20 sinh
Mỗi học kỳ chính đăng ký bao nhiêu tín chỉ?|14 ≤ n ≤ 24
Điểm trung bình cao thì được đăng ký tối đa mấy tín chỉ?|tối đa 30 tín chỉ
Học hè được đăng ký tối đa bao nhiêu?|không được vượt quá 12 tín chỉ
Muốn học vượt trong hè cần điểm trung bình bao nhiêu?|ĐTBC ≥ 7,0
Học cải thiện thì lấy điểm lần nào?|Kết quả cao nhất trong các lần học
Khi nào bị cảnh báo học vụ vì điểm thấp?|ĐTBHK dưới 3,0
Cảnh báo học vụ kéo dài bao lâu?|trong một học kỳ chính tiếp theo
Thi hộ lần đầu bị xử lý ra sao?|đình chỉ học tập 1 học kỳ
Hai kỳ liền điểm trung bình bằng không thì sao?|bị buộc thôi học
Được tạm dừng học tối đa mấy kỳ?|tối đa hai học kỳ chính liên tiếp
Học song ngành được đăng ký sau khi học xong năm mấy?|hoàn thành năm học đầu tiên
Sinh viên năm nhất có được chuyển ngành không?|Không thuộc năm nhất
Muốn chuyển ngành cần điểm trung bình bao nhiêu?|ĐTBC từ 6,0
Đi học bao nhiêu phần trăm thì được thi cuối kỳ?|từ 80% trở lên số buổi
Bao nhiêu điểm thì được điểm A+?|9,0 đến 10,0
Điểm thành phần làm tròn thế nào?|làm tròn đến 0,5
Bỏ thi giữa kỳ vì ốm thì tính điểm sao?|dùng điểm cuối kỳ thay
Đột xuất không thi được thì nộp đơn trong mấy ngày?|trong vòng 3
Tự ý bỏ thi thì được mấy điểm?|điểm không (0)
Điểm I phải thi lại trong bao lâu?|tối đa là 2 học kỳ chính tiếp theo
Xin miễn môn đã học nơi khác thì môn đó học cách đây tối đa mấy năm?|không quá 5 năm
Điểm quốc phòng có tính vào điểm trung bình không?|Không tính kết quả thi các học phần Giáo dục quốc phòng
Điểm trung bình được làm tròn mấy chữ số?|làm tròn đến 0,01
Môn đã học cần giống bao nhiêu phần trăm thì được chuyển tín chỉ?|80% trở lên nội dung tương đương
Chính quy được học online tối đa bao nhiêu chương trình?|tối đa 30% tổng khối lượng
Nhà trường liên lạc chính thức với sinh viên qua đâu?|kênh giao tiếp chính thức
Nợ bao nhiêu tín chỉ thì không được làm khóa luận?|quá 8 tín chỉ
Điểm trung bình tối thiểu để làm khóa luận?|tối thiểu 6,5
Hội đồng chấm khóa luận có mấy người?|khóa luận tốt nghiệp là 3 người
Một năm xét tốt nghiệp mấy lần?|4 đợt xét tốt nghiệp
Cần điểm rèn luyện bao nhiêu để tốt nghiệp?|tối thiểu là 50 điểm
"""

def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).lower().split())

os.makedirs("data", exist_ok=True)
req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
pdf = PdfReader(io.BytesIO(urllib.request.urlopen(req).read()))
text = " ".join(p.extract_text() for p in pdf.pages)
text = " ".join(unicodedata.normalize("NFC", re.sub(r"Trang\s+\d+\s*/\s*27", " ", text)).split())
text = text[[m.start() for m in re.finditer(r"CHƯƠNG 1", text)][-1]:]  # bỏ mục lục

starts, n = [], 1
for m in re.finditer(r"Điều\s+(\d+)\s*\.\s", text):
    if int(m.group(1)) == n:
        starts.append(m.start())
        n += 1
arts = [text[a:b].strip() for a, b in zip(starts, starts[1:] + [len(text)])]
open("data/quy_che.txt", "w", encoding="utf-8").write("\n".join(arts))

rows = [line.split("|") for line in QA.strip().splitlines()]
ok = [r for r in rows if any(norm(r[1]) in norm(a) for a in arts)]
with open("data/questions.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["question", "evidence"])
    w.writerows(ok)
if os.path.exists("data/quy_che_mau.txt"):
    os.remove("data/quy_che_mau.txt")
print(f"Số Điều: {len(arts)} (mong đợi 34) | Câu hỏi khớp: {len(ok)}/{len(rows)}")
for r in rows:
    if r not in ok:
        print("  Không khớp:", r)
