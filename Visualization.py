import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Get the folder where this script (Visualization.py) is located
script_dir = os.path.dirname(os.path.abspath(__file__))
# Create the full path to the csv file
file_path = os.path.join(script_dir, "hospital_patient_flow.csv")

print(f"Looking for file at: {file_path}")

# Load Data
try:
    df = pd.read_csv(file_path)
    print("File loaded successfully!")
except FileNotFoundError:
    print("\nERROR: File still not found.")
    print(f"Please make sure 'hospital_patient_flow.csv' is inside this folder: {script_dir}")
    exit()

# ... rest of your code ...

# Convert Times
for col in ["Arrival_Time", "Discharge_Time"]:
    df[col] = pd.to_datetime(df[col], format='%H:%M', errors='coerce')

# Convert Numerics
numeric_cols = ["Triage_Duration(min)", "Waiting_Time(min)", "Treatment_Duration(min)"]
for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Calculate hours for utilization
t_min = df["Arrival_Time"].min()
t_max = df["Arrival_Time"].max()
hours = (t_max - t_min).total_seconds() / 3600

# 1. Waiting Time Distribution
plt.figure(figsize=(7,4))
sns.histplot(df["Waiting_Time(min)"].dropna(), kde=True, bins=30, color='skyblue')
plt.title("Waiting Time Distribution")
plt.xlabel("Minutes")
plt.ylabel("Frequency")
plt.tight_layout()
plt.savefig("waiting_time_distribution.png")
plt.close()

# 2. Arrivals Per Hour
arrivals_hourly = df.set_index("Arrival_Time").resample("1h").size()
plt.figure(figsize=(8,4))
arrivals_hourly.plot(kind='line', marker='o')
plt.title("Patient Arrivals Per Hour")
plt.xlabel("Hour of Day")
plt.ylabel("Number of Patients")
plt.grid(True)
plt.tight_layout()
plt.savefig("arrivals_per_hour.png")
plt.close()

# 3. Triage Level Distribution
plt.figure(figsize=(6,4))
df["Triage_Level"].value_counts().plot(kind="bar", color=['red', 'orange', 'green'])
plt.title("Patient Distribution by Triage Level")
plt.xlabel("Triage Level")
plt.ylabel("Count")
plt.tight_layout()
plt.savefig("triage_levels.png")
plt.close()

# 4. Doctor Utilization (The "Impossible" Load)
util = df.groupby("Doctor_ID")["Treatment_Duration(min)"].sum() / 60 / hours
plt.figure(figsize=(7,4))
util.plot(kind="bar", color='purple')
plt.title("Doctor Utilization (Calculated from Data)")
plt.ylabel("Utilization Ratio (1.0 = 100%)")
plt.axhline(y=1.0, color='r', linestyle='--', label='Max Possible Capacity (1.0)')
plt.legend()
plt.tight_layout()
plt.savefig("doctor_utilization.png")
plt.close()

print("Plots generated.")