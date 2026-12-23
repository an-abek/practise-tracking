# Goals page: view, create and edit goals

# Streamlit reruns this whole file on every interaction, so anything that needs
# to last between runs is kept in st.session_state
import ast
import re
import pandas as pd
import streamlit as st
from sessions import Goal, connect

# ---------- helper functions ----------

# used for both creating and editing goals
def resource_table(resources, key): # editable table; returns the edited version as a dataframe
    # data_editor works like a small spreadsheet and returns the edited version
    return st.data_editor(
        pd.DataFrame(resources, columns=["name", "resource"], dtype="str"),
        key=key,
        num_rows="dynamic", # lets the user add and delete rows
        # hide pandas' row numbers
        hide_index=True,
        width="stretch",
        # set the column headings and make both columns text
        column_config={
            "name": st.column_config.TextColumn("Name"),
            "resource": st.column_config.TextColumn("Resource"),
        },
    )


def table_to_list(table): # turn the table into a list of dictionaries, leaving out empty rows
    resources = []
    # fillna replaces empty cells with blank text; to_dict gives one dictionary per row
    for row in table.fillna("").to_dict("records"):
        name, resource = row["name"].strip(), row["resource"].strip()
        if name or resource:
            resources.append({"name": name, "resource": resource})
    return resources


def escape(text): # stop symbols such as * or [ in the text being treated as formatting
    # put a backslash before each symbol
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~$:])", r"\\\1", text)


# the result is Markdown: [name](link) is displayed as a clickable name
def resource_link(resource): # combine a name and its link into one clickable name
    name, link = resource["name"], resource["resource"]
    if link.lower().startswith("www."):
        link = "https://" + link
    if link.lower().startswith(("http://", "https://")):
        # these characters would end the link early
        for symbol, code in {" ": "%20", "(": "%28", ")": "%29", "<": "%3C", ">": "%3E"}.items():
            link = link.replace(symbol, code)
        # if there is no name, the link itself is used as the text
        return f"[{escape(name or resource['resource'])}]({link})"
    return escape(": ".join(part for part in (name, link) if part)) # not a web link, e.g. a book


def toggle_form(): # runs when the New Goal/Cancel button is pressed
    # not flips True to False and False to True
    st.session_state.creating_goal = not st.session_state.creating_goal

#######################################################################################################################

# ---------- setup ----------
connection = connect()

# starting values, set the first time the page runs
if "creating_goal" not in st.session_state:
    st.session_state.creating_goal = False
if "table_version" not in st.session_state: # changed after each save so the table starts fresh
    st.session_state.table_version = 0

st.write("# Goals")

if "goal_message" in st.session_state: # show the message once after saving
    st.success(st.session_state.pop("goal_message"))

# rowid is the unique number SQLite gives each row; goals without a title are left out
rows = connection.execute("SELECT rowid, title, objective, resources FROM goals WHERE TRIM(title) != ''").fetchall()
# dictionary of rowid -> Goal
# resources are stored as text; literal_eval turns them back into a list and,
# unlike eval, can't run code
goals = {row[0]: Goal(row[1], row[2], ast.literal_eval(row[3])) for row in rows}

# one button with two labels; on_click runs toggle_form before the page reruns
st.button("Cancel" if st.session_state.creating_goal else "New Goal", key="goal_button", on_click=toggle_form)

# ---------- creating a goal ----------
if st.session_state.creating_goal:
    st.write("## New goal")

    # st.form sends all the inputs together when it is submitted
    with st.form("new_goal"):
        # strip() removes spaces at either end
        title = st.text_input("Title").strip()
        # text_area is a text box with several lines
        objective = st.text_area("Objective").strip()
        st.write("Resources")
        table = resource_table([], "new_resources")
        # True only on the rerun caused by clicking this button
        submitted = st.form_submit_button("Save Goal")

    if submitted:
        if not title:
            st.error("Please enter a title.")
        elif title in [goal.title.strip() for goal in goals.values()]:
            st.error("You already have a goal with this title.") # sessions are linked to goals by title
        else:
            # select the new goal in the dropdown
            st.session_state.selected_goal = Goal(title, objective, table_to_list(table)).save(connection)
            st.session_state.goal_message = f"Goal created: {title}"
            # close the form and restart the page
            st.session_state.creating_goal = False
            st.rerun()

elif not goals:
    # ---------- no goals yet ----------
    st.info("You haven't created any goals yet.")

else:
    # ---------- viewing a goal ----------
    # Streamlit doesn't allow a dropdown's stored value to change after it is drawn,
    # so this is done on the next run, before the dropdown
    if "goal_to_select" in st.session_state: # stay on the same goal after its title is edited
        st.session_state.selected_goal = st.session_state.pop("goal_to_select")

    # the options are rowids; format_func displays each one as its title
    goal_id = st.selectbox("Goal", list(goals), format_func=lambda id: goals[id].title, key="selected_goal")
    goal = goals[goal_id]

    st.header(escape(goal.title))
    # st.text shows the objective exactly as typed, with no formatting
    st.text(goal.objective or "No objective")

    st.write("# Resources")
    if goal.resources:
        # read-only table that supports Markdown, which makes the names clickable
        st.table(pd.DataFrame({"Resource": [resource_link(resource) for resource in goal.resources]}), hide_index=True)
    else:
        st.write("No resources yet.")

    # ---------- editing a goal ----------
    # an expander is a section that opens when clicked
    with st.expander("Edit goal"):
        # used in the keys below, so each goal has its own inputs and they reset after saving
        version = f"{goal_id}_{st.session_state.table_version}"
        new_title = st.text_input("Title", goal.title, key=f"title_{version}").strip()
        new_objective = st.text_area("Objective", goal.objective, key=f"objective_{version}").strip()
        st.write("Resources")
        table = resource_table(goal.resources, f"resources_{version}")

        # check the new title first, then save
        if st.button("Save Changes"):
            renamed = new_title != goal.title
            other_titles = [other.title.strip() for id, other in goals.items() if id != goal_id]

            if not new_title:
                st.error("Please enter a title.")
            elif renamed and new_title in other_titles:
                st.error("You already have a goal with this title.")
            else:
                connection.execute("UPDATE goals SET title = ?, objective = ?, resources = ? WHERE rowid = ?", (new_title, new_objective, str(table_to_list(table)), goal_id))
                # the database also renames the goal in its sessions (ON UPDATE CASCADE in sessions.py)
                connection.commit()
                st.session_state.goal_message = "Changes saved."
                st.session_state.goal_to_select = goal_id
                # new keys, so old table edits aren't applied a second time
                st.session_state.table_version += 1
                st.rerun()
