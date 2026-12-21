import streamlit as st
import joblib
import pandas as pd
from utils.inspection import VIEWS, inspect_design, reference

st.set_page_config(
    page_title="AI Patch Antenna Designer",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>

.stApp{
    background:#f5f6fa;
}

/* Remove Streamlit header */
header{
    visibility:hidden;
}

footer{
    visibility:hidden;
}

/* Main container */
.block-container{
    padding-top:2rem;
    padding-bottom:2rem;
    max-width:1200px;
}

/* Title */
h1{
    text-align:center;
    color:#2d3748;
    font-size:42px;
    font-weight:800;
}

h2,h3{
    color:#374151;
}

/* Input Labels */
label{
    font-weight:600 !important;
    color:#374151 !important;
}

/* Input Boxes */
.stNumberInput input{
    border-radius:12px;
    border:2px solid #d1d5db;
}

.stSelectbox div[data-baseweb="select"]{
    border-radius:12px;
}

/* Button */
.stButton>button{

    width:100%;
    height:55px;

    border:none;
    border-radius:12px;

    background:linear-gradient(
    90deg,
    #d4af37,
    #f4d03f
    );

    color:black;

    font-size:18px;
    font-weight:bold;

    transition:0.3s;
}

.stButton>button:hover{

    transform:scale(1.02);

    box-shadow:0 8px 25px rgba(212,175,55,.35);

}

/* Success */
.stSuccess{

    border-radius:12px;

}

/* Horizontal Line */
hr{

    border:1px solid #e5e7eb;

}

/* Metric Style */
.metric-card{

background:white;

padding:20px;

border-radius:15px;

text-align:center;

border:1px solid #ececec;

box-shadow:0 5px 20px rgba(0,0,0,.05);

margin-bottom:15px;

}

.metric-title{

font-size:18px;

color:#6b7280;

}

.metric-value{

font-size:28px;

font-weight:700;

color:#d4af37;

}

/* Summary Card */

.summary{

background:white;

padding:20px;

border-radius:15px;

box-shadow:0 5px 18px rgba(0,0,0,.05);

border:1px solid #ececec;

margin-top:10px;

}

</style>
""",
    unsafe_allow_html=True,
)

model = joblib.load("antenna_model.pkl")

st.markdown(
    """
<h1>📡 AI Patch Antenna Designer</h1>
<p style='text-align:center;
color:gray;
font-size:18px;'>

Intelligent Microstrip Patch Antenna Design using Machine Learning

</p>
""",
    unsafe_allow_html=True,
)

frequency = st.number_input(
    "Center Frequency (GHz)", min_value=1.0, max_value=20.0, value=9.5
)

material = st.selectbox(
    "Substrate Material", ["FR4", "Rogers 4003C", "Rogers RT5880", "Custom"]
)

er = st.number_input("Dielectric Constant (εr)", value=4.4)

height = st.number_input("Substrate Height (mm)", value=1.6)

loss = st.number_input("Loss Tangent", value=0.02, format="%.4f")

copper = st.number_input("Copper Thickness (mm)", value=0.035, format="%.3f")


inputs = (frequency, material, er, height, loss, copper)
if er < 1 or height <= 0 or copper <= 0 or loss < 0:
    st.error("Use εr ≥ 1, positive thicknesses and nonnegative loss.")
    st.stop()

if not (
    1 <= frequency <= 10
    and 2.2 <= er <= 10.2
    and 0.8 <= height <= 3.2
    and 0.0009 <= loss <= 0.03
    and copper in (0.017, 0.035, 0.07)
):
    st.warning(
        "Outside generated training data. Check predictions carefully. "
        "Training covers 1–10 GHz, εr 2.2–10.2, height 0.8–3.2 mm, "
        "loss 0.0009–0.03 and copper 17, 35 or 70 µm."
    )

if st.button("Generate Dimensions"):
    input_df = pd.DataFrame(
        {
            "Frequency_GHz": [frequency],
            "Dielectric_Constant": [er],
            "Height_mm": [height],
            "Loss_Tangent": [loss],
            "Copper_Thickness_mm": [copper],
        }
    )
    st.session_state.design = (inputs, tuple(map(float, model.predict(input_df)[0])))

if "design" not in st.session_state:
    st.stop()
saved, dims = st.session_state.design
if inputs != saved:
    st.info("Inputs changed. Generate dimensions again to update the design.")
    st.stop()

st.subheader("Antenna geometry")
st.caption(
    f"{material}  ·  {frequency:g} GHz  ·  εr {er:g}  ·  "
    f"{height:g} mm substrate  ·  {copper*1000:g} µm copper per side"
)
names = ["Patch width", "Patch length", "Ground width", "Ground length"]
for col, name, value in zip(st.columns(4), names, dims):
    col.metric(name, f"{value:.2f} mm")

left, right = st.columns([3, 1])
with right:
    view = st.selectbox("Camera", list(VIEWS))
    if st.button("Reset camera"):
        st.session_state.reset = st.session_state.get("reset", 0) + 1
    gap = st.slider("Layer separation (%)", 0, 100, 0)
    scale = st.selectbox("Vertical scale", [1, 5, 10], format_func=lambda n: f"{n}×")
    measures = st.checkbox("Dimensions", True)
    transparent = st.checkbox("Transparent substrate")
    if gap or scale != 1:
        st.caption("Display adjusted. Labels show physical dimensions.")
with left:
    try:
        fig = inspect_design(
            dims,
            height,
            copper,
            view,
            gap,
            scale,
            measures,
            transparent,
            st.session_state.get("reset", 0),
        )
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    st.plotly_chart(fig, use_container_width=True, theme=None)
    st.caption(
        "Click legend entries to hide layers. Feed width is illustrative "
        "(8% of patch width). Impedance matching has not been verified."
    )

w, length, gw, gl = dims
st.caption(
    f"Patch area {w*length:.2f} mm²  ·  Board coverage "
    f"{100*w*length/(gw*gl):.1f}%  ·  Total thickness {height+2*copper:g} mm"
)
with st.expander("Compare with analytical dimensions"):
    baseline = reference(frequency, er, height)
    if min(baseline) <= 0:
        st.warning("Analytical geometry is invalid for these inputs.")
    else:
        comparison = pd.DataFrame(
            {
                "Dimension": names,
                "AI (mm)": dims,
                "Formula (mm)": baseline,
                "Deviation (%)": [100 * abs(a - b) / b for a, b in zip(dims, baseline)],
            }
        )
        st.table(comparison.round(3))
        st.download_button(
            "Download comparison",
            comparison.to_csv(index=False),
            "dimensions.csv",
            "text/csv",
        )
    st.caption(
        "These are the dataset generation equations. Agreement does not "
        "validate real-world RF performance. Loss and copper thickness "
        "do not enter these equations."
    )
