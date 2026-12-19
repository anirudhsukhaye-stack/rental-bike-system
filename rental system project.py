import shutil
import os
from seed_fleet import seed_data

source_img = r"C:\Users\VIVEK JADHAV\.gemini\antigravity\brain\c0b5edf8-33cb-4afe-b583-0ac19637f88a\gt_bike_1780110125990.png"
dest_img = r"c:\rental\static\images\bikes\gt_bike.png"

try:
    if os.path.exists(source_img):
        shutil.copy(source_img, dest_img)
        print("GT Image copied successfully.")
    else:
        print("Source GT image not found.")
except Exception as e:
    print(f"Error copying image: {e}")

try:
    seed_data()
    print("Database updated with the GT bike.")
except Exception as e:
    print(f"Error updating database: {e}")
