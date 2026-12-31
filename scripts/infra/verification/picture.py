"""Write what the fake camera of Chromium sees: a card on a table, in one frame of MJPEG.

    python picture.py <file>

The card is red on its left and blue on its right: a mirrored photo would swap them. The strips
above and below are green, and the guide leaves them out of the photo of a document.
"""

import sys

from PIL import Image, ImageDraw, ImageFont

picture = Image.new("RGB", (1920, 1080), "green")
draw = ImageDraw.Draw(picture)
draw.rectangle((150, 40, 960, 1040), fill="red")
draw.rectangle((960, 40, 1770, 1040), fill="blue")
font = ImageFont.load_default(size=48)
draw.text((420, 300), "ANA LOPEZ PRUEBA", font=font, fill="white")
draw.text((420, 400), "CLAVE LOPA900101", font=font, fill="white")
picture.save(sys.argv[1], format="JPEG", quality=95)
