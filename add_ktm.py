import shutil
import os
from seed_fleet import seed_data

source_img = r"C:\Users\VIVEK JADHAV\.gemini\antigravity\brain\c0b5edf8-33cb-4afe-b583-0ac19637f88a\ktm_duke_390_1780109928566.png"
dest_img = r"c:\rental\static\images\bikes\ktm_duke_390.png"

try:
    if os.path.exists(source_img):
        shutil.copy(source_img, dest_img)
        print("Image copied successfully.")
    else:
        print("Source image not found.")
except Exception as e:
    print(f"Error copying image: {e}")

try:
    seed_data()
    print("Database updated with the new bike.")
except Exception as e:
    print(f"Error updating database: {e}")
