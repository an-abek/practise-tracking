import streamlit as st
import sqlite3
import pandas as pd

st.write("# Analytics")

connection = sqlite3.connect("sessionHistory.db")

cursor = connection.cursor()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT * FROM sessions", connection)

st.write("Progress vs. cumulative goal time")
chart_data = pd.DataFrame(dataframe, columns=["progress", "cum_goal_time"])
st.line_chart(chart_data, x="cum_goal_time", y="progress", x_label="Cumulative Goal Time", y_label="Progress")