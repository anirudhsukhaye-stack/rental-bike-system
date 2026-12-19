import shutil
import os

# This script helps move images from a source directory to the project static folder
# Update source_dir to where your images are located
source_dir = 'temp_images' 
target_dir = os.path.join('static', 'img')

if not os.path.exists(target_dir):
    os.makedirs(target_dir)

mapping = {
    'bike1.png': 'bike1.jpg',
    'bike2.png': 'bike2.jpg',
    'bike3.png': 'bike3.jpg',
    'bike4.png': 'bike4.jpg',
    'bike5.png': 'bike5.jpg',
    'bike6.png': 'bike6.jpg'
}

print(f"Looking for images in: {os.path.abspath(source_dir)}")

if os.path.exists(source_dir):
    for src_name, dst_name in mapping.items():
        src_path = os.path.join(source_dir, src_name)
        dst_path = os.path.join(target_dir, dst_name)
        if os.path.exists(src_path):
            shutil.copy(src_path, dst_path)
            print(f'Copied {src_name} to {dst_name}')
        else:
            print(f'Source {src_name} not found.')
else:
    print(f'Source directory {source_dir} not found. Please place images there.')
