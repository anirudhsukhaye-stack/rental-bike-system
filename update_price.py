import sqlite3
import re

# 1. Update Database
conn = sqlite3.connect('database.db')
cursor = conn.cursor()
cursor.execute('UPDATE bikes SET price_per_hour = 200.0 WHERE price_per_hour < 200.0')
conn.commit()
conn.close()
print('Database prices updated successfully.')

# 2. Update seed_fleet.py
with open('seed_fleet.py', 'r') as f:
    content = f.read()

# The tuples in seed_fleet.py look like:
# ('Brand', 'Model', 'Year', 'CC', 'Type', 50.0, 400.0, 'Petrol', '/static/images/bikes/...')
# We can use a regex to find the price_per_hour and replace it if it's less than 200.
# A regex to match the tuple elements: 
# r"('[^']+',\s*'[^']+',\s*'[^']+',\s*'[^']+',\s*'[^']+',\s*)([0-9]+\.[0-9]+)(,\s*[0-9]+\.[0-9]+,\s*'[^']+',\s*'[^']+')\)"

def replacer(match):
    prefix = match.group(1)
    price_per_hour = float(match.group(2))
    suffix = match.group(3)
    if price_per_hour < 200.0:
        price_per_hour = 200.0
    return f"{prefix}{price_per_hour}{suffix}"

pattern = r"('[^']+',\s*'[^']+',\s*'[^']+',\s*'[^']+',\s*'[^']+',\s*)([0-9]+\.[0-9]+)(,\s*[0-9]+\.[0-9]+,\s*'[^']+',\s*'[^']+'\))"
new_content = re.sub(pattern, replacer, content)

with open('seed_fleet.py', 'w') as f:
    f.write(new_content)

print('seed_fleet.py prices updated successfully.')
