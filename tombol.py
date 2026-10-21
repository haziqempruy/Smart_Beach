import time
import subprocess
import os

file_log = r"C:\Server_SmartBeach\logs\latest.log"

print("Sistem siaga. Menunggu tombol ditekan di dalam game...")

if not os.path.exists(file_log):
    print(f"[ERROR] File log tidak ditemukan di: {file_log}")
    exit()

with open(file_log, 'r', encoding='utf-8', errors='ignore') as f:
    # Lompat ke baris paling akhir log saat skrip mulai berjalan
    f.seek(0, 2)
    
    while True:
        baris = f.readline()
        if not baris:
            time.sleep(0.2)
            continue
            
        b = baris.lower()
        
        if "start_case1" in b:
            print("\n>> Tombol 1 Ditekan: Skenario Aman (Case 1)...")
            subprocess.run(["python", "main.py", "case1"])
            print("\nSistem siaga kembali...")

        elif "start_case2" in b:
            print("\n>> Tombol 2 Ditekan: Skenario Rip Current (Case 2)...")
            subprocess.run(["python", "main.py", "case2"])
            print("\nSistem siaga kembali...")

        elif "start_case3" in b:
            print("\n>> Tombol 3 Ditekan: Proteksi Zona Anak (Case 3)...")
            subprocess.run(["python", "main.py", "case3"])
            print("\nSistem siaga kembali...")

        elif "start_case4" in b:
            print("\n>> Tombol 4 Ditekan: Badai Ekstrem (Case 4)...")
            subprocess.run(["python", "main.py", "case4"])
            print("\nSistem siaga kembali...")