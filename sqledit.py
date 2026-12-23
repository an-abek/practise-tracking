import sqlite3

connection = sqlite3.connect("sessionHistory.db")
cursor = connection.cursor()
cursor.execute("DELETE FROM sessions WHERE rowid IN (?, ?, ?, ?)", (8,9,10,11)) # delete the session with id 10
connection.commit()