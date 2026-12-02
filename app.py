from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AutoSense", page_icon="🚗", layout="wide")
st.title("AutoSense – Smart Vehicle Health Monitoring")
st.caption("IoT & Cloud Computing | Simulated vehicle sensor readings")
st.info("Educational demo only. Thresholds are illustrative, not vehicle-specific safety limits. Battery readings simulate engine-off measurements.")

# Load data from the repository or an uploaded CSV.
columns = ["Vehicle_ID", "Model", "Battery_V", "Tire_PSI", "Engine_C", "Fuel_Percent"]
source = st.sidebar.file_uploader("Upload vehicle CSV", type=["csv"])
try:
    df = pd.read_csv(source if source is not None else Path(__file__).with_name("vehicles.csv"))
    if not set(columns).issubset(df.columns) or df.empty:
        raise ValueError("CSV must contain all six columns and at least one row.")
    df = df[columns].copy()
    for col in columns[2:]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    if df.isna().any().any() or df["Vehicle_ID"].duplicated().any():
        raise ValueError("Missing values or duplicate vehicle IDs.")
    for col, low, high in [("Battery_V",0,20),("Tire_PSI",0,100),("Engine_C",-50,200),("Fuel_Percent",0,100)]:
        if not df[col].between(low, high).all():
            raise ValueError(f"Invalid values in {col}.")
except Exception as exc:
    st.error(f"Cannot load CSV: {exc}")
    st.stop()

# Rule-based alerts and a simple demonstration score.
def alerts(row):
    issues = []
    if row.Battery_V < 12.4: issues.append("Low battery")
    if not 30 <= row.Tire_PSI <= 36: issues.append("Tire pressure")
    if row.Engine_C > 105: issues.append("High engine temperature")
    if row.Fuel_Percent < 20: issues.append("Low fuel")
    return issues

issues = df.apply(alerts, axis=1)
df["Alert_Count"] = issues.map(len)
df["Health_Score"] = 100 - 25 * df["Alert_Count"]
df["Status"] = df["Alert_Count"].map(lambda n: "Normal" if n == 0 else "Warning" if n == 1 else "Needs attention")
df["Alerts"] = issues.map(lambda x: ", ".join(x) if x else "None")

# Summary cards.
a,b,c,d = st.columns(4)
a.metric("Vehicles", len(df))
b.metric("Average battery", f'{df.Battery_V.mean():.2f} V')
c.metric("Average health score", f'{df.Health_Score.mean():.1f}/100')
d.metric("Vehicles with alerts", int((df.Alert_Count > 0).sum()))

# Interactive charts.
st.subheader("Fleet overview")
left,right = st.columns(2)
left.plotly_chart(px.bar(df, x="Vehicle_ID", y="Health_Score", color="Status", title="Vehicle health scores", range_y=[0,100]), use_container_width=True)
right.plotly_chart(px.pie(df, names="Status", title="Vehicle status distribution"), use_container_width=True)
metric = st.selectbox("Sensor measurement", columns[2:])
st.plotly_chart(px.bar(df, x="Vehicle_ID", y=metric, color="Status", title=f"Sensor readings: {metric}"), use_container_width=True)

# Search and filter the report.
st.subheader("Vehicle report")
query = st.text_input("Search vehicle ID or model")
status = st.selectbox("Filter status", ["All", "Normal", "Warning", "Needs attention"])
view = df[df.Vehicle_ID.astype(str).str.contains(query, case=False, regex=False) | df.Model.astype(str).str.contains(query, case=False, regex=False)]
if status != "All":
    view = view[view.Status == status]
st.dataframe(view, use_container_width=True, hide_index=True)
st.download_button("Download Vehicle Report CSV", df.to_csv(index=False).encode("utf-8"), "vehicle_report.csv", "text/csv")
with st.expander("How the system works"):
    st.write("CSV → Pandas → rule-based alerts and score → Plotly charts → Streamlit dashboard.")
    st.write("Health score = 100 − 25 × number of alerts. Each of four rules has equal weight. This is not an AI prediction or a validated diagnostic score.")
    st.write("Cloud service model: PaaS-style. Deployment context: Public Cloud when hosted on Streamlit Community Cloud. GitHub stores source code.")
