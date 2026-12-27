"""python -B compare.py : puts the 2D reference beside still.png as compare.png. Needs Pillow."""
import os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); a = Image.open(os.path.join(H, '../../../../public/v2/mascot/bee-snowboard.webp')).convert('RGBA'); w = Image.new('RGBA', a.size, 'white'); w.alpha_composite(a)
S = Image.new('RGB', (2020, 1000), 'white'); S.paste(w.convert('RGB').resize((1000, 1000), Image.LANCZOS), (0, 0)); S.paste(Image.open(os.path.join(H, 'still.png')).resize((1000, 1000), Image.LANCZOS), (1020, 0)); S.paste((225, 225, 225), (1009, 0, 1011, 1000)); S.save(os.path.join(H, 'compare.png'))
