
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Telemedicine Sustainability Simulator",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Telemedicine Sustainability Decision Simulator")
st.write(
    "Compare face-to-face, remote and hybrid outpatient care pathways "
    "across environmental, economic and social dimensions."
)

st.info(
    "Academic prototype: values and assumptions are illustrative, "
    "not clinically validated. This tool does not make real patient-care decisions."
)

# ---------------- INPUT FORM ----------------

st.header("1. Enter scenario details")

with st.form("scenario_form"):

    st.subheader("Patient and appointment")

    distance = st.number_input(
        "Round-trip travel distance (km)",
        min_value=0.0, value=48.0, step=1.0
    )

    transport = st.selectbox(
        "Main transport mode",
        ["Car", "Bus", "Train", "Walking / Cycling"]
    )

    digital_access = st.selectbox(
        "Does the patient have suitable internet access?",
        ["Yes", "No"]
    )

    device_access = st.selectbox(
        "Does the patient have a suitable device?",
        ["Yes", "No"]
    )

    language_support = st.selectbox(
        "Is language support available if needed?",
        ["Yes", "No", "Not needed"]
    )

    st.subheader("Clinical and technical suitability")

    remote_suitable = st.selectbox(
        "Is remote assessment clinically suitable?",
        ["Yes", "No", "Uncertain"]
    )

    image_quality = st.selectbox(
        "Can suitable diagnostic images be obtained remotely?",
        ["Yes", "No", "Not applicable", "Uncertain"]
    )

    physical_exam = st.selectbox(
        "Is a physical examination required?",
        ["Yes", "No", "Uncertain"]
    )

    privacy = st.selectbox(
        "Can the patient access a private setting?",
        ["Yes", "No"]
    )

    st.subheader("Model assumptions")

    conversion_rate = st.slider(
        "Remote-to-in-person conversion rate (%)",
        0, 100, 15
    )

    consultation_time = st.number_input(
        "Consultation time (minutes)",
        min_value=5, max_value=120, value=20
    )

    staff_time = st.number_input(
        "Staff time per consultation (minutes)",
        min_value=5, max_value=120, value=25
    )

    submitted = st.form_submit_button(
        "Calculate and compare pathways"
    )

# ---------------- CALCULATIONS ----------------

if submitted:

    emission_factors = {
        "Car": 0.1255,
        "Bus": 0.08,
        "Train": 0.04,
        "Walking / Cycling": 0.0
    }

    emission_factor = emission_factors[transport]

    # Illustrative model assumptions
    clinic_energy = 0.5
    digital_impact = 0.15
    staff_cost_per_min = 0.50
    travel_cost_per_km = 0.25
    platform_cost = 1.00

    travel_emissions = distance * emission_factor

    face_to_face_emissions = travel_emissions + clinic_energy

    remote_emissions = digital_impact

    conversion = conversion_rate / 100

    remote_total_emissions = (
        remote_emissions
        + conversion * face_to_face_emissions
    )

    face_to_face_cost = (
        distance * travel_cost_per_km
        + staff_time / 60 * staff_cost_per_min
    )

    remote_cost = (
        platform_cost
        + staff_time / 60 * staff_cost_per_min
        + conversion * distance * travel_cost_per_km
    )

    # ---------------- ELIGIBILITY GATES ----------------

    clinical_ok = (
        remote_suitable == "Yes"
        and physical_exam == "No"
        and image_quality in ["Yes", "Not applicable"]
    )

    access_ok = (
        digital_access == "Yes"
        and device_access == "Yes"
        and language_support in ["Yes", "Not needed"]
        and privacy == "Yes"
    )

    remote_admissible = clinical_ok and access_ok

    # ---------------- RESULTS ----------------

    st.header("2. Simulator results")

    st.subheader("Environmental comparison")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Face-to-face impact",
            f"{face_to_face_emissions:.2f} kg CO₂e"
        )

    with col2:
        st.metric(
            "Remote-first expected impact",
            f"{remote_total_emissions:.2f} kg CO₂e"
        )

    st.subheader("Economic comparison")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Face-to-face cost", f"€{face_to_face_cost:.2f}")

    with col2:
        st.metric("Remote-first cost", f"€{remote_cost:.2f}")

    st.subheader("Clinical and accessibility assessment")

    st.write(
        "Clinical suitability:",
        "Pass" if clinical_ok else "Does not pass / needs review"
    )

    st.write(
        "Digital accessibility:",
        "Pass" if access_ok else "Does not pass"
    )

    st.subheader("3. Decision")

    if remote_admissible:
        if remote_total_emissions < face_to_face_emissions:
            st.success(
                "Remote care is admissible and has a lower illustrative "
                "environmental impact."
            )
        else:
            st.info(
                "Remote care is admissible, but face-to-face care has a "
                "lower illustrative environmental impact."
            )
    else:
        st.warning(
            "Remote care is not currently admissible based on the entered "
            "clinical or accessibility criteria. Consider face-to-face "
            "assessment or an assisted hybrid pathway."
        )

    st.caption(
        "This is a simplified prototype. Hybrid pathways, full lifecycle "
        "device impacts, waiting time, caregiver burden and detailed staff "
        "resources will be added in the next development stage."
    )

