from pathlib import Path

import pandas as pd
import streamlit as st


st.set_page_config(page_title="Sensor Temperature Dashboard", layout="wide")
st.title("Sensor Temperature Dashboard")

# 1. 读取数据：兼容你 GitHub 仓库中的两种文件位置
folder = Path(__file__).resolve().parent
csv_file = folder / "data" / "sensor_data.csv"

if not csv_file.is_file():
    csv_file = folder / "sensor_data.csv"

if not csv_file.is_file():
    st.info("Upload sensor_data.csv to display the dashboard.")
    csv_file = st.file_uploader("Choose sensor_data.csv", type="csv")
    if csv_file is None:
        st.stop()

df = pd.read_csv(csv_file, encoding="utf-8-sig")
df.columns = df.columns.str.strip()

columns = ["Timestamp", "Sensor_ID", "Temperature"]
if not set(columns).issubset(df.columns):
    st.error("The CSV must contain Timestamp, Sensor_ID and Temperature.")
    st.stop()

df = df[columns].copy()
df["Timestamp"] = pd.to_datetime(
    df["Timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce"
)
df["Temperature"] = pd.to_numeric(df["Temperature"], errors="coerce")
df = df.dropna(subset=columns).sort_values("Timestamp")
df["Sensor_ID"] = df["Sensor_ID"].astype(str)

if df.empty:
    st.warning("No valid temperature readings were found.")
    st.stop()

# 2. 左侧筛选
st.sidebar.header("Filters")

sensor_ids = sorted(df["Sensor_ID"].unique())
chosen_sensors = st.sidebar.multiselect(
    "Sensor ID", options=sensor_ids, default=sensor_ids
)

dates = df["Timestamp"].dt.date
first_day = dates.min()
last_day = dates.max()

period = st.sidebar.date_input(
    "Date range",
    value=(first_day, last_day),
    min_value=first_day,
    max_value=last_day,
)

if len(period) != 2:
    st.info("Select both a start date and an end date.")
    st.stop()

start, end = period
view = df[
    df["Sensor_ID"].isin(chosen_sensors) & dates.between(start, end)
].copy()

st.caption(
    f"Showing {len(view):,} of {len(df):,} readings · "
    f"{start:%d %b %Y} to {end:%d %b %Y}"
)

if view.empty:
    st.info("No readings match your filters. Try another sensor or date range.")
    st.stop()

# 3. 顶部统计
temp = view["Temperature"]
col1, col2, col3, col4 = st.columns(4)

col1.metric("Readings", f"{len(view):,}")
col2.metric("Average temperature", f"{temp.mean():.2f} °C")
col3.metric("Minimum temperature", f"{temp.min():.2f} °C")
col4.metric("Maximum temperature", f"{temp.max():.2f} °C")

st.markdown("---")

# 4. 四个可切换的标签页
overview, sensors, hourly, data = st.tabs(
    ["Overview", "Sensors", "Hourly summary", "Data"]
)

view["Hour"] = view["Timestamp"].dt.floor("h")

with overview:
    st.subheader("Temperature over time")
    st.write(
        f"The selected data contains {len(view):,} readings from "
        f"{view['Sensor_ID'].nunique()} sensor(s). The average temperature "
        f"is {temp.mean():.2f} °C. Each line shows the hourly average "
        "temperature recorded by one sensor."
    )

    trend = view.pivot_table(
        index="Hour",
        columns="Sensor_ID",
        values="Temperature",
        aggfunc="mean",
    )
    st.line_chart(trend)

with sensors:
    st.subheader("Average temperature by sensor (°C)")
    averages = view.groupby("Sensor_ID")["Temperature"].mean()
    st.bar_chart(averages)

with hourly:
    st.subheader("Hourly temperature summary")
    summary = view.groupby("Hour")["Temperature"].agg(
        ["count", "mean", "min", "max"]
    )
    summary.columns = [
        "Readings", "Average (°C)", "Minimum (°C)", "Maximum (°C)"
    ]
    st.dataframe(summary.round(2))

with data:
    st.subheader("Individual sensor readings")
    st.dataframe(view[columns].round({"Temperature": 2}))
