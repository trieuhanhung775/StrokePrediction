
from pathlib import Path
import logging

import joblib
import pandas as pd


# ==========================================
# 1. CẤU HÌNH
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "stroke_pipeline.joblib"

logger = logging.getLogger(__name__)

_model = None


# Các đặc trưng phải khớp với dữ liệu huấn luyện
FEATURE_COLUMNS = [
    "gender",
    "age",
    "hypertension",
    "heart_disease",
    "ever_married",
    "work_type",
    "Residence_type",
    "avg_glucose_level",
    "bmi",
    "smoking_status"
]


# ==========================================
# 2. TẢI MÔ HÌNH
# ==========================================

def load_model():
    """
    Tải Pipeline Machine Learning từ file joblib.
    """

    global _model

    if _model is not None:
        return _model

    if not MODEL_PATH.is_file():

        logger.warning(
            "Không tìm thấy file mô hình: %s",
            MODEL_PATH
        )

        return None

    try:

        loaded_model = joblib.load(MODEL_PATH)

        if not hasattr(loaded_model, "predict"):
            raise TypeError(
                "Mô hình không có phương thức predict()."
            )

        if not hasattr(loaded_model, "predict_proba"):
            raise TypeError(
                "Mô hình không có phương thức predict_proba()."
            )

        if not hasattr(loaded_model, "classes_"):
            raise TypeError(
                "Không tìm thấy thông tin classes_ của mô hình."
            )

        _model = loaded_model

        logger.info(
            "Đã tải mô hình thành công từ: %s",
            MODEL_PATH
        )

        return _model

    except Exception:

        logger.exception(
            "Không thể tải mô hình Machine Learning."
        )

        _model = None

        return None


# ==========================================
# 3. KIỂM TRA TRẠNG THÁI MÔ HÌNH
# ==========================================

def model_status():
    """
    Kiểm tra trạng thái hoạt động của mô hình.
    """

    model = load_model()

    if model is None:

        return {
            "ready": False,
            "message": (
                "Không tìm thấy hoặc không thể tải mô hình. "
                "Vui lòng kiểm tra file stroke_pipeline.joblib."
            )
        }

    return {
        "ready": True,
        "message": "Mô hình Machine Learning đã sẵn sàng."
    }


# ==========================================
# 4. KIỂM TRA DỮ LIỆU ĐẦU VÀO
# ==========================================

def validate_features(data):
    """
    Kiểm tra dữ liệu có đủ 10 đặc trưng hay không.
    """

    if not isinstance(data, dict):

        raise TypeError(
            "Dữ liệu đầu vào phải ở dạng Dictionary."
        )

    missing_features = [
        column
        for column in FEATURE_COLUMNS
        if column not in data
    ]

    if missing_features:

        raise ValueError(
            "Thiếu các đặc trưng: "
            + ", ".join(missing_features)
        )

    # Chỉ sử dụng đúng 10 đặc trưng đã huấn luyện
    features = {
        column: data[column]
        for column in FEATURE_COLUMNS
    }

    return features


# ==========================================
# 5. DỰ ĐOÁN NGUY CƠ ĐỘT QUỴ
# ==========================================

def predict_risk(data):
    """
    Dự đoán bằng Pipeline Machine Learning.

    Đầu vào:
        Dictionary gồm 10 đặc trưng.

    Đầu ra:
        Nhãn dự đoán và xác suất thuộc lớp stroke = 1.

    Lưu ý:
        Kết quả chỉ phục vụ nghiên cứu,
        không thay thế chẩn đoán y khoa.
    """

    model = load_model()

    if model is None:

        return {
            "available": False,
            "message": (
                "Mô hình chưa sẵn sàng. "
                "Không thể thực hiện dự đoán."
            )
        }

    try:

        # ----------------------------------
        # Kiểm tra dữ liệu
        # ----------------------------------

        clean_data = validate_features(data)

        # ----------------------------------
        # Chuyển thành DataFrame
        # ----------------------------------

        features = pd.DataFrame(
            [clean_data],
            columns=FEATURE_COLUMNS
        )

        # ----------------------------------
        # Đồng bộ thứ tự cột
        # ----------------------------------

        expected_features = getattr(
            model,
            "feature_names_in_",
            None
        )

        if expected_features is not None:

            expected_features = list(expected_features)

            if set(expected_features) != set(FEATURE_COLUMNS):

                raise ValueError(
                    "Các cột đầu vào không khớp với mô hình. "
                    f"Mô hình yêu cầu: {expected_features}"
                )

            features = features[expected_features]

        # ----------------------------------
        # Dự đoán nhãn
        # ----------------------------------

        prediction = model.predict(features)[0]

        prediction = int(prediction)

        if prediction not in (0, 1):

            raise ValueError(
                "Nhãn dự đoán không hợp lệ."
            )

        # ----------------------------------
        # Tính xác suất thuộc lớp stroke = 1
        # ----------------------------------

        probabilities = model.predict_proba(features)[0]

        classes = list(model.classes_)

        if 1 not in classes:

            raise ValueError(
                "Mô hình không có lớp đột quỵ (stroke = 1)."
            )

        positive_index = classes.index(1)

        probability = float(
            probabilities[positive_index]
        )

        if not 0 <= probability <= 1:

            raise ValueError(
                "Xác suất dự đoán không hợp lệ."
            )

        # ----------------------------------
        # Tạo kết quả
        # ----------------------------------

        if prediction == 1:

            label = (
                "Mô hình phân loại vào nhóm có tín hiệu đột quỵ"
            )

        else:

            label = (
                "Mô hình phân loại vào nhóm không có tín hiệu đột quỵ"
            )

        return {
            "available": True,
            "label": label,
            "prediction": prediction,
            "probability": probability,
            "message": (
                "Kết quả do mô hình học máy tạo ra, "
                "chỉ có giá trị tham khảo nghiên cứu."
            )
        }

    except Exception:

        logger.exception(
            "Lỗi trong quá trình dự đoán."
        )

        return {
            "available": False,
            "message": (
                "Không thể thực hiện dự đoán. "
                "Vui lòng kiểm tra dữ liệu đầu vào "
                "và cấu hình mô hình."
            )
        }
