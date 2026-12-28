import streamlit as st
import pandas as pd
import altair as alt
# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Teledermatology Sustainability Simulator",
    page_icon="🏥",
    layout="wide"
)

# =====================================================
# DESIGN
# =====================================================

st.markdown("""
<style>
    .main {background-color: #f7f9fc;}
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
    .hero h1 {color: white; margin-bottom: 8px;}
    .hero p {color: #e4f2f3;}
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

# =====================================================
# SESSION STATE
# =====================================================

if "page" not in st.session_state:
    st.session_state.page = "input"

if "scenario" not in st.session_state:
    st.session_state.scenario = None

if "results" not in st.session_state:
    st.session_state.results = None


# =====================================================
# CALCULATION FUNCTION
# =====================================================

def calculate_results(x):

    # Illustrative transport emission factors:
    # kg CO2e per passenger-km
    emission_factors = {
        "Car": 0.1255,
        "Bus": 0.08,
        "Train": 0.04,
        "Walking / Cycling": 0.0
    }

    ef = emission_factors[x["transport"]]

    # Illustrative economic assumptions
    travel_cost_km = 0.25
    staff_cost_min = 0.50

    # Illustrative environmental assumptions
    clinic_energy = 0.50
    remote_digital = 0.15
    hybrid_digital = 0.12
    assisted_site_energy = 0.20

    # Basic face-to-face pathway
    p1_env = x["distance"] * ef + clinic_energy

    p1_cost = (
        x["distance"] * travel_cost_km
        + x["staff_time"] * staff_cost_min
    )

    staff_cost = x["staff_time"] * staff_cost_min

    # Combined probability of escalation:
    # either technical failure or conversion to in-person.
    def escalation(conv, failure):
        return 1 - (1 - conv) * (1 - failure)

    # Remote pathways
    p2_escalation = escalation(
        x["p2_conversion"], x["p2_failure"]
    )

    p3_escalation = escalation(
        x["p3_conversion"], x["p3_failure"]
    )

    p2_env = remote_digital + p2_escalation * p1_env
    p3_env = remote_digital + 0.05 + p3_escalation * p1_env

    p2_cost = (
        staff_cost + 1.00
        + p2_escalation * p1_cost
    )

    p3_cost = (
        staff_cost + 0.50 + 0.25
        + p3_escalation * p1_cost
    )

    # Hybrid pathway:
    # travel to a nearby assisted capture site,
    # followed by remote specialist review.
    p4_escalation = escalation(
        x["p4_conversion"], x["p4_failure"]
    )

    p4_env = (
        x["local_distance"] * ef
        + assisted_site_energy
        + hybrid_digital
        + p4_escalation * p1_env
    )

    p4_cost = (
        x["local_distance"] * travel_cost_km
        + staff_cost + 0.75
        + p4_escalation * p1_cost
    )

    # -------------------------------------------------
    # CLINICAL AND ACCESSIBILITY ELIGIBILITY
    # -------------------------------------------------

    common_clinical = (
        x["remote_suitable"] == "Yes"
        and x["physical_exam"] == "No"
    )

    common_support = (
        x["language_support"] == "Yes"
        and x["privacy"] == "Yes"
    )

    p1_eligible = True

    p2_eligible = (
        common_clinical
        and x["diagnostic_images"] == "Yes"
        and x["internet"] == "Yes"
        and x["device"] == "Yes"
        and common_support
    )

    p3_eligible = (
        common_clinical
        and x["smartphone_images"] == "Yes"
        and x["internet"] == "Yes"
        and x["device"] == "Yes"
        and common_support
    )

    p4_eligible = (
        common_clinical
        and x["trained_capture"] == "Yes"
        and x["assisted_site"] == "Yes"
        and common_support
    )

    # -------------------------------------------------
    # RESULTS TABLE
    # -------------------------------------------------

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


# =====================================================
# SCREEN 1: INPUT PAGE
# =====================================================

def show_input_page():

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
        "or anonymised scenario information. Do not enter patient names "
        "or identifying information."
    )

    st.progress(0.25, text="Step 1 of 2 · Scenario information")

    st.header("Scenario information")
    st.write(
        "Complete the sections below. Your inputs will be collected "
        "together before the results page is displayed."
    )

    with st.form("scenario_form"):

        # ---------------------------------------------
        # SECTION 1
        # ---------------------------------------------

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
                ["Car", "Bus", "Train", "Walking / Cycling"]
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

        # ---------------------------------------------
        # SECTION 2
        # ---------------------------------------------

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

        # ---------------------------------------------
        # SECTION 3
        # ---------------------------------------------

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

        # ---------------------------------------------
        # SECTION 4
        # ---------------------------------------------

        st.subheader("⚙️ 4. Model parameters")

        st.caption(
            "These are scenario assumptions. They can be changed "
            "to test different situations."
        )

        consultation_time = st.number_input(
            "Consultation duration (minutes)",
            min_value=5,
            max_value=120,
            value=20
        )

        staff_time = st.number_input(
            "Total staff time per pathway episode (minutes)",
            min_value=5,
            max_value=180,
            value=25
        )

        st.markdown("**P2 – Diagnostic-grade remote pathway**")

        col1, col2 = st.columns(2)

        with col1:
            p2_conversion = st.slider(
                "P2 conversion to in-person (%)",
                0, 100, 15
            )

        with col2:
            p2_failure = st.slider(
                "P2 technical failure (%)",
                0, 100, 5
            )

        st.markdown("**P3 – Smartphone remote pathway**")

        col1, col2 = st.columns(2)

        with col1:
            p3_conversion = st.slider(
                "P3 conversion to in-person (%)",
                0, 100, 20
            )

        with col2:
            p3_failure = st.slider(
                "P3 technical failure (%)",
                0, 100, 10
            )

        st.markdown("**P4 – Assisted hybrid pathway**")

        col1, col2 = st.columns(2)

        with col1:
            p4_conversion = st.slider(
                "P4 conversion to in-person (%)",
                0, 100, 10
            )

        with col2:
            p4_failure = st.slider(
                "P4 technical failure (%)",
                0, 100, 5
            )

        st.divider()

        submitted = st.form_submit_button(
            "Calculate results →",
            type="primary",
            use_container_width=True
        )

    # ---------------------------------------------
    # FORM SUBMISSION
    # ---------------------------------------------

    if submitted:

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
            "consultation_time": consultation_time,
            "staff_time": staff_time,
            "p2_conversion": p2_conversion / 100,
            "p2_failure": p2_failure / 100,
            "p3_conversion": p3_conversion / 100,
            "p3_failure": p3_failure / 100,
            "p4_conversion": p4_conversion / 100,
            "p4_failure": p4_failure / 100
        }

        st.session_state.scenario = scenario
        st.session_state.results = calculate_results(scenario)
        st.session_state.page = "results"
        st.rerun()


# =====================================================
# SCREEN 2: RESULTS PAGE
# =====================================================

def show_results_page():

    x = st.session_state.scenario
    df = st.session_state.results

    st.markdown("""
    <div class="hero">
        <h1>📊 Your Simulation Results</h1>
        <p>
        Four care pathways compared using your submitted scenario.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.progress(1.0, text="Step 2 of 2 · Results and comparison")

    if st.button("← Edit scenario inputs"):
        st.session_state.page = "input"
        st.rerun()

    st.divider()

    # ---------------------------------------------
    # OVERVIEW
    # ---------------------------------------------

    st.header("1. Pathway comparison")

    st.caption(
        "All figures are illustrative model outputs, not measured "
        "hospital data."
    )

    display_df = df.copy()

    display_df["Environmental impact"] = display_df[
        "Environmental impact"
    ].map(lambda v: f"{v:.2f} kg CO₂e")

    display_df["Economic cost"] = display_df[
        "Economic cost"
    ].map(lambda v: f"€{v:.2f}")

    display_df["Admissible"] = display_df[
        "Admissible"
    ].map(lambda v: "Yes" if v else "No")

    st.dataframe(
        display_df,
        hide_index=True,
        use_container_width=True
    )

    # ---------------------------------------------
    # ENVIRONMENTAL
    # ---------------------------------------------

    st.divider()
    st.header("🌱 2. Environmental assessment")

    st.write(
        "Expected environmental impact per completed care episode."
    )

    st.bar_chart(
        df.set_index("Pathway")["Environmental impact"],
        y_label="kg CO₂e"
    )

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

    # ---------------------------------------------
    # ECONOMIC
    # ---------------------------------------------

    st.divider()
    st.header("💶 3. Economic assessment")

    st.write("Illustrative expected cost per completed care episode.")

    st.bar_chart(
        df.set_index("Pathway")["Economic cost"],
        y_label="Cost (€)"
    )

    if not eligible.empty:
        best_cost = eligible.loc[
            eligible["Economic cost"].idxmin()
        ]

        st.info(
            f"Lowest illustrative cost among admissible pathways: "
            f"{best_cost['Pathway']} "
            f"(€{best_cost['Economic cost']:.2f})."
        )

    # ---------------------------------------------
    # SOCIAL AND CLINICAL
    # ---------------------------------------------

    st.divider()
    st.header("👥 4. Social and clinical assessment")

    st.write(
        "Clinical suitability and accessibility are eligibility "
        "checks. A low cost or environmental impact cannot override "
        "a failed clinical or access check."
    )

    for _, r in df.iterrows():

        with st.expander(r["Pathway"]):

            if r["Admissible"]:
                st.success(
                    "Passes the current simplified eligibility checks."
                )
            else:
                st.warning(
                    "Does not pass the current simplified eligibility checks."
                )

            if r["Pathway"] == "P1 - Face-to-face":
                st.write(
                    "In-person assessment is the baseline pathway. "
                    "Its clinical suitability still depends on the "
                    "real clinical situation."
                )

            elif r["Pathway"] == "P2 - Diagnostic-grade remote":
                st.write(
                    "Requires remote clinical suitability, diagnostic-grade "
                    "images, patient internet and device access, language "
                    "support and privacy."
                )

            elif r["Pathway"] == "P3 - Smartphone remote":
                st.write(
                    "Requires remote clinical suitability, suitable "
                    "smartphone images, patient internet and device access, "
                    "language support and privacy."
                )

            else:
                st.write(
                    "Requires remote clinical suitability, trained image "
                    "capture at an available assisted site, language "
                    "support and privacy."
                )

    # ---------------------------------------------
    # DECISION SUMMARY
    # ---------------------------------------------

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

    
    # ---------------------------------------------
    # OVERALL SUSTAINABILITY VERDICT
    # ---------------------------------------------

    st.divider()
    st.header("🌍 6. Overall sustainability verdict")

    baseline = df[df["Pathway"] == "P1 - Face-to-face"].iloc[0]

    remote = df[
        df["Pathway"].str.startswith(("P2", "P3"))
    ]

    eligible_remote = remote[remote["Admissible"]]

    st.caption(
        "P2 and P3 are telemedicine pathways. P4 is assessed "
        "separately as a hybrid pathway. P1 is the face-to-face baseline."
    )

    if eligible_remote.empty:

        st.error(
            "TELEMEDICINE IS NOT CURRENTLY ADMISSIBLE. "
            "Neither remote pathway passed the simplified "
            "clinical and accessibility checks. Sustainability "
            "cannot override these checks."
        )

    else:

        both_better = eligible_remote[
            (eligible_remote["Environmental impact"]
             < baseline["Environmental impact"])
            &
            (eligible_remote["Economic cost"]
             < baseline["Economic cost"])
        ]

        trade_off = eligible_remote[
            (
                (eligible_remote["Environmental impact"]
                 < baseline["Environmental impact"])
                &
                (eligible_remote["Economic cost"]
                 >= baseline["Economic cost"])
            )
            |
            (
                (eligible_remote["Environmental impact"]
                 >= baseline["Environmental impact"])
                &
                (eligible_remote["Economic cost"]
                 < baseline["Economic cost"])
            )
        ]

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
                + ", ".join(both_better["Pathway"].tolist())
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

    # ---------------------------------------------
    # HYBRID PATHWAY VERDICT
    # ---------------------------------------------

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
        and hybrid["Economic cost"]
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

    # ---------------------------------------------
    # FINAL NUMERICAL COMPARISON
    # ---------------------------------------------

    st.divider()
    st.header("📊 7. Final numerical comparison")

    st.write(
        "The following charts display the calculated numerical "
        "results for all four pathways."
    )

    # Environmental chart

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
        x=alt.X("Pathway:N", sort=None),
        y=alt.Y("Environmental impact:Q"),
        text=alt.Text("Environmental impact:Q", format=".2f")
    )

    st.altair_chart(
        env_chart + env_labels,
        use_container_width=True
    )

    # Economic chart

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
        x=alt.X("Pathway:N", sort=None),
        y=alt.Y("Economic cost:Q"),
        text=alt.Text("Economic cost:Q", format=".2f")
    )

    st.altair_chart(
        cost_chart + cost_labels,
        use_container_width=True
    )

    # ---------------------------------------------
    # EXACT NUMERICAL VALUES AND DIFFERENCES
    # ---------------------------------------------

    st.subheader("📋 Numerical results against baseline")

    comparison = df.copy()

    comparison["Environmental change (%)"] = (
        (comparison["Environmental impact"]
         - baseline["Environmental impact"])
        / baseline["Environmental impact"] * 100
        if baseline["Environmental impact"] != 0
        else 0
    )

    comparison["Economic change (%)"] = (
        (comparison["Economic cost"]
         - baseline["Economic cost"])
        / baseline["Economic cost"] * 100
        if baseline["Economic cost"] != 0
        else 0
    )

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

    st.info(
        "Important: 'Potentially more sustainable' is a provisional "
        "two-indicator conclusion, not proof of complete sustainability. "
        "Social sustainability, clinical validation and full lifecycle "
        "environmental impacts still require further assessment."
    )

    # ---------------------------------------------
    # MODEL LIMITATIONS
    # ---------------------------------------------

    with st.expander("Model assumptions and limitations"):

        st.write("""
        - All environmental and economic parameter values are illustrative.
        - The model uses simplified transport emission factors.
        - Digital infrastructure and device impacts are represented by
          simplified fixed values.
        - Conversion and technical failure are treated as independent
          events in the combined escalation probability.
        - The model does not yet include detailed caregiver burden,
          waiting time, privacy scoring, staff travel or full device
          life-cycle assessment.
        - Social and clinical checks are simplified eligibility gates,
          not validated clinical rules.
        - Results should not be used to make real patient-care decisions.
        """)

    st.caption(
        "CarePath · Academic prototype · For hypothetical or anonymised "
        "scenario analysis only."
    )


# =====================================================
# DISPLAY THE CORRECT SCREEN
# =====================================================

if st.session_state.page == "input":
    show_input_page()
else:
    show_results_page()
