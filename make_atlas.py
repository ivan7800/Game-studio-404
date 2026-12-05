"""Original, deterministic pixel reference atlas; no external assets."""
from PIL import Image, ImageDraw
from pathlib import Path
import random


def make_atlas(path):
    atlas=Image.new('RGBA',(352,256))
    for band in range(2):
        pal=('#33474a','#465c5b','#667772','#233236','#87918a','#c8b68c') if band==0 else ('#493d45','#675052','#85665d','#30282f','#ad8a71','#e1b77b')
        dark,mid,light,shadow,trim,glow=pal
        for f in range(4):
            for k in range(11):
                im=Image.new('RGBA',(32,32));d=ImageDraw.Draw(im);r=random.Random(band*100+f*20+k)
                def rect(a,c):d.rectangle(a,fill=c)
                def line(a,c,w=1):d.line(a,fill=c,width=w)
                if k in (0,1,2,3,10):
                    rect((0,0,31,31),dark)
                    for y in (0,16):
                        for x in (0,16):
                            rect((x+1,y+1,x+15,y+15),mid);line((x+2,y+2,x+14,y+2),light);line((x+15,y+3,x+15,y+15),shadow)
                    for _ in range(22):
                        x,y=r.randrange(1,31),r.randrange(1,31);rect((x,y,min(31,x+r.randrange(1,3)),y),r.choice([dark,light]))
                    if k==1:
                        rect((0,0,31,24),shadow)
                        for y in (1,9,17):
                            for x in range(-8 if y==9 else 0,32,16):
                                rect((max(0,x),y,min(31,x+14),y+6),mid);line((max(0,x),y,min(31,x+14),y),light)
                        rect((0,24,31,27),trim);rect((0,28,31,31),shadow)
                    if k==2:
                        rect((0,0,31,31),'#153943' if band==0 else '#443543')
                        for y in range(4,32,6):
                            x=(y*3+f*3)%23;line((x,y,x+8,y), '#4a7e83' if band==0 else '#916b79');line((x+2,y+1,x+6,y+1),mid)
                    if k in (3,10):
                        rect((2,0,6,31),shadow);rect((25,0,29,31),shadow);rect((3,0,5,31),trim);rect((26,0,28,31),trim)
                        if k==3:
                            rect((7,0,24,30),'#634b39');rect((8,2,23,26),'#98744e');line((12,3,12,25),'#584335');line((18,3,18,25),'#584335');rect((20,14,22,16),glow)
                elif k in (4,5,6):
                    # Transparent silhouettes, four idle/step poses, unique silhouettes.
                    bob=[0,1,0,-1][f]; y=4+bob
                    if k==4:
                        d.polygon([(9,y+8),(13,y+4),(19,y+4),(24,y+10),(25,y+21),(8,y+21)],fill='#243336');rect((11,y+9,21,y+19),'#59736b');rect((12,y,19,y+7),'#bdad91');rect((11,y,20,y+3),'#283a3b');rect((13,y+4,18,y+5),'#d1c5a5');rect((9,y+11,11,y+18),'#9d876b');rect((22,y+10,24,y+18),'#b2a183');rect((12,24,15,29-(f%2)), '#a6b0a0');rect((18,24,21,28+(f%2)),'#657c73');rect((22,y+14,26,y+16),glow)
                    elif k==5:
                        d.polygon([(8,y+7),(13,y+1),(20,y),(24,y+9),(28,y+19),(24,28),(7,28),(4,y+19)],fill='#392d33');d.polygon([(11,y+6),(16,y+2),(21,y+7),(22,y+21),(10,y+23)],fill='#77635d');rect((13,y+5,20,y+8),'#bca28e');rect((13,y+6,14,y+7),'#e9b86a');rect((19,y+6,20,y+7),'#e9b86a');line((9,y+13,5,24),'#aa8273',2);line((23,y+13,27,24),'#aa8273',2);rect((11,25,14,29-f%2),'#5a4746');rect((19,25,22,28+f%2),'#5a4746')
                    else:
                        d.polygon([(3,27),(4,y+9),(10,y+5),(7,y-2),(14,y+1),(19,y+1),(25,y-2),(23,y+5),(28,y+10),(29,27)],fill='#342c3c');d.polygon([(7,25),(8,y+12),(14,y+7),(20,y+7),(25,y+12),(26,25)],fill='#73546b');rect((12,y+2,21,y+9),'#bc9a8b');rect((13,y+5,15,y+6),'#f4b77a');rect((18,y+5,20,y+6),'#f4b77a');line((8,y+15,4,27),'#b18c83',3);line((24,y+15,28,27),'#b18c83',3);rect((15,y+13,18,y+17),'#df8a80');rect((9,25,14,29),'#514057');rect((20,25,25,29),'#514057')
                elif k==7:
                    rect((6,4,25,28),shadow);rect((8,6,23,25),trim);rect((11,9,20,25),dark);line((12,17,19,17),glow,2);line((16,13,20,17,16,21),glow,2)
                elif k==8:
                    rect((7,19,25,27),shadow);rect((9,8,23,24),mid);rect((12,10,20,20),'#79ad9e');rect((15,12,17,18),'#d8f1c7');rect((13,14,19,16),'#d8f1c7');rect((11,22,21,23),trim)
                else:
                    rect((7,12,25,24),shadow);rect((8,10,24,23),'#a7ae9a');rect((14,12,18,20),'#a64c4c');rect((12,14,20,18),'#a64c4c');line((9,11,23,11),'#e2dac6')
                atlas.alpha_composite(im,(k*32,(band*4+f)*32))
    atlas.save(path)

if __name__=='__main__':make_atlas(Path(__file__).parent/'runtime_web'/'atlas.png')
