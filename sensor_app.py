from pathlib import Path

import pandas as pd
import streamlit as st

st.title("Sensor Temperature Dashboard")

data_file = Path(__file__).parent / "data" / "sensor_data.csv"
df = pd.read_csv(data_file)
df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
df["Temperature"] = pd.to_numeric(df["Temperature"], errors="coerce")
df = df.dropna(subset=["Timestamp", "Sensor_ID", "Temperature"])
df = df.sort_values("Timestamp")

if df.empty:
    st.warning("No valid temperature readings were found.")
    st.stop()

st.write(
    f"This dataset contains {len(df):,} temperature readings from "
    f"{df['Sensor_ID'].nunique()} sensors. The recorded temperatures range "
    f"from {df['Temperature'].min():.1f} °C to {df['Temperature'].max():.1f} °C. "
    "The line chart shows how temperature changes over time, and the bar "
    "chart compares the average temperature recorded by each sensor."
)

st.subheader("Temperature over time (°C)")
trend = df.pivot_table(
    index="Timestamp", columns="Sensor_ID", values="Temperature", aggfunc="mean"
)
st.line_chart(trend)

st.subheader("Average temperature by sensor (°C)")
averages = df.groupby("Sensor_ID")["Temperature"].mean()
st.bar_chart(averages)

st.subheader("Sensor readings")
st.dataframe(df)
