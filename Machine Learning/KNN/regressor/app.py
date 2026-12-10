import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import r2_score, mean_squared_error

# ---------------------------------------------------------
# 1. Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Student GPA Predictor",
    page_icon="🎓",
    layout="wide"
)

# Custom CSS for clean card styling
st.markdown("""
    <style>
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        border-left: 5px solid #4CAF50;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. Load Data & Train Model (Cached)
# ---------------------------------------------------------
@st.cache_resource
def load_and_train_model():
    try:
        df = pd.read_csv('Student_performance_data.csv')
    except FileNotFoundError:
        return None, None, None, None

    # Drop StudentID as done in notebook, and GradeClass to avoid data leakage
    X = df.drop(['StudentID', 'GPA', 'GradeClass'], axis=1)
    y = df['GPA']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # KNN relies on distance, so feature scaling is mandatory
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train KNN Regressor
    knn = KNeighborsRegressor(n_neighbors=7, weights='distance')
    knn.fit(X_train_scaled, y_train)

    y_pred = knn.predict(X_test_scaled)
    metrics = {
        'r2': r2_score(y_test, y_pred),
        'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
        'avg_gpa': y.mean()
    }

    return df, scaler, knn, metrics

df, scaler, model, metrics = load_and_train_model()

# ---------------------------------------------------------
# 3. Header & Error Handling
# ---------------------------------------------------------
st.title("🎓 Student Performance & GPA Predictor")
st.markdown("Predict student GPA using **KNN Regression** based on demographics, study habits, and extracurricular activities.")

if df is None:
    st.error("⚠️ `Student_performance_data.csv` not found! Please place the CSV file in the same directory as `app.py`.")
    st.stop()

# ---------------------------------------------------------
# 4. Tabs for Prediction & Data Exploration
# ---------------------------------------------------------
tab1, tab2 = st.tabs(["🔮 GPA Prediction", "📊 Exploratory Data Analysis"])

with tab1:
    st.subheader("Enter Student Details")
    
    # Organize inputs into 3 clean columns
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**👤 Demographics**")
        age = st.slider("Age", min_value=15, max_value=18, value=17)
        gender_label = st.selectbox("Gender", ["Male (0)", "Female (1)"])
        gender = 0 if "0" in gender_label else 1

        ethnicity_map = {
            "Caucasian (0)": 0,
            "African American (1)": 1,
            "Asian (2)": 2,
            "Other (3)": 3
        }
        ethnicity_label = st.selectbox("Ethnicity", list(ethnicity_map.keys()))
        ethnicity = ethnicity_map[ethnicity_label]

        parent_edu_map = {
            "None (0)": 0,
            "High School (1)": 1,
            "Some College (2)": 2,
            "Bachelor's (3)": 3,
            "Higher Study (4)": 4
        }
        parent_edu_label = st.selectbox("Parental Education", list(parent_edu_map.keys()), index=2)
        parent_edu = parent_edu_map[parent_edu_label]

    with col2:
        st.markdown("**📚 Study Habits & Support**")
        study_time = st.slider("Weekly Study Time (Hours)", min_value=0.0, max_value=20.0, value=10.0, step=0.5)
        absences = st.slider("School Absences (Days)", min_value=0, max_value=30, value=5)
        
        tutoring_label = st.radio("Receives Tutoring?", ["No (0)", "Yes (1)"], horizontal=True)
        tutoring = 1 if "1" in tutoring_label else 0

        support_map = {
            "None (0)": 0,
            "Low (1)": 1,
            "Moderate (2)": 2,
            "High (3)": 3,
            "Very High (4)": 4
        }
        support_label = st.selectbox("Parental Support", list(support_map.keys()), index=2)
        support = support_map[support_label]

    with col3:
        st.markdown("**🏆 Extracurricular Activities**")
        extra = 1 if st.checkbox("General Extracurriculars", value=True) else 0
        sports = 1 if st.checkbox("Sports", value=False) else 0
        music = 1 if st.checkbox("Music", value=False) else 0
        volunteering = 1 if st.checkbox("Volunteering", value=False) else 0

    st.markdown("---")

    # Predict Button
    if st.button("Predict Student GPA", type="primary", use_container_width=True):
        # Arrange features in the exact column order of the training data
        input_data = pd.DataFrame([[
            age, gender, ethnicity, parent_edu, study_time, absences,
            tutoring, support, extra, sports, music, volunteering
        ]], columns=[
            'Age', 'Gender', 'Ethnicity', 'ParentalEducation', 'StudyTimeWeekly',
            'Absences', 'Tutoring', 'ParentalSupport', 'Extracurricular',
            'Sports', 'Music', 'Volunteering'
        ])

        input_scaled = scaler.transform(input_data)
        predicted_gpa = model.predict(input_scaled)[0]
        predicted_gpa = np.clip(predicted_gpa, 0.0, 4.0)

        # Determine GradeClass based on standard dataset thresholds
        if predicted_gpa >= 3.5:
            grade_letter, grade_desc = "Grade A (0.0)", "Excellent Performance"
        elif predicted_gpa >= 3.0:
            grade_letter, grade_desc = "Grade B (1.0)", "Good Performance"
        elif predicted_gpa >= 2.5:
            grade_letter, grade_desc = "Grade C (2.0)", "Average Performance"
        elif predicted_gpa >= 2.0:
            grade_letter, grade_desc = "Grade D (3.0)", "Below Average"
        else:
            grade_letter, grade_desc = "Grade F (4.0)", "At Risk / Needs Support"

        # Display Results
        res_col1, res_col2, res_col3 = st.columns(3)
        with res_col1:
            st.metric(
                label="Predicted GPA (Out of 4.0)",
                value=f"{predicted_gpa:.2f}",
                delta=f"{predicted_gpa - metrics['avg_gpa']:.2f} vs Dataset Avg"
            )
        with res_col2:
            st.metric(label="Estimated Grade Class", value=grade_letter)
        with res_col3:
            st.metric(label="Model Accuracy ($R^2$ Score)", value=f"{metrics['r2']*100:.1f}%")

        st.info(f"**Assessment:** {grade_desc} (Model RMSE: ±{metrics['rmse']:.2f} GPA points)")

with tab2:
    st.subheader("Dataset Visualizations")
    viz_col1, viz_col2 = st.columns(2)

    with viz_col1:
        st.markdown("**GPA Distribution (`histplot`)**")
        fig1, ax1 = plt.subplots(figsize=(6, 4))
        sns.histplot(data=df, x='GPA', kde=True, color="#4CAF50", ax=ax1)
        ax1.set_title("Distribution of Student GPA")
        st.pyplot(fig1)

    with viz_col2:
        st.markdown("**Study Time vs. GPA by Grade Class (`scatterplot`)**")
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        sns.scatterplot(data=df, x='StudyTimeWeekly', y='GPA', hue='GradeClass', palette='viridis', ax=ax2)
        ax2.set_title("Weekly Study Time vs. GPA")
        st.pyplot(fig2)

    with st.expander("View Raw Dataset Preview (Top 10 Rows)"):
        st.dataframe(df.head(10), use_container_width=True)