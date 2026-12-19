import os
import urllib.request
import urllib.parse
from seed_fleet import vehicles

def fetch_images():
    base_dir = os.path.join(os.path.dirname(__file__), 'static', 'images', 'bikes')
    os.makedirs(base_dir, exist_ok=True)
    
    for v in vehicles:
        brand = v[0]
        name = v[1]
        image_url = v[8]  # brand, name, model, cc, type, pph, ppd, fuel, image_url
        
        # image_url looks like /static/images/bikes/yamaha_r1.jpg
        filename = os.path.basename(image_url)
        filepath = os.path.join(base_dir, filename)
        
        if not os.path.exists(filepath):
            text = f"{brand} {name}"
            # URL encode the text
            encoded_text = urllib.parse.quote(text)
            url = f"https://placehold.co/800x533/2c3e50/ecf0f1/png?text={encoded_text}"
            print(f"Fetching {url} -> {filename}")
            try:
                # Need to pass User-Agent because some APIs block default urllib User-Agent
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req) as response, open(filepath, 'wb') as out_file:
                    data = response.read()
                    out_file.write(data)
                print(f"Successfully saved {filename}")
            except Exception as e:
                print(f"Failed to fetch {filename}: {e}")
        else:
            print(f"Skipping {filename}, already exists.")

if __name__ == '__main__':
    fetch_images()
