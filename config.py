
import os
from pathlib import Path


# ==========================================
# ĐƯỜNG DẪN DỰ ÁN
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INSTANCE_DIR = BASE_DIR / "instance"

# Tạo thư mục instance nếu chưa tồn tại
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# CẤU HÌNH FLASK
# ==========================================

class Config:

    # Khóa bảo mật Flask
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "stroke-care-development-key"
    )

    # Cấu hình cơ sở dữ liệu
    DATABASE_URL = os.environ.get("DATABASE_URL")

    if DATABASE_URL:
        # Hỗ trợ URL PostgreSQL dạng postgres://
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgres://",
                "postgresql://",
                1
            )

        SQLALCHEMY_DATABASE_URI = DATABASE_URL

    else:
        # Sử dụng SQLite khi chạy trên máy cá nhân
        SQLALCHEMY_DATABASE_URI = (
            f"sqlite:///{INSTANCE_DIR / 'stroke_care.db'}"
        )

    # Tắt theo dõi thay đổi để tiết kiệm tài nguyên
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Chế độ debug
    DEBUG = (
        os.environ.get("FLASK_DEBUG", "true").lower()
        == "true"
    )

    # Cấu hình cookie phiên đăng nhập
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Chỉ bật khi triển khai HTTPS
    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "false").lower()
        == "true"
    )
