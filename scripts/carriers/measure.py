# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11,<13"]
# ///
"""Measure official marks for CSS layout. The source artwork is never altered.

A local cache is optional and stays outside public/ and dist/. Only files matching
the pinned SHA-256 are accepted. To rebuild metadata without network access pass
--source with an existing directory of cached files.
"""
import argparse
import hashlib
import io
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, build_opener

from PIL import Image
from build import HERE, ROOT, SecureRedirect, read_catalog

CACHE = ROOT / ".cache" / "carrier-icons"
OUTPUT = HERE / "appearance.json"
# The official airport directory provides a wide lockup. Select only the original
# standalone emblem in CSS. Coordinates are x, y, width, height in source pixels.
EMBLEMS = {
    "de3fefd08f6c": (281, 8, 82, 83),    # Azul
    "a2a9448f5685": (66, 0, 66, 99),     # LATAM
    "b114328bc3d3": (0, 10, 101, 79),    # Aeromexico
    "5b2b7e60bea0": (345, 12, 74, 74),   # Copa
    "348aae7f3d63": (308, 2, 142, 94),   # Icelandair
    "d0494ff091b8": (185, 0, 114, 48),   # Allegiant
    "78205cb5ec00": (198, 1, 84, 98),    # Wings Air
    "f7f411425473": (0, 1, 24, 26),      # Lufthansa City Airlines
    "0a7e40307650": (4, 9, 26, 28),      # Middle East Airlines
    "00bc0a0fb94f": (6, 8, 33, 34),      # SunExpress
    "aefb9b8d5a77": (1803, 0, 309, 248), # Smartwings
    "1789305bfecc": (2, 24, 44, 40),     # SANSA
    "48a37b29502b": (4, 12, 20, 25),     # Brussels Airlines, BER directory
    "55b0303bab31": (0, 0, 308, 224),    # Saudia
    "240353315d9b": (0, 0, 36, 52),      # Reserved for matching originals only
}

VECTOR_MARKS = {
    "23e2a4aced69": [0, 38, 64, 64, 224, 140],   # Biman
    "faafdc9b5016": [0, 50, 55, 38, 224, 140],   # Air Tanzania
    "a6701c346908": [0, 35, 62, 48, 224, 140],   # Pakistan International
    "3d50183de18d": [0, 0, 116, 101.7, 243, 101.7],  # Nile Air
}

def measure(data: bytes, digest: str) -> dict:
    """Report geometry and background contrast; write no derived bitmap."""
    if b"<svg" in data[:4000].lower():
        if digest[:12] in VECTOR_MARKS:
            return {"kind": "emblem", "ext": "svg", "window": VECTOR_MARKS[digest[:12]]}
        return {"kind": "symbol", "ext": "svg", "scale": 82}
    with Image.open(io.BytesIO(data)) as raw:
        ext = {"JPEG": "jpg", "PNG": "png", "ICO": "ico", "WEBP": "webp", "GIF": "gif", "BMP":"bmp"}[raw.format]
        w, h = raw.size
        assert 0 < w <= 4096 and 0 < h <= 4096
        if digest[:12] in EMBLEMS:
            x, y, width, height = EMBLEMS[digest[:12]]
            assert x + width <= w and y + height <= h
            return {"kind": "emblem", "ext": ext, "window": [x, y, width, height, w, h]}
        image = raw.convert('RGBA')
        pixels = image.load()
        short = min(w, h)
        step = max(short // 80, 1)
        samples = [pixels[x, y] for x in range(0, w, step) for y in range(0, h, step)]
        solid = [color for color in samples if color[3] > 185]
        if not solid:
            return {"kind": "symbol", "ext": ext, "scale": 80}
        common = Counter(p[:3] for p in solid).most_common(1)[0][0]
        def near(p):
            return p[3] > 165 and max(abs(p[i]-common[i]) for i in range(3)) <= 14
        edges = [pixels[int((w-1)*x), int((h-1)*y)]
                 for x,y in ((.5,.05),(.95,.5),(.5,.95),(.05,.5),(.2,.2),(.8,.2),(.2,.8),(.8,.8))]
        # Full bleed tiles have a continuous, opaque brand-colour perimeter.
        if sum(near(p) for p in edges) >= 5 and min(common) < 219 and .91 <= w/h <= 1.09:
            return {"kind":"tile","ext":ext,"background":"#%02x%02x%02x" % common}
        if len(solid) > len(samples)*.85 and .94 <= w/h <= 1.06 and min(common)<165:
            return {"kind":"tile","ext":ext}
        # Wide lockups on a solid non-white field should extend that field
        # to the entire badge, including above and below the wordmark.
        corners = [pixels[x, y] for x in (0, w-1) for y in (0, h-1)]
        if w/h>1.15 and all(near(p) for p in corners) and min(common)<200 and len(solid)>.96*len(samples):
            return {"kind":"symbol","ext":ext,"scale":90 if w/h<3.6 else 128,
                    "background":"#%02x%02x%02x" % common}
        light_mat = min(common) >= 226 and sum(near(p) for p in edges) >= 3
        ink = [(x,y) for x in range(0,w,step) for y in range(0,h,step)
               if pixels[x,y][3]>130 and (not light_mat or min(pixels[x,y][:3])<220)]
        scale = 80
        if ink:
            xs,ys=zip(*ink)
            size=max(w-2*min(xs),2*(max(xs)+step)-w,h-2*min(ys),2*(max(ys)+step)-h)
            scale = min(157,max(76,round(.78*max(w,h)*100/size)))
        spec={"kind":"symbol","ext":ext,"scale":scale}
        if light_mat:
            spec["background"] = "#%02x%02x%02x" % common
        elif len(solid) < len(samples)*.68 and sum((.2126*r+.7152*g+.0722*b) for r,g,b,_ in solid)/len(solid)>171:
            spec["background"] = "#17283e"
        return spec


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=CACHE)
    parser.add_argument('--fetch',action='store_true',help='Read missing official assets from their documented URLs.')
    parser.add_argument('--cache',action='store_true',help='Enable verified originals in the local development server only.')
    parser.add_argument('--write',action='store_true',help='Regenerate layout metadata from a complete collection.')
    args=parser.parse_args()
    rows,_=read_catalog()
    urls={row['sha256']:row['logo'] for row in rows if row['logo']}
    if args.cache:
        CACHE.mkdir(parents=True,exist_ok=True)
    def read(entry):
        digest,url=entry
        file_key=hashlib.sha256(url.encode()).hexdigest()[:18]
        candidates=[args.source/file_key,*args.source.glob(digest[:16]+'.*')]
        hit=next((p for p in candidates if p.is_file()),None)
        if hit:
            data=hit.read_bytes()
        elif args.fetch:
            try:
                request=Request(url,headers={'User-Agent': 'AirAtlas/1.0 (airline identity reference)'})
                with build_opener(SecureRedirect).open(request,timeout=12) as response:
                    data=response.read(1_800_001)
            except OSError:
                return None
        else:
            return None
        if not data or len(data)>1_800_000 or hashlib.sha256(data).hexdigest()!=digest:
            return None
        info=measure(data,digest)
        key=digest[:16]
        if args.cache:
            (CACHE/(key+'.'+info['ext'])).write_bytes(data)
        return key,info
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=dict(x for x in pool.map(read,urls.items()) if x)
    print(f'{len(result)} / {len(urls)} verified images', dict(Counter(v['kind'] for v in result.values())))
    if args.write:
        if len(result)!=len(urls):
            raise SystemExit('Incomplete set. Keep the current metadata and review changed assets.')
        OUTPUT.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf8')
    if not result:
        raise SystemExit('No local images found. See docs/carriers.md.')


if __name__=='__main__':
    main()
