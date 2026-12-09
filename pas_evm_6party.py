import serial
import time
import pandas as pd
from datetime import datetime

# Change 'COM3' to your Nano's port (check Arduino IDE -> Tools -> Port)
SERIAL_PORT = 'COM3'
BAUD_RATE = 9600
CSV_FILE = "voters.csv"

# 6 Contesting Parties / Candidates (Update names before 11 Dec)
CANDIDATES = {
    1: "Party 1 (9A Mandate - Cand A)",
    2: "Party 2 (9A Mandate - Cand B)",
    3: "Party 3 (9B Charter - Cand C)",
    4: "Party 4 (9B Charter - Cand D)",
    5: "Party 5 (9C Sovereign / Equity - Cand E)",
    6: "Party 6 (9C Women-Reserved - Cand F)"
}

tally = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}

# Load student roster
df = pd.read_csv(CSV_FILE)
df['Roll_No'] = df['Roll_No'].astype(str)

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("\n==================================================")
    print(" PAS SCHOOL ELECTION 2026 - 6-BUTTON EVM ONLINE")
    print("==================================================")
except Exception as e:
    print(f"Connection Failed: {e}")
    exit()

while True:
    print("\n--------------------------------------------------")
    roll = input("Enter Student Roll No (or type 'RESULT' to end): ").strip()

    if roll.upper() == 'RESULT':
        print("\n============== OFFICIAL ELECTION RESULTS ==============")
        for num, label in CANDIDATES.items():
            print(f"Button {num} | {label}: {tally[num]} votes")
        print("-------------------------------------------------------")
        print(f"Total Turnout: {sum(tally.values())} / {len(df)} students")
        print("=======================================================")
        break

    student = df[df['Roll_No'] == roll]
    if student.empty:
        print(f"[ERROR] Roll No '{roll}' not found in voters.csv!")
        continue

    if student.iloc[0]['Status'] == 'VOTED':
        print(f"[BLOCKED] {student.iloc[0]['Name']} (Roll {roll}) has ALREADY VOTED!")
        continue

    s_name = student.iloc[0]['Name']
    print(f"VERIFIED: {s_name} | Unlocking 6-Button EVM...")
    
    # Send Unlock command to Nano
    ser.reset_input_buffer()
    ser.write(b'U')
    print("[ACTIVE] Green LED ON. Waiting for voter to press 1 of 6 buttons...")

    while True:
        if ser.in_waiting > 0:
            msg = ser.readline().decode('utf-8', errors='ignore').strip()
            if msg.startswith("VOTE:"):
                choice = int(msg.split(":")[1])
                tally[choice] += 1

                # Update spreadsheet immediately
                idx = df[df['Roll_No'] == roll].index[0]
                df.at[idx, 'Status'] = 'VOTED'
                df.at[idx, 'Timestamp'] = datetime.now().strftime("%I:%M:%S %p")
                df.to_csv(CSV_FILE, index=False)

                print(f"[RECORDED] Vote logged for {s_name}. Spreadsheet updated!")
                break
