import os
try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from seed_fleet import vehicles

def create_images():
    base_dir = os.path.join(os.path.dirname(__file__), 'static', 'images', 'bikes')
    os.makedirs(base_dir, exist_ok=True)
    
    for v in vehicles:
        brand = v[0]
        name = v[1]
        image_url = v[8]
        
        filename = os.path.basename(image_url)
        filepath = os.path.join(base_dir, filename)
        
        if HAS_PIL:
            img = Image.new('RGB', (800, 533), color=(44, 62, 80))
            d = ImageDraw.Draw(img)
            text = f"{brand}\n{name}"
            try:
                font = ImageFont.truetype("arial.ttf", 60)
            except IOError:
                font = ImageFont.load_default()
            d.text((400, 266), text, fill=(236, 240, 241), anchor="mm", align="center", font=font)
            img.save(filepath)
            print(f"Created {filename}")
        else:
            print("Pillow not installed. Please run: pip install Pillow")
            return

if __name__ == '__main__':
    create_images()
