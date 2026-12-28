
import os
import logging
import joblib
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report,
    ConfusionMatrixDisplay
)


# ==========================================
# 1. CẤU HÌNH ĐƯỜNG DẪN
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = (
    BASE_DIR / "data" /
    "healthcare-dataset-stroke-data.csv"
)

MODEL_DIR = BASE_DIR / "models"
RESULT_DIR = BASE_DIR / "training_results"

MODEL_DIR.mkdir(exist_ok=True)
RESULT_DIR.mkdir(exist_ok=True)

MODEL_PATH = MODEL_DIR / "stroke_pipeline.joblib"


# ==========================================
# 2. ĐỌC DỮ LIỆU
# ==========================================

logging.basicConfig(level=logging.INFO)

print("\n========== STROKE PREDICTION ==========\n")

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Không tìm thấy dữ liệu: {DATA_PATH}\n"
        "Hãy đặt file CSV vào thư mục data."
    )

df = pd.read_csv(DATA_PATH)

print("Kích thước dữ liệu:", df.shape)
print("\nCác cột dữ liệu:")
print(df.columns.tolist())

if "stroke" not in df.columns:
    raise ValueError("Không tìm thấy cột mục tiêu stroke.")

# Loại bỏ ID vì không có ý nghĩa dự đoán
if "id" in df.columns:
    df = df.drop(columns=["id"])

# Xóa các dòng bị thiếu nhãn
df = df.dropna(subset=["stroke"])

# Kiểm tra dữ liệu
df["stroke"] = pd.to_numeric(
    df["stroke"],
    errors="coerce"
)

df = df.dropna(subset=["stroke"])

df["stroke"] = df["stroke"].astype(int)

if not set(df["stroke"].unique()).issubset({0, 1}):
    raise ValueError("Cột stroke phải chỉ chứa giá trị 0 và 1.")

print("\nPhân bố nhãn:")
print(df["stroke"].value_counts())


# ==========================================
# 3. TÁCH ĐẶC TRƯNG VÀ NHÃN
# ==========================================

X = df.drop(columns=["stroke"])
y = df["stroke"]

# Xác định kiểu dữ liệu
categorical_features = X.select_dtypes(
    include=["object", "category"]
).columns.tolist()

numerical_features = X.select_dtypes(
    include=["number"]
).columns.tolist()

print("\nBiến số:", numerical_features)
print("Biến phân loại:", categorical_features)


# ==========================================
# 4. TIỀN XỬ LÝ DỮ LIỆU
# ==========================================

numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])

categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, numerical_features),
    ("categorical", categorical_pipeline, categorical_features)
])


# ==========================================
# 5. CHIA TẬP HUẤN LUYỆN VÀ KIỂM TRA
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nSố mẫu huấn luyện:", len(X_train))
print("Số mẫu kiểm tra:", len(X_test))


# ==========================================
# 6. KHAI BÁO CÁC THUẬT TOÁN
# ==========================================

classifiers = {
    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ),

    "Decision Tree": DecisionTreeClassifier(
        class_weight="balanced",
        max_depth=5,
        random_state=42
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        max_depth=10,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1
    ),

    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=2,
        random_state=42
    )
}


# ==========================================
# 7. HUẤN LUYỆN VÀ ĐÁNH GIÁ
# ==========================================

results = []
trained_models = {}

for name, classifier in classifiers.items():

    print(f"\nĐang huấn luyện: {name}")

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])

    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)

    y_prob = pipeline.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)

    precision = precision_score(
        y_test, y_pred, zero_division=0
    )

    recall = recall_score(
        y_test, y_pred, zero_division=0
    )

    f1 = f1_score(
        y_test, y_pred, zero_division=0
    )

    auc = roc_auc_score(y_test, y_prob)

    results.append({
        "Algorithm": name,
        "Accuracy": accuracy,
        "Precision": precision,
        "Recall": recall,
        "F1-score": f1,
        "ROC-AUC": auc
    })

    trained_models[name] = pipeline

    print("Accuracy:", round(accuracy, 4))
    print("Precision:", round(precision, 4))
    print("Recall:", round(recall, 4))
    print("F1-score:", round(f1, 4))
    print("ROC-AUC:", round(auc, 4))


# ==========================================
# 8. SO SÁNH KẾT QUẢ
# ==========================================

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    by=["ROC-AUC", "Recall"],
    ascending=False
)

print("\n========== BẢNG SO SÁNH ==========\n")
print(results_df.to_string(index=False))

results_df.to_csv(
    RESULT_DIR / "model_comparison.csv",
    index=False,
    encoding="utf-8-sig"
)


# ==========================================
# 9. CHỌN VÀ LƯU MÔ HÌNH
# ==========================================

best_name = results_df.iloc[0]["Algorithm"]

best_model = trained_models[best_name]

joblib.dump(best_model, MODEL_PATH)

print("\nMô hình được chọn:", best_name)
print("Đã lưu mô hình tại:", MODEL_PATH)


# ==========================================
# 10. LƯU BÁO CÁO ĐÁNH GIÁ
# ==========================================

best_predictions = best_model.predict(X_test)

report = classification_report(
    y_test,
    best_predictions,
    zero_division=0
)

with open(
    RESULT_DIR / "classification_report.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("MÔ HÌNH TỐT NHẤT: " + best_name + "\n\n")
    file.write(report)


# ==========================================
# 11. VẼ MA TRẬN NHẦM LẪN
# ==========================================

ConfusionMatrixDisplay.from_estimator(
    best_model,
    X_test,
    y_test,
    display_labels=["Không đột quỵ", "Đột quỵ"],
    cmap="Blues"
)

plt.title("Confusion Matrix - Stroke Prediction")
plt.tight_layout()

plt.savefig(
    RESULT_DIR / "confusion_matrix.png",
    dpi=300
)

plt.close()


# ==========================================
# 12. HOÀN THÀNH
# ==========================================

print("\n========== HOÀN THÀNH ==========")
print("Mô hình:", MODEL_PATH)
print("Báo cáo:", RESULT_DIR)
print("Các thuật toán đã được so sánh.")
