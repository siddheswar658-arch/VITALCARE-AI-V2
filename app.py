import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO
from supabase import create_client


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)


# =====================================================
# 2. SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def connect_supabase():

    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    url = url.split("/rest/v1")[0]

    key = st.secrets["SUPABASE_KEY"].strip()

    return create_client(url, key)


try:
    supabase = connect_supabase()

except Exception as e:
    st.error("Supabase connection failed.")
    st.error(str(e))
    st.stop()


# =====================================================
# 3. DATABASE FUNCTIONS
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
        st.error(f"Patient database error: {e}")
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
        st.error(f"Reading database error: {e}")
        return pd.DataFrame()


def patient_selector(patients):

    options = {
        f"{row['name']} ({row['patient_id']})":
        row["patient_id"]
        for _, row in patients.iterrows()
    }

    selected = st.selectbox(
        "Select Patient",
        list(options.keys())
    )

    return options[selected]


# =====================================================
# 4. SIDEBAR NAVIGATION
# =====================================================

st.sidebar.title("🏥 VITALCARE AI V2")

st.sidebar.caption("Smart Patient Monitoring System")

st.sidebar.divider()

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

st.sidebar.caption("Version 2.0 | 2026")


# =====================================================
# 5. DASHBOARD
# =====================================================

if page == "Dashboard":

    st.title("🏥 VITALCARE AI V2")

    st.subheader(
        "Smart Patient Monitoring and Health Analysis System"
    )

    st.write(
        "Monitor patient vital measurements, "
        "review historical records and identify unusual readings."
    )

    patients = get_patients()
    readings = get_readings()

    total_patients = len(patients)
    total_readings = len(readings)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Registered Patients",
            total_patients
        )

    with col2:
        st.metric(
            "Monitoring Records",
            total_readings
        )

    with col3:
        st.metric(
            "System Status",
            "Connected"
        )

    st.divider()

    st.subheader("Recent Monitoring Activity")

    if not readings.empty:

        recent = readings.head(10)

        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No monitoring records available.")

    st.divider()

    st.subheader("Patient Overview")

    if not patients.empty:

        st.dataframe(
            patients[
                ["patient_id", "name", "age", "gender"]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No patients registered yet.")


# =====================================================
# 6. PATIENT REGISTRATION
# =====================================================

elif page == "Patient Registration":

    st.title("👤 Patient Registration")

    st.write(
        "Register and manage patient information."
    )

    st.divider()

    with st.form("patient_registration_form"):

        col1, col2 = st.columns(2)

        with col1:

            patient_id = st.text_input(
                "Patient ID"
            )

            name = st.text_input(
                "Patient Name"
            )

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

            phone = st.text_input(
                "Phone Number"
            )

            address = st.text_area(
                "Address"
            )

        submitted = st.form_submit_button(
            "Register Patient",
            use_container_width=True
        )

        if submitted:

            if not patient_id.strip() or not name.strip():

                st.warning(
                    "Patient ID and Name are required."
                )

            elif gender == "Select":

                st.warning(
                    "Please select gender."
                )

            else:

                try:

                    supabase.table("patients").insert({

                        "patient_id": patient_id.strip(),
                        "name": name.strip(),
                        "age": age,
                        "gender": gender,
                        "phone": phone.strip() or None,
                        "address": address.strip() or None

                    }).execute()

                    st.success(
                        "Patient registered successfully!"
                    )

                except Exception as e:

                    st.error(
                        "Patient registration failed."
                    )

                    st.error(str(e))

    st.divider()

    st.subheader("Registered Patients")

    patients = get_patients()

    if not patients.empty:

        st.dataframe(
            patients,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered patients found.")


# =====================================================
# 7. VITAL MONITORING
# =====================================================

elif page == "Vital Monitoring":

    st.title("❤️ Vital Monitoring")

    st.subheader(
        "Patient Vital Signs Management"
    )

    st.write(
        "Record and monitor patient vital measurements."
    )

    patients = get_patients()

    if patients.empty:

        st.warning(
            "Register a patient before recording vital signs."
        )

    else:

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
                    value=72.0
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
                "Save Vital Reading",
                use_container_width=True
            )

        if submitted:

            try:

                supabase.table("readings").insert({

                    "patient_id": patient_id,
                    "pulse": pulse,
                    "temperature": temperature,
                    "recorded_at":
                    datetime.now().astimezone().isoformat()

                }).execute()

                st.success(
                    "Vital reading saved successfully!"
                )

            except Exception as e:

                st.error(
                    "Unable to save vital reading."
                )

                st.error(str(e))

        st.divider()

        st.subheader("Latest Monitoring Record")

        readings = get_readings()

        if not readings.empty:

            history = readings[
                readings["patient_id"] == patient_id
            ]

            if not history.empty:

                latest = history.iloc[0]

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Pulse Rate",
                    f"{latest['pulse']} BPM"
                )

                col2.metric(
                    "Temperature",
                    f"{latest['temperature']} °C"
                )

                col3.metric(
                    "Total Records",
                    len(history)
                )

                st.caption(
                    f"Last recorded: {latest['recorded_at']}"
                )

            else:

                st.info(
                    "No monitoring records for this patient."
                )


# =====================================================
# 8. PATIENT HISTORY
# =====================================================

elif page == "Patient History":

    st.title("📋 Patient History")

    st.subheader(
        "Patient Monitoring Records"
    )

    patients = get_patients()

    if patients.empty:

        st.warning("No registered patients available.")

    else:

        patient_id = patient_selector(patients)

        patient = patients[
            patients["patient_id"] == patient_id
        ].iloc[0]

        st.info(
            f"Patient: {patient['name']} | "
            f"Patient ID: {patient_id}"
        )

        readings = get_readings()

        if readings.empty:

            st.info("No monitoring records available.")

        else:

            history = readings[
                readings["patient_id"] == patient_id
            ].copy()

            if history.empty:

                st.info(
                    "No history found for this patient."
                )

            else:

                history["recorded_at"] = pd.to_datetime(
                    history["recorded_at"]
                )

                history = history.sort_values(
                    "recorded_at",
                    ascending=False
                )

                st.divider()

                st.subheader("Monitoring Summary")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Records",
                    len(history)
                )

                col2.metric(
                    "Average Pulse",
                    f"{history['pulse'].mean():.1f} BPM"
                )

                col3.metric(
                    "Average Temperature",
                    f"{history['temperature'].mean():.1f} °C"
                )

                st.divider()

                st.subheader("Complete Reading History")

                st.dataframe(
                    history[
                        [
                            "patient_id",
                            "pulse",
                            "temperature",
                            "recorded_at"
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

                st.divider()

                st.subheader("Filter Records by Date")

                min_date = history[
                    "recorded_at"
                ].min().date()

                max_date = history[
                    "recorded_at"
                ].max().date()

                col1, col2 = st.columns(2)

                with col1:

                    start_date = st.date_input(
                        "From Date",
                        value=min_date
                    )

                with col2:

                    end_date = st.date_input(
                        "To Date",
                        value=max_date
                    )

                if start_date > end_date:

                    st.warning(
                        "Start date cannot be after end date."
                    )

                else:

                    filtered = history[
                        (
                            history["recorded_at"].dt.date
                            >= start_date
                        )
                        &
                        (
                            history["recorded_at"].dt.date
                            <= end_date
                        )
                    ]

                    st.write(
                        f"Records found: {len(filtered)}"
                    )

                    st.dataframe(
                        filtered,
                        use_container_width=True,
                        hide_index=True
                    )


# =====================================================
# 9. HEALTH ANALYSIS
# =====================================================

elif page == "Health Analysis":

    st.title("🩺 Health Analysis")

    st.write(
        "Review vital measurements and identify "
        "readings outside general reference ranges."
    )

    patients = get_patients()
    readings = get_readings()

    if patients.empty or readings.empty:

        st.info(
            "Patient information and monitoring readings "
            "are required for analysis."
        )

    else:

        patient_id = patient_selector(patients)

        history = readings[
            readings["patient_id"] == patient_id
        ].copy()

        if history.empty:

            st.info(
                "No readings available for this patient."
            )

        else:

            latest = history.iloc[0]

            pulse = float(latest["pulse"])
            temperature = float(latest["temperature"])

            st.divider()

            st.subheader("Latest Vital Measurements")

            col1, col2 = st.columns(2)

            col1.metric(
                "Pulse Rate",
                f"{pulse:.1f} BPM"
            )

            col2.metric(
                "Temperature",
                f"{temperature:.1f} °C"
            )

            st.divider()

            st.subheader("Monitoring Observations")

            if 60 <= pulse <= 100:

                st.success(
                    "Pulse is within the general adult reference range."
                )

            else:

                st.warning(
                    "Pulse is outside the general adult reference range. "
                    "Further assessment may be required."
                )

            if 36.1 <= temperature <= 37.2:

                st.success(
                    "Temperature is within the general reference range."
                )

            else:

                st.warning(
                    "Temperature is outside the general reference range. "
                    "Further assessment may be required."
                )

            st.divider()

            st.subheader("Historical Averages")

            col1, col2 = st.columns(2)

            col1.metric(
                "Average Pulse",
                f"{history['pulse'].mean():.1f} BPM"
            )

            col2.metric(
                "Average Temperature",
                f"{history['temperature'].mean():.1f} °C"
            )

            st.caption(
                "Reference ranges are general adult examples, "
                "not universal clinical limits. Age, medical history "
                "and individual circumstances affect interpretation. "
                "This system does not provide a medical diagnosis."
            )


# =====================================================
# 10. GRAPHICAL REPRESENTATION
# =====================================================

elif page == "Graphical Representation":

    st.title("📊 Graphical Representation")

    st.write(
        "Visualize patient vital measurements over time."
    )

    patients = get_patients()
    readings = get_readings()

    if patients.empty or readings.empty:

        st.info(
            "Patient and reading data are required."
        )

    else:

        patient_id = patient_selector(patients)

        history = readings[
            readings["patient_id"] == patient_id
        ].copy()

        if history.empty:

            st.info(
                "No graphical data available."
            )

        else:

            history["recorded_at"] = pd.to_datetime(
                history["recorded_at"]
            )

            history = history.sort_values(
                "recorded_at"
            )

            st.divider()

            pulse_chart = px.line(
                history,
                x="recorded_at",
                y="pulse",
                markers=True,
                title="Pulse Rate Trend"
            )

            pulse_chart.update_layout(
                xaxis_title="Recorded Time",
                yaxis_title="Pulse (BPM)"
            )

            st.plotly_chart(
                pulse_chart,
                use_container_width=True
            )

            temperature_chart = px.line(
                history,
                x="recorded_at",
                y="temperature",
                markers=True,
                title="Temperature Trend"
            )

            temperature_chart.update_layout(
                xaxis_title="Recorded Time",
                yaxis_title="Temperature (°C)"
            )

            st.plotly_chart(
                temperature_chart,
                use_container_width=True
            )


# =====================================================
# 11. DOWNLOAD REPORTS
# =====================================================

elif page == "Download Reports":

    st.title("📥 Download Reports")

    st.write(
        "Generate and download patient monitoring reports."
    )

    patients = get_patients()
    readings = get_readings()

    if readings.empty:

        st.info(
            "No monitoring records available for reports."
        )

    else:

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

        if selected == "All Patients":

            report = readings.copy()

        else:

            patient_id = selected.split("(")[-1].replace(")", "")

            report = readings[
                readings["patient_id"] == patient_id
            ].copy()

        st.divider()

        st.subheader("Report Preview")

                st.dataframe(
            report,
            use_container_width=True
        )
          