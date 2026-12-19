from PIL import ImageFont
try:
    font = ImageFont.truetype('arial.ttf', 60)
    print('Arial found!')
except Exception as e:
    print('Error:', e)
