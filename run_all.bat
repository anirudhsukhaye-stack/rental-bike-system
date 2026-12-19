@echo off
echo Running update scripts...
python add_ktm.py
python add_gt.py
echo Starting Bike Rental Flask Application...
python app.py
pause
