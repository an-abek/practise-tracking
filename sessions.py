# Core of the app: the database setup, the Session and Goal classes, and the terminal version
# The Streamlit pages import from this file. To use the terminal version, run: python sessions.py
import time
import csv
import statistics
# import flet as ft
import os
import re
import sqlite3
import uuid
import pandas as pd
import plotly.express as px
import streamlit as st

# file types accepted as evidence; browsers can show or play these
EVIDENCE_TYPES = {
    "audio": ["mp3", "wav", "m4a", "ogg", "flac"],
    "image": ["png", "jpg", "jpeg", "gif", "webp"],
    "video": ["mp4", "mov", "m4v", "webm"],
}


def connect(): # open the database; every file that changes sessions or goals should use this
    connection = sqlite3.connect("sessionHistory.db")
    # SQLite only enforces the link between sessions and goals if this is turned on for each connection
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def established_goals(connection): # titles of all the goals that have been created
    return [row[0] for row in connection.execute("SELECT title FROM goals WHERE TRIM(title) != '' ORDER BY rowid")]


# ---------- shared by the Home and History pages ----------

def format_time(seconds): # e.g. 5 -> 5s, 65 -> 1m 5s, 3605 -> 1h 0m 5s
    seconds = int(round(seconds))
    # // gives whole units, % gives the remainder
    hours, minutes, seconds = seconds // 3600, seconds % 3600 // 60, seconds % 60
    if hours: # minutes are always shown after hours, even if there are 0
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def show_evidence(evidence): # show each evidence file on the page, in the right kind of viewer
    for file in evidence:
        st.text(file["name"])
        ending = os.path.splitext(file["path"])[1][1:] # e.g. evidence/abc.mp3 -> mp3

        if not os.path.exists(file["path"]):
            st.warning("This file is missing from the evidence folder.")
        elif ending in EVIDENCE_TYPES["audio"]:
            st.audio(file["path"])
        elif ending in EVIDENCE_TYPES["image"]:
            st.image(file["path"])
        else:
            st.video(file["path"])


connection = connect()

cursor = connection.cursor()

#############################################################################################################################################

# goal refers to a title in the goals table: a session can't be saved under any other title,
# and ON UPDATE CASCADE renames the goal in its sessions whenever its title changes
cursor.execute("""CREATE TABLE IF NOT EXISTS sessions (
   startDate TEXT,
   startTime TEXT,
   length REAL,
   reflection TEXT,
   goal TEXT REFERENCES goals(title) ON UPDATE CASCADE,
   progress REAL, 
    cum_goal_time REAL
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS goals (
        title TEXT,
        objective TEXT,
        resources LIST
    )""")

# add the evidence column to databases created before evidence existed
if "evidence" not in [column[1] for column in cursor.execute("PRAGMA table_info(sessions)")]:
    cursor.execute("ALTER TABLE sessions ADD COLUMN evidence TEXT")

# titles must be unique, so that each session refers to exactly one goal
cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS goal_titles ON goals(title)")

df = pd.read_sql_query("SELECT * FROM sessions", connection) # read the database into a pandas dataframe
# (only loaded once, so sessions added after this are missing from display_data until a restart)

#############################################################################################################################################

############################################################################################################################################

def choose_goal(prompt): # keep asking until an established goal is entered
    goals = established_goals(connection)
    print("Your goals: " + ", ".join(goals))
    goal = input(prompt)
    while goal not in goals:
        goal = input("That goal doesn't exist. " + prompt)
    return goal

# copy uploaded files into the evidence folder
# returns a list of dictionaries, each with the original name and where the file was stored
def store_evidence(uploads):
    evidence = []
    for upload in uploads:
        os.makedirs("evidence", exist_ok=True)
        # a random name, so files with the same name never replace each other
        extension = os.path.splitext(upload.name)[1].lower()
        path = f"evidence/{uuid.uuid4().hex}{extension}"
        with open(path, "wb") as file: # wb = write bytes, as these aren't text files
            file.write(upload.getbuffer())
        evidence.append({"name": upload.name, "path": path})
    return evidence

# one practice session
class Session:

    def __init__(self, startDate, startTime, length, reflection, goal, progress, cum_goal_time, evidence=None):
        self.startDate = startDate
        self.startTime = startTime
        self.length = length
        self.reflection = reflection
        self.goal = goal
        self.progress = progress
        self.cum_goal_time = cum_goal_time
        self.evidence = evidence or [] # optional; a list made by store_evidence

    # terminal version: ask for the details, then save to the csv file and the database
    def session(self): # time a session

        if input("Input s to start session") == "s":
            start = time.time()
        if input("Input s to start session") == "s":
            end = time.time()
            self.goal = choose_goal("Input goal for session: ")
            self.reflection = input("Input reflection for session")
            self.progress = float(input("Input % progress for session"))


        self.length = round(end - start, 0) # difference between start/end times
        start = time.ctime(start) # standardize the form of the given time
        end = time.ctime(end)

        # print(end)
        # print(start)
        # print(self.length)
        # print(self.reflection)
        # print(self.goal)

        elements = []

        # format: Sat Dec  5 22:11:50 2026
        # format: Fri Nov 20 23:23:08 2026
        # use regex to split the text into weekday, month, day, time and year (there can be two spaces before the day)
        if elements := re.search(r"(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", start): # check for pattern in string, assign to elements if found
            month = elements.group(2) # assign each captured group to a variable
            day = elements.group(3)
            clocktime = elements.group(4)
            year = elements.group(5)

        self.startDate = month + " " + day + " " + year # extract date
        self.startTime = clocktime # extract time

        with open("sessionHistory.csv", "a") as file: # append to csv file
             writer = csv.DictWriter(file, fieldnames=["startDate", "startTime", "length", "reflection", "goal", "progress"])
             writer.writerow({"startDate": self.startDate, "startTime": self.startTime, "length": self.length, "reflection": self.reflection, "goal": self.goal, "progress": self.progress})

        self.save(connection)

    # used by both the terminal and Home.py, which passes in its own connection
    # because an SQLite connection can only be used in the thread that created it
    def save(self, connection): # save the session to the database

        # COALESCE gives 0 instead of None when the goal has no earlier sessions
        self.cum_goal_time = connection.execute("SELECT COALESCE(SUM(length), 0) FROM sessions WHERE goal = ?", (self.goal,)).fetchone()[0] + self.length # fetch the cumulative time for the given goal

        # only the names and paths of the evidence are stored here, as text; the files are in the evidence folder
        connection.execute("INSERT INTO sessions (startDate, startTime, length, reflection, goal, progress, cum_goal_time, evidence) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (self.startDate, self.startTime, self.length, self.reflection, self.goal, self.progress, self.cum_goal_time, str(self.evidence)))
        connection.commit() # commit changes to the database

#############################################################################################################################################

# something to practise for, with a list of resources: [{"name": ..., "resource": ...}, ...]
class Goal:
    def __init__(self, title, objective, resources):
        self.title = title
        self.objective = objective
        self.resources = resources

    # terminal version: ask for the details, then save to the csv file and the database
    def goal(self):
        self.title = input("Input title of goal").strip()
        # sessions refer to goals by title, so it can't be blank or shared
        while not self.title or self.title in established_goals(connection):
            self.title = input("The title can't be blank or already used. Input title of goal").strip()
        self.objective = input("Input objective of goal")

        self.resources = []
        r = ""

        # keep adding resources until the user types exit
        while r != "exit":
            r = input("Input resource for goal (type 'exit' to finish): ")
            if r != "exit":
                name = input("Input name of resource: ")
                self.resources.append({"name": name, "resource": r})

        with open("goalSheet.csv", "a") as file: # append to csv file
             writer = csv.DictWriter(file, fieldnames=["title", "objective", "resources"])
             writer.writerow({"title": self.title, "objective": self.objective, "resources": self.resources})

        self.save(connection)

    # used by both the terminal and pages/3_Goals.py
    def save(self, connection): # save the goal to the database and return its row id

        # the ? marks are filled in safely by SQLite; the list of resources is stored as text
        result = connection.execute("INSERT INTO goals (title, objective, resources) VALUES (?, ?, ?)", (self.title, self.objective, str(self.resources)))
        connection.commit()
        # the number SQLite gave the new row, used to select the new goal on the goals page
        return result.lastrowid

############################################################################################################################################

# calculate mean session time
def mean():
    timelist = cursor.execute("SELECT length FROM sessions").fetchall() # fetch all lengths from the database
    # with open("sessionHistory.csv") as file: 
        # reader = csv.DictReader(file)

        # for session in reader: # for each dictionary/line
            # timelist.append(float(session["length"])) # append to the list of times

    for i in range(len(timelist)):
        timelist[i] = timelist[i][0] # convert from tuple to float

    mean = statistics.mean(timelist)
    mean = round(mean, 2) # round to 2 decimal places
    return mean

############################################################################################################################################

# print the details of every session for one goal
def see_sessions(goal):
    sessions = connection.execute(f"SELECT * FROM sessions WHERE goal = ?", (goal,)).fetchall()
    print("\n")
    for i in range(len(sessions)):
        print("Date: " + sessions[i][0])
        print("Time: " + sessions[i][1])
        print("Length: " + str(sessions[i][2]))
        print("Reflection: " + sessions[i][3])
        print("Goal: " + sessions[i][4])
        # early sessions were saved before progress and cumulative time were recorded
        if sessions[i][5] is None:
            print("Progress  unavailable")
        else:
            print("Progress made: " + str(sessions[i][5]) + "%")
        if sessions[i][6] is None:  
            print("Cumulative Goal Time unavailable")
        else:
            print("Cumulative Goal Time: " + str(sessions[i][6] // 60) + " minutes, " + str(sessions[i][6] % 60) + " seconds")
        print("\n")

############################################################################################################################################

# open a graph of progress against cumulative time for one goal
def display_data():
    goal = choose_goal("Enter the goal for which you want to view progress: ")
    if goal in df["goal"].values:
        fig = px.scatter(df[df["goal"] == goal], x="cum_goal_time", y="progress", title=f"Progress for {goal}")
        fig.show()
    else:
        print("No data available for the specified goal.")

###############################################################################################################################################

# main function to run the program
#    def main(page: ft.Page):    
#
 #       page.title = "Session Tracker"
  #      page.theme_mode = ft.ThemeMode.DARK
   #     page.window_width = 400
    #    page.window_height = 600
     #   page.window_resizable = True
      #  page.padding = 20

    # Input for reflections

# show the terminal menu until the user chooses to exit
def main():
    running = True
    while running:
        option = input("Input 1 to start a session, 2 to view mean session time, 3 to view goal-specific sessions, 4 to create goals, 5 to view progress data, or 6 to exit: ")
        # these options need a goal to choose from
        if option in ("1", "3", "5") and not established_goals(connection):
            print("Create a goal first.")
        elif option == "1":
            session = Session(0,0,0,"","",0,0) # create a session object
            session.session()
            print(session.startTime)
            print(session.startDate)
        elif option == "2":
            print(mean())
        elif option == "3":
            goal = choose_goal("Enter the goal for which you want to view sessions: ")
            see_sessions(goal)
        elif option == "4":
            goal = Goal("", "", []) # create a goal object
            goal.goal()
        elif option == "5":
            display_data()
        elif option == "6":
            running = False
        

if __name__ == "__main__":
    main() # only runs when this file is started directly, not when a page imports it


