
import re
import unicodedata


# ==================================================
# 1. CHUẨN HÓA CÂU HỎI
# ==================================================

def normalize_text(text):
    """
    Chuẩn hóa câu hỏi:
    - Chuyển chữ thường.
    - Loại bỏ dấu tiếng Việt.
    - Chuẩn hóa khoảng trắng.
    """

    text = text.lower().strip()

    text = unicodedata.normalize("NFD", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    text = text.replace("đ", "d")

    text = re.sub(r"\s+", " ", text)

    return text


# ==================================================
# 2. NHẬN DIỆN DẤU HIỆU ĐỘT QUỴ KHẨN CẤP
# ==================================================

def check_emergency(question):

    emergency_keywords = [
        "meo mieng",
        "le mieng",
        "yeu tay",
        "yeu chan",
        "te tay",
        "te chan",
        "liet nua nguoi",
        "noi kho",
        "noi ngong",
        "khong noi duoc",
        "mat thi luc",
        "mat dot ngot",
        "nhin mo dot ngot",
        "dau dau du doi dot ngot",
        "mat thang bang dot ngot",
        "roi loan y thuc"
    ]

    return any(
        keyword in question
        for keyword in emergency_keywords
    )


# ==================================================
# 3. TRỢ LÝ SỨC KHỎE
# ==================================================

def answer_health_question(question):
    """
    Trợ lý cung cấp thông tin giáo dục sức khỏe
    về đột quỵ bằng các quy tắc từ khóa.

    Không phải hệ thống AI chẩn đoán bệnh.
    """

    if not question or not question.strip():

        return (
            "Bạn vui lòng nhập câu hỏi để mình "
            "hỗ trợ cung cấp thông tin nhé."
        )

    original_question = question.strip()

    question = normalize_text(original_question)

    # --------------------------------------------------
    # CẢNH BÁO KHẨN CẤP
    # --------------------------------------------------

    if check_emergency(question):

        return (
            "CẢNH BÁO KHẨN CẤP!\n\n"
            "Các triệu chứng bạn mô tả có thể là dấu hiệu "
            "của đột quỵ.\n\n"
            "Hãy gọi cấp cứu 115 ngay lập tức, kể cả khi "
            "triệu chứng đã giảm hoặc biến mất.\n\n"
            "- Ghi nhớ thời điểm xuất hiện triệu chứng.\n"
            "- Không tự lái xe đến bệnh viện.\n"
            "- Không tự ý cho người bệnh ăn, uống hoặc dùng thuốc.\n"
            "- Làm theo hướng dẫn của nhân viên cấp cứu.\n\n"
            "Đột quỵ cần được xử trí y tế khẩn cấp."
        )

    # --------------------------------------------------
    # DẤU HIỆU NHẬN BIẾT - FAST
    # --------------------------------------------------

    if (
        "fast" in question
        or "nhan biet" in question
        or "dau hieu dot quy" in question
        or "trieu chung dot quy" in question
    ):

        return (
            "NHẬN BIẾT ĐỘT QUỴ THEO QUY TẮC FAST\n\n"
            "F - Face (Khuôn mặt): "
            "Mặt mất cân đối, méo miệng khi cười.\n\n"
            "A - Arm (Cánh tay): "
            "Yếu hoặc tê đột ngột một bên tay, "
            "không thể giơ đều hai tay.\n\n"
            "S - Speech (Lời nói): "
            "Nói khó, nói ngọng hoặc không hiểu lời nói.\n\n"
            "T - Time (Thời gian): "
            "Gọi cấp cứu 115 ngay khi phát hiện dấu hiệu.\n\n"
            "Ngoài ra, đột ngột mất thị lực, mất thăng bằng "
            "hoặc đau đầu dữ dội không rõ nguyên nhân "
            "cũng cần được đánh giá cấp cứu."
        )

    # --------------------------------------------------
    # PHÒNG NGỪA ĐỘT QUỴ
    # --------------------------------------------------

    if (
        "phong ngua" in question
        or "phong tranh" in question
        or "lam sao de tranh dot quy" in question
        or "giam nguy co dot quy" in question
    ):

        return (
            "CÁC BIỆN PHÁP HỖ TRỢ PHÒNG NGỪA ĐỘT QUỴ\n\n"
            "1. Kiểm tra và kiểm soát huyết áp theo "
            "hướng dẫn của bác sĩ.\n\n"
            "2. Kiểm soát đường huyết và mỡ máu.\n\n"
            "3. Không hút thuốc lá và hạn chế tiếp xúc "
            "với khói thuốc.\n\n"
            "4. Duy trì vận động thể chất thường xuyên "
            "phù hợp với sức khỏe.\n\n"
            "5. Ăn uống cân bằng, hạn chế muối và "
            "thực phẩm nhiều chất béo bão hòa.\n\n"
            "6. Duy trì cân nặng phù hợp và ngủ đủ giấc.\n\n"
            "7. Khám sức khỏe định kỳ và tuân thủ "
            "hướng dẫn điều trị của bác sĩ."
        )

    # --------------------------------------------------
    # NGUYÊN NHÂN
    # --------------------------------------------------

    if "nguyen nhan" in question or "vi sao bi dot quy" in question:

        return (
            "NGUYÊN NHÂN GÂY ĐỘT QUỴ\n\n"
            "Đột quỵ thường được chia thành hai nhóm chính:\n\n"
            "1. Đột quỵ thiếu máu não: Xảy ra khi mạch máu "
            "cung cấp máu cho não bị tắc nghẽn.\n\n"
            "2. Đột quỵ xuất huyết não: Xảy ra khi mạch máu "
            "trong não bị vỡ, gây chảy máu.\n\n"
            "Một số yếu tố nguy cơ gồm tăng huyết áp, "
            "bệnh tim mạch, đái tháo đường, hút thuốc, "
            "rối loạn mỡ máu và tuổi cao."
        )

    # --------------------------------------------------
    # KHÁI NIỆM ĐỘT QUỴ
    # --------------------------------------------------

    if (
        "dot quy la gi" in question
        or "dot quy la benh gi" in question
    ):

        return (
            "ĐỘT QUỴ LÀ GÌ?\n\n"
            "Đột quỵ là tình trạng tổn thương não cấp tính "
            "xảy ra khi nguồn cung cấp máu cho một vùng não "
            "bị gián đoạn do tắc nghẽn hoặc xuất huyết.\n\n"
            "Đây là tình trạng cấp cứu y tế cần được "
            "phát hiện và xử trí càng sớm càng tốt."
        )

    # --------------------------------------------------
    # TĂNG HUYẾT ÁP
    # --------------------------------------------------

    if "huyet ap" in question:

        return (
            "TĂNG HUYẾT ÁP VÀ NGUY CƠ ĐỘT QUỴ\n\n"
            "Tăng huyết áp là một yếu tố nguy cơ quan trọng "
            "của đột quỵ. Huyết áp cao kéo dài có thể "
            "làm tổn thương mạch máu.\n\n"
            "Bạn nên kiểm tra huyết áp định kỳ, duy trì "
            "lối sống lành mạnh và sử dụng thuốc theo "
            "đúng chỉ định của bác sĩ."
        )

    # --------------------------------------------------
    # HÚT THUỐC
    # --------------------------------------------------

    if "hut thuoc" in question or "thuoc la" in question:

        return (
            "HÚT THUỐC VÀ NGUY CƠ ĐỘT QUỴ\n\n"
            "Hút thuốc lá làm tăng nguy cơ mắc bệnh "
            "tim mạch và đột quỵ.\n\n"
            "Ngừng hút thuốc và tránh khói thuốc thụ động "
            "là những biện pháp có lợi cho sức khỏe."
        )

    # --------------------------------------------------
    # ĐỐI TƯỢNG CÓ NGUY CƠ
    # --------------------------------------------------

    if (
        "ai de bi dot quy" in question
        or "doi tuong nguy co" in question
        or "yeu to nguy co" in question
    ):

        return (
            "NHỮNG ĐỐI TƯỢNG CÓ YẾU TỐ NGUY CƠ\n\n"
            "Một số người có nguy cơ đột quỵ cao hơn gồm:\n\n"
            "- Người bị tăng huyết áp.\n"
            "- Người mắc bệnh tim mạch.\n"
            "- Người mắc bệnh đái tháo đường.\n"
            "- Người hút thuốc lá.\n"
            "- Người có rối loạn mỡ máu.\n"
            "- Người cao tuổi.\n"
            "- Người từng bị đột quỵ hoặc cơn thiếu máu não thoáng qua.\n\n"
            "Có yếu tố nguy cơ không đồng nghĩa chắc chắn "
            "sẽ bị đột quỵ."
        )

    # --------------------------------------------------
    # KẾT QUẢ MẶC ĐỊNH
    # --------------------------------------------------

    return (
        "XIN CHÀO! MÌNH LÀ TRỢ LÝ SỨC KHỎE STROKE CARE.\n\n"
        "Mình có thể hỗ trợ bạn tìm hiểu các chủ đề:\n\n"
        "1. Đột quỵ là gì?\n"
        "2. Dấu hiệu nhận biết đột quỵ theo FAST.\n"
        "3. Nguyên nhân gây đột quỵ.\n"
        "4. Cách phòng ngừa đột quỵ.\n"
        "5. Ảnh hưởng của tăng huyết áp.\n"
        "6. Hút thuốc và nguy cơ đột quỵ.\n"
        "7. Những đối tượng có yếu tố nguy cơ.\n\n"
        "Bạn hãy nhập câu hỏi cụ thể để mình hỗ trợ nhé.\n\n"
        "Lưu ý: Đây là trợ lý cung cấp kiến thức sức khỏe "
        "theo từ khóa, không phải AI chẩn đoán bệnh và "
        "không thay thế tư vấn của bác sĩ."
    )
