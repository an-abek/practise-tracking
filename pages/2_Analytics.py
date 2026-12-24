# Analytics page: this week's totals, and a progress graph for one goal at a time

# Streamlit reruns this whole file on every interaction, so choosing a goal
# reloads the data and redraws the graph
import streamlit as st
import pandas as pd
import plotly.express as px
from sessions import connect, established_goals


def format_time(seconds): # e.g. 3725 -> 1h 2m 5s
    seconds = int(round(seconds))
    # // gives whole units, % gives the remainder
    hours, minutes, seconds = seconds // 3600, seconds % 3600 // 60, seconds % 60
    # leave out the hours when there are none
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    return f"{minutes}m {seconds}s"


st.write("# Analytics")

connection = connect()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT * FROM sessions", connection)

# turn the date text (e.g. Dec 5 2026) into real dates so they can be compared
# %b = short month, %d = day, %Y = year
dataframe["date"] = pd.to_datetime(dataframe["startDate"], format="%b %d %Y")

#############################################################################################################################################

# ---------- General: all sessions this week ----------
st.write("## General")

today = pd.Timestamp.today().normalize() # today at midnight
# weekday() is 0 for Monday up to 6 for Sunday
week_start = today - pd.Timedelta(days=today.weekday()) # the most recent Monday
# keep only the rows from that Monday onwards
week = dataframe[dataframe["date"] >= week_start]

st.write(f"This week (since Monday, {week_start.strftime('%b')} {week_start.day})")

total = week["length"].sum()
# with no sessions the mean is NaN (not a number), which would crash format_time
mean = week["length"].mean() if len(week) > 0 else 0 # the mean of no sessions is undefined

# split the page into three equal columns
col1, col2, col3 = st.columns(3)
# metric shows a small label with a large value under it, inside that column
# border=True draws a card around it
col1.metric("Total practice time", format_time(total), border=True)
col2.metric("Mean session length", format_time(mean), border=True)
col3.metric("Practice sessions", len(week), border=True)

#############################################################################################################################################

# ---------- Goal progress: one goal at a time ----------
# a container groups elements together; border=True draws a card around them
with st.container(border=True):
    st.write("## Goal progress")

    # only sessions with a progress value and cumulative time can be placed on the graph
    # dropna leaves the other rows out of this table only; the database isn't changed
    graphable = dataframe.dropna(subset=["progress", "cum_goal_time"])
    # only goals that have been created on the goals page
    goals = established_goals(connection)

    if not goals:
        # blue message box, shown instead of an empty graph
        st.info("Create a goal on the Goals page to see its progress here.")
    else:
        # dropdown; returns the selected goal and starts on the first one
        goal = st.selectbox("Goal", goals)

        # keep this goal's sessions, sorted so the line runs from left to right
        goal_sessions = graphable[graphable["goal"] == goal].sort_values("cum_goal_time")
        # cumulative time is stored in seconds
        goal_sessions["minutes"] = goal_sessions["cum_goal_time"] / 60

        if goal_sessions.empty:
            st.info("No progress to show for this goal yet. Complete a session to see it here.")
        else:
            # each point is one session; hover over it for details
            # markers draws a dot for each session, hover_data adds details to the hover box,
            # and labels replaces the column names with readable ones
            fig = px.line(
                goal_sessions,
                x="minutes",
                y="progress",
                markers=True,
                hover_data=["startDate", "startTime", "reflection"],
                labels={"minutes": "Cumulative goal time (minutes)", "progress": "Progress (%)", "startDate": "Date", "startTime": "Time", "reflection": "Reflection"},
            )
            # fixed scale, so goals are easy to compare; 105 stops a point at 100% being cut off
            fig.update_yaxes(range=[0, 105])
            # px.line only creates the graph; this displays it
            st.plotly_chart(fig)
