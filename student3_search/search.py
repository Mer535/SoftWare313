
import streamlit as st
import database as db


def Retrieve_from_database():

    rows = db.query_all("""
        SELECT *
        FROM items
        WHERE item_type = 'Lost'
          AND status = 'Open'
    """)

    category_map = {}
    date_map = {}

    for row in rows:

        item = dict(row)

        # HashMap 1: Category
        category = item["category"].strip().lower()

        if category not in category_map:
            category_map[category] = []

        category_map[category].append(item)

        # HashMap 2: Date lost
        date = item["item_date"]

        if date not in date_map:
            date_map[date] = []

        date_map[date].append(item)

    return category_map, date_map


# Build the HashMaps once
category_map, date_map = Retrieve_from_database()


def search_lost_items(category=None, date=None):

    if category and date:

        category_results = category_map.get(
            category.strip().lower(), []
        )

        date_results = date_map.get(date, [])

        date_ids = {item["id"] for item in date_results}

        return [
            item for item in category_results
            if item["id"] in date_ids
        ]

    elif category:
        return category_map.get(category.strip().lower(), [])

    elif date:
        return date_map.get(date, [])

    return []


def show_search():

    st.title("Search Lost Items")

    # Retrieve available categories
    rows = db.query_all("""
        SELECT DISTINCT category
        FROM items
        WHERE item_type = 'Lost'
          AND status = 'Open'
        ORDER BY category
    """)

    categories = [row["category"] for row in rows]

    # Retrieve available dates
    dates = db.query_all("""
        SELECT DISTINCT item_date
        FROM items
        WHERE item_type = 'Lost'
          AND status = 'Open'
        ORDER BY item_date DESC
    """)

    date_options = [row["item_date"] for row in dates]

    selected_category = st.selectbox(
        "Select Category",
        ["All"] + categories
    )

    selected_date = st.selectbox(
        "Select Date",
        ["All"] + date_options
    )

    category = None if selected_category == "All" else selected_category
    date = None if selected_date == "All" else selected_date

    if st.button("Search"):

        results = search_lost_items(category, date)

        if results:

            st.success(f"Found {len(results)} matching items!")

            for item in results:

                with st.expander(item["title"]):

                    st.write("Category:", item["category"])
                    st.write("Description:", item["description"])
                    st.write("Location:", item["location"])
                    st.write("Date:", item["item_date"])

        else:
            st.warning("No matching lost items found.")
