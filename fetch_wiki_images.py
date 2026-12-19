import urllib.request
import urllib.parse
import json
import os

bikes_to_search = {
    "yamaha_mt_15.jpg": "Yamaha MT-15",
    "suzuki_gixxer_250.jpg": "Suzuki Gixxer 250",
    "honda_activa_6g.jpg": "Honda Activa",
    "tvs_ntorq_125.jpg": "TVS NTORQ",
    "tvs_jupiter_125.jpg": "TVS Jupiter",
    "honda_dio.jpg": "Honda Dio",
    "suzuki_access_125.jpg": "Suzuki Access 125",
    "suzuki_burgman_street.jpg": "Suzuki Burgman Street",
    "yamaha_fascino_125.jpg": "Yamaha Fascino",
    "ather_450x.jpg": "Ather Energy",
    "ola_s1_pro.jpg": "Ola S1",
    "tvs_iqube.jpg": "TVS iQube",
    "bajaj_chetak_premium.jpg": "Bajaj Chetak",
    "honda_cb350_hness.jpg": "Honda CB350",
    "bajaj_avenger_cruise_220.jpg": "Bajaj Avenger",
    "hero_xpulse_200_4v.jpg": "Hero Xpulse 200"
}

base_dir = os.path.join('static', 'images', 'bikes')

def search_wiki_image(title):
    url = f"https://en.wikipedia.org/w/api.php?action=query&prop=pageimages|images&format=json&piprop=original&titles={urllib.parse.quote(title)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            pages = data['query']['pages']
            for page_id in pages:
                if 'original' in pages[page_id]:
                    return pages[page_id]['original']['source']
    except Exception as e:
        print(f"Failed to search {title}: {e}")
    return None

for filename, search_title in bikes_to_search.items():
    img_url = search_wiki_image(search_title)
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
        print(f"No original image found for {search_title} on Wikipedia.")
