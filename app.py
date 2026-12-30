import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO
from supabase import create_client


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)


# ---------------- SUPABASE CONNECTION ----------------
@st.cache_resource
def connect_supabase():
    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    url = url.split("/rest/v1")[0]

    key = st.secrets["SUPABASE_KEY"].strip()

    return create_client(url, key)


try:
    supabase = connect_supabase()
except Exception as e:
    st.error("Unable to connect to Supabase.")
    st.info("Check the Supabase URL and publishable key in Streamlit Secrets.")
    st.stop()


# ---------------- DATABASE FUNCTIONS ----------------

def get_patients():
    try:
        response = (
            supabase.table("patients")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return pd.DataFrame(response.data)

    except Exception as e:
        st.error(f"Unable to load patients: {e}")
        return pd.DataFrame()


def get_readings():
    try:
        response = (
            supabase.table("readings")
            .select("*")
            .order("recorded_at", desc=True)
            .execute()
        )

        readings = pd.DataFrame(response.data)

        if readings.empty:
            return readings

        patients = get_patients()

        if patients.empty:
            readings["name"] = "Unknown"
            return readings

        readings = readings.merge(
            patients[["patient_id", "name"]],
            on="patient_id",
            how="left"
        )

        return readings

    except Exception as e:
        st.error(f"Unable to load readings: {e}")
        return pd.DataFrame()


def patient_selector(patients):
    if patients.empty:
        st.warning("No patients registered yet.")
        return None

    options = {
        f"{row['name']} ({row['patient_id']})": row["patient_id"]
        for _, row in patients.iterrows()
    }

    selected = st.selectbox(
        "Select Patient",
        list(options.keys())
    )

    return options[selected]


# ---------------- SIDEBAR ----------------

st.sidebar.title("🏥 VITALCARE AI V2")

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


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("🏥 VITALCARE AI V2")
    st.subheader("Smart Patient Monitoring System")

    patients = get_patients()
    readings = get_readings()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Patients", len(patients))

    with col2:
        st.metric("Total Readings", len(readings))

    with col3:
        st.metric("Monitoring System", "Active")

    st.divider()

    st.subheader("Recent Patient Readings")

    if not readings.empty:
        st.dataframe(
            readings.head(10),
            use_container_width=True
        )
    else:
        st.info("No patient readings available.")


# ---------------- PATIENT REGISTRATION ----------------

elif page == "Patient Registration":

    st.title("👤 Patient Registration")
    st.write("Register and manage patient information.")

    st.divider()

    with st.form("patient_form"):

        col1, col2 = st.columns(2)

        with col1:
            patient_id = st.text_input("Patient ID")
            name = st.text_input("Patient Name")
            age = st.number_input(
                "Age",
                min_value=0,
                max_value=120,
                value=18
            )

        with col2:
            gender = st.selectbox(
                "Gender",
                ["Select", "Male", "Female", "Other"]
            )

        submitted = st.form_submit_button(
            "Register Patient",
            use_container_width=True
        )

        if submitted:

            if not patient_id.strip() or not name.strip():
                st.warning("Please enter Patient ID and Patient Name.")

            elif gender == "Select":
                st.warning("Please select gender.")

            else:
                try:
                    supabase.table("patients").insert({
                        "patient_id": patient_id.strip(),
                        "name": name.strip(),
                        "age": age,
                        "gender": gender
                    }).execute()

                    st.success("Patient registered successfully!")

                except Exception as e:
                    st.error(f"Registration failed: {e}")

    st.divider()

    st.subheader("Registered Patients")

    patients = get_patients()

    if not patients.empty:
        st.dataframe(
            patients,
            use_container_width=True
        )
    else:
        st.info("No patients registered yet.")


# ---------------- VITAL MONITORING ----------------

# ---------------- VITAL MONITORING ----------------

elif page == "Vital Monitoring":

    st.title("❤️ Vital Monitoring")
    st.subheader("Patient Vital Signs Management")

    st.write(
        "Record, store and review patient vital measurements."
    )

    st.divider()

    patients = get_patients()

    if patients.empty:
        st.warning("No registered patients available.")
        st.stop()

    patient_id = patient_selector(patients)

    patient = patients[
        patients["patient_id"] == patient_id
    ].iloc[0]

    st.info(
        f"Patient: {patient['name']} | "
        f"Patient ID: {patient_id}"
    )

    st.divider()

    st.subheader("Record Vital Measurements")

    with st.form("vital_monitoring_form"):

        col1, col2 = st.columns(2)

        with col1:
            pulse = st.number_input(
                "Pulse Rate (BPM)",
                min_value=1.0,
                max_value=300.0,
                value=72.0,
                step=1.0
            )

        with col2:
            temperature = st.number_input(
                "Body Temperature (°C)",
                min_value=25.0,
                max_value=45.0,
                value=37.0,
                step=0.1,
                format="%.1f"
            )

        submitted = st.form_submit_button(
            "💾 Save Vital Reading",
            use_container_width=True
        )

    if submitted:

        try:

            supabase.table("readings").insert({
                "patient_id": patient_id,
                "pulse": pulse,
                "temperature": temperature,
                "recorded_at": datetime.now().astimezone().isoformat()
            }).execute()

            st.success("Vital reading saved successfully!")

        except Exception as e:

            st.error("Unable to save vital reading.")
            st.error(str(e))

    st.divider()

    st.subheader("Latest Monitoring Record")

    readings = get_readings()

    if not readings.empty:

        patient_readings = readings[
            readings["patient_id"] == patient_id
        ].copy()

        if not patient_readings.empty:

            latest = patient_readings.iloc[0]

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Pulse Rate",
                    f"{latest['pulse']} BPM"
                )

            with col2:
                st.metric(
                    "Temperature",
                    f"{latest['temperature']} °C"
                )

            with col3:
                st.metric(
                    "Monitoring Records",
                    len(patient_readings)
                )

            st.caption(
                f"Last recorded: {latest['recorded_at']}"
            )

        else:

            st.info("No monitoring records for this patient.")

    else:

        st.info("No monitoring records available.")
# ---------------- PATIENT HISTORY ----------------

elif page == "Patient History":

    st.title("📋 Patient History")
    st.write("View previously recorded patient readings.")

    patients = get_patients()

    if not patients.empty:

        patient_id = patient_selector(patients)

        readings = get_readings()

        if not readings.empty:

            history = readings[
                readings["patient_id"] == patient_id
            ]

            st.divider()
            st.subheader("Patient Reading History")

            if not history.empty:
                st.dataframe(
                    history,
                    use_container_width=True
                )
            else:
                st.info("No history available for this patient.")

        else:
            st.info("No readings available.")

    else:
        st.info("No registered patients found.")


# ---------------- HEALTH ANALYSIS ----------------

elif page == "Health Analysis":

    st.title("🩺 Health Analysis")
    st.write("View general observations based on recorded vital signs.")

    patients = get_patients()
    readings = get_readings()

    if not patients.empty and not readings.empty:

        patient_id = patient_selector(patients)

        patient_readings = readings[
            readings["patient_id"] == patient_id
        ]

        if not patient_readings.empty:

            latest = patient_readings.iloc[0]

            pulse = latest["pulse"]
            temperature = latest["temperature"]

            st.divider()

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Latest Pulse Rate", f"{pulse} BPM")

            with col2:
                st.metric(
                    "Latest Temperature",
                    f"{temperature} °C"
                )

            st.divider()

            st.subheader("General Observations")

            if 60 <= pulse <= 100:
                st.success("Pulse is within the general adult reference range.")
            else:
                st.warning("Pulse is outside the general adult reference range.")

            if 36.1 <= temperature <= 37.2:
                st.success("Temperature is within the general reference range.")
            else:
                st.warning("Temperature is outside the general reference range.")

            st.caption(
                "These are general reference observations, not a medical diagnosis. "
                "Interpretation depends on individual circumstances."
            )

        else:
            st.info("No readings available for this patient.")

    else:
        st.info("Patient and reading data are required for analysis.")


# ---------------- GRAPHICAL REPRESENTATION ----------------

elif page == "Graphical Representation":

    st.title("📊 Graphical Representation")
    st.write("Visualize patient vital readings.")

    patients = get_patients()
    readings = get_readings()

    if not patients.empty and not readings.empty:

        patient_id = patient_selector(patients)

        patient_readings = readings[
            readings["patient_id"] == patient_id
        ].copy()

        if not patient_readings.empty:

            patient_readings["recorded_at"] = pd.to_datetime(
                patient_readings["recorded_at"]
            )

            patient_readings = patient_readings.sort_values(
                "recorded_at"
            )

            st.divider()

            pulse_chart = px.line(
                patient_readings,
                x="recorded_at",
                y="pulse",
                title="Pulse Rate Monitoring",
                markers=True
            )

            st.plotly_chart(
                pulse_chart,
                use_container_width=True
            )

            temperature_chart = px.line(
                patient_readings,
                x="recorded_at",
                y="temperature",
                title="Temperature Monitoring",
                markers=True
            )

            st.plotly_chart(
                temperature_chart,
                use_container_width=True
            )

        else:
            st.info("No readings available for graphical representation.")

    else:
        st.info("Patient and reading data are required.")


# ---------------- DOWNLOAD REPORTS ----------------

elif page == "Download Reports":

    st.title("📥 Download Reports")
    st.write("View and download patient monitoring reports.")

    patients = get_patients()
    readings = get_readings()

    if not readings.empty:

        options = ["All Patients"]

        if not patients.empty:
            options += [
                f"{row['name']} ({row['patient_id']})"
                for _, row in patients.iterrows()
            ]

        selected = st.selectbox(
            "Select Report",
            options
        )

        if selected != "All Patients":

            patient_id = selected.split("(")[-1].replace(")", "")

            report = readings[
                readings["patient_id"] == patient_id
            ]

        else:
            report = readings.copy()

        st.divider()

        st.subheader("Report Preview")

        st.dataframe(
            report,
            use_container_width=True
        )

        csv_data = report.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download CSV Report",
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
            "Download Excel Report",
            data=excel_buffer.getvalue(),
            file_name="vitalcare_patient_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    else:
        st.info("No readings available to download.")


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "© 2026 VITALCARE AI V2 | Smart Patient Monitoring System"
)