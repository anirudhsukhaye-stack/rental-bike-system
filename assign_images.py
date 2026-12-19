import os, random, shutil
from seed_fleet import vehicles

base_dir = os.path.join('static', 'images', 'bikes')
# Get all large realistic images already present in the folder
all_files = os.listdir(base_dir)
large_images = [
    f for f in all_files 
    if os.path.getsize(os.path.join(base_dir, f)) > 50000 
    and not f.startswith('hero_splendor') 
    and not f.startswith('hero_hf') 
    and not f.startswith('honda_sp_125') 
    and not f.startswith('bajaj_pulsar')
    and not f.startswith('tvs_apache_rtr_160')
]

if not large_images:
    print("No large images found to assign.")
else:
    for v in vehicles:
        image_url = v[8]
        filename = os.path.basename(image_url)
        filepath = os.path.join(base_dir, filename)
        
        # We already have newly generated realistic images for these 6
        if filename in ['hero_splendor_plus.jpg', 'hero_hf_deluxe.jpg', 'honda_sp_125.jpg', 'bajaj_pulsar_150.jpg', 'bajaj_pulsar_ns200.jpg', 'tvs_apache_rtr_160.jpg']:
            continue
            
        # Pick a random realistic image to copy over
        random_src = random.choice(large_images)
        shutil.copy(os.path.join(base_dir, random_src), filepath)
        print(f'Assigned {random_src} to {filename}')
