import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime
from io import BytesIO
from supabase import create_client


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)


# =====================================================
# APPLICATION HEADER
# =====================================================

st.title("🏥 VITALCARE AI V2")
st.caption("Smart Patient Monitoring and Health Analysis System")


# =====================================================
# SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def connect_supabase():

    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    key = st.secrets["SUPABASE_KEY"]

    url = url.split("/rest/v1")[0]

    return create_client(url, key)


try:
    supabase = connect_supabase()
    connection_status = True

except Exception as e:
    connection_status = False
    st.error(f"Database connection failed: {e}")


# =====================================================
# DATABASE FUNCTIONS
# =====================================================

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
        st.error(f"Unable to retrieve patients: {e}")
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

        if not patients.empty and "name" in patients.columns:

            readings = readings.merge(
                patients[["patient_id", "name"]],
                on="patient_id",
                how="left"
            )

        return readings

    except Exception as e:
        st.error(f"Unable to retrieve readings: {e}")
        return pd.DataFrame()


# =====================================================
# LOAD DATABASE INFORMATION
# =====================================================

if connection_status:

    patients = get_patients()
    readings = get_readings()

else:

    patients = pd.DataFrame()
    readings = pd.DataFrame()


# =====================================================
# PATIENT SELECTION
# =====================================================

def patient_selector():

    if patients.empty:
        st.warning("No patients registered yet.")
        return None

    options = [
        f"{row['name']} ({row['patient_id']})"
        for _, row in patients.iterrows()
    ]

    selected = st.selectbox(
        "Select Patient",
        options
    )

    return selected


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

st.sidebar.title("🏥 VITALCARE AI")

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

st.sidebar.caption("Smart Patient Monitoring System")


# =====================================================
# 1. DASHBOARD
# =====================================================

if page == "Dashboard":

    st.header("📊 Dashboard")

    st.write(
        "Overview of registered patients and recorded vital readings."
    )

    col1, col2, col3 = st.columns(3)

    total_patients = len(patients)
    total_readings = len(readings)

    col1.metric(
        "Registered Patients",
        total_patients
    )

    col2.metric(
        "Total Readings",
        total_readings
    )

    if not readings.empty:

        latest = readings.iloc[0]["recorded_at"]

    else:

        latest = "No readings"

    col3.metric(
        "Latest Recording",
        str(latest)
    )

    st.divider()

    st.subheader("Recent Patient Readings")

    if not readings.empty:

        st.dataframe(
            readings.head(10),
            use_container_width=True
        )

    else:

        st.info("No patient readings available.")

    st.divider()

    st.subheader("Registered Patients")

    if not patients.empty:

        st.dataframe(
            patients,
            use_container_width=True
        )

    else:

        st.info("No patients registered.")


# =====================================================
# 2. PATIENT REGISTRATION
# =====================================================

elif page == "Patient Registration":

    st.header("👤 Patient Registration")

    st.write(
        "Register and manage patient information."
    )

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
                ["Male", "Female", "Other"]
            )

            phone = st.text_input("Phone Number")

            address = st.text_area("Address")

        submit = st.form_submit_button(
            "Register Patient",
            use_container_width=True
        )

    if submit:

        if not patient_id.strip() or not name.strip():

            st.error("Patient ID and Name are required.")

        else:

            try:

                patient_data = {
                    "patient_id": patient_id.strip(),
                    "name": name.strip(),
                    "age": age,
                    "gender": gender,
                    "phone": phone,
                    "address": address
                }

                supabase.table("patients").insert(
                    patient_data
                ).execute()

                st.success("Patient registered successfully!")

                st.cache_data.clear()
                st.rerun()

            except Exception as e:

                st.error(f"Registration failed: {e}")

    st.divider()

    st.subheader("Patient Records")

    if not patients.empty:

        st.dataframe(
            patients,
            use_container_width=True
        )

    else:

        st.info("No patient records available.")


# =====================================================
# 3. VITAL MONITORING
# =====================================================

elif page == "Vital Monitoring":

    st.header("❤️ Vital Monitoring")

    st.write(
        "Record and monitor patient vital parameters."
    )

    st.divider()

    selected = patient_selector()

    if selected:

        patient_id = selected.split("(")[-1].replace(")", "")

        st.subheader("Enter Vital Parameters")

        with st.form("vital_form"):

            col1, col2 = st.columns(2)

            with col1:

                pulse = st.number_input(
                    "Pulse Rate (BPM)",
                    min_value=1.0,
                    max_value=300.0,
                    value=72.0
                )

            with col2:

                temperature = st.number_input(
                    "Temperature (°C)",
                    min_value=25.0,
                    max_value=45.0,
                    value=36.5
                )

            submit = st.form_submit_button(
                "Save Vital Reading",
                use_container_width=True
            )

        if submit:

            try:

                reading_data = {
                    "patient_id": patient_id,
                    "pulse": pulse,
                    "temperature": temperature,
                    "recorded_at": datetime.now().astimezone().isoformat()
                }

                supabase.table("readings").insert(
                    reading_data
                ).execute()

                st.success("Vital reading saved successfully!")

                st.rerun()

            except Exception as e:

                st.error(f"Unable to save reading: {e}")

    st.divider()

    st.subheader("Latest Vital Readings")

    if not readings.empty:

        st.dataframe(
            readings.head(10),
            use_container_width=True
        )

    else:

        st.info("No vital readings recorded yet.")


# =====================================================
# 4. PATIENT HISTORY
# =====================================================

elif page == "Patient History":

    st.header("📋 Patient History")

    st.write(
        "View previously recorded patient vital information."
    )

    st.divider()

    selected = patient_selector()

    if selected:

        patient_id = selected.split("(")[-1].replace(")", "")

        report = readings[
            readings["patient_id"] == patient_id
        ].copy() if not readings.empty else pd.DataFrame()

        st.subheader("Patient Reading History")

        if not report.empty:

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Readings",
                len(report)
            )

            col2.metric(
                "Latest Recording",
                str(report.iloc[0]["recorded_at"])
            )

            st.dataframe(
                report,
                use_container_width=True
            )

        else:

            st.info("No history available for this patient.")


# =====================================================
# 5. HEALTH ANALYSIS
# =====================================================

elif page == "Health Analysis":

    st.header("🧠 Health Analysis")

    st.write(
        "Review recorded vital parameters using illustrative "
        "reference thresholds."
    )

    st.warning(
        "This is a demonstration tool, not a medical diagnostic "
        "system. Reference thresholds are illustrative and are "
        "not suitable for making clinical decisions."
    )

    st.divider()

    selected = patient_selector()

    if selected:

        patient_id = selected.split("(")[-1].replace(")", "")

        report = readings[
            readings["patient_id"] == patient_id
        ].copy() if not readings.empty else pd.DataFrame()

        if not report.empty:

            latest = report.iloc[0]

            pulse = float(latest["pulse"])

            temperature = float(latest["temperature"])

            col1, col2 = st.columns(2)

            col1.metric(
                "Latest Pulse",
                f"{pulse:.1f} BPM"
            )

            col2.metric(
                "Latest Temperature",
                f"{temperature:.1f} °C"
            )

            st.divider()

            st.subheader("Reading Review")

            if pulse < 60 or pulse > 100:

                st.warning(
                    "Pulse is outside the illustrative adult "
                    "reference range. Review the reading."
                )

            else:

                st.success(
                    "Pulse is within the illustrative adult "
                    "reference range."
                )

            if temperature < 36.1 or temperature > 37.2:

                st.warning(
                    "Temperature is outside the illustrative "
                    "reference range. Review the reading."
                )

            else:

                st.success(
                    "Temperature is within the illustrative "
                    "reference range."
                )

            st.divider()

            st.subheader("Historical Averages")

            col1, col2 = st.columns(2)

            col1.metric(
                "Average Pulse",
                f"{report['pulse'].mean():.1f} BPM"
            )

            col2.metric(
                "Average Temperature",
                f"{report['temperature'].mean():.1f} °C"
            )

        else:

            st.info("No readings available for analysis.")


# =====================================================
# 6. GRAPHICAL REPRESENTATION
# =====================================================

elif page == "Graphical Representation":

    st.header("📈 Graphical Representation")

    st.write(
        "Visualize patient vital readings and historical trends."
    )

    st.divider()

    selected = patient_selector()

    if selected:

        patient_id = selected.split("(")[-1].replace(")", "")

        report = readings[
            readings["patient_id"] == patient_id
        ].copy() if not readings.empty else pd.DataFrame()

        if not report.empty:

            report["recorded_at"] = pd.to_datetime(
                report["recorded_at"],
                errors="coerce"
            )

            report = report.dropna(
                subset=["recorded_at"]
            )

            report = report.sort_values