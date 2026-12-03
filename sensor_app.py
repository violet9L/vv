from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sensor Temperature Dashboard", layout="wide")
st.title("Sensor Temperature Dashboard")

# 读取课程数据。如果仓库中还没有 CSV，可以在网页上手动上传。
source = Path(__file__).parent / "data" / "sensor_data.csv"

if not source.is_file():
    source = st.file_uploader("Upload sensor_data.csv", type="csv")
    if source is None:
        st.stop()

df = pd.read_csv(source, dtype=str)
df.columns = df.columns.str.strip()

columns = ["Timestamp", "Sensor_ID", "Temperature"]
if not set(columns).issubset(df.columns):
    st.error("The CSV must contain Timestamp, Sensor_ID and Temperature.")
    st.stop()

df = df[columns].copy()
df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
df["Temperature"] = pd.to_numeric(df["Temperature"], errors="coerce")
df["Sensor_ID"] = df["Sensor_ID"].str.strip().replace("", pd.NA)
df = df.dropna().sort_values("Timestamp")

if df.empty:
    st.warning("No valid temperature readings were found.")
    st.stop()

# 左侧筛选栏
st.sidebar.header("Filters")

sensors = sorted(df["Sensor_ID"].unique())
selected_sensors = st.sidebar.multiselect(
    "Sensor ID",
    options=sensors,
    default=sensors,
)

dates = df["Timestamp"].dt.date
first_date = dates.min()
last_date = dates.max()

date_range = st.sidebar.date_input(
    "Date range",
    value=(first_date, last_date),
    min_value=first_date,
    max_value=last_date,
)

if len(date_range) != 2:
    st.info("Select both a start date and an end date.")
    st.stop()

start_date, end_date = date_range
filtered = df[
    df["Sensor_ID"].isin(selected_sensors)
    & dates.between(start_date, end_date)
]

st.caption(
    f"Showing {len(filtered):,} of {len(df):,} valid readings · "
    f"{start_date:%d %b %Y} to {end_date:%d %b %Y}"
)

if filtered.empty:
    st.info("No readings match your filters. Select a sensor or change the dates.")
    st.stop()

# 顶部四项统计，随左侧筛选条件更新
temperature = filtered["Temperature"]
count, average, lowest, highest = st.columns(4)

count.metric("Readings", f"{len(filtered):,}")
average.metric("Average temperature", f"{temperature.mean():.1f} °C")
lowest.metric("Minimum temperature", f"{temperature.min():.1f} °C")
highest.metric("Maximum temperature", f"{temperature.max():.1f} °C")

st.divider()

# 点击标签切换折线图、柱状图、每日汇总表或数据明细
overview, sensors_tab, daily, data = st.tabs(
    ["Overview", "Sensors", "Daily summary", "Data"]
)

with overview:
    st.subheader("Temperature over time")
    st.write(
        f"The selected data contains {len(filtered):,} temperature readings "
        f"from {filtered['Sensor_ID'].nunique()} sensor(s). "
        f"Temperatures range from {temperature.min():.1f} °C "
        f"to {temperature.max():.1f} °C. "
        "Each line shows how the temperature recorded by one sensor changes over time."
    )

    trend = filtered.pivot_table(
        index="Timestamp",
        columns="Sensor_ID",
        values="Temperature",
        aggfunc="mean",
    )
    st.line_chart(trend)

with sensors_tab:
    st.subheader("Average temperature by sensor (°C)")
    sensor_averages = filtered.groupby("Sensor_ID")["Temperature"].mean()
    st.bar_chart(sensor_averages)

with daily:
    st.subheader("Daily temperature summary")
    summary = (
        filtered.groupby(filtered["Timestamp"].dt.date)["Temperature"]
        .agg(["count", "mean", "min", "max"])
    )
    summary.index.name = "Date"
    summary.columns = ["Readings", "Average (°C)", "Minimum (°C)", "Maximum (°C)"]
    st.dataframe(summary.round(2), use_container_width=True)

with data:
    st.subheader("Temperature readings")
    st.dataframe(filtered, hide_index=True, use_container_width=True)
