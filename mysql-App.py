import streamlit as st
import mysql_connector_python as mysql
import pandas as pd
from datetime import date

# page configuration
st.set_page_config(page_title="Smart Hostel Management Dashboard", layout="wide")
st.title("🏢 Smart Hostel Management System Dashboard")
st.markdown("---")

# ----------------------------------------------------
# DATABASE CONNECTION
# ----------------------------------------------------
def get_db_connection():
    try:
        conn = mysql.connect(
            host="localhost",
            user="root",         # Update with your MySQL username
            password="password", # Update with your MySQL password
            database="smart_hostel"
        )
        return conn
    except mysql.Error as err:
        st.error(f"Database Connection Error: {err}")
        return None

def run_query(query, params=None):
    conn = get_db_connection()
    if conn is None:
        return None
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if query.strip().upper().startswith("SELECT"):
            columns = [desc[0] for desc in cursor.description]
            data = cursor.fetchall()
            df = pd.DataFrame(data, columns=columns)
            return df
        else:
            conn.commit()
            return True
    except mysql.Error as err:
        st.error(f"SQL Error: {err}")
        return False
    finally:
        cursor.close()
        conn.close()

# ----------------------------------------------------
# NAVIGATION TABS
# ----------------------------------------------------
tab1, tab2 = st.tabs(["📊 View Dashboard Data", "➕ Add New Records"])

# ====================================================
# TAB 1: VIEW DATA
# ====================================================
with tab1:
    st.subheader("System Overview & Quick Metrics")
    
    # Simple analytics cards
    col1, col2, col3, col4 = st.columns(4)
    
    total_students = run_query("SELECT COUNT(*) as count FROM STUDENT")
    total_rooms = run_query("SELECT COUNT(*) as count FROM ROOM")
    pending_fees = run_query("SELECT COUNT(*) as count FROM FEE WHERE Status = 'Pending' OR Status = 'Unpaid'")
    total_hostels = run_query("SELECT COUNT(*) as count FROM HOSTEL")
    
    if total_students is not None: col1.metric("Total Students Enrolled", int(total_students['count'].iloc[0]))
    if total_rooms is not None: col2.metric("Total Managed Rooms", int(total_rooms['count'].iloc[0]))
    if pending_fees is not None: col3.metric("Pending Fee Invoices", int(pending_fees['count'].iloc[0]))
    if total_hostels is not None: col4.metric("Active Hostels", int(total_hostels['count'].iloc[0]))
    
    st.markdown("---")
    
    # Entity View Dropdown
    entity = st.selectbox("Select Table View", ["STUDENT", "ROOM", "HOSTEL", "FEE", "STAFF"])
    st.write(f"### {entity} Records")
    
    df_data = run_query(f"SELECT * FROM {entity}")
    if df_data is not None and not df_data.empty:
        st.dataframe(df_data, use_container_width=True)
    else:
        st.info(f"No records found in the {entity} table yet.")

# ====================================================
# TAB 2: INSERT DATA FORMS
# ====================================================
with tab2:
    st.subheader("Insert New Records Into Database Tables")
    
    target_table = st.selectbox("Choose Target Table to Add Record", ["Hostel", "Room", "Student", "Fee", "Staff"])
    st.markdown("---")
    
    # ------------ HOSTEL FORM ------------
    if target_table == "Hostel":
        st.write("### Add New Hostel Branch")
        with st.form("hostel_form", clear_on_submit=True):
            h_id = st.text_input("Hostel ID* (e.g., H01)")
            h_name = st.text_input("Hostel Name*")
            h_loc = st.text_input("Location / Address")
            
            submit = st.form_submit_button("Save Hostel Record")
            if submit:
                if h_id and h_name:
                    query = "INSERT INTO HOSTEL (Hostel_ID, Hostel_Name, Location) VALUES (%s, %s, %s)"
                    if run_query(query, (h_id, h_name, h_loc)):
                        st.success(f"Hostel '{h_name}' successfully added!")
                else:
                    st.warning("Please fill in all mandatory fields (*)")

    # ------------ ROOM FORM ------------
    elif target_table == "Room":
        st.write("### Register a Room")
        # Fetch available hostels for dropdown matching
        hostels_df = run_query("SELECT Hostel_ID, Hostel_Name FROM HOSTEL")
        
        if hostels_df is not None and not hostels_df.empty:
            hostel_options = {f"{row['Hostel_Name']} ({row['Hostel_ID']})": row['Hostel_ID'] for _, row in hostels_df.iterrows()}
            
            with st.form("room_form", clear_on_submit=True):
                r_id = st.text_input("Room ID* (e.g., RM-101)")
                r_type = st.selectbox("Room Type", ["Single", "Shared (2 Person)", "Shared (3 Person)", "Dormitory"])
                capacity = st.number_input("Capacity", min_value=1, value=2)
                status = st.selectbox("Status", ["Available", "Full", "Under Maintenance"])
                selected_hostel = st.selectbox("Assign to Hostel Branch*", options=list(hostel_options.keys()))
                
                submit = st.form_submit_button("Save Room Record")
                if submit:
                    if r_id:
                        query = "INSERT INTO ROOM (Room_ID, Room_Type, Capacity, Status, Hostel_ID) VALUES (%s, %s, %s, %s, %s)"
                        if run_query(query, (r_id, r_type, capacity, status, hostel_options[selected_hostel])):
                            st.success(f"Room {r_id} registered successfully!")
                    else:
                        st.warning("Room ID is required.")
        else:
            st.error("⚠️ You must add a Hostel record first before adding a Room.")

    # ------------ STUDENT FORM ------------
    elif target_table == "Student":
        st.write("### Register a New Student")
        rooms_df = run_query("SELECT Room_ID FROM ROOM WHERE Status != 'Full'")
        
        if rooms_df is not None and not rooms_df.empty:
            room_options = rooms_df['Room_ID'].tolist()
            
            with st.form("student_form", clear_on_submit=True):
                s_id = st.text_input("Student ID* (e.g., STU001)")
                s_name = st.text_input("Full Name*")
                phone = st.text_input("Phone Number")
                address = st.text_area("Permanent Address")
                selected_room = st.selectbox("Allocate Room ID", options=room_options)
                
                submit = st.form_submit_button("Register Student")
                if submit:
                    if s_id and s_name:
                        query = "INSERT INTO STUDENT (Student_ID, Name, Phone, Address, Room_ID) VALUES (%s, %s, %s, %s, %s)"
                        if run_query(query, (s_id, s_name, phone, address, selected_room)):
                            st.success(f"Student '{s_name}' profile successfully built!")
                    else:
                        st.warning("Please fill out both Student ID and Name.")
        else:
            st.error("⚠️ No functional rooms are available. Register an available room first.")

    # ------------ FEE FORM ------------
    elif target_table == "Fee":
        st.write("### Process/Create Fee Statement")
        students_df = run_query("SELECT Student_ID, Name FROM STUDENT")
        
        if students_df is not None and not students_df.empty:
            student_options = {f"{row['Name']} ({row['Student_ID']})": row['Student_ID'] for _, row in students_df.iterrows()}
            
            with st.form("fee_form", clear_on_submit=True):
                f_id = st.text_input("Invoice/Fee ID*")
                amount = st.number_input("Amount Charged ($)*", min_value=0.0, format="%.2f")
                p_date = st.date_input("Payment Due/Processing Date", value=date.today())
                f_status = st.selectbox("Payment Status", ["Paid", "Pending", "Overdue"])
                selected_student = st.selectbox("Assign to Student*", options=list(student_options.keys()))
                
                submit = st.form_submit_button("Generate Ledger Record")
                if submit:
                    if f_id:
                        query = "INSERT INTO FEE (Fee_ID, Amount, Payment_Date, Status, Student_ID) VALUES (%s, %s, %s, %s, %s)"
                        if run_query(query, (f_id, amount, p_date, f_status, student_options[selected_student])):
                            st.success("Fee transaction logging complete.")
                    else:
                        st.warning("Fee Transaction ID is required.")
        else:
            st.error("⚠️ Add a Student profile prior to constructing Fee invoices.")

    # ------------ STAFF FORM ------------
    elif target_table == "Staff":
        st.write("### Appoint Hostel Staff")
        hostels_df = run_query("SELECT Hostel_ID, Hostel_Name FROM HOSTEL")
        
        if hostels_df is not None and not hostels_df.empty:
            hostel_options = {f"{row['Hostel_Name']} ({row['Hostel_ID']})": row['Hostel_ID'] for _, row in hostels_df.iterrows()}
            
            with st.form("staff_form", clear_on_submit=True):
                st_id = st.text_input("Staff ID*")
                st_name = st.text_input("Staff Member Name*")
                selected_hostel = st.selectbox("Assign to Hostel Facility*", options=list(hostel_options.keys()))
                
                submit = st.form_submit_button("Add Staff Profile")
                if submit:
                    if st_id and st_name:
                        query = "INSERT INTO STAFF (Staff_ID, Name, Hostel_ID) VALUES (%s, %s, %s)"
                        if run_query(query, (st_id, st_name, hostel_options[selected_hostel])):
                            st.success(f"Staff member '{st_name}' added to employment matrix.")
                    else:
                        st.warning("Missing core identification strings.")
        else:
            st.error("⚠️ No structural hostels configured to assign staff members.")