#!/usr/bin/env python3
"""Synthetic contract tests for spatial-background silhouette diagnostics."""
import json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from visual_silhouette import analyze
SCENES=["math-surface.png","fractal-menger.png","living-coral.png","curve-trefoil.png","burst-menger.png","reform-menger.png"]

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); path=root/"gradient.png"
        w,h=160,120
        im=Image.new("RGB",(w,h)); p=im.load()
        for y in range(h):
            for x in range(w):
                p[x,y]=(18+x//8, 12+y//10, 30+x//16+y//20)
        d=ImageDraw.Draw(im)
        d.ellipse((52,28,108,88),fill=(235,220,190))
        d.rectangle((12,101,148,114),fill=(210,80,140))
        im.save(path)
        result=analyze(path)
        low,mid,high=result["threshold_sweep"]
        assert low["foreground_pixels"] >= mid["foreground_pixels"] >= high["foreground_pixels"]
        assert mid["bbox_xyxy"] is not None and mid["bbox_xyxy"][0] <= 52 and mid["bbox_xyxy"][2] >= 108
        assert mid["bbox_xyxy"][3] == 115
        assert mid["background_model"].startswith("bilinear")
        edge=root/"edge.png"; edge_im=Image.new("RGB",(100,80),(20,20,30))
        ImageDraw.Draw(edge_im).rectangle((2,18,25,55),fill=(230,220,210)); edge_im.save(edge)
        edge_result=analyze(edge)["threshold_sweep"][1]
        assert edge_result["bbox_xyxy"][0] <= 2
        legacy=root/"legacy"; legacy.mkdir(); records=[]
        for name in SCENES:
            Image.new("RGB",(20,20),(0,0,0)).save(legacy/name); records.append({"file":name,"viewport":[20,20]})
        (legacy/"manifest.json").write_text(json.dumps({"scenes":records}),encoding="utf-8")
        proc=subprocess.run([sys.executable,str(Path(__file__).with_name("visual_silhouette.py")),str(legacy)],capture_output=True,text=True)
        assert proc.returncode != 0
    print("PASSED: spatial-background silhouette synthetic contract")
if __name__=="__main__": main()
