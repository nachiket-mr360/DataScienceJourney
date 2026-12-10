import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score

# Page configuration
st.set_page_config(page_title="Heart Disease Predictor", page_icon="❤️", layout="wide")

# 1. Load Data
@st.cache_data
def load_data():
    return pd.read_csv("heart.csv")

try:
    df = load_data()
except FileNotFoundError:
    st.error("Error: 'heart.csv' not found. Please place it in the same directory as this script.")
    st.stop()

# 2. Train Model (Cached so it doesn't retrain on every click)
@st.cache_resource
def train_knn(data, k_neighbors):
    X = data.drop("target", axis=1)
    y = data["target"]
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scaling is mandatory for KNN distance calculations
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    model = KNeighborsClassifier(n_neighbors=k_neighbors)
    model.fit(X_train_scaled, y_train)
    
    acc = accuracy_score(y_test, model.predict(X_test_scaled))
    return model, scaler, acc

# Sidebar: Model Settings & Patient Inputs
st.sidebar.header("⚙️ Model Hyperparameters")
k_val = st.sidebar.slider("Select K (Number of Neighbors)", min_value=1, max_value=25, value=5, step=2)

model, scaler, accuracy = train_knn(df, k_val)
st.sidebar.metric("Model Test Accuracy", f"{accuracy * 100:.2f}%")

st.title("❤️ Heart Disease Prediction (KNN)")
st.write("Enter patient medical attributes below to predict heart disease risk, or switch tabs to explore the dataset.")

tab1, tab2 = st.tabs(["🩺 Prediction", "📊 Exploratory Data Analysis"])

# --- TAB 1: PREDICTION UI ---
with tab1:
    with st.form("patient_form"):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            age = st.number_input("Age", min_value=18, max_value=100, value=50)
            sex = st.selectbox("Sex", options=[1, 0], format_func=lambda x: "Male (1)" if x == 1 else "Female (0)")
            cp = st.selectbox(
                "Chest Pain Type (cp)", 
                options=[0, 1, 2, 3],
                format_func=lambda x: {
                    0: "0: Typical Angina",
                    1: "1: Atypical Angina",
                    2: "2: Non-anginal Pain",
                    3: "3: Asymptomatic"
                }[x]
            )
            trestbps = st.number_input("Resting Blood Pressure (mm Hg)", min_value=80, max_value=220, value=120)
            chol = st.number_input("Serum Cholesterol (mg/dl)", min_value=100, max_value=600, value=200)

        with col2:
            fbs = st.selectbox("Fasting Blood Sugar > 120 mg/dl", options=[0, 1], format_func=lambda x: "Yes (1)" if x == 1 else "No (0)")
            restecg = st.selectbox(
                "Resting ECG Results", 
                options=[0, 1, 2],
                format_func=lambda x: {
                    0: "0: Normal",
                    1: "1: ST-T Wave Abnormality",
                    2: "2: Left Ventricular Hypertrophy"
                }[x]
            )
            thalach = st.number_input("Max Heart Rate Achieved (thalach)", min_value=60, max_value=220, value=150)
            exang = st.selectbox("Exercise Induced Angina", options=[0, 1], format_func=lambda x: "Yes (1)" if x == 1 else "No (0)")

        with col3:
            oldpeak = st.number_input("ST Depression (oldpeak)", min_value=0.0, max_value=7.0, value=1.0, step=0.1)
            slope = st.selectbox(
                "Slope of Peak Exercise ST Segment", 
                options=[0, 1, 2],
                format_func=lambda x: {0: "0: Upsloping", 1: "1: Flat", 2: "2: Downsloping"}[x]
            )
            ca = st.selectbox("Major Vessels Colored by Fluoroscopy (ca)", options=[0, 1, 2, 3, 4])
            thal = st.selectbox(
                "Thalassemia (thal)", 
                options=[0, 1, 2, 3],
                format_func=lambda x: {0: "0: Null", 1: "1: Fixed Defect", 2: "2: Normal", 3: "3: Reversible Defect"}[x]
            )

        submitted = st.form_submit_button("Predict Risk", use_container_width=True)

    if submitted:
        # Arrange features in the exact column order of df
        input_data = pd.DataFrame([[
            age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang, oldpeak, slope, ca, thal
        ]], columns=df.drop("target", axis=1).columns)
        
        input_scaled = scaler.transform(input_data)
        prediction = model.predict(input_scaled)[0]
        probability = model.predict_proba(input_scaled)[0]

        st.divider()
        if prediction == 1:
            st.error(f"⚠️ **High Risk Detected** (Confidence: {probability[1]*100:.1f}%)")
            st.write("The model predicts the presence of heart disease based on the provided attributes[cite: 1].")
        else:
            st.success(f"✅ **Low Risk Detected** (Confidence: {probability[0]*100:.1f}%)")
            st.write("The model predicts no presence of heart disease based on the provided attributes[cite: 1].")

# --- TAB 2: EDA (From your notebook) ---
with tab2:
    st.subheader("Dataset Overview")
    st.dataframe(df.head(10), use_container_width=True)

    col_a, col_b = st.columns(2)
    
    with col_a:
        st.markdown("**Age Distribution**")
        fig1, ax1 = plt.subplots()
        sns.histplot(data=df, x="age", kde=True, ax=ax1, color="#ff4b4b")
        st.pyplot(fig1)

    with col_b:
        st.markdown("**Age vs. Cholesterol by Target**")
        fig2, ax2 = plt.subplots()
        sns.scatterplot(data=df, x="age", y="chol", hue="target", ax=ax2)
        st.pyplot(fig2)

    st.markdown("**Feature Correlation Heatmap**")
    fig3, ax3 = plt.subplots(figsize=(10, 6))
    sns.heatmap(df.corr(), annot=True, fmt=".2f", cmap="coolwarm", ax=ax3)
    st.pyplot(fig3)