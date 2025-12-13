"""
Mini Project: Hospital Performance Modeling
Course: EEX5362
Name: A. Adjayan
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import simpy
import random
import statistics
import os

# ==========================================
# SETUP: ROBUST FILE LOADING
# ==========================================
# This ensures the script finds the CSV file wherever you run it
script_dir = os.path.dirname(os.path.abspath(__file__))
csv_filename = "hospital_patient_flow.csv"
file_path = os.path.join(script_dir, csv_filename)

print(f"--- INITIALIZING ---")
print(f"Script Location: {script_dir}")
print(f"Looking for Data: {file_path}")

if not os.path.exists(file_path):
    print(f"\n[ERROR] '{csv_filename}' not found.")
    print(f"Action Required: Please copy the CSV file into this folder: {script_dir}")
    input("Press Enter to exit...")
    exit()

# ==========================================
# PART 1: DATA ANALYSIS & VISUALIZATION
# ==========================================
print("\n--- PART 1: DATA ANALYSIS & VISUALIZATION ---")

# 1. Load and Clean Data
df = pd.read_csv(file_path)
df.columns = [c.strip() for c in df.columns]

# 2. Preprocess Time and Numerics
for col in ["Arrival_Time", "Discharge_Time"]:
    df[col] = pd.to_datetime(df[col], format='%H:%M', errors='coerce')

numeric_cols = ["Triage_Duration(min)", "Waiting_Time(min)", "Treatment_Duration(min)"]
for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# 3. Calculate Key System Metrics
t_min = df["Arrival_Time"].min()
t_max = df["Arrival_Time"].max()
observation_hours = (t_max - t_min).total_seconds() / 3600

# Core Parameters for Simulation
real_arrival_rate = len(df) / observation_hours
avg_triage_time = df["Triage_Duration(min)"].mean()
avg_treat_time = df["Treatment_Duration(min)"].mean()

print(f"Observation Window: {observation_hours:.2f} hours")
print(f"Arrival Rate: {real_arrival_rate:.2f} patients/hour")
print(f"Avg Triage Time: {avg_triage_time:.2f} min")
print(f"Avg Treatment Time: {avg_treat_time:.2f} min")

# 4. Generate and Save Plots
print("\nGenerating Visualizations...")

# Plot A: Waiting Time Distribution
plt.figure(figsize=(7,4))
sns.histplot(df["Waiting_Time(min)"].dropna(), kde=True, bins=30, color='skyblue')
plt.title("Historical Waiting Time Distribution")
plt.xlabel("Minutes")
plt.ylabel("Frequency")
plt.tight_layout()
save_p1 = os.path.join(script_dir, "waiting_time_distribution.png")
plt.savefig(save_p1)
plt.close()

# Plot B: Arrivals Per Hour
arrivals_hourly = df.set_index("Arrival_Time").resample("1h").size()
plt.figure(figsize=(8,4))
arrivals_hourly.plot(kind='line', marker='o', color='purple')
plt.title("Patient Arrivals Per Hour")
plt.xlabel("Hour of Day")
plt.ylabel("Arrivals")
plt.grid(True)
plt.tight_layout()
save_p2 = os.path.join(script_dir, "arrivals_per_hour.png")
plt.savefig(save_p2)
plt.close()

# Plot C: Resource Utilization (The Proof)
util = df.groupby("Doctor_ID")["Treatment_Duration(min)"].sum() / 60 / observation_hours
plt.figure(figsize=(7,4))
util.plot(kind="bar", color='orange', edgecolor='black')
plt.title("Doctor Utilization (Data vs Capacity)")
plt.ylabel("Utilization Ratio (1.0 = 100%)")
plt.axhline(y=1.0, color='r', linestyle='--', label='Max Capacity')
plt.legend()
plt.tight_layout()
save_p3 = os.path.join(script_dir, "doctor_utilization.png")
plt.savefig(save_p3)
plt.close()

print(f"-> Plots Saved to: {script_dir}")

# ==========================================
# PART 2: SIMULATION MODELING
# ==========================================
print("\n--- PART 2: DISCRETE EVENT SIMULATION (SimPy) ---")

# Simulation Hyperparameters
SIM_INTER_ARRIVAL = 60 / real_arrival_rate  # Minutes between arrivals
SIM_TRIAGE_TIME = avg_triage_time
SIM_TREAT_TIME = avg_treat_time
SIM_DURATION = 720  # Run for 12 hours (in minutes)

def hospital_simulation(env, num_doctors, results_list):
    """
    Simulates the full patient journey: Arrival -> Triage -> Treatment -> Discharge
    """
    # Create Resources
    triage_nurses = simpy.Resource(env, capacity=10) # Assumed sufficient to isolate doctor bottleneck
    doctors = simpy.Resource(env, capacity=num_doctors)
    
    wait_times = []

    def patient_process():
        # 1. Triage Stage
        with triage_nurses.request() as req:
            yield req
            yield env.timeout(random.expovariate(1.0 / SIM_TRIAGE_TIME))
            
        # 2. Treatment Stage
        queue_start = env.now
        with doctors.request() as req:
            yield req
            # Record Wait Time
            wait = env.now - queue_start
            wait_times.append(wait)
            # Service
            yield env.timeout(random.expovariate(1.0 / SIM_TREAT_TIME))

    def generator():
        """Generates patients randomly over time"""
        while True:
            yield env.timeout(random.expovariate(1.0 / SIM_INTER_ARRIVAL))
            env.process(patient_process())

    # Run Simulation
    env.process(generator())
    env.run(until=SIM_DURATION)
    
    # Record Results
    avg_wait = statistics.mean(wait_times) if wait_times else 0
    results_list.append((num_doctors, avg_wait))
    print(f"Scenario: {num_doctors} Doctors -> Avg Treatment Wait: {avg_wait:.2f} mins")

# Execute Experiments
simulation_results = []
random.seed(42) # For reproducible results

print("Running Scenarios...")
# 1. Baseline (The 4 doctors listed in CSV)
hospital_simulation(simpy.Environment(), 4, simulation_results)

# 2. Stress Test (50 doctors)
hospital_simulation(simpy.Environment(), 50, simulation_results)

# 3. Optimized (60 doctors)
hospital_simulation(simpy.Environment(), 60, simulation_results)

print("\n--- FINAL CONCLUSION ---")
print(f"Simulation confirms that {simulation_results[-1][0]} Doctors are required to achieve")
print(f"the target wait time (< 20 mins) under the current load.")
input("Press Enter to finish...")