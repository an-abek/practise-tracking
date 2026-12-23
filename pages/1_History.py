# History page: a table of every session, oldest first
import streamlit as st
import sqlite3
import pandas as pd

st.write("# History")

connection = sqlite3.connect("sessionHistory.db")

cursor = connection.cursor()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT startDate, startTime, length, reflection, goal, progress, cum_goal_time FROM sessions", connection)

st.write(dataframe)
