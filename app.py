from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AutoSense – چاودێری ئۆتۆمبێل", page_icon="🚗", layout="wide")
st.markdown('''<style>
[data-testid="stMainBlockContainer"], [data-testid="stSidebarContent"] {direction: rtl; text-align: right;}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {direction: ltr;}
</style>''', unsafe_allow_html=True)
st.title("🚗 AutoSense – سیستەمی زیرەکی چاودێری دۆخی ئۆتۆمبێل")
st.caption("ئینتەرنێتی شتەکان و کلاود | داتای نموونەیی سێنسەرەکانی ئۆتۆمبێل")
st.info("تەنها بۆ مەبەستی فێرکاری. سنوورەکان نموونەیین و پێوەری فەرمی سەلامەتی ئۆتۆمبێل نین. داتای باتری بۆ دۆخی بزوێنەری کوژاوەیە.")

# ناوی ستوونەکان لە CSV بە ئینگلیزی دەمێننەوە بۆ گونجان لەگەڵ داتای پێشوو.
columns = ["Vehicle_ID", "Model", "Battery_V", "Tire_PSI", "Engine_C", "Fuel_Percent"]
labels = {"Vehicle_ID":"ژمارەی ئۆتۆمبێل", "Model":"مۆدێل", "Battery_V":"ڤۆڵتی باتری (V)", "Tire_PSI":"فشاری تایەر (PSI)", "Engine_C":"گەرمی بزوێنەر (°C)", "Fuel_Percent":"ئاستی بەنزین (%)", "Alert_Count":"ژمارەی ئاگادارکردنەوەکان", "Health_Score":"نمرەی دۆخ", "Status":"دۆخ", "Alerts":"ئاگادارکردنەوەکان"}
normal, warning, attention = "ئاسایی", "ئاگادارکردنەوە", "پێویستی بە پشکنین"
colors = {normal:"#22c55e", warning:"#eab308", attention:"#ef4444"}
source = st.sidebar.file_uploader("بارکردنی فایلی CSV ـی ئۆتۆمبێل", type=["csv"])
try:
    df = pd.read_csv(source if source is not None else Path(__file__).with_name("vehicles.csv"))
    if not set(columns).issubset(df.columns) or df.empty:
        raise ValueError("فایلی CSV دەبێت هەموو شەش ستوونەکە و لانیکەم یەک ڕیز هەبێت.")
    df = df[columns].copy()
    for col in columns[2:]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    if df.isna().any().any() or df["Vehicle_ID"].duplicated().any():
        raise ValueError("داتای بەتاڵ یان ژمارەی ئۆتۆمبێلی دووبارە هەیە.")
    for col, low, high in [("Battery_V",0,20),("Tire_PSI",0,100),("Engine_C",-50,200),("Fuel_Percent",0,100)]:
        if not df[col].between(low, high).all():
            raise ValueError(f"بەهای نادروست لە ستوونی {labels[col]}.")
except Exception as exc:
    st.error(f"نەتوانرا فایلەکە بخوێندرێتەوە: {exc}")
    st.stop()

# چوار مەرجی پشکنین و هەمان یاسای نمرەی دۆخ.
def alerts(row):
    issues = []
    if row.Battery_V < 12.4: issues.append("ڤۆڵتی باتری نزمە")
    if not 30 <= row.Tire_PSI <= 36: issues.append("فشاری تایەر نائاساییە")
    if row.Engine_C > 105: issues.append("گەرمی بزوێنەر بەرزە")
    if row.Fuel_Percent < 20: issues.append("بەنزین کەمە")
    return issues

issues = df.apply(alerts, axis=1)
df["Alert_Count"] = issues.map(len)
df["Health_Score"] = 100 - 25 * df["Alert_Count"]
df["Status"] = df["Alert_Count"].map(lambda n: normal if n == 0 else warning if n == 1 else attention)
df["Alerts"] = issues.map(lambda x: "، ".join(x) if x else "هیچ")

# پوختەی زانیارییەکان.
a,b,c,d = st.columns(4)
a.metric("ژمارەی ئۆتۆمبێلەکان", len(df))
b.metric("تێکڕای ڤۆڵتی باتری", f'{df.Battery_V.mean():.2f} V')
c.metric("تێکڕای نمرەی دۆخ", f'{df.Health_Score.mean():.1f}/100')
d.metric("ئۆتۆمبێلە ئاگادارکراوەکان", int((df.Alert_Count > 0).sum()))

# گرافەکان بە ڕەنگی جێگیر بەپێی دۆخ.
st.subheader("پوختەی دۆخی ئۆتۆمبێلەکان")
left,right = st.columns(2)
left.plotly_chart(px.bar(df, x="Vehicle_ID", y="Health_Score", color="Status", title="نمرەی دۆخی ئۆتۆمبێلەکان", range_y=[0,100], labels=labels, color_discrete_map=colors), use_container_width=True)
fig = px.pie(df, names="Status", color="Status", title="دابەشبوونی دۆخی ئۆتۆمبێلەکان", labels=labels, color_discrete_map=colors)
fig.update_traces(hovertemplate="%{label}: %{value}<extra></extra>")
right.plotly_chart(fig, use_container_width=True)
metric = st.selectbox("هەڵبژاردنی پێوانەی سێنسەر", columns[2:], format_func=lambda col: labels[col])
st.plotly_chart(px.bar(df, x="Vehicle_ID", y=metric, color="Status", title=f"پێوانەی سێنسەر: {labels[metric]}", labels=labels, color_discrete_map=colors), use_container_width=True)

# گەڕان و فلتەرکردن.
st.subheader("ڕاپۆرتی ئۆتۆمبێلەکان")
query = st.text_input("گەڕان بە ژمارە یان مۆدێلی ئۆتۆمبێل", placeholder="V003 / Car C")
status = st.selectbox("فلتەرکردن بەپێی دۆخ", ["هەموو", normal, warning, attention])
view = df[df.Vehicle_ID.astype(str).str.contains(query, case=False, regex=False) | df.Model.astype(str).str.contains(query, case=False, regex=False)]
if status != "هەموو":
    view = view[view.Status == status]
st.dataframe(view.rename(columns=labels), use_container_width=True, hide_index=True)
# ڕاپۆرتی تەواو بە ناونیشانی کوردی و کۆدکردنی گونجاو بۆ Excel.
st.download_button("داگرتنی ڕاپۆرتی تەواوی ئۆتۆمبێلەکان (CSV)", df.rename(columns=labels).to_csv(index=False).encode("utf-8-sig"), "vehicle_report.csv", "text/csv")
with st.expander("سیستەمەکە چۆن کار دەکات؟"):
    st.write("داتای CSV، شیکردنەوە بە Pandas، پشکنینی مەرجەکان، حیسابکردنی نمرە، دروستکردنی گراف بە Plotly و پیشاندانی ئەنجام بە Streamlit.")
    st.write("نمرەی دۆخ = ١٠٠ کەمکردنەوەی (٢٥ × ژمارەی ئاگادارکردنەوەکان). هەر چوار مەرجەکە هەمان گرنگییان هەیە. ئەمە پێشبینی زیرەکی دەستکرد یان پێوەری پشتڕاستکراوەی دەستنیشانکردنی کێشەی ئۆتۆمبێل نییە.")
    st.write("جۆری خزمەتگوزاری کلاود: PaaS. جۆری کلاود: Public Cloud لە کاتی بڵاوکردنەوە لە Streamlit Community Cloud. GitHub کۆدی سەرچاوە هەڵدەگرێت.")
