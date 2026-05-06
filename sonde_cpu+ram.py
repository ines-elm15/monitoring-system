#!/usr/bin/env python3
import psutil
from datetime import datetime


#j'initialise une collection appelée CPU_RAM
def collect_cpu_ram():
    
    #récupère la date actuelle
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    #récupére le pourcentage grace à psutil chaque seconde
    cpu_percent = psutil.cpu_percent(interval=1)
    #récupère informations sur la mémoire vive de la RAM
    ram = psutil.virtual_memory()
    #récupère le pourcentage
    ram_percent = ram.percent
    
    #affiche la date/heure avec l'utilisation du CPU et de la RAM
    print(f"[{now}] CPU: {cpu_percent}% | RAM: {ram_percent}%")

if __name__ == "__main__":
    collect_cpu_ram()
