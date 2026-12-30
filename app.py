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

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.main {
    background-color: #F5F8FC;
}
h1, h2, h3 {
    color: #126782;
}
[data-testid="stMetric"] {
    background-color: #EAF4F8;
    padding: 18px;
    border-radius: 12px;
}
.stButton button, .stDownloadButton button {
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------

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
    recorded_at TEXT
)
""")

conn.commit()


# ---------------- DATA FUNCTIONS ----------------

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
    options = {
        f"{row['patient_id']} - {row['name']}": row["patient_id"]
        for _, row in patients.iterrows()
    }

    selected = st.selectbox(
        "Select Patient",
        list(options.keys())
    )

    return options[selected]


# ---------------- SIDEBAR ----------------

st.sidebar.title("🏥 VITALCARE AI V2")
st.sidebar.caption("Smart Patient Monitoring System")

page = st.sidebar.radio(
    "Navigation",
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
st.sidebar.caption("VITALCARE AI V2 | 2026")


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

    today = datetime.now().strftime("%Y-%m-%d")

    registered_today = 0

    if not patients.empty:
        registered_today = patients[
            patients["registered_at"].str.startswith(today)
        ].shape[0]

    st.subheader("📊 Dashboard Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Patients", len(patients))
    col2.metric("Total Readings", len(readings))
    col3.metric("Registered Today", registered_today)

    st.divider()

    st.subheader("👤 Recent Patients")

    if not patients.empty:
        st.dataframe(
            patients.head(5),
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


# ==================================================
# PATIENT REGISTRATION
# ==================================================

elif page == "Patient Registration":

    st.title("👤 Patient Registration")
    st.write("Register and manage patient information.")

    st.divider()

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
                st.error("Enter Patient ID and Patient Name.")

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

    st.metric("Total Registered Patients", len(patients))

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
    st.write("Record patient vital information.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("Register a patient first.")

    else:

        patient_id = patient_selector(patients)

        st.subheader("Enter Vital Readings")

        with st.form("vital_form"):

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

            submit = st.form_submit_button(
                "💾 Save Reading",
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

        st.subheader("Latest Readings")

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

            st.caption(latest.iloc[0]["recorded_at"])

        else:
            st.info("No readings available.")


# ==================================================
# PATIENT HISTORY
# ==================================================

elif page == "Patient History":

    st.title("📋 Patient History")
    st.write("View patient information and previous readings.")

    st.divider()

    patients = get_patients()

    if patients.empty:

        st.warning("No patients registered.")

    else:

        patient_id = patient_selector(patients)

        info = patients[
            patients["patient_id"] == patient_id
        ].iloc[0]

        st.subheader("Patient Information")

        col1, col2, col3 = st.columns(3)

        col1.metric("Patient ID", info["patient_id"])
        col2.metric("Age", info["age"])
        col3.metric("Gender", info["gender"])

        st.divider()

        history = pd.read_sql_query("""
            SELECT pulse, temperature, recorded_at
            FROM readings
            WHERE patient_id = ?
            ORDER BY recorded_at DESC
        """, conn, params=(patient_id,))

        st.subheader("Vital Reading History")

        if not history.empty:

            col1, col2 = st.columns(2)

            col1.metric("Total Records", len(history))

            col2.metric(
                "Latest Pulse",
                f"{history.iloc[0]['pulse']} BPM"
            )

            st.dataframe(
                history,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No readings found.")


# ==================================================
# HEALTH ANALYSIS
# ==================================================

elif page == "Health Analysis":

    st.title("🩺 Health Analysis")
    st.write("Review recorded vital information.")

    readings = get_readings()

    if readings.empty:

        st.warning("No vital readings available.")

    else:

        latest = readings.iloc[0]

        col1, col2 = st.columns(2)

        col1.metric(
            "Latest Pulse",
            f"{latest['pulse']} BPM"
        )

        col2.metric(
            "Latest Temperature",
            f"{latest['temperature']} °C"
        )

        st.divider()

        st.subheader("Reference Information")

        st.info(
            "General adult resting pulse reference: "
            "60–100 BPM. Typical body temperature is often "
            "around 36.1–37.2 °C. Individual readings vary."
        )

        if 60 <= latest["pulse"] <= 100:
            st.success("Pulse is within the displayed reference range.")
        else:
            st.warning("Pulse is outside the displayed reference range.")

        if 36.1 <= latest["temperature"] <= 37.2:
            st.success("Temperature is within the displayed reference range.")
        else:
            st.warning("Temperature is outside the displayed reference range.")

        st.caption(
            "This is an educational monitoring tool, not a medical "
            "diagnostic system."
        )


# ==================================================
# GRAPHICAL REPRESENTATION
# ==================================================

elif page == "Graphical Representation":

    st.title("📊 Graphical Representation")

    readings = get_readings()

    if readings.empty:

        st.warning("No readings available for graphs.")

    else:

        readings = readings.sort_values("recorded_at")

        st.subheader("❤️ Pulse Rate Graph")

        fig1 = px.line(
            readings,
            x="recorded_at",
            y="pulse",
            color="name",
            markers=True,
            title="Patient Pulse Monitoring"
        )

        st.plotly_chart(fig1, use_container_width=True)

        st.divider()

        st.subheader("🌡️ Temperature Graph")

        fig2 = px.line(
            readings,
            x="recorded_at",
            y="temperature",
            color="name",
            markers=True,
            title="Patient Temperature Monitoring"
        )

        st.plotly_chart(fig2, use_container_width=True)


# ==================================================
# DOWNLOAD REPORTS
# ==================================================

elif page == "Download Reports":

    st.title("📥 Patient Report Centre")
    st.write("Generate and download patient monitoring reports.")

    patients = get_patients()
    readings = get_readings()

    if patients.empty:

        st.warning("No patient records available.")

    else:

        options = {"All Patients": None}

        for _, row in patients.iterrows():
            options[
                f"{row['patient_id']} - {row['name']}"
            ] = row["patient_id"]

        selected = st.selectbox(
            "Select Patient",
            list(options.keys())
        )

        patient_id = options[selected]

        if patient_id is None:
            report = readings.copy()
        else:
            report = readings[
                readings["patient_id"] == patient_id
            ].copy()

        st.divider()

        st.subheader("Patient Report")

        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )

        csv_data = report.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "📄 Download CSV Report",
            data=csv_data,
            file_name="VITALCARE_Patient_Report.csv",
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
            "📊 Download Excel Report",
            data=excel_buffer.getvalue(),
            file_name="VITALCARE_Patient_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "© 2026 VITALCARE AI V2 | Smart Patient Monitoring System"
)