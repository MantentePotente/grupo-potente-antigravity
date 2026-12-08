#!/bin/bash
cd "$(dirname "$0")"
echo "Iniciando Portal Técnico Fueltools en http://127.0.0.1:8080 ..."
(sleep 1.5 && open "http://127.0.0.1:8080") &
/usr/bin/python3 server.py
