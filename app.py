import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime, timezone
from io import BytesIO

from supabase import create_client

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

@st.cache_resource
def connect_supabase():

    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    key = st.secrets["SUPABASE_KEY"]

    if "/rest/v1" in url:
        url = url.split("/rest/v1")[0]

    return create_client(url, key)


try:
    supabase = connect_supabase()
    database_connected = True

except Exception as error:
    supabase = None
    database_connected = False
    st.error(f"Database connection failed: {error}")


# =========================================================
# DATABASE FUNCTIONS
# =========================================================

def get_patients():

    if not database_connected:
        return pd.DataFrame()

    try:
        response = (
            supabase.table("patients")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return pd.DataFrame(response.data)

    except Exception as error:
        st.error(f"Unable to load patients: {error}")
        return pd.DataFrame()


def get_readings():

    if not database_connected:
        return pd.DataFrame()

    try:
        response = (
            supabase.table("readings")
            .select("*")
            .order("recorded_at", desc=True)
            .execute()
        )

        report = pd.DataFrame(response.data)

        if report.empty:
            return report

        report["recorded_at"] = pd.to_datetime(
            report["recorded_at"],
            errors="coerce",
            utc=True
        )

        return report

    except Exception as error:
        st.error(f"Unable to load readings: {error}")
        return pd.DataFrame()


def register_patient(data):

    return (
        supabase.table("patients")
        .insert(data)
        .execute()
    )


def update_patient(patient_id, data):

    return (
        supabase.table("patients")
        .update(data)
        .eq("patient_id", patient_id)
        .execute()
    )


def save_reading(data):

    return (
        supabase.table("readings")
        .insert(data)
        .execute()
    )


# =========================================================
# MONITORING ANALYSIS
# =========================================================

PULSE_MIN = 60
PULSE_MAX = 100

TEMP_MIN = 36.1
TEMP_MAX = 37.2


def assess_reading(row):

    alerts = []

    pulse = row.get("pulse")
    temperature = row.get("temperature")

    if pd.notna(pulse):

        if pulse < PULSE_MIN:
            alerts.append("Pulse below reference range")

        elif pulse > PULSE_MAX:
            alerts.append("Pulse above reference range")

    if pd.notna(temperature):

        if temperature < TEMP_MIN:
            alerts.append("Temperature below reference range")

        elif temperature > TEMP_MAX:
            alerts.append("Temperature above reference range")

    if alerts:
        return "REVIEW REQUIRED", ", ".join(alerts)

    return "WITHIN REFERENCE", "No threshold flag detected"


def analyze_patient_history(report):

    if report.empty:
        return report

    report = report.copy()

    results = report.apply(
        assess_reading,
        axis=1
    )

    report["Monitoring Status"] = [
        item[0] for item in results
    ]

    report["Alert Details"] = [
        item[1] for item in results
    ]

    return report


def repeated_alert_detection(report):

    if report.empty:
        return False

    latest = report.sort_values(
        "recorded_at",
        ascending=False
    ).head(3)

    flagged = (
        latest["Monitoring Status"] == "REVIEW REQUIRED"
    ).sum()

    return flagged >= 2


def trend_direction(report, column):

    if report.empty or len(report) < 2:
        return "Insufficient data"

    ordered = report.sort_values("recorded_at")

    first = ordered[column].iloc[0]
    latest = ordered[column].iloc[-1]

    if latest > first:
        return "Increasing"

    elif latest < first:
        return "Decreasing"

    return "Stable"


# =========================================================
# PDF REPORT GENERATOR
# =========================================================

def generate_patient_pdf(patient, report):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#123B5D"),
        alignment=1,
        spaceAfter=8
    )

    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#123B5D"),
        spaceBefore=12,
        spaceAfter=7
    )

    normal_style = styles["BodyText"]

    elements = []

    # Report heading

    elements.append(
        Paragraph(
            "VITALCARE AI V2",
            title_style
        )
    )

    elements.append(
        Paragraph(
            "Patient Monitoring Report",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f"Report generated: "
            f"{datetime.now().strftime('%d-%m-%Y %H:%M')}",
            normal_style
        )
    )

    elements.append(Spacer(1, 15))

    # Patient information

    elements.append(
        Paragraph(
            "Patient Information",
            section_style
        )
    )

    patient_data = [
        ["Field", "Information"],
        ["Patient ID", str(patient.get("patient_id", ""))],
        ["Patient Name", str(patient.get("name", ""))],
        ["Age", str(patient.get("age", ""))],
        ["Gender", str(patient.get("gender", ""))],
        ["Phone", str(patient.get("phone", ""))],
        ["Address", str(patient.get("address", ""))]
    ]

    patient_table = Table(
        patient_data,
        colWidths=[45 * mm, 115 * mm]
    )

    patient_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#123B5D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP")
        ])
    )

    elements.append(patient_table)

    # Monitoring summary

    elements.append(
        Paragraph(
            "Monitoring Summary",
            section_style
        )
    )

    if not report.empty:

        latest = report.sort_values(
            "recorded_at",
            ascending=False
        ).iloc[0]

        summary_data = [
            ["Measurement", "Latest Recorded Value"],
            ["Pulse", f"{latest['pulse']} BPM"],
            ["Temperature", f"{latest['temperature']} °C"],
            ["Total Readings", str(len(report))]
        ]

        summary_table = Table(
            summary_data,
            colWidths=[75 * mm, 85 * mm]
        )

        summary_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#123B5D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 7)
            ])
        )

        elements.append(summary_table)

    else:

        elements.append(
            Paragraph(
                "No monitoring readings available.",
                normal_style
            )
        )

    # Reading history

    elements.append(
        Paragraph(
            "Detailed Monitoring History",
            section_style
        )
    )

    if not report.empty:

        ordered = report.sort_values(
            "recorded_at",
            ascending=False
        )

        table_data = [
            [
                "Date and Time",
                "Pulse",
                "Temperature",
                "Status"
            ]
        ]

        for _, row in ordered.iterrows():

            recorded = row.get("recorded_at")

            if pd.notna(recorded):

                recorded_text = recorded.strftime(
                    "%d-%m-%Y %H:%M"
                )

            else:

                recorded_text = "Unavailable"

            table_data.append([
                recorded_text,
                str(row.get("pulse", "")),
                str(row.get("temperature", "")),
                str(row.get("Monitoring Status", ""))
            ])

        history_table = Table(
            table_data,
            colWidths=[
                45 * mm,
                25 * mm,
                35 * mm,
                55 * mm
            ],
            repeatRows=1
        )

        history_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#123B5D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
            ])
        )

        elements.append(history_table)

    # Disclaimer

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            "<b>Important Notice:</b> This report is generated "
            "by an educational patient monitoring prototype. "
            "Reference thresholds are illustrative and do not "
            "provide a medical diagnosis or replace professional "
            "clinical assessment.",
            normal_style
        )
    )

    document.build(elements)

    buffer.seek(0)

    return buffer.getvalue()


# =========================================================
# LOAD DATABASE DATA
# =========================================================

patients = get_patients()
readings = get_readings()

if not patients.empty and not readings.empty:

    readings = readings.merge(
        patients[["patient_id", "name"]],
        on="patient_id",
        how="left"
    )

elif not readings.empty:

    readings["name"] = "Unknown"


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def get_patient_report(patient_id):

    if readings.empty:
        return pd.DataFrame()

    report = readings[
        readings["patient_id"] == patient_id
    ].copy()

    return analyze_patient_history(report)


def patient_label(row):

    return f"{row['name']} ({row['patient_id']})"


def refresh_data():

    st.cache_data.clear()
    st.rerun()


def get_patient_options(data):

    return {
        patient_label(row): row["patient_id"]
        for _, row in data.iterrows()
    }


# =========================================================
# HEADER
# =========================================================

st.title("🏥 VITALCARE AI V2")

st.caption(
    "Smart Patient Monitoring and Health Analysis System"
)

st.divider()


# =========================================================
# SIDEBAR
# =========================================================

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

st.sidebar.divider()

if database_connected:
    st.sidebar.success("Database Connected")
else:
    st.sidebar.error("Database Disconnected")


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.header("📊 Dashboard Overview")

    total_patients = len(patients)
    total_readings = len(readings)

    if not readings.empty:

        analyzed = analyze_patient_history(readings)

        review_count = (
            analyzed["Monitoring Status"] ==
            "REVIEW REQUIRED"
        ).sum()

        normal_count = (
            analyzed["Monitoring Status"] ==
            "WITHIN REFERENCE"
        ).sum()

    else:

        review_count = 0
        normal_count = 0

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Registered Patients", total_patients)
    col2.metric("Total Readings", total_readings)
    col3.metric("Review Required", review_count)
    col4.metric("Within Reference", normal_count)

    st.divider()

    st.subheader("Recent Monitoring Activity")

    if not readings.empty:

        recent = readings.head(10)

        st.dataframe(
            recent[
                [
                    "patient_id",
                    "name",
                    "pulse",
                    "temperature",
                    "recorded_at"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        status_counts = (
            analyzed["Monitoring Status"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = ["Status", "Count"]

        fig = px.pie(
            status_counts,
            names="Status",
            values="Count",
            title="Monitoring Status Distribution",
            hole=0.45
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No monitoring readings available yet.")


# =========================================================
# PATIENT REGISTRATION
# =========================================================

elif page == "Patient Registration":

    st.header("👤 Patient Registration")

    st.write(
        "Register and manage patient information."
    )

    st.divider()

    with st.form("patient_registration_form"):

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
                ["Male", "Female", "Other", "Not specified"]
            )

            phone = st.text_input("Phone Number")
            address = st.text_area("Address")

        submitted = st.form_submit_button(
            "Register Patient",
            use_container_width=True
        )

    if submitted:

        if not patient_id.strip() or not name.strip():

            st.warning(
                "Please enter both Patient ID and Patient Name."
            )

        else:

            try:

                data = {
                    "patient_id": patient_id.strip(),
                    "name": name.strip(),
                    "age": int(age),
                    "gender": gender,
                    "phone": phone.strip(),
                    "address": address.strip()
                }

                register_patient(data)

                st.success("Patient registered successfully!")

                refresh_data()

            except Exception as error:

                st.error(f"Registration failed: {error}")

    st.divider()

    st.subheader("Registered Patients")

    if not patients.empty:

        st.dataframe(
            patients,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No patients registered yet.")


# =========================================================
# VITAL MONITORING
# =========================================================

elif page == "Vital Monitoring":

    st.header("❤️ Vital Monitoring")

    if patients.empty:

        st.warning(
            "Register a patient before recording readings."
        )

    else:

        patient_options = get_patient_options(patients)

        selected_label = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        selected_id = patient_options[selected_label]

        with st.form("vital_form"):

            col1, col2 = st.columns(2)

            with col1:

                pulse = st.number_input(
                    "Pulse (BPM)",
                    min_value=0.0,
                    max_value=300.0,
                    value=75.0
                )

            with col2:

                temperature = st.number_input(
                    "Temperature (°C)",
                    min_value=0.0,
                    max_value=50.0,
                    value=36.8
                )

            submitted = st.form_submit_button(
                "Save Reading",
                use_container_width=True
            )

        if submitted:

            try:

                data = {
                    "patient_id": selected_id,
                    "pulse": pulse,
                    "temperature": temperature,
                    "recorded_at": datetime.now(
                        timezone.utc
                    ).isoformat()
                }

                save_reading(data)

                st.success("Vital reading saved successfully!")

                refresh_data()

            except Exception as error:

                st.error(f"Unable to save reading: {error}")


# =========================================================
# PATIENT HISTORY
# =========================================================

elif page == "Patient History":

    st.header("📋 Patient History")

    if patients.empty:

        st.info("No registered patients available.")

    else:

        patient_options = get_patient_options(patients)

        selected_label = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        selected_id = patient_options[selected_label]

        report = get_patient_report(selected_id)

        if report.empty:

            st.info("No monitoring history found.")

        else:

            st.dataframe(
                report,
                use_container_width=True,
                hide_index=True
            )


# =========================================================
# HEALTH ANALYSIS
# =========================================================

elif page == "Health Analysis":

    st.header("🧠 Health Analysis")

    if patients.empty:

        st.info("No registered patients available.")

    else:

        patient_options = get_patient_options(patients)

        selected_label = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        selected_id = patient_options[selected_label]

        report = get_patient_report(selected_id)

        if report.empty:

            st.info("No readings available for analy