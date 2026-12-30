import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime
from io import BytesIO

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)

# ---------------- DATABASE CONNECTION ----------------

conn = sqlite3.connect(
    "vitalcare.db",
    check_same_thread=False
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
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

# ---------------- HELPER FUNCTIONS ----------------

def get_patients():
    return pd.read_sql_query(
        "SELECT * FROM patients ORDER BY registered_at DESC",
        conn
    )


def get_readings():
    return pd.read_sql_query("""
        SELECT readings.*, patients.name
        FROM readings
        LEFT JOIN patients
        ON readings.patient_id = patients.patient_id
        ORDER BY readings.recorded_at DESC
    """, conn)


# ---------------- SIDEBAR ----------------

st.sidebar.title("🏥 VITALCARE AI V2")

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

# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.markdown("""
        <h1 style="color:#167D9A;">
            🏥 VITALCARE AI V2
        </h1>
        <h3>Smart Patient Monitoring System</h3>
        <p style="color:gray;">
            Welcome to your intelligent patient monitoring dashboard.
            Monitor patient records and vital information in one place.
        </p>
    """, unsafe_allow_html=True)

    st.divider()

    patients = get_patients()
    readings = get_readings()

    total_patients = len(patients)
    total_readings = len(readings)

    today = datetime.now().strftime("%Y-%m-%d")

    if not patients.empty:
        registered_today = patients[
            patients["registered_at"].str.startswith(today)
        ].shape[0]
    else:
        registered_today = 0

    st.subheader("📊 Dashboard Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "👥 Total Patients",
            total_patients
        )

    with col2:
        st.metric(
            "❤️ Total Readings",
            total_readings
        )

    with col3:
        st.metric(
            "📅 Registered Today",
            registered_today
        )

    st.divider()

    st.subheader("👤 Recent Patient Registrations")

    if not patients.empty:
        st.dataframe(
            patients.tail(5),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No patients registered yet.")

    st.divider()

    st.subheader("❤️ Recent Vital Readings")

    if not readings.empty:
        st.dataframe(
            readings.head(5),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No vital readings available.")

    st.divider()

    st.caption(
        "VITALCARE AI V2 | Smart Patient Monitoring System"
    )
# ---------------- PATIENT REGISTRATION ----------------
# ---------------- PATIENT REGISTRATION ----------------

elif page == "Patient Registration":

    st.title("👤 Patient Registration")
    st.write("Register and manage patient information.")

    st.divider()

    st.subheader("New Patient Details")

    with st.form("patient_form"):

        col1, col2 = st.columns(2)

        with col1:
            patient_id = st.text_input("Patient ID")
            name = st.text_input("Patient Name")

        with col2:
            age = st.number_input(
                "Age",
                min_value=0,
                max_value=120,
                value=18
            )

            gender = st.selectbox(
                "Gender",
                ["Male", "Female", "Other"]
            )

        submit = st.form_submit_button(
            "➕ Register Patient",
            use_container_width=True
        )

        if submit:

            if not patient_id.strip() or not name.strip():

                st.error("Please enter Patient ID and Patient Name.")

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

    st.divider()

    st.subheader("📋 Registered Patient Records")

    patients = get_patients()

    if not patients.empty:

        st.metric("Total Registered Patients", len(patients))

        st.dataframe(
            patients,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered patients available.")

# ---------------- VITAL MONITORING ----------------
# ---------------- VITAL MONITORING ----------------

elif page == "Vital Monitoring":

    st.title("❤️ Vital Monitoring")
    st.write("Record and monitor patient vital signs.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("Please register a patient first.")

    else:

        patient_options = {
            f"{row['patient_id']} - {row['name']}":
            row["patient_id"]
            for _, row in patients.iterrows()
        }

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        patient_id = patient_options[selected]

        st.divider()

        st.subheader("📋 Enter Vital Information")

        with st.form("vital_form"):

            col1, col2 = st.columns(2)

            with col1:

                pulse = st.number_input(
                    "❤️ Pulse Rate (BPM)",
                    min_value=0.0,
                    max_value=300.0,
                    value=72.0
                )

            with col2:

                temperature = st.number_input(
                    "🌡️ Temperature (°C)",
                    min_value=0.0,
                    max_value=50.0,
                    value=37.0
                )

            submit = st.form_submit_button(
                "💾 Save Vital Reading",
                use_container_width=True
            )

            if submit:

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

                st.success("Vital reading saved successfully!")

        st.divider()

        st.subheader("📊 Latest Patient Readings")

        latest = pd.read_sql_query("""
            SELECT pulse, temperature, recorded_at
            FROM readings
            WHERE patient_id = ?
            ORDER BY recorded_at DESC
            LIMIT 1
        """, conn, params=(patient_id,))

        if not latest.empty:

            col1, col2 = st.columns(2)

            col1.metric(
                "Pulse Rate",
                f"{latest.iloc[0]['pulse']} BPM"
            )

            col2.metric(
                "Temperature",
                f"{latest.iloc[0]['temperature']} °C"
            )

            st.caption(
                f"Recorded at: {latest.iloc[0]['recorded_at']}"
            )

        else:

            st.info("No readings available for this patient.")

# ---------------- PATIENT HISTORY ----------------
# ---------------- PATIENT HISTORY ----------------

elif page == "Patient History":

    st.title("📋 Patient History")
    st.write("View previously recorded patient vital information.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("No patient records available.")

    else:

        patient_options = {
            f"{row['patient_id']} - {row['name']}":
            row["patient_id"]
            for _, row in patients.iterrows()
        }

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        patient_id = patient_options[selected]

        patient_info = patients[
            patients["patient_id"] == patient_id
        ].iloc[0]

        st.divider()

        st.subheader("👤 Patient Information")

        col1, col2, col3 = st.columns(3)

        col1.metric("Patient ID", patient_id)
        col2.metric("Age", patient_info["age"])
        col3.metric("Gender", patient_info["gender"])

        st.divider()

        st.subheader("❤️ Vital Reading History")

        history = pd.read_sql_query("""
            SELECT pulse, temperature, recorded_at
            FROM readings
            WHERE patient_id = ?
            ORDER BY recorded_at DESC
        """, conn, params=(patient_id,))

        if not history.empty:

            col1, col2, col3 = st.columns(3)

            col1.metric("Total Records", len(history))

            col2.metric(
                "Latest Pulse",
                f"{history.iloc[0]['pulse']} BPM"
            )

            col3.metric(
                "Latest Temperature",
                f"{history.iloc[0]['temperature']} °C"
            )

            st.dataframe(
                history,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No vital readings found for this patient.")

# ---------------- HEALTH ANALYSIS ----------------

elif page == "Health Analysis":

    st.title("🩺 Health Analysis")

    readings = get_readings()

    if readings.empty:

        st.warning("No vital readings available.")

    else:

        st.subheader("Latest Vital Readings")

        latest = readings.iloc[0]

        col1, col2 = st.columns(2)

        col1.metric(
            "Pulse Rate",
            f"{latest['pulse']} BPM"
        )

        col2.metric(
            "Temperature",
            f"{latest['temperature']} °C"
        )

        st.divider()

        st.subheader("Reference Range Information")

        st.info(
            "For general adult reference information only: "
            "resting pulse is commonly around 60–100 BPM, "
            "and body temperature is often around 36.1–37.2 °C. "
            "Values vary with age, activity and individual factors."
        )

        if 60 <= latest["pulse"] <= 100:
            st.success("Latest pulse is within the general adult reference range.")
        else:
            st.warning("Latest pulse is outside the general adult reference range.")

        if 36.1 <= latest["temperature"] <= 37.2:
            st.success("Latest temperature is within the displayed reference range.")
        else:
            st.warning("Latest temperature is outside the displayed reference range.")

        st.caption(
            "This software provides reference information only. "
            "It does not diagnose medical conditions."
        )

# ---------------- GRAPHICAL REPRESENTATION ----------------

elif page == "Graphical Representation":

    st.title("📊 Graphical Representation")

    readings = get_readings()

    if readings.empty:

        st.warning("No readings available to display.")

    else:

        st.subheader("Pulse Rate Graph")

        fig1 = px.line(
            readings.sort_values("recorded_at"),
            x="recorded_at",
            y="pulse",
            color="name",
            markers=True,
            title="Patient Pulse Monitoring"
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        st.subheader("Temperature Graph")

        fig2 = px.line(
            readings.sort_values("recorded_at"),
            x="recorded_at",
            y="temperature",
            color="name",
            markers=True,
            title="Patient Temperature Monitoring"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

# ---------------- DOWNLOAD REPORTS ----------------

elif page == "Download Reports":

    st.title("📥 Patient Report Centre")

    patients = get_patients()
    readings = get_readings()

    if patients.empty:

        st.warning("No patient records available.")

    else:

        patient_options = {
            "All Patients": None
        }

        for _, row in patients.iterrows():

            patient_options[
                f"{row['patient_id']} - {row['name']}"
            ] = row["patient_id"]

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        patient_id = patient_options[selected]

        if patient_id is not None:

            report = readings[
                readings["patient_id"] == patient_id
            ]

        else:

            report = readings

        st.subheader("Patient Report")

        st.dataframe(
            report,
            use_container_width=True
        )

        csv_data = report.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download CSV Report",
            data=csv_data,
            file_name="patient_report.csv",
            mime="text/csv"
        )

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
            label="Download Excel Report",
            data=excel_buffer.getvalue(),
            file_name="patient_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

# ---------------- FOOTER ----------------

st.sidebar.divider()

st.sidebar.caption("VITALCARE AI V2")
st.sidebar.caption("Smart Patient Monitoring System")