import logging
from datetime import datetime
from urllib.parse import urlsplit

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    jsonify
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from config import Config
from extensions import db
from models import (
    User,
    Prediction,
    ScreeningAssessment,
    Doctor,
    Review
)
from ml_service import predict_risk, model_status
from assistant_service import answer_health_question


# ==================================================
# 1. KHỞI TẠO ỨNG DỤNG
# ==================================================

app = Flask(__name__)
app.config.from_object(Config)

logging.basicConfig(level=logging.INFO)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)

login_manager.login_view = "login"
login_manager.login_message = "Vui lòng đăng nhập để tiếp tục."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None


# ==================================================
# 2. THÔNG TIN DÙNG CHUNG CHO TEMPLATE
# ==================================================

@app.context_processor
def inject_globals():
    status = model_status()

    return {
        "model_ready": status.get("ready", False)
    }


# ==================================================
# 3. KHỞI TẠO DATABASE VÀ DỮ LIỆU MINH HỌA
# ==================================================

with app.app_context():

    db.create_all()

    # Dữ liệu bác sĩ minh họa phục vụ kiểm thử.
    if not Doctor.query.first():

        sample_doctors = [
            Doctor(
                name="BS. Nguyễn Minh Anh",
                specialty="Thần kinh",
                workplace="Bệnh viện minh họa",
                description=(
                    "Hồ sơ bác sĩ minh họa phục vụ "
                    "kiểm thử chức năng website."
                )
            ),

            Doctor(
                name="BS. Trần Quốc Bảo",
                specialty="Tim mạch",
                workplace="Bệnh viện minh họa",
                description=(
                    "Hồ sơ bác sĩ minh họa phục vụ "
                    "kiểm thử chức năng website."
                )
            )
        ]

        db.session.add_all(sample_doctors)
        db.session.commit()


# ==================================================
# 4. HÀM HỖ TRỢ
# ==================================================

def is_safe_redirect(target):
    """Kiểm tra URL chuyển hướng có cùng máy chủ hay không."""

    if not target:
        return False

    ref_url = urlsplit(request.host_url)
    test_url = urlsplit(target)

    return (
        test_url.scheme in ("", ref_url.scheme)
        and test_url.netloc in ("", ref_url.netloc)
        and not target.startswith("//")
        and "\\" not in target
    )


def get_form_text(field_name, default=""):
    """Lấy chuỗi từ form và loại bỏ khoảng trắng thừa."""

    return request.form.get(field_name, default).strip()


def get_optional_text(field_name, max_length=500):
    """Lấy dữ liệu văn bản tùy chọn."""

    value = get_form_text(field_name)

    if not value:
        return None

    if len(value) > max_length:
        raise ValueError(
            f"Trường {field_name} không được vượt quá "
            f"{max_length} ký tự."
        )

    return value


def get_optional_number(field_name, minimum, maximum):
    """
    Lấy số liệu sàng lọc không bắt buộc.
    Để trống được hiểu là chưa cung cấp dữ liệu.
    """

    raw_value = get_form_text(field_name)

    if not raw_value:
        return None

    try:
        value = float(raw_value)
    except (ValueError, TypeError):
        raise ValueError(
            f"Giá trị tại trường {field_name} phải là số."
        )

    if not minimum <= value <= maximum:
        raise ValueError(
            f"Giá trị tại trường {field_name} không hợp lệ."
        )

    return value


def get_checkbox_value(field_name):
    """Chuyển giá trị checkbox thành Boolean."""

    value = request.form.get(field_name, "").lower()

    return value in ("on", "1", "true", "yes")


def get_optional_date(field_name):
    """Đọc ngày đo chỉ số sức khỏe."""

    raw_value = get_form_text(field_name)

    if not raw_value:
        return None

    try:
        return datetime.strptime(
            raw_value,
            "%Y-%m-%d"
        ).date()

    except ValueError:
        raise ValueError(
            "Ngày đo chỉ số sức khỏe không hợp lệ."
        )


# ==================================================
# 5. KIỂM TRA 10 ĐẶC TRƯNG ĐẦU VÀO CỦA MÔ HÌNH
# ==================================================

def validate_prediction_data(data):

    if not (0 < data["age"] <= 120):
        raise ValueError("Tuổi không hợp lệ.")

    if not (0 < data["avg_glucose_level"] <= 1000):
        raise ValueError("Chỉ số đường huyết không hợp lệ.")

    if not (5 <= data["bmi"] <= 100):
        raise ValueError("Chỉ số BMI không hợp lệ.")

    if data["hypertension"] not in (0, 1):
        raise ValueError("Thông tin huyết áp không hợp lệ.")

    if data["heart_disease"] not in (0, 1):
        raise ValueError("Thông tin bệnh tim không hợp lệ.")

    if data["gender"] not in ("Male", "Female", "Other"):
        raise ValueError("Giới tính không hợp lệ.")

    if data["ever_married"] not in ("Yes", "No"):
        raise ValueError("Tình trạng hôn nhân không hợp lệ.")

    if data["work_type"] not in (
        "Private",
        "Self-employed",
        "Govt_job",
        "children",
        "Never_worked"
    ):
        raise ValueError("Loại công việc không hợp lệ.")

    if data["residence_type"] not in ("Urban", "Rural"):
        raise ValueError("Khu vực sinh sống không hợp lệ.")

    if data["smoking_status"] not in (
        "never smoked",
        "formerly smoked",
        "smokes",
        "Unknown"
    ):
        raise ValueError("Tình trạng hút thuốc không hợp lệ.")

    return True


def get_prediction_form_data():
    """Lấy và kiểm tra dữ liệu của 10 đặc trưng Machine Learning."""

    try:
        data = {
            "age": float(get_form_text("age")),

            "gender": get_form_text("gender"),

            "hypertension": int(
                get_form_text("hypertension")
            ),

            "heart_disease": int(
                get_form_text("heart_disease")
            ),

            "avg_glucose_level": float(
                get_form_text("avg_glucose_level")
            ),

            "bmi": float(get_form_text("bmi")),

            "ever_married": get_form_text("ever_married"),

            "work_type": get_form_text("work_type"),

            "residence_type": get_form_text("residence_type"),

            "smoking_status": get_form_text("smoking_status")
        }

    except (ValueError, TypeError):
        raise ValueError(
            "Vui lòng nhập đầy đủ và chính xác "
            "10 thông tin đầu vào dự đoán."
        )

    validate_prediction_data(data)

    return data


# ==================================================
# 6. LẤY THÔNG TIN PHIẾU SÀNG LỌC SỨC KHỎE
# ==================================================

def get_screening_form_data():
    """
    Thu thập thông tin sàng lọc bổ sung.

    Các thông tin này được lưu riêng trong bảng
    ScreeningAssessment, không đưa vào mô hình ML.
    """

    data = {
        # Tiền sử bệnh
        "previous_stroke": get_optional_text(
            "previous_stroke", 30
        ),

        "previous_tia": get_optional_text(
            "previous_tia", 30
        ),

        "atrial_fibrillation": get_optional_text(
            "atrial_fibrillation", 30
        ),

        "diabetes": get_optional_text(
            "diabetes", 30
        ),

        "dyslipidemia": get_optional_text(
            "dyslipidemia", 30
        ),

        "family_stroke_history": get_optional_text(
            "family_stroke_history", 30
        ),

        # Chỉ số sức khỏe
        "systolic_bp": get_optional_number(
            "systolic_bp", 40, 300
        ),

        "diastolic_bp": get_optional_number(
            "diastolic_bp", 20, 200
        ),

        "resting_heart_rate": get_optional_number(
            "resting_heart_rate", 20, 250
        ),

        "total_cholesterol": get_optional_number(
            "total_cholesterol", 0, 1000
        ),

        "hdl_cholesterol": get_optional_number(
            "hdl_cholesterol", 0, 500
        ),

        "ldl_cholesterol": get_optional_number(
            "ldl_cholesterol", 0, 1000
        ),

        "measurement_date": get_optional_date(
            "measurement_date"
        ),

        # Lối sống
        "physical_activity": get_optional_text(
            "physical_activity", 100
        ),

        "alcohol_frequency": get_optional_text(
            "alcohol_frequency", 100
        ),

        "diet_type": get_optional_text(
            "diet_type", 100
        ),

        "sleep_duration": get_optional_text(
            "sleep_duration", 100
        ),

        "frequent_stress": get_optional_text(
            "frequent_stress", 100
        ),

        # Điều trị
        "hypertension_treatment": get_optional_text(
            "hypertension_treatment", 100
        ),

        "diabetes_treatment": get_optional_text(
            "diabetes_treatment", 100
        ),

        "cardiovascular_medication": get_optional_text(
            "cardiovascular_medication", 100
        ),

        "other_medical_conditions": get_optional_text(
            "other_medical_conditions", 2000
        ),

        # Dấu hiệu cảnh báo cấp tính
        "sudden_warning_symptoms": get_checkbox_value(
            "sudden_warning_symptoms"
        )
    }

    # Kiểm tra tính hợp lý của hai chỉ số huyết áp.
    systolic = data["systolic_bp"]
    diastolic = data["diastolic_bp"]

    if (
        systolic is not None
        and diastolic is not None
        and systolic <= diastolic
    ):
        raise ValueError(
            "Huyết áp tâm thu phải lớn hơn huyết áp tâm trương."
        )

    return data


def save_screening_assessment(data, prediction_id=None):
    """
    Lưu phiếu sàng lọc.

    prediction_id có thể để None trong trường hợp
    người dùng chỉ gửi thông tin cảnh báo cấp tính
    hoặc chưa có kết quả dự đoán.
    """

    assessment = ScreeningAssessment(
        user_id=current_user.id,
        prediction_id=prediction_id,

        previous_stroke=data["previous_stroke"],
        previous_tia=data["previous_tia"],
        atrial_fibrillation=data["atrial_fibrillation"],
        diabetes=data["diabetes"],
        dyslipidemia=data["dyslipidemia"],
        family_stroke_history=data["family_stroke_history"],

        systolic_bp=data["systolic_bp"],
        diastolic_bp=data["diastolic_bp"],
        resting_heart_rate=data["resting_heart_rate"],
        total_cholesterol=data["total_cholesterol"],
        hdl_cholesterol=data["hdl_cholesterol"],
        ldl_cholesterol=data["ldl_cholesterol"],
        measurement_date=data["measurement_date"],

        physical_activity=data["physical_activity"],
        alcohol_frequency=data["alcohol_frequency"],
        diet_type=data["diet_type"],
        sleep_duration=data["sleep_duration"],
        frequent_stress=data["frequent_stress"],

        hypertension_treatment=data["hypertension_treatment"],
        diabetes_treatment=data["diabetes_treatment"],
        cardiovascular_medication=data[
            "cardiovascular_medication"
        ],

        other_medical_conditions=data[
            "other_medical_conditions"
        ],

        sudden_warning_symptoms=data[
            "sudden_warning_symptoms"
        ]
    )

    db.session.add(assessment)

    return assessment


# ==================================================
# 7. TRANG CHỦ
# ==================================================

@app.route("/")
def index():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    return render_template("landing.html")


# ==================================================
# 8. ĐĂNG KÝ TÀI KHOẢN
# ==================================================

@app.route("/dang-ky", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = get_form_text("name")
        email = get_form_text("email").lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not all([name, email, password, confirm_password]):

            flash(
                "Vui lòng nhập đầy đủ thông tin.",
                "error"
            )

        elif len(name) > 120:

            flash(
                "Họ tên không được vượt quá 120 ký tự.",
                "error"
            )

        elif len(email) > 180:

            flash(
                "Email không được vượt quá 180 ký tự.",
                "error"
            )

        elif len(password) < 8:

            flash(
                "Mật khẩu phải có ít nhất 8 ký tự.",
                "error"
            )

        elif password != confirm_password:

            flash(
                "Mật khẩu xác nhận không khớp.",
                "error"
            )

        elif User.query.filter_by(email=email).first():

            flash(
                "Email này đã được đăng ký.",
                "error"
            )

        else:

            try:
                user = User(
                    name=name,
                    email=email
                )

                user.set_password(password)

                db.session.add(user)
                db.session.commit()

                login_user(user)

                flash(
                    "Đăng ký tài khoản thành công!",
                    "success"
                )

                return redirect(url_for("dashboard"))

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Lỗi khi đăng ký tài khoản."
                )

                flash(
                    "Không thể tạo tài khoản. Vui lòng thử lại.",
                    "error"
                )

    return render_template("register.html")


# ==================================================
# 9. ĐĂNG NHẬP
# ==================================================

@app.route("/dang-nhap", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = get_form_text("email").lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(
            email=email
        ).first()

        if user and user.check_password(password):

            login_user(user)

            flash(
                "Đăng nhập thành công!",
                "success"
            )

            next_page = request.args.get("next")

            if is_safe_redirect(next_page):
                return redirect(next_page)

            return redirect(url_for("dashboard"))

        flash(
            "Email hoặc mật khẩu không chính xác.",
            "error"
        )

    return render_template("login.html")


# ==================================================
# 10. ĐĂNG XUẤT
# ==================================================

@app.route("/dang-xuat", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash(
        "Bạn đã đăng xuất thành công.",
        "success"
    )

    return redirect(url_for("login"))


# ==================================================
# 11. TRANG TỔNG QUAN
# ==================================================

@app.route("/tong-quan")
@login_required
def dashboard():

    total = Prediction.query.filter_by(
        user_id=current_user.id
    ).count()

    recent = Prediction.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Prediction.created_at.desc()
    ).limit(5).all()

    screening_total = ScreeningAssessment.query.filter_by(
        user_id=current_user.id
    ).count()

    status = model_status()

    return render_template(
        "dashboard.html",
        total=total,
        recent=recent,
        screening_total=screening_total,
        model_ready=status.get("ready", False)
    )


# ==================================================
# 12. DỰ ĐOÁN VÀ SÀNG LỌC SỨC KHỎE
# ==================================================

@app.route("/du-doan", methods=["GET", "POST"])
@login_required
def predict():

    result = None
    screening_result = None

    if request.method == "POST":

        try:

            # --------------------------------------
            # BƯỚC 1: LẤY THÔNG TIN SÀNG LỌC
            # --------------------------------------

            screening_data = get_screening_form_data()

            # --------------------------------------
            # BƯỚC 2: KIỂM TRA DẤU HIỆU CẤP TÍNH
            # --------------------------------------

            if screening_data["sudden_warning_symptoms"]:

                # Không chạy mô hình ML trong trường hợp này.
                # Vẫn lưu phiếu để ghi nhận thông tin người dùng.

                save_screening_assessment(
                    screening_data,
                    prediction_id=None
                )

                db.session.commit()

                result = {
                    "available": False,
                    "emergency": True,
                    "message": (
                        "Hệ thống ghi nhận bạn đã khai báo "
                        "có dấu hiệu cảnh báo đột quỵ xuất hiện "
                        "đột ngột. Hãy gọi cấp cứu 115 ngay lập tức."
                    )
                }

                screening_result = screening_data

                flash(
                    "Cảnh báo: Không chờ kết quả dự đoán. "
                    "Hãy gọi cấp cứu 115 ngay.",
                    "error"
                )

            else:

                # ----------------------------------
                # BƯỚC 3: LẤY 10 ĐẶC TRƯNG ML
                # ----------------------------------

                form_data = get_prediction_form_data()

                # ----------------------------------
                # BƯỚC 4: CHUẨN BỊ DỮ LIỆU CHO ML
                # ----------------------------------

                model_data = {
                    "age": form_data["age"],
                    "gender": form_data["gender"],
                    "hypertension": form_data["hypertension"],
                    "heart_disease": form_data["heart_disease"],
                    "avg_glucose_level": form_data[
                        "avg_glucose_level"
                    ],
                    "bmi": form_data["bmi"],
                    "ever_married": form_data["ever_married"],
                    "work_type": form_data["work_type"],
                    "Residence_type": form_data["residence_type"],
                    "smoking_status": form_data["smoking_status"]
                }

                # ----------------------------------
                # BƯỚC 5: GỌI MÔ HÌNH HỌC MÁY
                # ----------------------------------

                result = predict_risk(model_data)

                if result.get("available"):

                    # Lưu kết quả dự đoán.
                    record = Prediction(
                        user_id=current_user.id,

                        age=form_data["age"],
                        gender=form_data["gender"],
                        hypertension=form_data["hypertension"],
                        heart_disease=form_data["heart_disease"],
                        avg_glucose_level=form_data[
                            "avg_glucose_level"
                        ],
                        bmi=form_data["bmi"],
                        smoking_status=form_data["smoking_status"],

                        risk_label=result["label"],
                        risk_probability=result.get("probability")
                    )

                    db.session.add(record)

                    # Lấy ID trước khi tạo phiếu liên kết.
                    db.session.flush()

                    # Lưu phiếu sàng lọc riêng.
                    save_screening_assessment(
                        screening_data,
                        prediction_id=record.id
                    )

                    db.session.commit()

                    screening_result = screening_data

                    flash(
                        "Đã hoàn thành phân tích và lưu "
                        "kết quả dự đoán cùng phiếu sàng lọc.",
                        "success"
                    )

                else:

                    # Nếu mô hình chưa sẵn sàng, vẫn lưu
                    # phiếu sàng lọc độc lập.
                    save_screening_assessment(
                        screening_data,
                        prediction_id=None
                    )

                    db.session.commit()

                    screening_result = screening_data

                    flash(
                        result.get(
                            "message",
                            "Mô hình chưa sẵn sàng. "
                            "Thông tin sàng lọc đã được lưu."
                        ),
                        "warning"
                    )

        except ValueError as error:

            db.session.rollback()

            result = {
                "available": False,
                "message": str(error)
            }

            flash(
                str(error),
                "error"
            )

        except (KeyError, TypeError):

            db.session.rollback()

            app.logger.exception(
                "Dữ liệu đầu vào không hợp lệ."
            )

            result = {
                "available": False,
                "message": (
                    "Dữ liệu nhập không hợp lệ. "
                    "Vui lòng kiểm tra lại thông tin."
                )
            }

            flash(
                result["message"],
                "error"
            )

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Lỗi khi thực hiện dự đoán và sàng lọc."
            )

            result = {
                "available": False,
                "message": (
                    "Đã xảy ra lỗi khi xử lý dữ liệu. "
                    "Vui lòng thử lại."
                )
            }

            flash(
                result["message"],
                "error"
            )

    return render_template(
        "predict.html",
        result=result,
        screening_result=screening_result,
        status=model_status()
    )


# ==================================================
# 13. LỊCH SỬ DỰ ĐOÁN
# ==================================================

@app.route("/lich-su")
@login_required
def history():

    records = Prediction.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Prediction.created_at.desc()
    ).all()

    return render_template(
        "history.html",
        records=records
    )


# ==================================================
# 14. DANH SÁCH BÁC SĨ
# ==================================================

@app.route("/bac-si")
@login_required
def doctors():

    items = Doctor.query.order_by(
        Doctor.name
    ).all()

    return render_template(
        "doctors.html",
        doctors=items
    )


# ==================================================
# 15. ĐÁNH GIÁ BÁC SĨ
# ==================================================

@app.route(
    "/bac-si/<int:doctor_id>/danh-gia",
    methods=["POST"]
)
@login_required
def review_doctor(doctor_id):

    doctor = db.session.get(
        Doctor,
        doctor_id
    )

    if not doctor:

        flash(
            "Không tìm thấy thông tin bác sĩ.",
            "error"
        )

        return redirect(url_for("doctors"))

    try:

        rating = int(
            request.form.get("rating", 0)
        )

        content = get_form_text("content")

        if rating not in (1, 2, 3, 4, 5):
            raise ValueError("Số sao không hợp lệ.")

        if not content or len(content) > 1000:
            raise ValueError("Nội dung đánh giá không hợp lệ.")

        review = Review(
            user_id=current_user.id,
            doctor_id=doctor.id,
            rating=rating,
            content=content
        )

        db.session.add(review)
        db.session.commit()

        flash(
            "Đã gửi đánh giá thành công.",
            "success"
        )

    except (ValueError, TypeError):

        db.session.rollback()

        flash(
            "Vui lòng chọn số sao và nhập nhận xét hợp lệ.",
            "error"
        )

    except Exception:

        db.session.rollback()

        app.logger.exception(
            "Lỗi khi gửi đánh giá bác sĩ."
        )

        flash(
            "Không thể gửi đánh giá. Vui lòng thử lại.",
            "error"
        )

    return redirect(url_for("doctors"))


# ==================================================
# 16. TRỢ LÝ SỨC KHỎE
# ==================================================

@app.route("/tro-ly-ai", methods=["GET", "POST"])
@login_required
def assistant():

    answer = None
    question = ""

    if request.method == "POST":

        question = get_form_text("question")

        if not question:

            flash(
                "Vui lòng nhập câu hỏi.",
                "warning"
            )

        elif len(question) > 1000:

            flash(
                "Câu hỏi không được vượt quá 1000 ký tự.",
                "warning"
            )

        else:

            answer = answer_health_question(question)

    return render_template(
        "assistant.html",
        answer=answer,
        question=question
    )


# ==================================================
# 17. KIẾN THỨC ĐỘT QUỴ
# ==================================================

@app.route("/kien-thuc")
@login_required
def knowledge():

    return render_template("knowledge.html")


# ==================================================
# 18. HỒ SƠ CÁ NHÂN
# ==================================================

@app.route("/ho-so", methods=["GET", "POST"])
@login_required
def profile():

    if request.method == "POST":

        name = get_form_text("name")

        if not name:

            flash(
                "Họ tên không được để trống.",
                "error"
            )

        elif len(name) > 120:

            flash(
                "Họ tên không được vượt quá 120 ký tự.",
                "error"
            )

        else:

            try:

                current_user.name = name
                db.session.commit()

                flash(
                    "Cập nhật hồ sơ thành công.",
                    "success"
                )

            except Exception:

                db.session.rollback()

                app.logger.exception(
                    "Lỗi khi cập nhật hồ sơ."
                )

                flash(
                    "Không thể cập nhật hồ sơ.",
                    "error"
                )

    return render_template("profile.html")


# ==================================================
# 19. CÀI ĐẶT TÀI KHOẢN
# ==================================================

@app.route("/cai-dat", methods=["GET", "POST"])
@login_required
def settings():

    if request.method == "POST":

        try:

            current_user.email_notifications = (
                request.form.get("email_notifications") == "on"
            )

            db.session.commit()

            flash(
                "Đã lưu cài đặt tài khoản.",
                "success"
            )

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Lỗi khi cập nhật cài đặt."
            )

            flash(
                "Không thể lưu cài đặt.",
                "error"
            )

    return render_template("settings.html")


# ==================================================
# 20. API KIỂM TRA TRẠNG THÁI MÔ HÌNH
# ==================================================

@app.route("/api/model-status")
def api_model_status():

    return jsonify(model_status())


# ==================================================
# 21. TRANG LỖI 404
# ==================================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template("404.html"), 404


# ==================================================
# 22. TRANG LỖI 500
# ==================================================

@app.errorhandler(500)
def internal_server_error(error):

    db.session.rollback()

    app.logger.exception(
        "Lỗi máy chủ nội bộ."
    )

    return (
        "Đã xảy ra lỗi máy chủ. Vui lòng thử lại sau.",
        500
    )


# ==================================================
# 23. CHẠY ỨNG DỤNG
# ==================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config.get("DEBUG", True)
    )