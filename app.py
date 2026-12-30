import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime
from io import BytesIO

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)

# ==================================================
# DATABASE CONNECTION
# ==================================================

conn = sqlite3.connect(
    "vitalcare.db",
    check_same_thread=False
)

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
    recorded_at TEXT
)
""")

conn.commit()

# ==================================================
# DATABASE FUNCTIONS
# ==================================================

def get_patients():

    return pd.read_sql_query(
        "SELECT * FROM patients ORDER BY registered_at DESC",
        conn
    )


def get_readings():

    return pd.read_sql_query("""
        SELECT r.*, p.name
        FROM readings r
        LEFT JOIN patients p
        ON r.patient_id = p.patient_id
        ORDER BY r.recorded_at DESC
    """, conn)


def patient_selector(patients):

    if patients.empty:
        return None

    options = {
        f"{row['name']} ({row['patient_id']})": row['patient_id']
        for _, row in patients.iterrows()
    }

    selected = st.selectbox(
        "Select Patient",
        list(options.keys())
    )

    return options[selected]


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("🏥 VITALCARE AI V2")

st.sidebar.write("Smart Patient Monitoring System")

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

st.sidebar.divider()

st.sidebar.caption("VITALCARE AI V2 | Patient Monitoring")


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.title("🏥 VITALCARE AI V2")

    st.subheader("Smart Patient Monitoring System")

    st.write(
        "A digital platform for patient registration, "
        "vital-sign recording and health-data visualization."
    )

    st.divider()

    patients = get_patients()
    readings = get_readings()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Patients",
            len(patients)
        )

    with col2:
        st.metric(
            "Total Readings",
            len(readings)
        )

    with col3:
        st.metric(
            "Monitoring Status",
            "Active"
        )

    st.divider()

    st.subheader("📋 Recent Patient Records")

    if not readings.empty:

        st.dataframe(
            readings.head(10),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No monitoring records available yet.")

    st.divider()

    st.info(
        "Use the sidebar to access patient registration, "
        "vital monitoring and other modules."
    )


# ==================================================
# PATIENT REGISTRATION
# ==================================================

elif page == "Patient Registration":

    st.title("👤 Patient Registration")

    st.write("Register and manage patient information.")

    st.divider()

    with st.form("patient_registration_form"):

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

                    st.error("This Patient ID already exists.")

    st.divider()

    st.subheader("📋 Registered Patients")

    patients = get_patients()

    st.metric(
        "Total Registered Patients",
        len(patients)
    )

    if not patients.empty:

        st.dataframe(
            patients,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No patient records available.")


# ==================================================
# VITAL MONITORING
# ==================================================

elif page == "Vital Monitoring":

    st.title("❤️ Vital Monitoring")

    st.write("Record patient vital-sign information.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("Please register a patient first.")

    else:

        selected_patient = patient_selector(patients)

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            pulse = st.number_input(
                "Pulse Rate (BPM)",
                min_value=0.0,
                max_value=300.0,
                value=72.0
            )

        with col2:

            temperature = st.number_input(
                "Temperature (°C)",
                min_value=0.0,
                max_value=50.0,
                value=37.0
            )

        if st.button(
            "💾 Save Vital Reading",
            use_container_width=True
        ):

            cursor.execute("""
                INSERT INTO readings
                (patient_id, pulse, temperature, recorded_at)
                VALUES (?, ?, ?, ?)
            """, (
                selected_patient,
                pulse,
                temperature,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            conn.commit()

            st.success("Vital reading saved successfully!")

        st.divider()

        st.subheader("Latest Patient Reading")

        latest = pd.read_sql_query("""
            SELECT *
            FROM readings
            WHERE patient_id = ?
            ORDER BY recorded_at DESC
            LIMIT 1
        """, conn, params=(selected_patient,))

        if not latest.empty:

            st.dataframe(
                latest,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No readings available for this patient.")


# ==================================================
# PATIENT HISTORY
# ==================================================

elif page == "Patient History":

    st.title("📋 Patient History")

    st.write("View previously recorded patient information.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("No registered patients available.")

    else:

        selected_patient = patient_selector(patients)

        history = pd.read_sql_query("""
            SELECT
                r.id,
                r.patient_id,
                p.name,
                r.pulse,
                r.temperature,
                r.recorded_at
            FROM readings r
            LEFT JOIN patients p
            ON r.patient_id = p.patient_id
            WHERE r.patient_id = ?
            ORDER BY r.recorded_at DESC
        """, conn, params=(selected_patient,))

        st.divider()

        st.subheader("Monitoring History")

        if not history.empty:

            st.dataframe(
                history,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No history available for this patient.")


# ==================================================
# HEALTH ANALYSIS
# ==================================================

elif page == "Health Analysis":

    st.title("🩺 Health Analysis")

    st.write(
        "View basic reference-based observations "
        "from recorded vital signs."
    )

    st.divider()

    readings = get_readings()

    if readings.empty:

        st.warning("No vital readings available for analysis.")

    else:

        patients = get_patients()

        selected_patient = patient_selector(patients)

        data = readings[
            readings["patient_id"] == selected_patient
        ]

        if not data.empty:

            latest = data.iloc[0]

            pulse = latest["pulse"]
            temperature = latest["temperature"]

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Pulse Rate",
                    f"{pulse} BPM"
                )

            with col2:

                st.metric(
                    "Temperature",
                    f"{temperature} °C"
                )

            st.divider()

            st.subheader("Reference-Based Observations")

            if 60 <= pulse <= 100:

                st.success("Pulse is within the common adult resting reference range.")

            else:

                st.warning("Pulse is outside the common adult resting reference range.")

            if 36.1 <= temperature <= 37.2:

                st.success("Temperature is within a common reference range.")

            else:

                st.warning("Temperature is outside the displayed reference range.")

            st.caption(
                "Educational observations only. These readings do not "
                "provide a medical diagnosis. Interpretation depends on "
                "individual circumstances and professional assessment."
            )


# ==================================================
# GRAPHICAL REPRESENTATION
# ==================================================

elif page == "Graphical Representation":

    st.title("📊 Graphical Representation")

    st.write("Visualize patient vital-sign readings.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("No registered patients available.")

    else:

        selected_patient = patient_selector(patients)

        data = pd.read_sql_query("""
            SELECT pulse, temperature, recorded_at
            FROM readings
            WHERE patient_id = ?
            ORDER BY recorded_at ASC
        """, conn, params=(selected_patient,))

        if not data.empty:

            data["recorded_at"] = pd.to_datetime(
                data["recorded_at"]
            )

            st.subheader("Pulse Rate Graph")

            pulse_chart = px.line(
                data,
                x="recorded_at",
                y="pulse",
                markers=True,
                title="Pulse Rate Monitoring"
            )

            st.plotly_chart(
                pulse_chart,
                use_container_width=True
            )

            st.divider()

            st.subheader("Temperature Graph")

            temperature_chart = px.line(
                data,
                x="recorded_at",
                y="temperature",
                markers=True,
                title="Temperature Monitoring"
            )

            st.plotly_chart(
                temperature_chart,
                use_container_width=True
            )

        else:

            st.info("No readings available to display graphs.")


# ==================================================
# DOWNLOAD REPORTS
# ==================================================

elif page == "Download Reports":

    st.title("📥 Download Reports")

    st.write("Generate and download patient monitoring reports.")

    st.divider()

    patients = get_patients()

    readings = get_readings()

    if patients.empty:

        st.warning("No patient records available.")

    else:

        selected_option = st.selectbox(
            "Select Patient",
            ["All Patients"] +
            [
                f"{row['name']} ({row['patient_id']})"
                for _, row in patients.iterrows()
            ]
        )

        if selected_option == "All Patients":

            report = readings.copy()

        else:

            selected_id = selected_option.split("(")[-1].replace(")", "")

            report = readings[
                readings["patient_id"] == selected_id
            ].copy()

        st.divider()

        st.subheader("Patient Report Preview")

        if not report.empty:

            st.dataframe(
                report,
                use_container_width=True,
                hide_index=True
            )

            csv_data = report.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="📄 Download CSV Report",
                data=csv_data,
                file_name="vitalcare_patient_report.csv",
                mime="text/csv",
                use_container_width=True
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
                label="📊 Download Excel Report",
                data=excel_buffer.getvalue(),
                file_name="vitalcare_patient_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

        else:

            st.info("No monitoring records available for this report.")


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "© 2026 VITALCARE AI V2 | Smart Patient Monitoring System"
)r 