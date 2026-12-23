# One-off script for deleting sessions by rowid
# WARNING: this deletes rows from the real database every time it runs, so check the rowids below first
# (later sessions keep their old cumulative times)
import sqlite3

connection = sqlite3.connect("sessionHistory.db")
cursor = connection.cursor()
cursor.execute("DELETE FROM sessions WHERE rowid IN (?, ?, ?, ?)", (8,9,10,11)) # delete the sessions with rowids 8, 9, 10 and 11
connection.commit()