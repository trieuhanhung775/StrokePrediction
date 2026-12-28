
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


# ==================================================
# 1. NGƯỜI DÙNG
# ==================================================

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(
        db.String(180),
        unique=True,
        nullable=False,
        index=True
    )
    password_hash = db.Column(db.String(255), nullable=False)
    email_notifications = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ==================================================
# 2. LỊCH SỬ DỰ ĐOÁN MACHINE LEARNING
# ==================================================

class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # 10 đặc trưng đầu vào của mô hình
    age = db.Column(db.Float, nullable=False)
    gender = db.Column(db.String(30))
    hypertension = db.Column(db.Integer)
    heart_disease = db.Column(db.Integer)
    avg_glucose_level = db.Column(db.Float)
    bmi = db.Column(db.Float)
    smoking_status = db.Column(db.String(50))

    # Kết quả mô hình
    risk_label = db.Column(db.String(100), nullable=False)
    risk_probability = db.Column(db.Float)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = db.relationship(
        "User",
        backref=db.backref("predictions", lazy=True)
    )

    # Một dự đoán có tối đa một bảng sàng lọc đi kèm
    screening = db.relationship(
        "ScreeningAssessment",
        backref=db.backref("prediction", uselist=False),
        uselist=False,
        cascade="all, delete-orphan"
    )


# ==================================================
# 3. BẢNG SÀNG LỌC SỨC KHỎE
# ==================================================

class ScreeningAssessment(db.Model):
    __tablename__ = "screening_assessments"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # Có thể để trống nếu chỉ lưu cảnh báo cấp tính
    prediction_id = db.Column(
        db.Integer,
        db.ForeignKey("predictions.id"),
        nullable=True,
        unique=True
    )

    # ----------------------------------------------
    # A. TIỀN SỬ BỆNH LÝ
    # ----------------------------------------------

    previous_stroke = db.Column(db.String(20))
    previous_tia = db.Column(db.String(20))
    atrial_fibrillation = db.Column(db.String(20))
    diabetes = db.Column(db.String(20))
    dyslipidemia = db.Column(db.String(20))
    family_stroke_history = db.Column(db.String(20))

    # ----------------------------------------------
    # B. CHỈ SỐ SỨC KHỎE BỔ SUNG
    # ----------------------------------------------

    systolic_bp = db.Column(db.Float)
    diastolic_bp = db.Column(db.Float)
    resting_heart_rate = db.Column(db.Float)

    total_cholesterol = db.Column(db.Float)
    hdl_cholesterol = db.Column(db.Float)
    ldl_cholesterol = db.Column(db.Float)

    measurement_date = db.Column(db.Date)

    # ----------------------------------------------
    # C. THÓI QUEN SINH HOẠT
    # ----------------------------------------------

    physical_activity = db.Column(db.String(50))
    alcohol_frequency = db.Column(db.String(50))
    diet_type = db.Column(db.String(50))
    sleep_duration = db.Column(db.String(50))
    frequent_stress = db.Column(db.String(20))

    # ----------------------------------------------
    # D. THÔNG TIN ĐIỀU TRỊ
    # ----------------------------------------------

    hypertension_treatment = db.Column(db.String(20))
    diabetes_treatment = db.Column(db.String(20))
    cardiovascular_medication = db.Column(db.String(20))

    other_medical_conditions = db.Column(db.Text)

    # ----------------------------------------------
    # E. DẤU HIỆU CẢNH BÁO HIỆN TẠI
    # ----------------------------------------------

    sudden_warning_symptoms = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    # ----------------------------------------------
    # F. THỜI GIAN LƯU
    # ----------------------------------------------

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = db.relationship(
        "User",
        backref=db.backref("screening_assessments", lazy=True)
    )


# ==================================================
# 4. THÔNG TIN BÁC SĨ
# ==================================================

class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    specialty = db.Column(db.String(120), nullable=False)
    workplace = db.Column(db.String(180))
    description = db.Column(db.Text)
    avatar = db.Column(db.String(255))


# ==================================================
# 5. ĐÁNH GIÁ BÁC SĨ
# ==================================================

class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("doctors.id"),
        nullable=False
    )

    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship(
        "User",
        backref="reviews"
    )

    doctor = db.relationship(
        "Doctor",
        backref=db.backref("reviews", lazy=True)
    )
