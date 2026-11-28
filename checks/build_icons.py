"""Generate Android-compatible PNG icons from the existing TOS logo asset."""
import base64, io, pathlib, re
from PIL import Image, ImageOps
root=pathlib.Path(__file__).resolve().parents[1]/'site'
src=(root/'icon.svg').read_text()
m=re.search(r'data:image/webp;base64,([A-Za-z0-9+/=]+)',src)
if not m: raise ValueError('TOS emblem missing')
logo=Image.open(io.BytesIO(base64.b64decode(m.group(1)))).convert('RGBA')
# Remove the neutral white matte while retaining colored emblem strokes.
pixels=logo.load()
for y in range(logo.height):
    for x in range(logo.width):
        r,g,b,a=pixels[x,y]
        white=min(r,g,b)
        if white>=248 and max(r,g,b)-white<=12:
            pixels[x,y]=(r,g,b,0)
        elif white>220 and max(r,g,b)-white<25:
            pixels[x,y]=(r,g,b,round(a*(248-white)/28) if white<248 else 0)
logo.save(root/'tos-emblem.png')
for size,mask in [(192,False),(512,False),(512,True)]:
    canvas=Image.new('RGBA',(size,size),'#071321')
    side=round(size*(.66 if mask else .83))
    tile=Image.new('RGBA',(side,side),(0,0,0,0))
    art=ImageOps.contain(logo,(round(side*.94),round(side*.94)),Image.Resampling.LANCZOS)
    tile.alpha_composite(art,((side-art.width)//2,(side-art.height)//2))
    canvas.alpha_composite(tile,((size-side)//2,(size-side)//2))
    name='tos-maskable-512.png' if mask else f'tos-icon-{size}.png'
    canvas.convert('RGB').save(root/name,optimize=True)
    with Image.open(root/name) as check: assert check.size==(size,size)
