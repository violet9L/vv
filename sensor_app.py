from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st


# 生成传感器对比表，每个传感器一行
def comparison_table(data):
    table = (
        data.groupby("Sensor_ID")["Temperature"]
        .agg(["count", "mean", "min", "max"])
    )
    table.columns = ["Readings", "Average (°C)", "Minimum (°C)", "Maximum (°C)"]
    table.index = "Sensor " + table.index.astype(str)
    table.index.name = "Sensor"
    return table


# 设置表格样式，仅高亮选中数据里的最高温度
def show_table(table):
    css = """
    <style>
    .sensor-table {
        width: 100%; border-collapse: collapse;
        font: 15px Arial, sans-serif; color: #193446;
    }
    .sensor-table th, .sensor-table td {
        padding: 12px; text-align: right; border-bottom: 1px solid #dce7ea;
    }
    .sensor-table thead {background: #164e63; color: white;}
    .sensor-table th:first-child {text-align: left;}
    .sensor-table tbody tr {background: white;}
    .sensor-table tbody tr:nth-child(even) {background: #f1f7f8;}
    .sensor-table td.peak {background: #ffe5b4; font-weight: bold;}
    </style>
    """
    headers = "".join(
        f"<th>{escape(col)}</th>" for col in ["Sensor", *table.columns]
    )
    rows = []
    peak = table["Maximum (°C)"].max()

    for sensor, count, avg, low, high in table.itertuples():
        mark = "peak" if high == peak else ""
        rows.append(
            f"<tr><th>{escape(sensor)}</th><td>{count}</td>"
            f"<td>{avg:.2f}</td><td>{low:.2f}</td>"
            f"<td class='{mark}'>{high:.2f}</td></tr>"
        )

    return (
        css + "<div style='overflow-x:auto'><table class='sensor-table'>"
        f"<thead><tr>{headers}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


st.set_page_config(page_title="Sensor Temperature Dashboard", layout="wide")
st.title("Sensor Temperature Dashboard")

# 1. 读取数据，兼容 data 文件夹和仓库首页两种位置
folder = Path(__file__).resolve().parent
source = folder / "data" / "sensor_data.csv"

if not source.is_file():
    source = folder / "sensor_data.csv"

if not source.is_file():
    source = st.file_uploader("Upload sensor_data.csv", type="csv")
    if source is None:
        st.stop()

df = pd.read_csv(source, encoding="utf-8-sig")
df.columns = df.columns.str.strip()

fields = ["Timestamp", "Sensor_ID", "Temperature"]
if not set(fields).issubset(df.columns):
    st.error("Expected columns: Timestamp, Sensor_ID and Temperature.")
    st.stop()

df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
df["Temperature"] = pd.to_numeric(df["Temperature"], errors="coerce")
df = df.dropna(subset=fields).sort_values("Timestamp")

if df.empty:
    st.info("No valid readings were found.")
    st.stop()

# 2. 左侧筛选栏，控制全部标签页
st.sidebar.header("Filters")

ids = sorted(df["Sensor_ID"].unique())
sensors = st.sidebar.multiselect("Sensor ID", ids, default=ids)

dates = df["Timestamp"].dt.date
period = st.sidebar.date_input(
    "Date range",
    value=(dates.min(), dates.max()),
    min_value=dates.min(),
    max_value=dates.max(),
)

if len(period) != 2:
    st.info("Choose a start date and an end date.")
    st.stop()

view = df[df["Sensor_ID"].isin(sensors) & dates.between(*period)].copy()

if view.empty:
    st.info("No readings match your filters.")
    st.stop()

# 3. 顶部统计
st.caption(
    f"Showing {len(view):,} of {len(df):,} readings · "
    f"{period[0]} to {period[1]}"
)

temp = view["Temperature"]
a, b, c, d = st.columns(4)
a.metric("Readings", f"{len(view):,}")
b.metric("Average", f"{temp.mean():.2f} °C")
c.metric("Minimum", f"{temp.min():.2f} °C")
d.metric("Maximum", f"{temp.max():.2f} °C")

# 4. 可切换标签页
overview, compare, detail, raw = st.tabs(
    ["Overview", "Sensor comparison", "Sensor detail", "Raw data"]
)

view["Hour"] = view["Timestamp"].dt.floor("h")
summary = comparison_table(view)

# 总览：一段英文数据说明 + 所选读数的每小时平均温度
with overview:
    st.subheader("Hourly temperature trend")
    peak = view.loc[temp.idxmax()]

    st.write(
        f"The selected readings cover {view['Sensor_ID'].nunique()} sensors. "
        f"Their average temperature was {temp.mean():.2f} °C. "
        f"The highest individual reading was {peak['Temperature']:.2f} °C, "
        f"recorded by Sensor {peak['Sensor_ID']} at "
        f"{peak['Timestamp']:%H:%M on %d %b %Y}."
    )

    hourly_average = view.groupby("Hour")["Temperature"].mean()
    st.line_chart(hourly_average.rename("Hourly average (°C)"))

# 对比：用表格查具体数值，用柱状图比较平均温度
with compare:
    st.subheader("Sensor temperature comparison")
    st.caption("One row per sensor. Amber marks the highest individual reading.")
    st.markdown(show_table(summary), unsafe_allow_html=True)

    st.subheader("Average temperature by sensor (°C)")
    st.bar_chart(summary["Average (°C)"])

# 详情：选择一台传感器，查看它每个小时的读数数量和温度
with detail:
    sensor = st.selectbox("Explore a sensor", sorted(view["Sensor_ID"].unique()))
    one_sensor = view[view["Sensor_ID"] == sensor]
    hourly = one_sensor.groupby("Hour")["Temperature"]

    st.subheader(f"Sensor {sensor} · hourly readings")
    st.line_chart(hourly.mean().rename("Average (°C)"))

    hourly_stats = hourly.agg(["count", "mean", "min", "max"])
    hourly_stats.columns = summary.columns
    st.dataframe(hourly_stats.round(2), use_container_width=True)

# 原始记录：默认按时间排列，也可以优先查看最高温记录
with raw:
    st.subheader("Individual readings")
    hottest = st.checkbox("Show highest temperatures first")
    rows = view.sort_values("Temperature", ascending=False) if hottest else view

    st.dataframe(
        rows[fields].round({"Temperature": 2}),
        hide_index=True,
        use_container_width=True,
    )
