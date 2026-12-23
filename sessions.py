import time
import csv
import statistics
# import flet as ft
import re
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

connection = sqlite3.connect("sessionHistory.db")

cursor = connection.cursor()

#############################################################################################################################################

cursor.execute("""CREATE TABLE IF NOT EXISTS sessions (
   startDate TEXT,
   startTime TEXT,
   length REAL,
   reflection TEXT,
   goal TEXT,
   progress REAL, 
    cum_goal_time REAL
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS goals (
        title TEXT,
        objective TEXT,
        resources LIST
    )""")

df = pd.read_sql_query("SELECT * FROM sessions", connection) # read the database into a pandas dataframe

#############################################################################################################################################

############################################################################################################################################

class Session:

    def __init__(self, startDate, startTime, length, reflection, goal, progress, cum_goal_time):
        self.startDate = startDate
        self.startTime = startTime
        self.length = length
        self.reflection = reflection
        self.goal = goal
        self.progress = progress
        self.cum_goal_time = cum_goal_time

    def session(self): # time a session

        if input("Input s to start session") == "s":
            start = time.time()
        if input("Input s to start session") == "s":
            end = time.time()
            self.goal = input("Input goal for session")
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
        # use regex to remove empty strings from the list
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

    def save(self, connection): # save the session to the database

        self.cum_goal_time = connection.execute("SELECT COALESCE(SUM(length), 0) FROM sessions WHERE goal = ?", (self.goal,)).fetchone()[0] + self.length # fetch the cumulative time for the given goal

        connection.execute("INSERT INTO sessions (startDate, startTime, length, reflection, goal, progress, cum_goal_time) VALUES (?, ?, ?, ?, ?, ?, ?)", (self.startDate, self.startTime, self.length, self.reflection, self.goal, self.progress, self.cum_goal_time))
        connection.commit() # commit changes to the database

#############################################################################################################################################

class Goal:
    def __init__(self, title, objective, resources):
        self.title = title
        self.objective = objective
        self.resources = resources

    def goal(self):
        self.title = input("Input title of goal")
        self.objective = input("Input objective of goal")

        self.resources = []
        r = ""

        while r != "exit":
            r = input("Input resource for goal (type 'exit' to finish): ")
            if r != "exit":
                name = input("Input name of resource: ")
                self.resources.append({"name": name, "resource": r})

        with open("goalSheet.csv", "a") as file: # append to csv file
             writer = csv.DictWriter(file, fieldnames=["title", "objective", "resources"])
             writer.writerow({"title": self.title, "objective": self.objective, "resources": self.resources})

        cursor.execute("INSERT INTO goals (title, objective, resources) VALUES (?, ?, ?)", (self.title, self.objective, str(self.resources)))
        connection.commit()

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

def see_sessions(goal):
    sessions = connection.execute(f"SELECT * FROM sessions WHERE goal = ?", (goal,)).fetchall()
    print("\n")
    for i in range(len(sessions)):
        print("Date: " + sessions[i][0])
        print("Time: " + sessions[i][1])
        print("Length: " + str(sessions[i][2]))
        print("Reflection: " + sessions[i][3])
        print("Goal: " + sessions[i][4])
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

def display_data():
    goal = input("Enter the goal for which you want to view progress: ")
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

def main():
    running = True
    while running:
        option = input("Input 1 to start a session, 2 to view mean session time, 3 to view goal-specific sessions, 4 to create goals, 5 to view progress data, or 6 to exit: ")
        if option == "1":
            session = Session(0,0,0,"","",0,0) # create a session object
            session.session()
            print(session.startTime)
            print(session.startDate)
        elif option == "2":
            print(mean())
        elif option == "3":
            goal = input("Enter the goal for which you want to view sessions: ")
            see_sessions(goal)
        elif option == "4":
            goal = Goal("", "", []) # create a goal object
            goal.goal()
        elif option == "5":
            display_data()
        elif option == "6":
            running = False
        

if __name__ == "__main__":
    main() # target is the main function that runs the program


