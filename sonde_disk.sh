#!/bin/bash

#execute date puis stock dans DATE
DATE=$(date '+%Y-%m-%d %H:%M:%S')
#stocke dans DISK_USAGE le pourcentage du DISK
DISK_USAGE=$(df -h / | awk 'NR==2 {print $5}')
#affiche le tout
echo "[$DATE] Disk usage on / : $DISK_USAGE"
