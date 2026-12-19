import os, shutil
from seed_fleet import vehicles
from PIL import Image, ImageDraw, ImageFont

base_dir = os.path.join('static', 'images', 'bikes')

# Map bikes to exactly matching real images if we have them
matching_map = {
    'yamaha_r15_v4.jpg': 'yamaha_r15.jpg',
    'ktm_rc_200.jpg': 'ktm_duke_200.jpg',
    'ktm_duke_390.jpg': 'ktm_duke_390.png',
    'tvs_apache_rr_310.jpg': 'tvs_apache.jpg',
    'royalenfield_classic_350.jpg': 'royal_enfield_classic_350.jpg',
    'royalenfield_hunter_350.jpg': 'royal_enfield.jpg',
    'royalenfield_himalayan_450.jpg': 'royal_enfield_himalayan_450.jpg'
}

# The ones we successfully generated using AI are already correct
ai_generated = [
    'hero_splendor_plus.jpg', 
    'hero_hf_deluxe.jpg', 
    'honda_sp_125.jpg', 
    'bajaj_pulsar_150.jpg', 
    'bajaj_pulsar_ns200.jpg', 
    'tvs_apache_rtr_160.jpg'
]

for v in vehicles:
    brand = v[0]
    name = v[1]
    image_url = v[8]
    filename = os.path.basename(image_url)
    filepath = os.path.join(base_dir, filename)
    
    if filename in ai_generated:
        print(f"{filename} is AI generated, skipping.")
        continue
        
    if filename in matching_map:
        src = os.path.join(base_dir, matching_map[filename])
        if os.path.exists(src):
            shutil.copy(src, filepath)
            print(f"Mapped exact real image {matching_map[filename]} to {filename}")
            continue
            
    # For all others, they are currently mismatched! We will replace them with a correct text placeholder.
    img = Image.new('RGB', (800, 533), color=(44, 62, 80))
    d = ImageDraw.Draw(img)
    text = f"{brand}\n{name}"
    try:
        font = ImageFont.truetype("arial.ttf", 60)
    except IOError:
        font = ImageFont.load_default()
    d.text((400, 266), text, fill=(236, 240, 241), anchor="mm", align="center", font=font)
    img.save(filepath)
    print(f"Created text placeholder for {filename}")

print("Fixed mismatches!")
