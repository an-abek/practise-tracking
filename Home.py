# Home page: time a practice session, then save its details

# Streamlit reruns this whole file from top to bottom on every interaction,
# so normal variables are reset each time
import time
import streamlit as st
import pandas as pd
from sessions import Session, connect, established_goals

# a new connection is opened on every run, because an SQLite connection
# can only be used in the thread that created it
connection = connect()

cursor = connection.cursor()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT * FROM sessions", connection)

st.write("# Welcome!")

# Streamlit reruns this file on every click, so the session is remembered in st.session_state
# stage goes: "idle" -> "running" -> "ended" -> back to "idle" once saved
# session_state is a dictionary-like store that survives reruns (one per browser tab)
if "stage" not in st.session_state:
    st.session_state.stage = "idle"


def toggle_session(): # runs when the Start/End button is pressed
    if st.session_state.stage == "idle":
        # first press: record the start time
        st.session_state.start = time.time()
        st.session_state.stage = "running"
    else:
        # second press: record the end time
        st.session_state.end = time.time()
        st.session_state.stage = "ended"


# st.success shows a green box; pop() also removes the message from the store
if "saved_message" in st.session_state: # show the message once after saving
    st.success(st.session_state.pop("saved_message"))

# sessions can only be saved under goals that have been created on the goals page
goals = established_goals(connection)

# ---------- the form shown after a session ends ----------
if st.session_state.stage == "ended":
    start = time.localtime(st.session_state.start)
    # session length in seconds
    length = round(st.session_state.end - st.session_state.start, 0)
    st.write(f"Your session has ended. It lasted {int(length // 60)} minutes, {int(length % 60)} seconds.")

    # st.form groups inputs, so the page only reruns when the form is submitted
    with st.form("session_details"):
        # one-line text box; returns what was typed
        reflection = st.text_input("Reflection")
        # dropdown; index=None means nothing is selected at first (goal is None)
        goal = st.selectbox("Goal", goals, index=None, placeholder="Choose a goal")
        # slider from 1 to 100; starts at the minimum
        progress = st.slider("Progress (%)", 1, 100)
        # True only on the rerun caused by clicking this button
        submitted = st.form_submit_button("Save Session")

    # ---------- saving the session ----------
    if submitted:
        if not goal:
            # red message; nothing is saved
            st.error("Please choose a goal.")
        else:
            # match the date and time format of the rows already in the database
            start_date = f"{time.strftime('%b', start)} {start.tm_mday} {start.tm_year}" # e.g. Dec 5 2026
            start_time = time.strftime("%H:%M:%S", start)
            # the last 0 is a placeholder: save() works out the cumulative time
            session = Session(start_date, start_time, length, reflection, goal, progress, 0)
            session.save(connection)
            # keep a message for the next run, then go back to the start
            st.session_state.saved_message = f"Session saved for goal: {goal}"
            st.session_state.stage = "idle"
            # restart the file now, so the form disappears
            st.rerun()
elif st.session_state.stage == "idle" and not goals:
    st.info("Create a goal on the Goals page before starting a session.")
else:
    # ---------- the Start/End button ----------
    # the label and message depend on the stage
    if st.session_state.stage == "idle":
        st.write("Start a session by clicking the button below.")
        label = "Start Session ▶"
    else:
        st.write("Session in progress...")
        label = "End Session ■"
    # on_click runs toggle_session before the page reruns, so the label changes after one click
    # key gives the button a fixed identity even though its label changes
    st.button(label, key="session_button", on_click=toggle_session)

