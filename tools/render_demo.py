"""Render computed results, not simulated product screenshots."""
from pathlib import Path
import sys,json,subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
W,H=1200,700
BG="#0d1b27"; PANEL="#152a39"; INK="#e6f3f6"; MUTED="#94b3bd"; GRID="#28414f"; TEAL="#52d6b1"; GOLD="#ffc879"
def font(size,bold=False):
    try:return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)
    except OSError:return ImageFont.load_default(size=size)
def canvas(title,subtitle):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    d.text((48,26),"BEGOVIC  /  NUMERICAL WORKBENCH",font=font(16,True),fill=TEAL)
    d.text((48,58),title,font=font(34,True),fill=INK)
    d.text((48,107),subtitle,font=font(17),fill=MUTED)
    return im,d
def panel(d,xy,title):
    d.rounded_rectangle(xy,radius=16,fill=PANEL)
    d.text((xy[0]+22,xy[1]+15),title,font=font(18,True),fill=INK)
def metric(d,x,y,label,value):
    d.text((x,y),label,font=font(15),fill=MUTED)
    d.text((x,y+24),value,font=font(26,True),fill=INK)
def plot(d,xy,series,ymax,upto,ylabel,xlabel):
    x0,y0,x1,y1=xy
    for i in range(5):
        y=y1-(y1-y0)*i/4
        d.line((x0,y,x1,y),fill=GRID,width=1)
        d.text((x0-12,y),f"{ymax*i/4:g}",anchor="rm",font=font(14),fill=MUTED)
    d.text((x0,y0-24),ylabel,font=font(13),fill=MUTED)
    d.text((x1,y1+22),xlabel,anchor="ra",font=font(13),fill=MUTED)
    for vals,color in series:
        pts=[(x0+(x1-x0)*i/(len(vals)-1),y1-(y1-y0)*v/ymax) for i,v in enumerate(vals)]
        d.line(pts,fill=GRID,width=2)
        if upto>0:d.line(pts[:upto+1],fill=color,width=4)
        x,y=pts[upto];d.ellipse((x-5,y-5,x+5,y+5),fill=color)
def record(draw,count):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for i in range(count):
            im=draw(i);im.save(tmp/f"{i:04d}.png")
        im.save(ROOT/"docs/analysis.png")
        base=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(tmp/"%04d.png")]
        subprocess.run(base+["-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/analysis.mp4")],check=True)
        subprocess.run(base+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(ROOT/"docs/analysis.gif")],check=True)
    print("Generated",count,"frames from actual solver results.")

from rainwater_balance import simulate,read_series,Design
def main():
    days,_=read_series(ROOT/"examples/synthetic.csv")
    result=simulate(days,Design(100,.85),1000,timeline=True)
    rows=result["timeline"];n=len(rows)
    storage=[r["storage_l"] for r in rows]
    unmet=[r["unmet_l"] for r in rows]
    worst=result["worst_shortage_episode"]
    assert worst is not None, "Expected at least one shortage in the illustrative scenario"
    def draw(frame):
        i=round(frame*(n-1)/59)
        r=rows[i];im,d=canvas("Rainwater  /  storage replay","Fabricated daily rainfall and non-potable demand; 100 m2 catchment, 1,000 L tank.")
        panel(d,(48,150,1152,260),"Daily accounting")
        metric(d,70,191,"Date",r["date"])
        metric(d,420,191,"End-of-day storage",f'{storage[i]:,.0f} L')
        metric(d,780,191,"Unmet demand",f'{unmet[i]:,.1f} L')
        panel(d,(48,278,1152,478),"Stored volume")
        plot(d,(125,346,1120,435),[(storage,TEAL)],1000,i,"L","Synthetic year / day 1 to 365")
        panel(d,(48,490,1152,646),"Daily shortage")
        plot(d,(125,547,1120,610),[(unmet,GOLD)],max(1,round(max(unmet)+10,-1)),i,"L","Day 1 to 365")
        footer=f'Worst episode: {worst["start_date"]} to {worst["end_date"]}, {worst["unmet_l"]:,.0f} L unmet' if worst else "No shortages in evaluated series"
        d.text((48,665),footer,font=font(14),fill=MUTED)
        return im
    record(draw,60)
if __name__=="__main__":main()
