"""
Hospital Patient Flow Simulation
Course: EEX5362 - Performance Modeling
Mini Project
"""

import simpy
import random
import statistics
import pandas as pd

# --- CONFIGURATION & HYPERPARAMETERS ---
RANDOM_SEED = 42
SIM_TIME = 720          # Run for 12 hours (720 minutes)
AVG_ARRIVAL_INTERVAL = 0.72  # Derived from dataset (minutes)
AVG_TRIAGE_DURATION = 5.93   # Derived from dataset (minutes)
AVG_TREATMENT_DURATION = 36.15 # Derived from dataset (minutes)

# Resource Configuration (Experiments)
# We use 60 Doctors based on our analysis that 4 is insufficient for the load
NUM_TRIAGE_NURSES = 10       
NUM_DOCTORS = 60             

class Hospital(object):
    """
    The Hospital system containing resources (Nurses, Doctors)
    and processes (Triage, Treatment).
    """
    def __init__(self, env, num_nurses, num_doctors):
        self.env = env
        self.nurse = simpy.Resource(env, num_nurses)
        self.doctor = simpy.Resource(env, num_doctors)

    def triage(self, patient):
        yield self.env.timeout(random.expovariate(1.0 / AVG_TRIAGE_DURATION))

    def treat(self, patient):
        yield self.env.timeout(random.expovariate(1.0 / AVG_TREATMENT_DURATION))

def patient_flow(env, name, hospital, data_log):
    """
    Simulates the lifecycle of a patient:
    Arrival -> Triage Queue -> Triage -> Treatment Queue -> Treatment -> Discharge
    """
    arrival_time = env.now
    
    # --- STAGE 1: TRIAGE ---
    with hospital.nurse.request() as request:
        yield request # Wait for nurse
        triage_wait = env.now - arrival_time
        yield env.process(hospital.triage(name))
    
    # --- STAGE 2: TREATMENT ---
    arrival_treatment_q = env.now
    with hospital.doctor.request() as request:
        yield request # Wait for doctor
        treatment_wait = env.now - arrival_treatment_q
        yield env.process(hospital.treat(name))

    # --- LOGGING ---
    total_time = env.now - arrival_time
    data_log.append({
        'Patient_ID': name,
        'Triage_Wait': triage_wait,
        'Treatment_Wait': treatment_wait,
        'Total_Time': total_time
    })

def setup(env, num_nurses, num_doctors, arrival_rate, data_log):
    """Generates patients at random intervals"""
    hospital = Hospital(env, num_nurses, num_doctors)
    i = 0
    while True:
        yield env.timeout(random.expovariate(1.0 / arrival_rate))
        i += 1
        env.process(patient_flow(env, f'P{i}', hospital, data_log))

def run_simulation(n_doctors):
    """Runs a single simulation experiment"""
    print(f"--- Running Simulation with {n_doctors} Doctors ---")
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    data_log = []
    
    env.process(setup(env, NUM_TRIAGE_NURSES, n_doctors, AVG_ARRIVAL_INTERVAL, data_log))
    env.run(until=SIM_TIME)
    
    # Analyze Results
    df_res = pd.DataFrame(data_log)
    if not df_res.empty:
        avg_wait = df_res['Treatment_Wait'].mean()
        print(f"Processed {len(df_res)} patients.")
        print(f"Average Treatment Wait Time: {avg_wait:.2f} minutes")
        return avg_wait
    return 0

if __name__ == "__main__":
    # Experiment: Compare strict resource constraint vs optimal
    results = {}
    
    # 1. Baseline (Low resources - Theoretical Failure)
    # results[4] = run_simulation(4) 
    
    # 2. Optimized (High resources - Stable)
    results[60] = run_simulation(60)
    
    # 3. Stress Test (Slightly less resources)
    results[50] = run_simulation(50)

    print("\nSummary of Findings:")
    for doc_count, wait_time in results.items():
        print(f"Doctors: {doc_count} -> Avg Wait: {wait_time:.2f} min")