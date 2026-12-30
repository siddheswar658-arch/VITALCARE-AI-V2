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

st.header("🏥 VITALCARE AI V2")
st.subheader("Smart Patient Monitoring Dashboard")

st.markdown("---")

# DATABASE RECORDS
patients = pd.read_sql_query(
    "SELECT * FROM patients", conn
)

readings = pd.read_sql_query(
    "SELECT * FROM readings", conn
)

# PATIENT STATISTICS
total_patients = len(patients)
total_readings = len(readings)

if not patients.empty:
    registered_today = len(
        patients[
            patients["registered_at"].astype(str).str[:10]
            == datetime.now().strftime("%Y-%m-%d")
        ]
    )
else:
    registered_today = 0

# DASHBOARD METRICS
col1, col2, col3 = st.columns(3)

col1.metric(
    "👥 Total Patients",
    total_patients
)

col2.metric(
    "❤️ Total Readings",
    total_readings
)

col3.metric(
    "📅 Registered Today",
    registered_today
)

st.markdown("---")

# RECENT PATIENTS
st.subheader("👤 Recently Registered Patients")

if patients.empty:
    st.info("No registered patients available.")
else:
    recent_patients = patients.sort_values(
        "registered_at",
        ascending=False
    ).head(5)

    st.dataframe(
        recent_patients[
            ["patient_id", "name", "age", "gender", "registered_at"]
        ],
        use_container_width=True,
        hide_index=True
    )

st.markdown("---")

# LATEST MONITORING RECORDS
st.subheader("❤️ Latest Vital Monitoring Records")

if readings.empty:
    st.info("No vital monitoring records available.")
else:
    latest_readings = readings.sort_values(
        "id",
        ascending=False
    ).head(5)

    st.dataframe(
        latest_readings[
            ["patient_id", "pulse", "temperature", "recorded_at"]
        ],
        use_container_width=True,
        hide_index=True
    )

st.markdown("---")

# SYSTEM MODULES
st.subheader("⚙️ System Modules")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    **👤 Patient Management**
    - Patient Registration
    - Patient History
    - Patient Information
    """)

with col2:
    st.markdown("""
    **🩺 Health Monitoring**
    - Pulse Monitoring
    - Temperature Monitoring
    - Health Analysis
    - Graphical Representation
    """)

st.success("VITALCARE AI V2 is ready for patient monitoring.")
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

    st.header("📥 Patient Report Centre")

    st.write("Generate and download patient monitoring reports.")

    patients = pd.read_sql_query(
        "SELECT * FROM patients", conn
    )

    if patients.empty:
        st.warning("No patient records available.")

    else:

        patient_option = st.selectbox(
            "Select Patient",
            ["All Patients"] + patients["patient_id"].tolist()
        )

        if patient_option == "All Patients":

            report = pd.read_sql_query("""
                SELECT
                    p.patient_id,
                    p.name,
                    p.age,
                    p.gender,
                    r.pulse,
                    r.temperature,
                    r.recorded_at
                FROM patients p
                LEFT JOIN readings r
                ON p.patient_id = r.patient_id
                ORDER BY r.id DESC
            """, conn)

        else:

            report = pd.read_sql_query("""
                SELECT
                    p.patient_id,
                    p.name,
                    p.age,
                    p.gender,
                    r.pulse,
                    r.temperature,
                    r.recorded_at
                FROM patients p
                LEFT JOIN readings r
                ON p.patient_id = r.patient_id
                WHERE p.patient_id = ?
                ORDER BY r.id DESC
            """, conn, params=(patient_option,))

        st.subheader("Patient Report Preview")

        st.dataframe(
            report,
            use_container_width=True
        )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            csv_data = report.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "📄 Download CSV",
                csv_data,
                "VITALCARE_Patient_Report.csv",
                "text/csv"
            )

        with col2:

            from io import BytesIO

            excel_buffer = BytesIO()

            with pd.ExcelWriter(
                excel_buffer,
                engine="openpyxl"
            ) as writer:

                report.to_excel(
                    writer,
                    index=False,
                    sheet_name="Patient Report"
                )

            st.download_button(
                "📊 Download Excel",
                excel_buffer.getvalue(),
                "VITALCARE_Patient_Report.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        st.success("Patient report is ready for download.")
# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "VITALCARE AI V2 | Smart Patient Monitoring System"
)