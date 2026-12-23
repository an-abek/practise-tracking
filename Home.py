import time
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

# Streamlit reruns this file on every click, so the session is remembered in st.session_state
# stage goes: "idle" -> "running" -> "ended" -> back to "idle" once saved
if "stage" not in st.session_state:
    st.session_state.stage = "idle"


def toggle_session(): # runs when the Start/End button is pressed
    if st.session_state.stage == "idle":
        st.session_state.start = time.time()
        st.session_state.stage = "running"
    else:
        st.session_state.end = time.time()
        st.session_state.stage = "ended"


if "saved_message" in st.session_state: # show the message once after saving
    st.success(st.session_state.pop("saved_message"))

if st.session_state.stage == "ended":
    start = time.localtime(st.session_state.start)
    length = round(st.session_state.end - st.session_state.start, 0)
    st.write(f"Your session has ended. It lasted {int(length // 60)} minutes, {int(length % 60)} seconds.")

    # goals that were created, plus any used in past sessions
    rows = connection.execute("SELECT title FROM goals UNION SELECT goal FROM sessions").fetchall()
    goals = [row[0] for row in rows if row[0] and row[0].strip()]

    with st.form("session_details"):
        reflection = st.text_input("Reflection")
        goal = st.selectbox("Goal", goals, index=None, placeholder="Choose a goal or type a new one", accept_new_options=True)
        progress = st.slider("Progress (%)", 1, 100)
        submitted = st.form_submit_button("Save Session")

    if submitted:
        if not goal:
            st.error("Please choose a goal.")
        else:
            start_date = f"{time.strftime('%b', start)} {start.tm_mday} {start.tm_year}" # e.g. Dec 5 2026
            start_time = time.strftime("%H:%M:%S", start)
            session = Session(start_date, start_time, length, reflection, goal, progress, 0)
            session.save(connection)
            st.session_state.saved_message = f"Session saved for goal: {goal}"
            st.session_state.stage = "idle"
            st.rerun()
else:
    if st.session_state.stage == "idle":
        st.write("Start a session by clicking the button below.")
        label = "Start Session"
    else:
        st.write("Session in progress...")
        label = "End Session"
    st.button(label, key="session_button", on_click=toggle_session)


instrument = st.text_input("Your instrument?")
st.write(f"Your instrument is: {instrument}")


