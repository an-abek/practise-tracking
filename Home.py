import streamlit as st
import sqlite3
import pandas as pd
from sessions import Session
from sessions import Goal


connection = sqlite3.connect("sessionHistory.db")

cursor = connection.cursor()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT * FROM sessions", connection)

st.write("# Welcome!")
st.write("Start a session by clicking the button below.")

if st.button("Session"):
    session = Session("", "", 0, "", "", 0, 0)
    session.session()
    st.write(f"Your session has ended. You spent {session.length} seconds on your goal: {session.goal}.")
    st.write(f"Your reflection: {session.reflection}")
    st.write(f"Your progress: {session.progress}%")



instrument = st.text_input("Your instrument?")
st.write(f"Your instrument is: {instrument}")


