#!/usr/bin/env python3
import psutil
from datetime import datetime

def collect_users_and_processes():
    
    #attrape la date
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    #donne le nombre de connexion totales
    users = len(psutil.users())
    #donne le nombre de PID actifs
    processes = len(psutil.pids())
    #affiche le tout
    print(f"[{now}] Users connected: {users} | Processes: {processes}")

if __name__ == "__main__":
    collect_users_and_processes()
