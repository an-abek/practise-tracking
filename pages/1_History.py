# History page: a table of every session, oldest first, and the evidence added to them
import ast
import os
import pandas as pd
import streamlit as st
from sessions import EVIDENCE_TYPES, connect, established_goals


def format_time(seconds): # e.g. 5 -> 5s, 65 -> 1m 5s, 3605 -> 1h 0m 5s
    seconds = int(round(seconds))
    # // gives whole units, % gives the remainder
    hours, minutes, seconds = seconds // 3600, seconds % 3600 // 60, seconds % 60
    if hours: # minutes are always shown after hours, even if there are 0
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def format_date(date): # e.g. Dec 7 2026
    return f"{date.strftime('%b')} {date.day} {date.year}"


st.write("# History")

connection = connect()

# read the database into a pandas dataframe
# rowid is the unique number SQLite gives each session
dataframe = pd.read_sql_query("SELECT rowid AS id, startDate, startTime, length, reflection, goal, progress, cum_goal_time, evidence FROM sessions", connection)

# evidence is stored as text; literal_eval turns it back into a list
# sessions from before evidence was added have nothing stored, so they get an empty list
dataframe["evidence"] = [ast.literal_eval(text) if isinstance(text, str) else [] for text in dataframe["evidence"]]

# ---------- choosing which sessions to show ----------
# dropdown; starts on the first option, which shows every session
# the choice applies to both the table and the evidence below
goal = st.selectbox("Show sessions for", ["All goals"] + established_goals(connection))
if goal != "All goals":
    dataframe = dataframe[dataframe["goal"] == goal]

# ---------- sessions ----------
# build the table to display: each key is a heading, each value is that column's contents
table = pd.DataFrame({
    # a real date and time instead of text, so sessions on the same day also sort in the right order
    # %b = short month, %d = day, %Y = year, then hours:minutes:seconds
    "Date": pd.to_datetime(dataframe["startDate"] + " " + dataframe["startTime"], format="%b %d %Y %H:%M:%S"),
    "Time": dataframe["startTime"],
    "Length": dataframe["length"],
    "Reflection": dataframe["reflection"],
    "Goal": dataframe["goal"],
    "% Progress": dataframe["progress"],
    "Cumulative time on goal": dataframe["cum_goal_time"],
    "Files": [len(evidence) for evidence in dataframe["evidence"]], # the number of evidence files
})
if table.empty:
    st.info("No sessions for this goal yet." if goal != "All goals" else "No sessions yet.")
else:
    # style.format only changes how values are displayed: the dates are still real dates and the times
    # are still numbers of seconds, so clicking a heading sorts them properly
    # :g removes unneeded decimals (12.0 -> 12), and na_rep stops missing values being sent to format_time
    table = table.style.format({"Date": format_date, "Length": format_time, "% Progress": "{:g}", "Cumulative time on goal": format_time}, na_rep="")
    st.dataframe(table, hide_index=True) # hide_index removes the row numbers

# ---------- evidence ----------
st.write("## Evidence")

# dictionary of id -> session, newest first, for the sessions that have evidence
sessions = {row["id"]: row for row in reversed(dataframe.to_dict("records")) if row["evidence"]}

if not sessions:
    st.info("No evidence to show here yet. You can add audio, images or video while a session is running.")
else:
    # the options are ids; format_func displays each one as its date, time and goal
    session_id = st.selectbox("Session", list(sessions), format_func=lambda id: f"{sessions[id]['startDate']}, {sessions[id]['startTime']} - {sessions[id]['goal']}")

    for file in sessions[session_id]["evidence"]:
        st.text(file["name"])
        ending = os.path.splitext(file["path"])[1][1:] # e.g. evidence/abc.mp3 -> mp3

        # show the file in the right kind of viewer
        if not os.path.exists(file["path"]):
            st.warning("This file is missing from the evidence folder.")
        elif ending in EVIDENCE_TYPES["audio"]:
            st.audio(file["path"])
        elif ending in EVIDENCE_TYPES["image"]:
            st.image(file["path"])
        else:
            st.video(file["path"])
