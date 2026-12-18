"""Generate the launcher resources from one G outline, including small Windows sizes."""
from PIL import Image, ImageDraw

MARK = [(12,3),(41,3),(37,11),(16,11),(10,31),(25,31),(27,25),(18,25),
        (20,17),(39,17),(32,39),(0,39)]

def build_icon(folder):
    icon = Image.new("RGBA", (1024,1024))
    draw = ImageDraw.Draw(icon)
    draw.polygon([(40+23*x,29+23*y) for x,y in MARK],fill="#62e9c2")
    icon = icon.resize((256,256),Image.Resampling.LANCZOS)
    icon.save(folder/"icon.png")
    icon.save(folder/"icon.ico", sizes=[(i,i) for i in (16,20,24,32,40,48,64,96,128,256)])
