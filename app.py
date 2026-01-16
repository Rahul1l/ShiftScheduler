import streamlit as st
from datetime import time
import smtplib
from email.mime.text import MIMEText
from pymongo import MongoClient
import pandas as pd
from bson.objectid import ObjectId

# ------------------ CONFIG ------------------
st.set_page_config(page_title="ShiftScheduler", layout="wide")

# ------------------ MONGODB CONNECTION ------------------
@st.cache_resource
def get_collection():
    client = MongoClient(st.secrets["MONGO"]["uri"])
    db = client[st.secrets["MONGO"]["database"]]
    return db[st.secrets["MONGO"]["collection"]]

collection = get_collection()

# ------------------ EMAIL FUNCTION ------------------
def send_email(trainer_name, trainer_email, client, from_date, to_date, start, end):
    body = f"""Dear {trainer_name},

You have a training schedule at {client} from {from_date} till {to_date}
with timings from {start} till {end}.

Regards,
KPMG Team
"""

    msg = MIMEText(body)
    msg["Subject"] = "Training Schedule Notification"
    msg["From"] = st.secrets["EMAIL"]["sender"]
    msg["To"] = trainer_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(
            st.secrets["EMAIL"]["sender"],
            st.secrets["EMAIL"]["password"]
        )
        server.send_message(msg)

# ------------------ DELETE FUNCTION ------------------
def delete_schedule(record_id):
    collection.delete_one({"_id": ObjectId(record_id)})

# ------------------ UI ------------------
st.title("📅 ShiftScheduler")

menu = st.sidebar.radio("Navigation", ["Add Schedule", "View & Edit Schedules"])

# ------------------ ADD SCHEDULE ------------------
if menu == "Add Schedule":
    st.header("➕ Add Trainer Schedule")

    col1, col2 = st.columns(2)

    with col1:
        trainer_name = st.text_input("Trainer Name")
        trainer_email = st.text_input("Trainer Email ID")
        client_name = st.text_input("Client Name")

    with col2:
        from_date = st.date_input("From Date")
        to_date = st.date_input("To Date")
        start_time = st.time_input("Start Time", value=time(9, 0))
        end_time = st.time_input("End Time", value=time(17, 0))

    if st.button("Save Schedule"):
        if trainer_name and trainer_email and client_name:
            collection.insert_one({
                "trainer_name": trainer_name,
                "trainer_email": trainer_email,
                "client_name": client_name,
                "from_date": str(from_date),
                "to_date": str(to_date),
                "start_time": str(start_time),
                "end_time": str(end_time)
            })
            st.success("✅ Schedule saved successfully")
        else:
            st.error("❌ Please fill all required fields")

# ------------------ VIEW & EDIT ------------------
if menu == "View & Edit Schedules":
    st.header("📋 View & Edit All Schedules")

    records = list(collection.find())

    if not records:
        st.info("No schedules available.")
    else:
        # Display table
        df = pd.DataFrame(records).drop(columns=["_id"])
        st.dataframe(df, use_container_width=True)

        st.divider()

        # Editable rows
        for record in records:
            with st.expander(f"{record['trainer_name']} | {record['client_name']}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    name = st.text_input(
                        "Trainer Name",
                        record["trainer_name"],
                        key=f"name{record['_id']}"
                    )
                    email = st.text_input(
                        "Trainer Email",
                        record["trainer_email"],
                        key=f"email{record['_id']}"
                    )
                    client = st.text_input(
                        "Client Name",
                        record["client_name"],
                        key=f"client{record['_id']}"
                    )

                with col2:
                    from_d = st.date_input(
                        "From Date",
                        pd.to_datetime(record["from_date"]),
                        key=f"from{record['_id']}"
                    )
                    to_d = st.date_input(
                        "To Date",
                        pd.to_datetime(record["to_date"]),
                        key=f"to{record['_id']}"
                    )

                with col3:
                    start = st.time_input(
                        "Start Time",
                        pd.to_datetime(record["start_time"]).time(),
                        key=f"start{record['_id']}"
                    )
                    end = st.time_input(
                        "End Time",
                        pd.to_datetime(record["end_time"]).time(),
                        key=f"end{record['_id']}"
                    )

                col_a, col_b, col_c = st.columns(3)

                # UPDATE
                if col_a.button("💾 Update", key=f"update{record['_id']}"):
                    collection.update_one(
                        {"_id": ObjectId(record["_id"])},
                        {"$set": {
                            "trainer_name": name,
                            "trainer_email": email,
                            "client_name": client,
                            "from_date": str(from_d),
                            "to_date": str(to_d),
                            "start_time": str(start),
                            "end_time": str(end)
                        }}
                    )
                    st.success("Updated successfully")

                # SEND EMAIL
                if col_b.button("📧 Send Email", key=f"send{record['_id']}"):
                    try:
                        send_email(name, email, client, from_d, to_d, start, end)
                        st.success("Email sent successfully")
                    except Exception as e:
                        st.error(f"Email failed: {e}")

                # DELETE
                if col_c.button("🗑 Delete", key=f"delete{record['_id']}"):
                    delete_schedule(record["_id"])
                    st.warning("Schedule deleted successfully")
                    st.experimental_rerun()
