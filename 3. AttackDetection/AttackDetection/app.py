
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Privilege Escalation Detection",
    page_icon="🔐",
    layout="wide"
)

st.title("🔐 Privilege Escalation Attack Detection")
st.markdown(
    "### Machine Learning Based Cybersecurity System"
)
st.write(
    "Detect potential insider attacks using machine learning algorithms."
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "Dataset"


# ---------------- LOAD DATASETS ----------------

@st.cache_data
def load_training_data():
    return pd.read_csv(DATA_DIR / "CERT.csv")


@st.cache_data
def load_test_data():
    return pd.read_csv(DATA_DIR / "testData.csv")


# ---------------- MODEL TRAINING ----------------

def train_models(X_train, X_test, y_train, y_test):

    models = {
        "Random Forest": RandomForestClassifier(
            n_estimators=100,
            random_state=42
        ),

        "AdaBoost": AdaBoostClassifier(
            n_estimators=100,
            random_state=42
        ),

        "XGBoost": XGBClassifier(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.1,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1
        ),

        "LightGBM": LGBMClassifier(
            n_estimators=100,
            random_state=42,
            verbosity=-1
        ),

        "CatBoost": CatBoostClassifier(
            iterations=100,
            verbose=False,
            random_seed=42,
            allow_writing_files=False
        )
    }

    trained_models = {}
    results = []

    progress = st.progress(0)
    status = st.empty()

    for index, (name, model) in enumerate(models.items()):

        status.write(f"Training {name}...")

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)
        predictions = np.asarray(predictions).reshape(-1)

        trained_models[name] = model

        results.append({
            "Algorithm": name,
            "Accuracy (%)": round(
                accuracy_score(y_test, predictions) * 100, 2
            ),
            "Precision (%)": round(
                precision_score(
                    y_test, predictions,
                    average="macro",
                    zero_division=0
                ) * 100, 2
            ),
            "Recall (%)": round(
                recall_score(
                    y_test, predictions,
                    average="macro",
                    zero_division=0
                ) * 100, 2
            ),
            "F1 Score (%)": round(
                f1_score(
                    y_test, predictions,
                    average="macro",
                    zero_division=0
                ) * 100, 2
            )
        })

        progress.progress((index + 1) / len(models))

    status.success("All five models trained successfully!")

    return trained_models, pd.DataFrame(results), X_test, y_test


# ---------------- MAIN APPLICATION ----------------

try:
    training_data = load_training_data()
    test_data = load_test_data()

    st.success("Datasets loaded successfully!")

    col1, col2, col3 = st.columns(3)

    col1.metric("Training Records", training_data.shape[0])
    col2.metric("Input Features", training_data.shape[1] - 1)
    col3.metric("Test Records", test_data.shape[0])

    st.divider()

    # Dataset preview

    with st.expander("View Training Dataset"):
        st.dataframe(training_data.head())

    with st.expander("View Test Dataset"):
        st.dataframe(test_data.head())

    # Target validation

    if "insider" not in training_data.columns:
        st.error("The training dataset must contain an 'insider' column.")
        st.stop()

    X = training_data.drop(columns=["insider"])
    y = training_data["insider"]

    if not X.select_dtypes(exclude="number").empty:
        st.error("The training dataset contains non-numeric features.")
        st.stop()

    if y.nunique() != 2:
        st.error("This application currently expects two target classes.")
        st.stop()

    if not set(y.unique()).issubset({0, 1}):
        st.error("The insider target must use labels 0 and 1.")
        st.stop()

    # Training and testing split

    st.subheader("1. Dataset Processing")

    if st.button("Process Dataset"):

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )

        st.session_state["split_data"] = (
            X_train, X_test, y_train, y_test
        )

        st.success("Dataset divided into training and testing sets.")

        st.write("Training records:", len(X_train))
        st.write("Testing records:", len(X_test))

    # Model training

    st.divider()
    st.subheader("2. Machine Learning Model Training")

    if st.button("Train All Five Models"):

        if "split_data" not in st.session_state:
            st.warning("Please process the dataset first.")
        else:
            X_train, X_test, y_train, y_test = (
                st.session_state["split_data"]
            )

            try:
                trained_models, results, X_test, y_test = train_models(
                    X_train, X_test, y_train, y_test
                )

                st.session_state["trained_models"] = trained_models
                st.session_state["results"] = results
                st.session_state["X_test"] = X_test
                st.session_state["y_test"] = y_test

            except Exception as error:
                st.error(f"Model training failed: {error}")

    # Evaluation results

    if "results" in st.session_state:

        st.divider()
        st.subheader("3. Model Performance Comparison")

        results = st.session_state["results"]

        st.dataframe(results, use_container_width=True)

        st.bar_chart(
            results.set_index("Algorithm")[
                ["Accuracy (%)", "Precision (%)",
                 "Recall (%)", "F1 Score (%)"]
            ]
        )

        # Individual model evaluation

        st.subheader("4. Confusion Matrix")

        selected_model = st.selectbox(
            "Select an algorithm",
            list(st.session_state["trained_models"].keys())
        )

        model = st.session_state["trained_models"][selected_model]

        predictions = model.predict(
            st.session_state["X_test"]
        )

        matrix = confusion_matrix(
            st.session_state["y_test"],
            predictions,
            labels=[0, 1]
        )

        fig, ax = plt.subplots(figsize=(5, 4))

        ax.imshow(matrix)
        ax.set_title(selected_model + " Confusion Matrix")
        ax.set_xlabel("Predicted Class")
        ax.set_ylabel("Actual Class")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Normal", "Insider Attack"])
        ax.set_yticklabels(["Normal", "Insider Attack"])

        for i in range(2):
            for j in range(2):
                ax.text(j, i, matrix[i, j],
                        ha="center", va="center")

        st.pyplot(fig)
        plt.close(fig)

        st.text("Classification Report")
        st.text(
            classification_report(
                st.session_state["y_test"],
                predictions,
                zero_division=0
            )
        )

    # Prediction using testData.csv

    st.divider()
    st.subheader("5. Insider Attack Prediction")

    if "trained_models" in st.session_state:

        prediction_model = st.selectbox(
            "Choose model for prediction",
            list(st.session_state["trained_models"].keys()),
            key="prediction_model"
        )

        if st.button("Predict Test Dataset"):

            prediction_data = test_data.copy()

            trained_columns = X.columns.tolist()

            if prediction_data.columns.tolist() != trained_columns:
                st.error(
                    "Test dataset features do not match training features."
                )
            else:
                model = st.session_state["trained_models"][
                    prediction_model
                ]

                predicted = model.predict(prediction_data)
                predicted = np.asarray(predicted).reshape(-1)

                output = prediction_data.copy()

                output["Prediction"] = [
                    "Insider Attack" if value == 1 else "Normal"
                    for value in predicted
                ]

                st.success("Prediction completed!")

                st.dataframe(output[["Prediction"]])

                st.write("Prediction Summary")
                st.write(
                    pd.Series(output["Prediction"]).value_counts()
                )

                csv = output.to_csv(index=False).encode("utf-8")

                st.download_button(
                    "Download Prediction Results",
                    data=csv,
                    file_name="attack_predictions.csv",
                    mime="text/csv"
                )

    else:
        st.info("Train all five models before making predictions.")

except FileNotFoundError:
    st.error(
        "Dataset files not found. Make sure CERT.csv and "
        "testData.csv are inside the Dataset folder."
    )

except Exception as error:
    st.error(f"Application error: {error}")
