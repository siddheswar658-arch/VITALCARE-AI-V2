import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)

# ---------------- DATABASE ----------------

conn = sqlite3.connect("vitalcare.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    name TEXT,
    age INTEGER,
    gender TEXT,
    registered_at TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT,
    pulse REAL,
    temperature REAL,
    recorded_at TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
)
""")

conn.commit()

# ---------------- HEADER ----------------

st.title("🏥 VITALCARE AI V2")
st.subheader("Smart Patient Monitoring System")

st.info(
    "A digital platform for patient registration, "
    "vital-sign recording and health-data visualization."
)

# ---------------- SIDEBAR ----------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Patient Registration",
        "Vital Monitoring",
        "Patient History",
        "Health Analysis",
        "Graphical Representation",
        "Download Reports"
    ]
)

# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.header("System Dashboard")

    patients = pd.read_sql_query(
        "SELECT * FROM patients", conn
    )

    readings = pd.read_sql_query(
        "SELECT * FROM readings", conn
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Patients", len(patients))
    col2.metric("Total Readings", len(readings))

    col3.metric(
        "Registered Today",
        len(patients[
            patients["registered_at"].str[:10]
            == datetime.now().strftime("%Y-%m-%d")
        ]) if not patients.empty else 0
    )

    st.subheader("System Features")

    st.markdown("""
    - 👤 Patient Registration
    - ❤️ Pulse Monitoring
    - 🌡️ Temperature Monitoring
    - 📋 Patient History
    - 🩺 Health Analysis
    - 📊 Graphical Representation
    - 📥 CSV Report Download
    """)

# ---------------- PATIENT REGISTRATION ----------------

elif page == "Patient Registration":

    st.header("👤 Patient Registration")

    with st.form("patient_form"):

        patient_id = st.text_input("Patient ID")
        name = st.text_input("Patient Name")
        age = st.number_input("Age", min_value=0, max_value=120)
        gender = st.selectbox(
            "Gender", ["Male", "Female", "Other"]
        )

        submit = st.form_submit_button("Register Patient")

        if submit:

            if not patient_id.strip() or not name.strip():
                st.error("Please enter Patient ID and Name.")

            else:
                try:
                    cursor.execute("""
                    INSERT INTO patients
                    VALUES (?, ?, ?, ?, ?)
                    """, (
                        patient_id.strip(),
                        name.strip(),
                        age,
                        gender,
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    ))

                    conn.commit()

                    st.success("Patient registered successfully!")

                except sqlite3.IntegrityError:
                    st.error("Patient ID already exists.")

# ---------------- VITAL MONITORING ----------------

elif page == "Vital Monitoring":

    st.header("❤️ Patient Vital Monitoring")

    patients = pd.read_sql_query(
        "SELECT * FROM patients", conn
    )

    if patients.empty:

        st.warning("Register a patient first.")

    else:

        patient_id = st.selectbox(
            "Select Patient",
            patients["patient_id"].tolist()
        )

        patient = patients[
            patients["patient_id"] == patient_id
        ].iloc[0]

        st.write("Patient:", patient["name"])

        with st.form("vitals_form"):

            pulse = st.number_input(
                "Pulse Rate (BPM)",
                min_value=0.0,
                max_value=300.0,
                value=75.0
            )

            temperature = st.number_input(
                "Body Temperature (°C)",
                min_value=0.0,
                max_value=50.0,
                value=36.5
            )

            save = st.form_submit_button("Save Readings")

            if save:

                cursor.execute("""
                INSERT INTO readings
                (patient_id, pulse, temperature, recorded_at)
                VALUES (?, ?, ?, ?)
                """, (
                    patient_id,
                    pulse,
                    temperature,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))

                conn.commit()

                st.success("Vital readings saved successfully!")

# ---------------- PATIENT HISTORY ----------------

elif page == "Patient History":

    st.header("📋 Patient History")

    patients = pd.read_sql_query(
        "SELECT * FROM patients", conn
    )

    if patients.empty:

        st.info("No registered patients.")

    else:

        patient_id = st.selectbox(
            "Select Patient",
            patients["patient_id"].tolist()
        )

        history = pd.read_sql_query(
            """
            SELECT pulse, temperature, recorded_at
            FROM readings
            WHERE patient_id = ?
            ORDER BY id DESC
            """,
            conn,
            params=(patient_id,)
        )

        st.subheader("Previous Vital Readings")

        if history.empty:
            st.info("No readings available.")

        else:
            st.dataframe(history, use_container_width=True)

# ---------------- HEALTH ANALYSIS ----------------

elif page == "Health Analysis":

    st.header("🩺 Health Analysis")

    readings = pd.read_sql_query(
        """
        SELECT patients.name,
               readings.pulse,
               readings.temperature,
               readings.recorded_at
        FROM readings
        JOIN patients
        ON patients.patient_id = readings.patient_id
        ORDER BY readings.id DESC
        """,
        conn
    )

    if readings.empty:

        st.info("No patient readings available.")

    else:

        st.dataframe(
            readings,
            use_container_width=True
        )

        st.caption(
            "Recorded values are for monitoring and screening "
            "only. They do not establish a medical diagnosis."
        )

# ---------------- GRAPHS ----------------

elif page == "Graphical Representation":

    st.header("📊 Vital Sign Graphs")

    readings = pd.read_sql_query(
        "SELECT * FROM readings ORDER BY id",
        conn
    )

    if readings.empty:

        st.info("No readings available for graphs.")

    else:

        fig1 = px.line(
            readings,
            x="recorded_at",
            y="pulse",
            markers=True,
            title="Pulse Rate Monitoring"
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        fig2 = px.line(
            readings,
            x="recorded_at",
            y="temperature",
            markers=True,
            title="Temperature Monitoring"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

# ---------------- CSV REPORT ----------------

elif page == "Download Reports":

    st.header("📥 Download Patient Reports")

    patients = pd.read_sql_query(
        "SELECT * FROM patients",
        conn
    )

    readings = pd.read_sql_query(
        """
        SELECT patients.patient_id,
               patients.name,
               patients.age,
               patients.gender,
               readings.pulse,
               readings.temperature,
               readings.recorded_at
        FROM patients
        JOIN readings
        ON patients.patient_id = readings.patient_id
        """,
        conn
    )

    st.subheader("Patient Details")

    st.dataframe(patients, use_container_width=True)

    st.subheader("Monitoring Records")

    st.dataframe(readings, use_container_width=True)

    csv = readings.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download CSV Report",
        data=csv,
        file_name="VITALCARE_AI_Report.csv",
        mime="text/csv"
    )

# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "VITALCARE AI V2 | Smart Patient Monitoring System"
)