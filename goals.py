# Older standalone script for creating a goal in the terminal
# sessions.py has a newer version of this class, which also checks for blank and repeated titles

import csv
import sqlite3




connection = sqlite3.connect("sessionHistory.db")

cursor = connection.cursor()

# create the table the first time the program is used
cursor.execute("""CREATE TABLE IF NOT EXISTS goals (
        title TEXT,
        objective TEXT,
        resources LIST
    )""")

class Goal:
    def __init__(self, title, objective, resources):
        self.title = title
        self.objective = objective
        self.resources = resources

    # ask for the details, then save to the csv file and the database
    def goal(self):
        self.title = input("Input title of goal")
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

        # the list of resources is stored as text
        cursor.execute("INSERT INTO goals (title, objective, resources) VALUES (?, ?, ?)", (self.title, self.objective, str(self.resources)))
        connection.commit()

# only runs when this file is started directly
if __name__ == "__main__":

    goal = Goal("","","")
    goal.goal()