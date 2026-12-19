import urllib.request
import urllib.parse
import json
import re
import os
import time

bikes_to_search = {
    "suzuki_gixxer_250.jpg": "Suzuki Gixxer 250",
    "tvs_ntorq_125.jpg": "TVS NTORQ 125 scooter",
    "suzuki_burgman_street.jpg": "Suzuki Burgman Street",
    "yamaha_fascino_125.jpg": "Yamaha Fascino 125",
    "ather_450x.jpg": "Ather 450x scooter",
    "ola_s1_pro.jpg": "Ola S1 Pro scooter",
    "tvs_iqube.jpg": "TVS iQube scooter",
    "bajaj_chetak_premium.jpg": "Bajaj Chetak electric",
    "honda_cb350_hness.jpg": "Honda H'ness CB350",
    "bajaj_avenger_cruise_220.jpg": "Bajaj Avenger Cruise 220",
    "ktm_390_adventure.jpg": "KTM 390 Adventure",
    "hero_xpulse_200_4v.jpg": "Hero Xpulse 200 4V"
}

base_dir = os.path.join('static', 'images', 'bikes')

def search_ddg_image(query):
    try:
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query + " motorcycle")
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        with urllib.request.urlopen(req) as response:
            html = response.read().decode('utf-8')
            # Look for image links in the HTML
            # duckduckgo html doesn't show images directly, only links. 
            # We can't easily scrape images from standard DDG html without javascript.
            pass
    except Exception as e:
        print(f"Failed DDG {query}: {e}")
    return None

def fetch_wiki_commons(query):
    url = f"https://en.wikipedia.org/w/api.php?action=query&prop=pageimages|images&format=json&piprop=original&titles={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebkit/537.36'})
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            pages = data['query']['pages']
            for page_id in pages:
                if 'original' in pages[page_id]:
                    return pages[page_id]['original']['source']
    except Exception as e:
        pass
    return None

for filename, search_title in bikes_to_search.items():
    img_url = fetch_wiki_commons(search_title)
    if not img_url:
        img_url = fetch_wiki_commons(search_title.split()[0] + " " + search_title.split()[1]) # Try shorter name
    
    if img_url:
        filepath = os.path.join(base_dir, filename)
        print(f"Found image for {search_title}: {img_url}")
        try:
            req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response, open(filepath, 'wb') as out_file:
                out_file.write(response.read())
            print(f"Saved {filename}")
        except Exception as e:
            print(f"Failed to download {img_url}: {e}")
    else:
        print(f"No image found for {search_title}")
    time.sleep(1) # prevent 429
