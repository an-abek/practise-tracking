# Home page: time a practice session, then save its details

# Streamlit reruns this whole file from top to bottom on every interaction,
# so normal variables are reset each time
import time
import streamlit as st
import pandas as pd
from sessions import EVIDENCE_TYPES, Session, connect, established_goals, store_evidence

# a new connection is opened on every run, because an SQLite connection
# can only be used in the thread that created it
connection = connect()

cursor = connection.cursor()

# read the database into a pandas dataframe
dataframe = pd.read_sql_query("SELECT * FROM sessions", connection)

st.write("# Welcome!")

# session_state is a dictionary-like store that survives reruns (one per browser tab)
# stage goes: "idle" -> "running" -> back to "idle" once the session is saved
if "stage" not in st.session_state:
    st.session_state.stage = "idle"

if "draft" not in st.session_state: # the inputs are kept here while the session is running
    st.session_state.draft = {"goal": None, "reflection": "", "progress": 1} # empty inputs

# a fragment can rerun by itself without the rest of the page
# run_every=1 reruns it every second, which makes the stopwatch tick without disturbing the inputs
@st.fragment(run_every=1)
def stopwatch(): # show the time since the session started, as hours:minutes:seconds
    seconds = int(time.time() - st.session_state.start)
    st.metric("Session time", f"{seconds // 3600:02}:{seconds % 3600 // 60:02}:{seconds % 60:02}")


# st.success shows a green box; pop() also removes the message from the store
if "saved_message" in st.session_state: # show the message once after saving
    st.success(st.session_state.pop("saved_message"))

# sessions can only be saved under goals that have been created on the goals page
goals = established_goals(connection)

# ---------- a session is running ----------
if st.session_state.stage == "running":
    stopwatch()

    # Streamlit forgets inputs when the user visits another page, so a copy is kept in draft
    # put the copy back if the inputs have been forgotten
    draft = st.session_state.draft
    if draft["goal"] not in goals: # nothing chosen yet, or the goal was renamed during the session
        draft["goal"] = None
    for name, value in draft.items():
        if name not in st.session_state:
            st.session_state[name] = value

    # key links each input to the value with that name in session_state
    # dropdown; index=None means nothing is selected at first (goal is None)
    goal = st.selectbox("Goal (required to end the session)", goals, index=None, placeholder="Choose a goal", key="goal")
    # one-line text box; returns what was typed
    reflection = st.text_area("Reflection", key="reflection")
    # slider from 0 to 100
    progress = st.slider("Progress (%)", 0, 100, key="progress")

    st.session_state.draft = {"goal": goal, "reflection": reflection, "progress": progress}

    # ---------- evidence (optional) ----------
    # uploads can't be put back into an uploader, so if the user visits another page
    # the files added before that are moved to earlier_evidence
    if "evidence" not in st.session_state:
        st.session_state.earlier_evidence = st.session_state.get("earlier_evidence", []) + st.session_state.get("current_evidence", [])

    # returns a list of the uploaded files; type is one list of all the accepted file endings
    st.session_state.current_evidence = st.file_uploader(
        "Evidence (optional)",
        type=[ending for upload_types in EVIDENCE_TYPES.values() for ending in upload_types],
        accept_multiple_files=True,
        max_upload_size=500, # MB per file
        help="Audio, images or video of your practice. Wait for uploads to finish before ending the session.",
        key="evidence",
    )

    if st.session_state.earlier_evidence:
        # st.text shows the file names exactly, with no formatting
        st.text("Already added: " + ", ".join(upload.name for upload in st.session_state.earlier_evidence))
        if st.button("Remove these files"):
            st.session_state.earlier_evidence = []
            st.rerun()

    # ---------- ending and saving the session ----------
    # st.button returns True only on the rerun caused by clicking it
    if st.button("End Session ■"):
        if not goal:
            # red message; the session keeps running
            st.error("Please choose a goal before ending the session.")
        else:
            # session length in seconds
            length = round(time.time() - st.session_state.start, 0)
            start = time.localtime(st.session_state.start)
            # match the date and time format of the rows already in the database
            start_date = f"{time.strftime('%b', start)} {start.tm_mday} {start.tm_year}" # e.g. Dec 5 2026
            start_time = time.strftime("%H:%M:%S", start)
            # the 0 is a placeholder: save() works out the cumulative time
            evidence = store_evidence(st.session_state.earlier_evidence + st.session_state.current_evidence)
            session = Session(start_date, start_time, length, reflection, goal, progress, 0, evidence)
            session.save(connection)
            # keep a message for the next run, then go back to the start
            st.session_state.saved_message = f"Session saved for goal: {goal}. It lasted {int(length // 60)} minutes, {int(length % 60)} seconds."
            st.session_state.stage = "idle"
            # the files are saved now, so stop keeping them in memory
            st.session_state.earlier_evidence = []
            st.session_state.current_evidence = []
            # restart the file now, so the inputs disappear
            st.rerun()

# ---------- no session is running ----------
elif not goals:
    st.info("Create a goal on the Goals page before starting a session.")
else:
    st.write("Start a session by clicking the button below.")
    if st.button("Start Session ▶"):
        st.session_state.start = time.time()
        st.session_state.draft = {"goal": None, "reflection": "", "progress": 0} # empty inputs
        st.session_state.stage = "running"
        st.rerun()
