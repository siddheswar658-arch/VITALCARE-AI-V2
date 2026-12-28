import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="VITALCARE AI V2",
    page_icon="🏥",
    layout="wide"
)

# ---------------- SESSION STATE ----------------

if "patients" not in st.session_state:
    st.session_state.patients = []

if "history" not in st.session_state:
    st.session_state.history = []

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.main {
    background-color: #f4f8fb;
}
.stButton>button {
    background-color: #0077b6;
    color: white;
    border-radius: 8px;
    width: 100%;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.title("🏥 VITALCARE AI V2")
st.subheader("Smart Patient Health Monitoring System")

st.info(
    "A Biomedical Engineering Project "
    "for Patient Health Monitoring and Data Management."
)

# ---------------- SIDEBAR ----------------

st.sidebar.title("VITALCARE AI V2")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Patient Registration",
        "Health Monitoring",
        "Health Analysis",
        "Patient History",
        "Reports"
    ]
)

# ---------------- DASHBOARD ----------------

if menu == "Dashboard":

    st.header("📊 Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Registered Patients",
        len(st.session_state.patients)
    )

    col2.metric(
        "Total Readings",
        len(st.session_state.history)
    )

    col3.metric(
        "System Status",
        "Active"
    )

    st.success("VITALCARE AI V2 is running successfully.")

    st.markdown("""
    ### System Features

    - Patient Registration
    - Pulse Rate Monitoring
    - Body Temperature Monitoring
    - Basic Health Reference Checks
    - Patient History
    - Graphical Data Visualization
    - CSV Report Generation
    """)

# ---------------- PATIENT REGISTRATION ----------------

elif menu == "Patient Registration":

    st.header("👤 Patient Registration")

    with st.form("registration_form"):

        name = st.text_input("Patient Name")

        patient_id = st.text_input("Patient ID")

        age = st.number_input(
            "Age",
            min_value=0,
            max_value=120,
            value=18
        )

        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other", "Prefer not to say"]
        )

        submitted = st.form_submit_button("Register Patient")

        if submitted:

            if name.strip() and patient_id.strip():

                existing = [
                    p["Patient ID"]
                    for p in st.session_state.patients
                ]

                if patient_id.strip() in existing:

                    st.error("Patient ID already exists.")

                else:

                    patient = {
                        "Patient Name": name.strip(),
                        "Patient ID": patient_id.strip(),
                        "Age": age,
                        "Gender": gender
                    }

                    st.session_state.patients.append(patient)

                    st.success(
                        f"Patient {name} registered successfully!"
                    )

            else:

                st.warning(
                    "Please enter patient name and ID."
                )

# ---------------- HEALTH MONITORING ----------------

elif menu == "Health Monitoring":

    st.header("❤️ Patient Health Monitoring")

    if not st.session_state.patients:

        st.warning("Please register a patient first.")

    else:

        patient_options = {
            f"{p['Patient Name']} ({p['Patient ID']})": p
            for p in st.session_state.patients
        }

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        patient = patient_options[selected]

        st.subheader("Enter Patient Readings")

        with st.form("monitoring_form"):

            pulse = st.number_input(
                "Pulse Rate (BPM)",
                min_value=0,
                max_value=300,
                value=72
            )

            temperature = st.number_input(
                "Body Temperature (°C)",
                min_value=0.0,
                max_value=50.0,
                value=36.8,
                step=0.1
            )

            save = st.form_submit_button("Save Readings")

            if save:

                reading = {
                    "Patient Name": patient["Patient Name"],
                    "Patient ID": patient["Patient ID"],
                    "Pulse": pulse,
                    "Temperature": temperature,
                    "Date": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                }

                st.session_state.history.append(reading)

                st.success("Readings saved successfully!")

# ---------------- HEALTH ANALYSIS ----------------

elif menu == "Health Analysis":

    st.header("🔬 Basic Health Analysis")

    if not st.session_state.history:

        st.info("No patient readings available.")

    else:

        df = pd.DataFrame(st.session_state.history)

        patient_options = {
            f"{p['Patient Name']} ({p['Patient ID']})":
            p["Patient ID"]
            for p in st.session_state.patients
        }

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        selected_id = patient_options[selected]

        patient_data = df[
            df["Patient ID"] == selected_id
        ]

        latest = patient_data.iloc[-1]

        pulse = latest["Pulse"]
        temp = latest["Temperature"]

        col1, col2 = st.columns(2)

        col1.metric("Pulse Rate", f"{pulse} BPM")

        col2.metric("Temperature", f"{temp} °C")

        st.subheader("Reference Check")

        if 60 <= pulse <= 100:

            st.success(
                "Pulse is within the general adult resting reference range."
            )

        else:

            st.warning(
                "Pulse is outside the general adult resting reference range."
            )

        if 36.1 <= temp <= 37.2:

            st.success(
                "Temperature is within the selected general reference range."
            )

        else:

            st.warning(
                "Temperature is outside the selected general reference range."
            )

        st.caption(
            "These simplified reference checks are educational only, "
            "not a medical diagnosis. Interpretation depends on age "
            "and clinical context."
        )

# ---------------- PATIENT HISTORY ----------------

elif menu == "Patient History":

    st.header("📈 Patient History")

    if st.session_state.history:

        df = pd.DataFrame(st.session_state.history)

        df["Date"] = pd.to_datetime(df["Date"])

        patient_options = {
            f"{p['Patient Name']} ({p['Patient ID']})":
            p["Patient ID"]
            for p in st.session_state.patients
        }

        selected = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        selected_id = patient_options[selected]

        patient_data = df[
            df["Patient ID"] == selected_id
        ].sort_values("Date")

        st.subheader("Patient Reading History")

        st.dataframe(
            patient_data,
            use_container_width=True
        )

        if len(patient_data) < 2:

            st.info(
                "Save at least two readings to see a trend in the graphs."
            )

        # PULSE GRAPH

        st.subheader("❤️ Pulse Rate Graph")

        fig1 = px.line(
            patient_data,
            x="Date",
            y="Pulse",
            markers=True,
            text="Pulse",
            title="Pulse Rate History"
        )

        fig1.update_traces(
            mode="lines+markers+text",
            textposition="top center",
            line=dict(width=3),
            marker=dict(size=11)
        )

        fig1.update_layout(
            height=500,
            xaxis_title="Date and Time",
            yaxis_title="Pulse Rate (BPM)",
            yaxis=dict(
                showgrid=True,
                autorange=True
            ),
            hovermode="x unified"
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        # TEMPERATURE GRAPH

        st.subheader("🌡️ Temperature Graph")

        fig2 = px.line(
            patient_data,
            x="Date",
            y="Temperature",
            markers=True,
            text="Temperature",
            title="Body Temperature History"
        )

        fig2.update_traces(
            mode="lines+markers+text",
            textposition="top center",
            line=dict(width=3),
            marker=dict(size=11)
        )

        fig2.update_layout(
            height=500,
            xaxis_title="Date and Time",
            yaxis_title="Temperature (°C)",
            yaxis=dict(
                showgrid=True,
                autorange=True
            ),
            hovermode="x unified"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

    else:

        st.info("No patient history available.")

# ---------------- REPORTS ----------------

elif menu == "Reports":

    st.header("📄 Patient Reports")

    if st.session_state.history:

        df = pd.DataFrame(st.session_state.history)

        st.dataframe(
            df,
            use_container_width=True
        )

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="📥 Download Patient Report (CSV)",
            data=csv,
            file_name="VITALCARE_AI_Report.csv",
            mime="text/csv"
        )

        st.success("Patient report is ready for download.")

    else:

        st.warning("No patient records available for reporting.")

# ---------------- FOOTER ----------------

st.markdown("---")

st.caption(
    "VITALCARE AI V2 | Biomedical Engineering Project"
)

st.caption(
    "Educational prototype – Not intended for clinical diagnosis."
)