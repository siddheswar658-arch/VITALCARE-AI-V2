import streamlit as st
import pandas as pd
import plotly.express as px
import random

from datetime import datetime, timezone
from io import BytesIO
from supabase import create_client

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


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


# =====================================================
# DATABASE FUNCTIONS
# =====================================================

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
        st.error(f"Patient loading error: {error}")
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
        data = pd.DataFrame(response.data)

        if not data.empty:
            data["recorded_at"] = pd.to_datetime(
                data["recorded_at"],
                errors="coerce",
                utc=True
            )

        return data
    except Exception as error:
        st.error(f"Reading loading error: {error}")
        return pd.DataFrame()


def register_patient(data):
    return supabase.table("patients").insert(data).execute()


def update_patient(patient_id, data):
    return (
        supabase.table("patients")
        .update(data)
        .eq("patient_id", patient_id)
        .execute()
    )


def save_reading(data):
    return supabase.table("readings").insert(data).execute()


# =====================================================
# MONITORING ANALYSIS
# =====================================================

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
            alerts.append("Pulse below illustrative reference range")
        elif pulse > PULSE_MAX:
            alerts.append("Pulse above illustrative reference range")

    if pd.notna(temperature):
        if temperature < TEMP_MIN:
            alerts.append("Temperature below illustrative reference range")
        elif temperature > TEMP_MAX:
            alerts.append("Temperature above illustrative reference range")

    if alerts:
        return "REVIEW REQUIRED", ", ".join(alerts)

    return "WITHIN REFERENCE", "No threshold flag detected"


def analyze_patient_history(report):
    if report.empty:
        return report.copy()

    report = report.copy()
    results = report.apply(assess_reading, axis=1)
    report["Monitoring Status"] = [item[0] for item in results]
    report["Alert Details"] = [item[1] for item in results]
    return report


def trend_direction(report, column):
    if report.empty or len(report) < 2:
        return "Insufficient data"

    ordered = report.sort_values("recorded_at")
    values = ordered[column].dropna()

    if len(values) < 2:
        return "Insufficient data"

    first = values.iloc[0]
    latest = values.iloc[-1]

    if latest > first:
        return "Increasing"
    if latest < first:
        return "Decreasing"
    return "Stable"


# =====================================================
# PDF GENERATOR
# =====================================================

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
        alignment=1
    )

    elements = [
        Paragraph("VITALCARE AI V2", title_style),
        Paragraph("Patient Monitoring Report", styles["Heading2"]),
        Spacer(1, 12)
    ]

    patient_data = [
        ["Patient Information", "Details"],
        ["Patient ID", str(patient.get("patient_id", ""))],
        ["Name", str(patient.get("name", ""))],
        ["Age", str(patient.get("age", ""))],
        ["Gender", str(patient.get("gender", ""))]
    ]

    patient_table = Table(patient_data, colWidths=[55 * mm, 105 * mm])
    patient_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123B5D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    elements.extend([
        patient_table,
        Spacer(1, 15),
        Paragraph("Monitoring History", styles["Heading2"])
    ])

    table_data = [["Date and Time", "Pulse", "Temperature", "Status"]]

    for _, row in report.iterrows():
        recorded = row.get("recorded_at")
        recorded_text = (
            recorded.strftime("%d-%m-%Y %H:%M")
            if pd.notna(recorded)
            else "Unavailable"
        )

        table_data.append([
            recorded_text,
            str(row.get("pulse", "")),
            str(row.get("temperature", "")),
            str(row.get("Monitoring Status", ""))
        ])

    history_table = Table(
        table_data,
        colWidths=[45 * mm, 25 * mm, 35 * mm, 55 * mm],
        repeatRows=1
    )

    history_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123B5D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTSIZE", (0, 0), (-1, -1), 8)
    ]))

    elements.extend([
        history_table,
        Spacer(1, 15),
        Paragraph(
            "Educational prototype only. This report does not provide "
            "a medical diagnosis. Reference thresholds are illustrative "
            "and are not suitable for clinical decisions.",
            styles["BodyText"]
        )
    ])

    document.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


# =====================================================
# LOAD DATA
# =====================================================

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


def get_patient_report(patient_id):
    if readings.empty:
        return pd.DataFrame()

    report = readings[readings["patient_id"] == patient_id].copy()
    return analyze_patient_history(report)


def patient_options():
    if patients.empty:
        return {}

    return {
        f"{row['name']} ({row['patient_id']})": row["patient_id"]
        for _, row in patients.iterrows()
    }


# =====================================================
# HEADER AND NAVIGATION
# =====================================================

st.title("🏥 VITALCARE AI V2")
st.caption("Smart Patient Monitoring and Health Analysis System")
st.divider()

pages = [
    "Dashboard",
    "Patient Registration",
    "Vital Monitoring",
    "Patient History",
    "Health Analysis",
    "Graphical Representation",
    "Download Reports",
    "Sensor Simulator"
]

page = st.sidebar.radio("Navigation", pages)
st.sidebar.divider()

if database_connected:
    st.sidebar.success("Database Connected")
else:
    st.sidebar.error("Database Disconnected")

if st.sidebar.button("🔄 Refresh Application", use_container_width=True):
    st.rerun()


# =====================================================
# DASHBOARD
# =====================================================

if page == "Dashboard":
    st.header("📊 Dashboard Overview")
    st.caption(
        "Central overview of patient registration and monitoring activity."
    )

    analyzed = analyze_patient_history(readings)
    review_count = 0
    normal_count = 0

    if not analyzed.empty:
        review_count = int(
            (analyzed["Monitoring Status"] == "REVIEW REQUIRED").sum()
        )
        normal_count = int(
            (analyzed["Monitoring Status"] == "WITHIN REFERENCE").sum()
        )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("👥 Registered Patients", len(patients))
    col2.metric("📊 Total Readings", len(readings))
    col3.metric("⚠️ Review Required", review_count)
    col4.metric("✅ Within Reference", normal_count)

    st.divider()
    st.subheader("System Status")

    status_col1, status_col2, status_col3 = st.columns(3)
    status_col1.metric(
        "Database",
        "Connected" if database_connected else "Disconnected"
    )
    status_col2.metric(
        "Patient Records",
        "Available" if not patients.empty else "No records"
    )
    status_col3.metric(
        "Monitoring Data",
        "Available" if not readings.empty else "No readings"
    )

    st.divider()
    st.subheader("🕒 Recent Monitoring Activity")

    if not analyzed.empty:
        recent = analyzed.head(10).copy()
        display_columns = [
            column for column in [
                "patient_id", "name", "pulse", "temperature",
                "recorded_at", "Monitoring Status"
            ]
            if column in recent.columns
        ]
        st.dataframe(
            recent[display_columns],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No monitoring readings available.")

    st.divider()
    st.subheader("👤 Patient Monitoring Summary")

    if not patients.empty:
        if not readings.empty:
            summary = readings.groupby("patient_id").agg(
                Total_Readings=("patient_id", "count"),
                Latest_Reading=("recorded_at", "max")
            ).reset_index()

            summary = patients[["patient_id", "name"]].merge(
                summary,
                on="patient_id",
                how="left"
            )

            summary["Total_Readings"] = (
                summary["Total_Readings"].fillna(0).astype(int)
            )
            summary["Latest_Reading"] = (
                summary["Latest_Reading"].fillna("No readings")
            )

            st.dataframe(
                summary,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "Patients are registered, but no readings are available."
            )
    else:
        st.info("No patients registered yet.")

    st.divider()
    st.caption(
        "Monitoring flags use illustrative reference thresholds for "
        "educational demonstration only. They are not medical diagnoses."
    )


# =====================================================
# PATIENT REGISTRATION
# =====================================================

elif page == "Patient Registration":
    st.header("👤 Patient Registration")

    with st.form("patient_registration_form"):
        col1, col2 = st.columns(2)

        with col1:
            patient_id = st.text_input("Patient ID")
            name = st.text_input("Patient Name")
            age = st.number_input(
                "Age", min_value=0, max_value=120, value=18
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
            st.warning("Enter Patient ID and Patient Name.")
        else:
            try:
                register_patient({
                    "patient_id": patient_id.strip(),
                    "name": name.strip(),
                    "age": int(age),
                    "gender": gender,
                    "phone": phone.strip(),
                    "address": address.strip()
                })
                st.success("Patient registered successfully!")
                st.rerun()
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
        st.info("No registered patients available.")


# =====================================================
# VITAL MONITORING
# =====================================================

elif page == "Vital Monitoring":
    st.header("❤️ Vital Monitoring")
    options = patient_options()

    if not options:
        st.warning("Register a patient first.")
    else:
        selected = st.selectbox("Select Patient", list(options.keys()))
        selected_id = options[selected]

        with st.form("vital_form"):
            pulse = st.number_input(
                "Pulse (BPM)",
                min_value=0.0,
                max_value=300.0,
                value=75.0
            )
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
                save_reading({
                    "patient_id": selected_id,
                    "pulse": pulse,
                    "temperature": temperature,
                    "recorded_at": datetime.now(timezone.utc).isoformat()
                })
                st.success("Reading saved successfully!")
                st.rerun()
            except Exception as error:
                st.error(f"Saving failed: {error}")


# =====================================================
# PATIENT HISTORY
# =====================================================

elif page == "Patient History":
    st.header("📋 Patient History")
    options = patient_options()

    if options:
        selected = st.selectbox("Select Patient", list(options.keys()))
        report = get_patient_report(options[selected])

        if report.empty:
            st.info("No monitoring history available.")
        else:
            st.dataframe(
                report,
                use_container_width=True,
                hide_index=True
            )
    else:
        st.info("No registered patients available.")


# =====================================================
# HEALTH ANALYSIS
# =====================================================

elif page == "Health Analysis":
    st.header("🧠 Health Analysis")
    options = patient_options()

    if options:
        selected = st.selectbox("Select Patient", list(options.keys()))
        report = get_patient_report(options[selected])

        if not report.empty:
            latest = report.sort_values(
                "recorded_at",
                ascending=False
            ).iloc[0]

            status, details = assess_reading(latest)
            col1, col2 = st.columns(2)
            col1.metric("Pulse", f"{latest['pulse']} BPM")
            col2.metric("Temperature", f"{latest['temperature']} °C")

            if status == "REVIEW REQUIRED":
                st.warning(details)
            else:
                st.success("No threshold flag detected.")

            st.write("Pulse trend:", trend_direction(report, "pulse"))
            st.write(
                "Temperature trend:",
                trend_direction(report, "temperature")
            )
        else:
            st.info("No readings available.")
    else:
        st.info("No registered patients available.")

    st.caption(
        "Illustrative reference thresholds only. "
        "This system does not diagnose medical conditions."
    )


# =====================================================
# GRAPHICAL REPRESENTATION
# =====================================================

elif page == "Graphical Representation":
    st.header("📈 Graphical Representation")
    options = patient_options()

    if options:
        selected = st.selectbox("Select Patient", list(options.keys()))
        report = get_patient_report(options[selected])

        if not report.empty:
            report = report.sort_values("recorded_at")

            fig1 = px.line(
                report,
                x="recorded_at",
                y="pulse",
                markers=True,
                title="Pulse Monitoring Trend"
            )
            st.plotly_chart(fig1, use_container_width=True)

            fig2 = px.line(
                report,
                x="recorded_at",
                y="temperature",
                markers=True,
                title="Temperature Monitoring Trend"
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No readings available.")
    else:
        st.info("No registered patients available.")


# =====================================================
# DOWNLOAD REPORTS
# =====================================================

elif page == "Download Reports":
    st.header("📥 Professional Reports")
    options = patient_options()

    if options:
        selected = st.selectbox("Select Patient", list(options.keys()))
        selected_id = options[selected]

        patient = patients[
            patients["patient_id"] == selected_id
        ].iloc[0]

        report = get_patient_report(selected_id)
        st.subheader("Patient Report Preview")

        if not report.empty:
            st.dataframe(
                report,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No monitoring readings available.")

        pdf_data = generate_patient_pdf(patient, report)

        st.download_button(
            "📄 Download PDF Report",
            data=pdf_data,
            file_name=f"VITALCARE_{selected_id}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

        if not report.empty:
            csv_data = report.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download CSV Report",
                data=csv_data,
                file_name=f"VITALCARE_{selected_id}.csv",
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
        sheet_name="Monitoring Report"
    )