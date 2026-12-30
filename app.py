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
# DATABASE CONNECTION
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
        st.error(f"Patient retrieval failed: {e}")
        return pd.DataFrame()


def get_readings():

    try:
        response = (
            supabase.table("readings")
            .select("*")
            .order("recorded_at", desc=True)
            .execute()
        )

        data = pd.DataFrame(response.data)

        if data.empty:
            return data

        patient_data = get_patients()

        if not patient_data.empty and "name" in patient_data.columns:

            data = data.merge(
                patient_data[["patient_id", "name"]],
                on="patient_id",
                how="left"
            )

        data["recorded_at"] = pd.to_datetime(
            data["recorded_at"],
            errors="coerce"
        )

        return data

    except Exception as e:
        st.error(f"Reading retrieval failed: {e}")
        return pd.DataFrame()


# =====================================================
# INTELLIGENT MONITORING ENGINE
# =====================================================

PULSE_MIN = 60
PULSE_MAX = 100

TEMP_MIN = 36.1
TEMP_MAX = 37.2


def assess_reading(row):

    alerts = []

    pulse = float(row["pulse"])
    temperature = float(row["temperature"])

    if pulse < PULSE_MIN:
        alerts.append("Pulse below illustrative reference range")

    elif pulse > PULSE_MAX:
        alerts.append("Pulse above illustrative reference range")

    if temperature < TEMP_MIN:
        alerts.append("Temperature below illustrative reference range")

    elif temperature > TEMP_MAX:
        alerts.append("Temperature above illustrative reference range")

    if alerts:
        return "REVIEW REQUIRED", alerts

    return "WITHIN REFERENCE", []


def analyze_patient_history(report):

    if report.empty:
        return report

    report = report.copy()

    statuses = []
    alert_details = []

    for _, row in report.iterrows():

        status, alerts = assess_reading(row)

        statuses.append(status)
        alert_details.append(
            ", ".join(alerts) if alerts else "None"
        )

    report["Monitoring Status"] = statuses
    report["Alert Details"] = alert_details

    return report


def repeated_alert_detection(report):

    if report.empty:
        return False, 0

    recent = report.head(3)

    unusual_count = (
        recent["Monitoring Status"] == "REVIEW REQUIRED"
    ).sum()

    return unusual_count >= 2, int(unusual_count)


def trend_direction(report, column):

    if len(report) < 2:
        return "Not enough readings"

    ordered = report.sort_values("recorded_at")

    first = float(ordered[column].iloc[0])
    latest = float(ordered[column].iloc[-1])

    difference = latest - first

    if difference > 0:
        return "Increasing"

    elif difference < 0:
        return "Decreasing"

    return "Stable"


# =====================================================
# LOAD DATA
# =====================================================

if connection_status:

    patients = get_patients()
    readings = get_readings()

else:

    patients = pd.DataFrame()
    readings = pd.DataFrame()


# =====================================================
# PATIENT SELECTOR
# =====================================================

def patient_selector():

    if patients.empty:
        st.warning("No patients registered.")
        return None

    options = [
        f"{row['name']} ({row['patient_id']})"
        for _, row in patients.iterrows()
    ]

    return st.selectbox(
        "Select Patient",
        options
    )


def get_patient_report(selected):

    if selected is None or readings.empty:
        return pd.DataFrame()

    patient_id = selected.split("(")[-1].replace(")", "")

    report = readings[
        readings["patient_id"] == patient_id
    ].copy()

    report = report.sort_values(
        "recorded_at",
        ascending=False
    )

    return analyze_patient_history(report)


# =====================================================
# HEADER
# =====================================================

st.title("🏥 VITALCARE AI V2")

st.caption(
    "Smart Patient Monitoring and Health Analysis System"
)

st.divider()


# =====================================================
# SIDEBAR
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

st.sidebar.caption("Intelligent Monitoring System")


# =====================================================
# 1. PROFESSIONAL DASHBOARD
# =====================================================

if page == "Dashboard":

    st.header("📊 Hospital Monitoring Dashboard")

    st.write(
        "Centralized overview of patient registrations, "
        "vital recordings and monitoring assessments."
    )

    st.divider()

    # AUTOMATIC READING ASSESSMENT

    if not readings.empty:

        dashboard_data = analyze_patient_history(readings)

        total_readings = len(dashboard_data)

        review_count = int(
            (
                dashboard_data["Monitoring Status"]
                == "REVIEW REQUIRED"
            ).sum()
        )

        normal_count = int(
            (
                dashboard_data["Monitoring Status"]
                == "WITHIN REFERENCE"
            ).sum()
        )

    else:

        dashboard_data = pd.DataFrame()

        total_readings = 0
        review_count = 0
        normal_count = 0

    # MAIN STATISTICS

    st.subheader("System Statistics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "👥 Registered Patients",
        len(patients)
    )

    col2.metric(
        "📊 Total Readings",
        total_readings
    )

    col3.metric(
        "⚠️ Review Required",
        review_count
    )

    col4.metric(
        "✅ Within Reference",
        normal_count
    )

    st.divider()

    # LATEST ACTIVITY

    st.subheader("🕒 Recent Monitoring Activity")

    if not dashboard_data.empty:

        recent = dashboard_data.head(10).copy()

        display_columns = [
            col for col in [
                "patient_id",
                "name",
                "pulse",
                "temperature",
                "recorded_at",
                "Monitoring Status"
            ]
            if col in recent.columns
        ]

        st.dataframe(
            recent[display_columns],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No monitoring activity recorded yet.")

    st.divider()

    # MONITORING STATUS OVERVIEW

    st.subheader("📈 Monitoring Status Overview")

    if total_readings > 0:

        status_data = pd.DataFrame({
            "Status": [
                "Within Reference",
                "Review Required"
            ],
            "Readings": [
                normal_count,
                review_count
            ]
        })

        fig = px.pie(
            status_data,
            names="Status",
            values="Readings",
            hole=0.55,
            title="Distribution of Monitoring Assessments"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("Status distribution will appear after readings are recorded.")

    st.divider()

    # PATIENT-WISE OVERVIEW

    st.subheader("👤 Patient-wise Monitoring Overview")

    if not patients.empty:

        patient_summary = []

        for _, patient in patients.iterrows():

            patient_id = patient["patient_id"]

            patient_readings = dashboard_data[
                dashboard_data["patient_id"] == patient_id
            ] if not dashboard_data.empty else pd.DataFrame()

            patient_summary.append({

                "Patient ID": patient_id,

                "Patient Name": patient["name"],

                "Total Readings": len(patient_readings),

                "Readings Requiring Review": (
                    int(
                        (
                            patient_readings["Monitoring Status"]
                            == "REVIEW REQUIRED"
                        ).sum()
                    )
                    if not patient_readings.empty
                    else 0
                )

            })

        summary_df = pd.DataFrame(patient_summary)

        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered patients available.")

    st.divider()

    # LATEST DATABASE UPDATE

    st.subheader("Database Activity")

    if not readings.empty:

        latest_time = readings["recorded_at"].max()

        st.info(
            f"Latest recorded monitoring activity: {latest_time}"
        )

    else:

        st.info("Waiting for the first vital reading.")

    st.caption(
        "Monitoring assessments use illustrative adult reference "
        "thresholds and are not medical diagnoses."
    )


# =====================================================
# 2. PATIENT REGISTRATION
# =====================================================

elif page == "Patient Registration":

    st.header("👤 Patient Registration")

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

                supabase.table("patients").insert({
                    "patient_id": patient_id.strip(),
                    "name": name.strip(),
                    "age": age,
                    "gender": gender,
                    "phone": phone,
                    "address": address
                }).execute()

                st.success("Patient registered successfully!")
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


# =====================================================
# 3. VITAL MONITORING
# =====================================================

elif page == "Vital Monitoring":

    st.header("❤️ Vital Monitoring")

    st.write("Record patient vital parameters.")

    st.divider()

    selected = patient_selector()

    if selected:

        patient_id = selected.split("(")[-1].replace(")", "")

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

                supabase.table("readings").insert({
                    "patient_id": patient_id,
                    "pulse": pulse,
                    "temperature": temperature,
                    "recorded_at": datetime.now().astimezone().isoformat()
                }).execute()

                st.success("Vital reading saved successfully!")
                st.rerun()

            except Exception as e:

                st.error(f"Unable to save reading: {e}")

    st.divider()

    st.subheader("Recent Readings")

    if not readings.empty:

        st.dataframe(
            readings.head(10),
            use_container_width=True
        )


# =====================================================
# 4. PATIENT HISTORY
# =====================================================

elif page == "Patient History":

    st.header("📋 Patient History")

    selected = patient_selector()

    if selected:

        report = get_patient_report(selected)

        if not report.empty:

            st.metric(
                "Total Readings",
                len(report)
            )

            st.dataframe(
                report,
                use_container_width=True
            )

        else:

            st.info("No history available.")


# =====================================================
# 5. HEALTH ANALYSIS
# =====================================================

elif page == "Health Analysis":

    st.header("🧠 Intelligent Health Analysis")

    st.write(
        "Automated review of recorded vital parameters and historical trends."
    )

    st.warning(
        "This demonstration uses illustrative adult reference thresholds. "
        "It does not diagnose medical conditions or replace professional "
        "clinical assessment."
    )

    st.divider()

    selected = patient_selector()

    if selected:

        report = get_patient_report(selected)

        if not report.empty:

            latest = report.iloc[0]

            st.subheader("Latest Vital Parameters")

            col1, col2 = st.columns(2)

            col1.metric(
                "Pulse Rate",
                f"{latest['pulse']:.1f} BPM"
            )

            col2.metric(
                "Temperature",
                f"{latest['temperature']:.1f} °C"
            )

            st.divider()

            st.subheader("Automated Reading Assessment")

            if latest["Monitoring Status"] == "REVIEW REQUIRED":

                st.warning(
                    latest["Alert Details"]
                )

            else:

                st.success(
                    "Latest reading is within the illustrative reference ranges."
                )

            st.divider()

            st.subheader("Repeated Alert Detection")

            repeated, count = repeated_alert_detection(report)

            if repeated:

                st.warning(
                    f"{count} of the latest 3 readings require review. "
                    "Repeated unusual readings have been detected."
                )

            else:

                st.info(
                    f"{count} of the latest 3 readings require review."
                )

            st.divider()

            st.subheader("Historical Trend Analysis")

            col1, col2 = st.columns(2)

            col1.metric(
                "Pulse Trend",
                trend_direction(report, "pulse")
            )

            col2.metric(
                "Temperature Trend",
                trend_direction(report, "temperature")
            )

            st.divider()

            st.subheader("Average Readings")

            col1, col2 = st.columns(2)

            col1.metric(
                "Average Pulse",
                f"{report['pulse'].mean():.1f} BPM"
            )

            col2.metric(
                "Average Temperature",
                f"{report['temperature'].mean():.1f} °C"
            )

            st.divider()

            st.subheader("Reading Assessment History")

            st.dataframe(
                report[
                    [
                        "recorded_at",
                        "pulse",
                        "temperature",
                        "Monitoring Status",
                        "Alert Details"
                    ]
                ],
                use_container_width=True
            )

        else:

            st.info("No readings available for analysis.")


# =====================================================
# 6. GRAPHICAL REPRESENTATION
# =====================================================

elif page == "Graphical Representation":

    st.header("📈 Graphical Representation")

    selected = patient_selector()

    if selected:

        report = get_patient_report(selected)

        if not report.empty:

            report = report.sort_values("recorded_at")

            fig1 = px.line(
                report,
                x="recorded_at",
                y="pulse",
                markers=True,
                title="Pulse Rate Trend"
            )

            st.plotly_chart(
                fig1,
                use_container_width=True
            )

            fig2 = px.line(
                report,
                x="recorded_at",
                y="temperature",
                markers=True,
                title="Temperature Trend"
            )

            st.plotly_chart(
                fig2,
                use_container_width=True
            )

            fig3 = px.bar(
                report,
                x="recorded_at",
                y="pulse",
                color="Monitoring Status",
                title="Pulse Reading Assessment"
            )

            st.plotly_chart(
                fig3,
                use_container_width=True
            )

        else:

            st.info("No readings available for graphs.")


# =====================================================
# 7. DOWNLOAD REPORTS
# =====================================================

elif page == "Download Reports":

    st.header("📥 Download Reports")

    selected = patient_selector()

    if selected:

        report = get_patient_report(selected)

        if not report.empty:

            st.subheader("Report Preview")

            st.dataframe(
                report,
                use_container_width=True
            )

            st.divider()

            csv_data = report.to_csv(
                index=False
            ).encode("utf-8")

            st.download_bu