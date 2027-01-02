
# ============================================================
# TELEMEDICINE SUSTAINABILITY SIMULATOR
# Academic Decision-Support Prototype
# ============================================================


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

import streamlit as st
import pandas as pd
import json
import altair as alt

from supabase import create_client


# ------------------------------------------------------------
# 1.1 Page Configuration
# ------------------------------------------------------------

st.set_page_config(
    page_title="Teledermatology Sustainability Simulator",
    page_icon="🏥",
    layout="wide"
)


# ------------------------------------------------------------
# 1.2 Application Design
# ------------------------------------------------------------

st.markdown("""
<style>

    .main {
        background-color: #f7f9fc;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    .hero {
        padding: 28px;
        border-radius: 18px;
        background: linear-gradient(120deg, #123b50, #267b78);
        color: white;
        margin-bottom: 24px;
    }

    .hero h1 {
        color: white;
        margin-bottom: 8px;
    }

    .hero p {
        color: #e4f2f3;
    }

    .section-card {
        background: white;
        padding: 18px;
        border-radius: 14px;
        border: 1px solid #e5eaf0;
        margin-bottom: 12px;
    }

    div.stButton > button,
    div.stFormSubmitButton > button {
        border-radius: 10px;
        min-height: 45px;
        font-weight: 600;
    }

</style>
""", unsafe_allow_html=True)


# ============================================================
# 2. SESSION STATE MANAGEMENT
# ============================================================

if "page" not in st.session_state:
    st.session_state.page = "input"

if "scenario" not in st.session_state:
    st.session_state.scenario = None

if "results" not in st.session_state:
    st.session_state.results = None

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


# ============================================================
# 3. SUPABASE DATABASE CONNECTION
# ============================================================

def get_supabase():

    """
    Establish a Supabase connection.

    The URL and anon/publishable key must be stored
    in Streamlit secrets.
    """

    if "supabase_client" not in st.session_state:

        st.session_state.supabase_client = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_ANON_KEY"]
        )

    return st.session_state.supabase_client


# ============================================================
# 4. USER AUTHENTICATION
# ============================================================


# ------------------------------------------------------------
# 4.1 Login and Registration Page
# ------------------------------------------------------------

def show_auth_page():

    st.markdown("""
    <div class="hero">
        <h1>🏥 Telemedicine Sustainability Simulator</h1>
        <p>Sign in or create an account to use the simulator.</p>
    </div>
    """, unsafe_allow_html=True)

    try:
        supabase = get_supabase()

    except Exception as e:
        st.error(f"Could not connect to Supabase: {e}")
        st.stop()

    choice = st.radio(
        "Account access",
        ["Login", "Register"],
        horizontal=True
    )

    with st.form("authentication_form"):

        email = st.text_input("Email address")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Continue",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not email or not password:

            st.warning("Please enter your email and password.")
            return

        try:

            # ------------------------------------------------
            # LOGIN
            # ------------------------------------------------

            if choice == "Login":

                response = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })

                if response.user:

                    st.session_state.user_id = response.user.id

                    st.session_state.user_email = (
                        response.user.email
                    )

                    st.session_state.logged_in = True
                    st.session_state.page = "input"

                    st.rerun()

            # ------------------------------------------------
            # REGISTRATION
            # ------------------------------------------------

            else:

                response = supabase.auth.sign_up({
                    "email": email,
                    "password": password
                })

                if response.session and response.user:

                    st.session_state.user_id = response.user.id

                    st.session_state.user_email = (
                        response.user.email
                    )

                    st.session_state.logged_in = True
                    st.session_state.page = "input"

                    st.rerun()

                else:

                    st.success(
                        "Registration submitted. "
                        "Please check your email for confirmation, "
                        "then return here to log in."
                    )

        except Exception as e:

            st.error(f"Authentication failed: {e}")


# ============================================================
# 5. SIMULATION CALCULATION ENGINE
# ============================================================


# ------------------------------------------------------------
# 5.1 Main Calculation Function
# ------------------------------------------------------------

def calculate_results(x):

    """
    Calculate environmental impact and economic cost
    for the four care pathways.

    P1 = Face-to-face
    P2 = Diagnostic-grade remote
    P3 = Smartphone remote
    P4 = Assisted hybrid

    All parameters are illustrative model assumptions.
    """

    # --------------------------------------------------------
    # 5.2 Transport Emission Factors
    # --------------------------------------------------------

    # kg CO2e per passenger-km

    emission_factors = {
        "Car": 0.1255,
        "Bus": 0.08,
        "Train": 0.04,
        "Walking / Cycling": 0.0
    }

    ef = emission_factors[x["transport"]]

    # --------------------------------------------------------
    # 5.3 Illustrative Economic Assumptions
    # --------------------------------------------------------

    travel_cost_km = 0.25
    staff_cost_min = 0.50

    # --------------------------------------------------------
    # 5.4 Illustrative Environmental Assumptions
    # --------------------------------------------------------

    clinic_energy = 0.50
    remote_digital = 0.15
    hybrid_digital = 0.12
    assisted_site_energy = 0.20

    # --------------------------------------------------------
    # 5.5 P1 - Face-to-Face Pathway
    # --------------------------------------------------------

    p1_env = (
        x["distance"] * ef
        + clinic_energy
    )

    p1_cost = (
        x["distance"] * travel_cost_km
        + x["staff_time"] * staff_cost_min
    )

    # --------------------------------------------------------
    # 5.6 Staff Cost
    # --------------------------------------------------------

    staff_cost = (
        x["staff_time"] * staff_cost_min
    )

    # --------------------------------------------------------
    # 5.7 Combined Escalation Probability
    # --------------------------------------------------------

    def escalation(conv, failure):

        return 1 - (1 - conv) * (1 - failure)

    # --------------------------------------------------------
    # 5.8 P2 - Diagnostic-Grade Remote Pathway
    # --------------------------------------------------------

    p2_escalation = escalation(
        x["p2_conversion"],
        x["p2_failure"]
    )

    p2_env = (
        remote_digital
        + p2_escalation * p1_env
    )

    p2_cost = (
        staff_cost
        + 1.00
        + p2_escalation * p1_cost
    )

    # --------------------------------------------------------
    # 5.9 P3 - Smartphone Remote Pathway
    # --------------------------------------------------------

    p3_escalation = escalation(
        x["p3_conversion"],
        x["p3_failure"]
    )

    p3_env = (
        remote_digital
        + 0.05
        + p3_escalation * p1_env
    )

    p3_cost = (
        staff_cost
        + 0.50
        + 0.25
        + p3_escalation * p1_cost
    )

    # --------------------------------------------------------
    # 5.10 P4 - Assisted Hybrid Pathway
    # --------------------------------------------------------

    p4_escalation = escalation(
        x["p4_conversion"],
        x["p4_failure"]
    )

    p4_env = (
        x["local_distance"] * ef
        + assisted_site_energy
        + hybrid_digital
        + p4_escalation * p1_env
    )

    p4_cost = (
        x["local_distance"] * travel_cost_km
        + staff_cost
        + 0.75
        + p4_escalation * p1_cost
    )

    # ========================================================
    # 6. CLINICAL AND ACCESSIBILITY ELIGIBILITY
    # ========================================================

    # --------------------------------------------------------
    # 6.1 Common Clinical Requirements
    # --------------------------------------------------------

    common_clinical = (
        x["remote_suitable"] == "Yes"
        and x["physical_exam"] == "No"
    )

    # --------------------------------------------------------
    # 6.2 Common Accessibility Requirements
    # --------------------------------------------------------

    common_support = (
        x["language_support"] == "Yes"
        and x["privacy"] == "Yes"
    )

    # --------------------------------------------------------
    # 6.3 P1 Eligibility
    # --------------------------------------------------------

    p1_eligible = True

    # --------------------------------------------------------
    # 6.4 P2 Eligibility
    # --------------------------------------------------------

    p2_eligible = (
        common_clinical
        and x["diagnostic_images"] == "Yes"
        and x["internet"] == "Yes"
        and x["device"] == "Yes"
        and common_support
    )

    # --------------------------------------------------------
    # 6.5 P3 Eligibility
    # --------------------------------------------------------

    p3_eligible = (
        common_clinical
        and x["smartphone_images"] == "Yes"
        and x["internet"] == "Yes"
        and x["device"] == "Yes"
        and common_support
    )

    # --------------------------------------------------------
    # 6.6 P4 Eligibility
    # --------------------------------------------------------

    p4_eligible = (
        common_clinical
        and x["trained_capture"] == "Yes"
        and x["assisted_site"] == "Yes"
        and common_support
    )

    # ========================================================
    # 7. CREATE PATHWAY RESULTS TABLE
    # ========================================================

    data = [

        {
            "Pathway": "P1 - Face-to-face",
            "Environmental impact": p1_env,
            "Economic cost": p1_cost,
            "Admissible": p1_eligible
        },

        {
            "Pathway": "P2 - Diagnostic-grade remote",
            "Environmental impact": p2_env,
            "Economic cost": p2_cost,
            "Admissible": p2_eligible
        },

        {
            "Pathway": "P3 - Smartphone remote",
            "Environmental impact": p3_env,
            "Economic cost": p3_cost,
            "Admissible": p3_eligible
        },

        {
            "Pathway": "P4 - Assisted hybrid",
            "Environmental impact": p4_env,
            "Economic cost": p4_cost,
            "Admissible": p4_eligible
        }

    ]

    df = pd.DataFrame(data)

    return df


# ============================================================
# 8. DATABASE OPERATIONS
# ============================================================


# ------------------------------------------------------------
# 8.1 Save Simulation to Supabase
# ------------------------------------------------------------

def save_simulation(scenario, results):

    """
    Save the current simulation to Supabase.

    Row-level security should restrict access to the
    authenticated user's own records, with admin access
    controlled by the database policies.
    """

    supabase = get_supabase()

    user_id = st.session_state.user_id

    # --------------------------------------------------------
    # Convert DataFrame to JSON-compatible records
    # --------------------------------------------------------

    pathway_results = json.loads(
        results.to_json(orient="records")
    )

    # --------------------------------------------------------
    # Identify Face-to-Face Baseline
    # --------------------------------------------------------

    baseline = results[
        results["Pathway"] == "P1 - Face-to-face"
    ].iloc[0]

    # --------------------------------------------------------
    # Identify Remote Pathways
    # P2 and P3 are telemedicine pathways.
    # P4 is assessed separately as hybrid care.
    # --------------------------------------------------------

    remote = results[
        results["Pathway"].str.startswith(("P2", "P3"))
    ]

    eligible_remote = remote[
        remote["Admissible"]
    ]

    # --------------------------------------------------------
    # Calculate Provisional Verdict
    # --------------------------------------------------------

    if eligible_remote.empty:

        verdict = "Telemedicine not currently admissible"

    else:

        both_better = eligible_remote[
            (
                eligible_remote["Environmental impact"]
                < baseline["Environmental impact"]
            )
            &
            (
                eligible_remote["Economic cost"]
                < baseline["Economic cost"]
            )
        ]

        if not both_better.empty:

            verdict = "Potentially more sustainable"

        else:

            verdict = (
                "No combined environmental and economic advantage"
            )

    # --------------------------------------------------------
    # Prepare Database Record
    # --------------------------------------------------------

    record = {

        "user_id": user_id,

        "consultation_type": scenario["consultation_type"],

        "analysis_scope": "Single consultation",

        "scenario_inputs": scenario,

        "pathway_results": pathway_results,

        "final_verdict": verdict,

        "model_version": "1.0"

    }

    # --------------------------------------------------------
    # Insert Record into Supabase
    # --------------------------------------------------------

    response = (
        supabase
        .table("simulations")
        .insert(record)
        .execute()
    )

    return response


# ============================================================
# END OF PART 1
# ============================================================


# ============================================================
# 9. INPUT PAGE
# ============================================================

def show_input_page():

    # --------------------------------------------------------
    # 9.1 Page Header
    # --------------------------------------------------------

    st.markdown("""
    <div class="hero">
        <h1>🏥 Teledermatology Sustainability Simulator</h1>
        <p>
            Compare outpatient care pathways across environmental,
            economic, social and clinical dimensions.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.info(
        "Academic decision-support prototype. Enter hypothetical "
        "or anonymised scenario information. Do not enter patient "
        "names or identifying information."
    )

    st.progress(
        0.25,
        text="Step 1 of 2 · Scenario information"
    )

    st.header("Scenario information")

    st.write(
        "Complete the sections below. Your inputs will be "
        "collected together before the results page is displayed."
    )

    # ========================================================
    # 9.2 SCENARIO INPUT FORM
    # ========================================================

    with st.form("scenario_form"):

        # ----------------------------------------------------
        # SECTION 1: PATIENT AND TRAVEL DETAILS
        # ----------------------------------------------------

        st.subheader("🚗 1. Patient and travel details")

        col1, col2 = st.columns(2)

        with col1:

            distance = st.number_input(
                "Round-trip distance to hospital (km)",
                min_value=0.0,
                value=48.0,
                step=1.0
            )

            transport = st.selectbox(
                "Main transport mode",
                [
                    "Car",
                    "Bus",
                    "Train",
                    "Walking / Cycling"
                ]
            )

        with col2:

            local_distance = st.number_input(
                "Round-trip distance to nearby assisted site (km)",
                min_value=0.0,
                value=10.0,
                step=1.0
            )

            assisted_site = st.selectbox(
                "Is an assisted capture site available?",
                ["Yes", "No"]
            )

        st.divider()

        # ----------------------------------------------------
        # SECTION 2: DIGITAL ACCESS AND ACCESSIBILITY
        # ----------------------------------------------------

        st.subheader("💻 2. Digital access and accessibility")

        col1, col2 = st.columns(2)

        with col1:

            internet = st.selectbox(
                "Does the patient have suitable internet access?",
                ["Yes", "No"]
            )

            device = st.selectbox(
                "Does the patient have a suitable device?",
                ["Yes", "No"]
            )

        with col2:

            language_support = st.selectbox(
                "Is language support available if needed?",
                ["Yes", "No"]
            )

            privacy = st.selectbox(
                "Can a private setting be accessed?",
                ["Yes", "No"]
            )

        st.divider()

        # ----------------------------------------------------
        # SECTION 3: CLINICAL SUITABILITY AND IMAGING
        # ----------------------------------------------------

        st.subheader("🩺 3. Clinical suitability and imaging")

        col1, col2 = st.columns(2)

        with col1:

            remote_suitable = st.selectbox(
                "Is remote assessment clinically suitable?",
                ["Yes", "No", "Uncertain"]
            )

            physical_exam = st.selectbox(
                "Is a physical examination required?",
                ["No", "Yes", "Uncertain"]
            )

            diagnostic_images = st.selectbox(
                "Can diagnostic-grade images be obtained?",
                ["Yes", "No", "Uncertain"]
            )

        with col2:

            smartphone_images = st.selectbox(
                "Are smartphone images suitable for this assessment?",
                ["Yes", "No", "Uncertain"]
            )

            trained_capture = st.selectbox(
                "Can trained personnel capture suitable images?",
                ["Yes", "No", "Uncertain"]
            )

        st.divider()

        # ----------------------------------------------------
        # SECTION 4: MODEL PARAMETERS
        # ----------------------------------------------------

        st.subheader("⚙️ 4. Model parameters")

        st.caption(
            "These are scenario assumptions. They can be changed "
            "to test different situations."
        )

        # ----------------------------------------------------
        # 4.1 Consultation Type
        # ----------------------------------------------------

        consultation_type = st.selectbox(
            "Consultation type",
            [
                "Initial consultation",
                "Follow-up consultation"
            ]
        )

        # ----------------------------------------------------
        # 4.2 Consultation Duration
        # ----------------------------------------------------

        consultation_time = st.number_input(
            "Consultation duration (minutes)",
            min_value=5,
            max_value=120,
            value=20
        )

        # ----------------------------------------------------
        # 4.3 Staff Time
        # ----------------------------------------------------

        staff_time = st.number_input(
            "Total staff time per pathway episode (minutes)",
            min_value=5,
            max_value=180,
            value=25
        )

        st.divider()

        # ----------------------------------------------------
        # 4.4 P2: DIAGNOSTIC-GRADE REMOTE PATHWAY
        # ----------------------------------------------------

        st.markdown(
            "**P2 – Diagnostic-grade remote pathway**"
        )

        col1, col2 = st.columns(2)

        with col1:

            p2_conversion = st.slider(
                "P2 conversion to in-person (%)",
                min_value=0,
                max_value=100,
                value=15
            )

        with col2:

            p2_failure = st.slider(
                "P2 technical failure (%)",
                min_value=0,
                max_value=100,
                value=5
            )

        st.divider()

        # ----------------------------------------------------
        # 4.5 P3: SMARTPHONE REMOTE PATHWAY
        # ----------------------------------------------------

        st.markdown(
            "**P3 – Smartphone remote pathway**"
        )

        col1, col2 = st.columns(2)

        with col1:

            p3_conversion = st.slider(
                "P3 conversion to in-person (%)",
                min_value=0,
                max_value=100,
                value=20
            )

        with col2:

            p3_failure = st.slider(
                "P3 technical failure (%)",
                min_value=0,
                max_value=100,
                value=10
            )

        st.divider()

        # ----------------------------------------------------
        # 4.6 P4: ASSISTED HYBRID PATHWAY
        # ----------------------------------------------------

        st.markdown(
            "**P4 – Assisted hybrid pathway**"
        )

        col1, col2 = st.columns(2)

        with col1:

            p4_conversion = st.slider(
                "P4 conversion to in-person (%)",
                min_value=0,
                max_value=100,
                value=10
            )

        with col2:

            p4_failure = st.slider(
                "P4 technical failure (%)",
                min_value=0,
                max_value=100,
                value=5
            )

        st.divider()

        # ----------------------------------------------------
        # 9.3 FORM SUBMISSION BUTTON
        # ----------------------------------------------------

        submitted = st.form_submit_button(
            "Calculate results →",
            type="primary",
            use_container_width=True
        )

    # ========================================================
    # 9.4 PROCESS FORM SUBMISSION
    # ========================================================

    if submitted:

        # ----------------------------------------------------
        # Create Scenario Dictionary
        # ----------------------------------------------------

        scenario = {

            "distance": distance,

            "local_distance": local_distance,

            "transport": transport,

            "internet": internet,

            "device": device,

            "language_support": language_support,

            "privacy": privacy,

            "assisted_site": assisted_site,

            "remote_suitable": remote_suitable,

            "physical_exam": physical_exam,

            "diagnostic_images": diagnostic_images,

            "smartphone_images": smartphone_images,

            "trained_capture": trained_capture,

            "consultation_type": consultation_type,

            "consultation_time": consultation_time,

            "staff_time": staff_time,

            "p2_conversion": p2_conversion / 100,

            "p2_failure": p2_failure / 100,

            "p3_conversion": p3_conversion / 100,

            "p3_failure": p3_failure / 100,

            "p4_conversion": p4_conversion / 100,

            "p4_failure": p4_failure / 100

        }

        # ----------------------------------------------------
        # Calculate Results
        # ----------------------------------------------------

        try:

            results = calculate_results(scenario)

            st.session_state.scenario = scenario

            st.session_state.results = results

        except Exception as e:

            st.error(
                f"Could not calculate simulation results: {e}"
            )

            return

        # ----------------------------------------------------
        # Save Simulation to Supabase
        # ----------------------------------------------------

        try:

            save_simulation(
                scenario,
                results
            )

            st.success(
                "Simulation saved successfully!"
            )

        except Exception as e:

            st.error(
                f"Could not save simulation to Supabase: {e}"
            )

        # ----------------------------------------------------
        # Navigate to Results Page
        # ----------------------------------------------------

        st.session_state.page = "results"

        st.rerun()


# ============================================================
# 10. SIMULATION HISTORY PAGE
# ============================================================

def show_history_page():

    # --------------------------------------------------------
    # 10.1 Page Header
    # --------------------------------------------------------

    st.title("📚 Simulation History")

    st.write(
        "Your saved simulations are displayed below. "
        "Administrators can view records from all users, "
        "subject to the configured database permissions."
    )

    st.divider()

    # --------------------------------------------------------
    # 10.2 Retrieve Supabase Records
    # --------------------------------------------------------

    try:

        supabase = get_supabase()

        response = (
            supabase
            .table("simulations")
            .select("*")
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        )

        records = response.data

        # ----------------------------------------------------
        # 10.3 Check Whether Records Exist
        # ----------------------------------------------------

        if not records:

            st.info(
                "No saved simulations found."
            )

            return

        # ----------------------------------------------------
        # 10.4 Prepare History Table
        # ----------------------------------------------------

        history = pd.DataFrame([

            {
                "Date": record.get("created_at"),

                "User ID": record.get("user_id"),

                "Consultation": record.get(
                    "consultation_type"
                ),

                "Verdict": record.get(
                    "final_verdict"
                )
            }

            for record in records

        ])

        # ----------------------------------------------------
        # 10.5 Display History Table
        # ----------------------------------------------------

        st.subheader("Saved simulations")

        st.dataframe(
            history,
            hide_index=True,
            use_container_width=True
        )

        st.divider()

        # ----------------------------------------------------
        # 10.6 Display Individual Simulation Details
        # ----------------------------------------------------

        st.subheader("Simulation details")

        for index, record in enumerate(records):

            with st.expander(
                f"Simulation {index + 1} — "
                f"{record.get('created_at', '')}"
            ):

                st.write(
                    "**Consultation type:**",
                    record.get("consultation_type")
                )

                st.write(
                    "**Verdict:**",
                    record.get("final_verdict")
                )

                st.write(
                    "**Scenario inputs:**"
                )

                st.json(
                    record.get("scenario_inputs", {})
                )

                st.write(
                    "**Pathway results:**"
                )

                pathway_data = pd.DataFrame(
                    record.get("pathway_results", [])
                )

                st.dataframe(
                    pathway_data,
                    hide_index=True,
                    use_container_width=True
                )

    except Exception as e:

        st.error(
            f"Could not retrieve simulation history: {e}"
        )


# ============================================================
# END OF PART 2
# ============================================================


# ============================================================
# 11. RESULTS DASHBOARD
# ============================================================

def show_results_page():

    # --------------------------------------------------------
    # 11.1 Retrieve Stored Scenario and Results
    # --------------------------------------------------------

    x = st.session_state.scenario
    df = st.session_state.results

    if x is None or df is None:

        st.warning(
            "No simulation results are available. "
            "Please enter your scenario first."
        )

        if st.button("Return to simulator"):

            st.session_state.page = "input"
            st.rerun()

        return

    # --------------------------------------------------------
    # 11.2 Results Page Header
    # --------------------------------------------------------

    st.markdown("""
    <div class="hero">
        <h1>📊 Your Simulation Results</h1>
        <p>
            Four care pathways compared using your submitted scenario.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.progress(
        1.0,
        text="Step 2 of 2 · Results and comparison"
    )

    # --------------------------------------------------------
    # 11.3 Navigation Back to Input Page
    # --------------------------------------------------------

    if st.button("← Edit scenario inputs"):

        st.session_state.page = "input"
        st.rerun()

    st.divider()

    # ========================================================
    # 12. PATHWAY COMPARISON
    # ========================================================

    st.header("1. Pathway comparison")

    st.caption(
        "All figures are illustrative model outputs, "
        "not measured hospital data."
    )

    display_df = df.copy()

    display_df["Environmental impact"] = (
        display_df["Environmental impact"]
        .map(lambda value: f"{value:.2f} kg CO₂e")
    )

    display_df["Economic cost"] = (
        display_df["Economic cost"]
        .map(lambda value: f"€{value:.2f}")
    )

    display_df["Admissible"] = (
        display_df["Admissible"]
        .map(lambda value: "Yes" if value else "No")
    )

    st.dataframe(
        display_df,
        hide_index=True,
        use_container_width=True
    )

    # ========================================================
    # 13. ENVIRONMENTAL ASSESSMENT
    # ========================================================

    st.divider()

    st.header("🌱 2. Environmental assessment")

    st.write(
        "Expected environmental impact per completed care episode."
    )

    st.bar_chart(
        df.set_index("Pathway")["Environmental impact"],
        y_label="kg CO₂e"
    )

    # --------------------------------------------------------
    # 13.1 Lowest Environmental Impact
    # --------------------------------------------------------

    eligible = df[df["Admissible"]]

    if not eligible.empty:

        best_env = eligible.loc[
            eligible["Environmental impact"].idxmin()
        ]

        st.success(
            f"Lowest illustrative environmental impact among "
            f"admissible pathways: {best_env['Pathway']} "
            f"({best_env['Environmental impact']:.2f} kg CO₂e)."
        )

    else:

        st.warning(
            "No pathway passed the simplified eligibility checks."
        )

    # ========================================================
    # 14. ECONOMIC ASSESSMENT
    # ========================================================

    st.divider()

    st.header("💶 3. Economic assessment")

    st.write(
        "Illustrative expected cost per completed care episode."
    )

    st.bar_chart(
        df.set_index("Pathway")["Economic cost"],
        y_label="Cost (€)"
    )

    # --------------------------------------------------------
    # 14.1 Lowest Economic Cost
    # --------------------------------------------------------

    if not eligible.empty:

        best_cost = eligible.loc[
            eligible["Economic cost"].idxmin()
        ]

        st.info(
            f"Lowest illustrative cost among admissible pathways: "
            f"{best_cost['Pathway']} "
            f"(€{best_cost['Economic cost']:.2f})."
        )

    # ========================================================
    # 15. SOCIAL AND CLINICAL ASSESSMENT
    # ========================================================

    st.divider()

    st.header("👥 4. Social and clinical assessment")

    st.write(
        "Clinical suitability and accessibility are eligibility "
        "checks. A low cost or environmental impact cannot "
        "override a failed clinical or access check."
    )

    # --------------------------------------------------------
    # 15.1 Individual Pathway Eligibility
    # --------------------------------------------------------

    for _, row in df.iterrows():

        with st.expander(row["Pathway"]):

            if row["Admissible"]:

                st.success(
                    "Passes the current simplified eligibility checks."
                )

            else:

                st.warning(
                    "Does not pass the current simplified eligibility checks."
                )

            # ------------------------------------------------
            # P1
            # ------------------------------------------------

            if row["Pathway"] == "P1 - Face-to-face":

                st.write(
                    "In-person assessment is the baseline pathway. "
                    "Its clinical suitability still depends on the "
                    "real clinical situation."
                )

            # ------------------------------------------------
            # P2
            # ------------------------------------------------

            elif row["Pathway"] == "P2 - Diagnostic-grade remote":

                st.write(
                    "Requires remote clinical suitability, "
                    "diagnostic-grade images, patient internet "
                    "and device access, language support and privacy."
                )

            # ------------------------------------------------
            # P3
            # ------------------------------------------------

            elif row["Pathway"] == "P3 - Smartphone remote":

                st.write(
                    "Requires remote clinical suitability, "
                    "suitable smartphone images, patient internet "
                    "and device access, language support and privacy."
                )

            # ------------------------------------------------
            # P4
            # ------------------------------------------------

            else:

                st.write(
                    "Requires remote clinical suitability, "
                    "trained image capture at an available assisted "
                    "site, language support and privacy."
                )

    # ========================================================
    # 16. DECISION SUMMARY
    # ========================================================

    st.divider()

    st.header("5. Decision summary")

    if eligible.empty:

        st.error(
            "No pathway passed the simplified eligibility checks. "
            "Clinical review is needed before comparing pathway options."
        )

    else:

        st.write(
            "The following pathways passed the current simplified "
            "eligibility checks:"
        )

        for name in eligible["Pathway"]:

            st.write(f"✓ {name}")

        st.info(
            "There is no single overall winner in this prototype. "
            "Environmental impact, economic cost and social/clinical "
            "eligibility are reported separately. A final decision "
            "requires clinical judgement and evidence-based parameters."
        )

    # ========================================================
    # 17. OVERALL TELEMEDICINE SUSTAINABILITY VERDICT
    # ========================================================

    st.divider()

    st.header("🌍 6. Overall sustainability verdict")

    baseline = df[
        df["Pathway"] == "P1 - Face-to-face"
    ].iloc[0]

    remote = df[
        df["Pathway"].str.startswith(("P2", "P3"))
    ]

    eligible_remote = remote[
        remote["Admissible"]
    ]

    st.caption(
        "P2 and P3 are telemedicine pathways. "
        "P4 is assessed separately as a hybrid pathway. "
        "P1 is the face-to-face baseline."
    )

    # --------------------------------------------------------
    # 17.1 No Eligible Telemedicine Pathway
    # --------------------------------------------------------

    if eligible_remote.empty:

        st.error(
            "TELEMEDICINE IS NOT CURRENTLY ADMISSIBLE. "
            "Neither remote pathway passed the simplified "
            "clinical and accessibility checks. Sustainability "
            "cannot override these checks."
        )

    else:

        # ----------------------------------------------------
        # 17.2 Both Environmental and Economic Improvement
        # ----------------------------------------------------

        both_better = eligible_remote[
            (
                eligible_remote["Environmental impact"]
                < baseline["Environmental impact"]
            )
            &
            (
                eligible_remote["Economic cost"]
                < baseline["Economic cost"]
            )
        ]

        # ----------------------------------------------------
        # 17.3 Identify Trade-Offs
        # ----------------------------------------------------

        trade_off = eligible_remote[

            (
                (
                    eligible_remote["Environmental impact"]
                    < baseline["Environmental impact"]
                )
                &
                (
                    eligible_remote["Economic cost"]
                    >= baseline["Economic cost"]
                )
            )

            |

            (
                (
                    eligible_remote["Environmental impact"]
                    >= baseline["Environmental impact"]
                )
                &
                (
                    eligible_remote["Economic cost"]
                    < baseline["Economic cost"]
                )
            )

        ]

        # ----------------------------------------------------
        # 17.4 Final Telemedicine Verdict
        # ----------------------------------------------------

        if not both_better.empty:

            st.success(
                "TELEMEDICINE IS POTENTIALLY MORE SUSTAINABLE "
                "UNDER THE CURRENT MODEL ASSUMPTIONS."
            )

            st.write(
                "At least one admissible telemedicine pathway "
                "has BOTH lower environmental impact and lower "
                "economic cost than face-to-face care."
            )

            st.write(
                "**Pathway(s) meeting both conditions:** "
                + ", ".join(
                    both_better["Pathway"].tolist()
                )
            )

        elif not trade_off.empty:

            st.warning(
                "MIXED SUSTAINABILITY RESULTS: "
                "Telemedicine has an advantage in one measured "
                "dimension but not both."
            )

            st.write(
                "The model cannot conclude that telemedicine "
                "is better overall based on the current "
                "environmental and economic indicators."
            )

        else:

            st.error(
                "TELEMEDICINE IS NOT MORE SUSTAINABLE "
                "UNDER THE CURRENT MODEL ASSUMPTIONS."
            )

            st.write(
                "No admissible telemedicine pathway has both "
                "lower environmental impact and lower economic "
                "cost than face-to-face care."
            )

    # ========================================================
    # 18. HYBRID PATHWAY ASSESSMENT
    # ========================================================

    st.divider()

    st.subheader("Hybrid pathway assessment")

    hybrid = df[
        df["Pathway"] == "P4 - Assisted hybrid"
    ].iloc[0]

    if not hybrid["Admissible"]:

        st.warning(
            "P4 hybrid care is not admissible under the "
            "current eligibility checks."
        )

    elif (
        hybrid["Environmental impact"]
        < baseline["Environmental impact"]

        and

        hybrid["Economic cost"]
        < baseline["Economic cost"]
    ):

        st.success(
            "P4 HYBRID CARE IS POTENTIALLY MORE SUSTAINABLE "
            "than face-to-face care on both measured indicators."
        )

    else:

        st.info(
            "P4 hybrid care does not have an advantage on "
            "both measured indicators compared with P1."
        )

    # ========================================================
    # 19. FINAL NUMERICAL COMPARISON
    # ========================================================

    st.divider()

    st.header("📊 7. Final numerical comparison")

    st.write(
        "The following charts display the calculated numerical "
        "results for all four pathways."
    )

    # --------------------------------------------------------
    # 19.1 Environmental Impact Chart
    # --------------------------------------------------------

    st.subheader("🌱 Environmental impact")

    env_chart = alt.Chart(df).mark_bar().encode(

        x=alt.X(
            "Pathway:N",
            sort=None,
            title="Care pathway",
            axis=alt.Axis(labelAngle=-25)
        ),

        y=alt.Y(
            "Environmental impact:Q",
            title="Impact (kg CO₂e)",
            scale=alt.Scale(zero=True)
        ),

        tooltip=[
            "Pathway",

            alt.Tooltip(
                "Environmental impact:Q",
                format=".3f",
                title="kg CO₂e"
            ),

            "Admissible"
        ]

    )

    env_labels = alt.Chart(df).mark_text(
        dy=-8,
        fontSize=12
    ).encode(

        x=alt.X(
            "Pathway:N",
            sort=None
        ),

        y=alt.Y(
            "Environmental impact:Q"
        ),

        text=alt.Text(
            "Environmental impact:Q",
            format=".2f"
        )

    )

    st.altair_chart(
        env_chart + env_labels,
        use_container_width=True
    )

    # --------------------------------------------------------
    # 19.2 Economic Cost Chart
    # --------------------------------------------------------

    st.subheader("💶 Economic cost")

    cost_chart = alt.Chart(df).mark_bar().encode(

        x=alt.X(
            "Pathway:N",
            sort=None,
            title="Care pathway",
            axis=alt.Axis(labelAngle=-25)
        ),

        y=alt.Y(
            "Economic cost:Q",
            title="Cost (€)",
            scale=alt.Scale(zero=True)
        ),

        tooltip=[
            "Pathway",

            alt.Tooltip(
                "Economic cost:Q",
                format=".2f",
                title="Cost (€)"
            ),

            "Admissible"
        ]

    )

    cost_labels = alt.Chart(df).mark_text(
        dy=-8,
        fontSize=12
    ).encode(

        x=alt.X(
            "Pathway:N",
            sort=None
        ),

        y=alt.Y(
            "Economic cost:Q"
        ),

        text=alt.Text(
            "Economic cost:Q",
            format=".2f"
        )

    )

    st.altair_chart(
        cost_chart + cost_labels,
        use_container_width=True
    )

    # ========================================================
    # 20. EXACT NUMERICAL VALUES AND DIFFERENCES
    # ========================================================

    st.subheader("📋 Numerical results against baseline")

    comparison = df.copy()

    # --------------------------------------------------------
    # 20.1 Environmental Percentage Change
    # --------------------------------------------------------

    if baseline["Environmental impact"] != 0:

        comparison["Environmental change (%)"] = (

            (
                comparison["Environmental impact"]
                - baseline["Environmental impact"]
            )

            / baseline["Environmental impact"]

            * 100

        )

    else:

        comparison["Environmental change (%)"] = 0

    # --------------------------------------------------------
    # 20.2 Economic Percentage Change
    # --------------------------------------------------------

    if baseline["Economic cost"] != 0:

        comparison["Economic change (%)"] = (

            (
                comparison["Economic cost"]
                - baseline["Economic cost"]
            )

            / baseline["Economic cost"]

            * 100

        )

    else:

        comparison["Economic change (%)"] = 0

    # --------------------------------------------------------
    # 20.3 Display Numerical Comparison
    # --------------------------------------------------------

    st.dataframe(

        comparison.style.format({

            "Environmental impact": "{:.3f} kg CO₂e",

            "Economic cost": "€{:.2f}",

            "Environmental change (%)": "{:+.1f}%",

            "Economic change (%)": "{:+.1f}%"

        }),

        hide_index=True,

        use_container_width=True

    )

    st.caption(
        "Negative percentage = lower impact or cost than P1. "
        "Positive percentage = higher impact or cost than P1. "
        "All results are per modelled care episode."
    )

    # ========================================================
    # 21. MODEL ASSUMPTIONS AND LIMITATIONS
    # ========================================================

    st.info(
        "Important: 'Potentially more sustainable' is a provisional "
        "two-indicator conclusion, not proof of complete sustainability. "
        "Social sustainability, clinical validation and full lifecycle "
        "environmental impacts still require further assessment."
    )

    with st.expander("Model assumptions and limitations"):

        st.write("""
        - All environmental and economic parameter values are illustrative.

        - The model uses simplified transport emission factors.

        - Digital infrastructure and device impacts are represented
          by simplified fixed values.

        - Conversion and technical failure are treated as independent
          events in the combined escalation probability.

        - The model does not yet include detailed caregiver burden,
          waiting time, privacy scoring, staff travel or full device
          life-cycle assessment.

        - Social and clinical checks are simplified eligibility gates,
          not validated clinical rules.

        - Results should not be used to make real patient-care decisions.
        """)

    # --------------------------------------------------------
    # 21.1 Application Footer
    # --------------------------------------------------------

    st.caption(
        "CarePath · Academic prototype · For hypothetical or "
        "anonymised scenario analysis only."
    )


# ============================================================
# 22. APPLICATION NAVIGATION
# ============================================================

# ------------------------------------------------------------
# 22.1 Authentication Check
# ------------------------------------------------------------

if not st.session_state.logged_in:

    show_auth_page()

else:

    # --------------------------------------------------------
    # 22.2 Account Information
    # --------------------------------------------------------

    st.sidebar.title("Account")

    st.sidebar.write(
        f"Logged in as: {st.session_state.user_email}"
    )

    # --------------------------------------------------------
    # 22.3 Navigation Menu
    # --------------------------------------------------------

    page_choice = st.sidebar.radio(
        "Navigation",
        [
            "Simulator",
            "Simulation History"
        ]
    )

    # --------------------------------------------------------
    # 22.4 Logout
    # --------------------------------------------------------

    if st.sidebar.button("Logout"):

        try:

            get_supabase().auth.sign_out()

        except Exception as e:

            st.error(
                f"Logout request failed: {e}"
            )

        finally:

            for key in [
                "logged_in",
                "user_id",
                "user_email",
                "supabase_client",
                "scenario",
                "results"
            ]:

                st.session_state.pop(
                    key,
                    None
                )

            st.session_state.page = "input"

            st.rerun()

    # --------------------------------------------------------
    # 22.5 Display Selected Page
    # --------------------------------------------------------

    if page_choice == "Simulation History":

        show_history_page()

    elif (
        st.session_state.page == "results"
        and st.session_state.results is not None
    ):

        show_results_page()

    else:

        show_input_page()


# ============================================================
# END OF STREAMLIT APPLICATION
# ============================================================
