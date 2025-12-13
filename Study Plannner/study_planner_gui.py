import streamlit as st
import pandas as pd
from sklearn.linear_model import LinearRegression
import datetime

# ==========================================
# 1. ML MODEL (Predicting Total Effort)
# ==========================================
data = {
    'Difficulty': [3, 5, 8, 2, 9, 6, 4, 7, 10, 1],
    'Last_Score': [85, 70, 45, 90, 40, 60, 75, 55, 30, 95],
    'Hours_Needed': [2, 4, 8, 1, 10, 5, 3, 6, 12, 1] 
}
df = pd.DataFrame(data)
model = LinearRegression()
model.fit(df[['Difficulty', 'Last_Score']], df['Hours_Needed'])

def predict_total_hours(diff, score):
    pred = model.predict([[diff, score]])
    return max(2.0, round(pred[0], 1)) # Minimum 2 hours to ensure meaningful study

# ==========================================
# 2. SETUP & INPUTS
# ==========================================
st.set_page_config(page_title="Balanced Exam Planner", page_icon="⚖️")
st.title("⚖️ Balanced Study Planner")
st.markdown("This system spreads your study load evenly **until the exam day**.")

if 'subjects' not in st.session_state:
    st.session_state.subjects = []

# Sidebar
st.sidebar.header("Configure Plan")
today = datetime.date.today()
daily_limit = st.sidebar.number_input("Max Study Hours per Day", 1.0, 12.0, 5.0)

with st.sidebar.form("add_sub"):
    st.write("Add Subject Details:")
    s_name = st.text_input("Subject Name")
    s_date = st.date_input("Exam Date", min_value=today + datetime.timedelta(days=2))
    s_diff = st.slider("Difficulty", 1, 10, 5)
    s_score = st.number_input("Last Score", 0, 100, 60)
    
    if st.form_submit_button("Add Subject"):
        if s_name:
            needed = predict_total_hours(s_diff, s_score)
            st.session_state.subjects.append({
                'Subject': s_name,
                'Exam_Date': s_date,
                'Total_Hours': needed,
                'Remaining_Hours': needed
            })
            st.success(f"Added {s_name}")

if st.sidebar.button("Clear All"):
    st.session_state.subjects = []
    st.experimental_rerun()

# ==========================================
# 3. BALANCED SCHEDULING LOGIC
# ==========================================

if st.session_state.subjects:
    st.subheader("Your Subjects")
    st.table(pd.DataFrame(st.session_state.subjects)[['Subject', 'Exam_Date', 'Total_Hours']])

    if st.button("Generate Balanced Schedule"):
        st.subheader("🗓️ Daily Study Roadmap")
        
        # We need a working copy of the subjects
        # We process DAY BY DAY from Today -> Last Exam Date
        
        last_exam = max(s['Exam_Date'] for s in st.session_state.subjects)
        current_date = today
        schedule_log = []
        
        # Reset remaining hours to total (in case user clicks button twice)
        working_subjects = [s.copy() for s in st.session_state.subjects]
        
        while current_date < last_exam:
            
            day_capacity = daily_limit
            day_tasks = []
            
            # Identify which subjects are active (Exam is in future)
            # AND still need study hours
            active_subjects = [s for s in working_subjects if s['Exam_Date'] > current_date and s['Remaining_Hours'] > 0]
            
            if not active_subjects:
                # Skip day if no exams pending
                current_date += datetime.timedelta(days=1)
                continue
                
            # --- THE BALANCING ALGORITHM ---
            # Instead of picking one subject and finishing it, we calculate a "Daily Portion"
            # Formula: Daily_Portion = Remaining_Hours / Days_Left_Until_Exam
            
            for sub in active_subjects:
                days_left = (sub['Exam_Date'] - current_date).days
                
                # Avoid division by zero
                days_left = max(1, days_left)
                
                # Calculate ideal amount to study today to stay on track
                daily_portion = sub['Remaining_Hours'] / days_left
                
                # If the portion is tiny (e.g. 0.1 hours), round it up slightly or keep it
                daily_portion = round(daily_portion, 2)
                
                # We add this to a temporary list to check against daily_capacity
                sub['daily_target'] = daily_portion

            # Sort by who needs the most time today (Prioritize heavy loads)
            active_subjects.sort(key=lambda x: x['daily_target'], reverse=True)

            # Assign hours
            for sub in active_subjects:
                if day_capacity <= 0.1:
                    break
                
                # We study either the Target Portion OR whatever time is left in the day
                actual_time = min(sub['daily_target'], day_capacity)
                
                # If actual_time is very small, skip to keep schedule clean
                if actual_time < 0.1: 
                    continue
                    
                sub['Remaining_Hours'] -= actual_time
                day_capacity -= actual_time
                
                day_tasks.append(f"**{sub['Subject']}**: {round(actual_time, 1)}h")

            # Save the day's plan
            date_str = current_date.strftime("%A, %d %b")
            if day_tasks:
                schedule_log.append(f"👉 **{date_str}**: {' | '.join(day_tasks)}")
            else:
                schedule_log.append(f"⚪ **{date_str}**: Light Review / Rest Day")

            current_date += datetime.timedelta(days=1)

        # Output
        for log in schedule_log:
            st.markdown(log)
            
        # Check if we finished everything
        unfinished = [s['Subject'] for s in working_subjects if s['Remaining_Hours'] > 0.5]
        if unfinished:
            st.warning(f"⚠️ Warning: Daily limit was too low to finish: {', '.join(unfinished)}. Increase study hours!")
        else:
            st.success("🎉 Perfect Distribution! You will study consistently until every exam.")

else:
    st.info("Please add subjects to begin.")