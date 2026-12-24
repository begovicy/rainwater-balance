"""Reproduce scientific demonstration media from bundled synthetic model inputs."""
from pathlib import Path
import sys, tempfile, subprocess, math
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/"docs"
def font(n,bold=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if bold else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def canvas(title,subtitle,footer):
    im=Image.new("RGB",(1440,900),"#101c25");d=ImageDraw.Draw(im)
    def text(x,y,s,n=23,c="#dce9ed",bold=False):
        d.text((x,y),str(s),font=font(n,bold),fill=c)
    d.rectangle((0,0,1440,8),fill="#60d1b6")
    text(40,30,"BEGOVIC / NUMERICAL EXPERIMENT",19,"#80a9b2",True)
    text(40,70,title,43,bold=True)
    text(42,135,subtitle,22,"#a7bcc6")
    text(42,852,footer,18,"#a7bcc6")
    return im,d,text
def axes(d,text,rect,xlim,ylim,xlabel,ylabel):
    l,t,r,b=rect
    d.rounded_rectangle((l-72,t-56,r+25,b+66),12,fill="#192d38",outline="#3c5662")
    text(l-56,t-42,ylabel,20,"#aac5cb",True)
    def xy(x,y):
        return (l+(r-l)*(x-xlim[0])/(xlim[1]-xlim[0]), b-(b-t)*(y-ylim[0])/(ylim[1]-ylim[0]))
    for i in range(5):
        v=ylim[0]+(ylim[1]-ylim[0])*i/4
        _,y=xy(xlim[0],v);d.line((l,y,r,y),fill="#304854",width=1)
        text(l-65,y-11,f"{v:.3g}",17,"#aac5cb")
        v=xlim[0]+(xlim[1]-xlim[0])*i/4
        x,_=xy(v,ylim[0]);text(x-12,b+8,f"{v:.3g}",17,"#aac5cb")
    text((l+r)//2-65,b+36,xlabel,17,"#aac5cb")
    return xy
def line(d,xy,points,color,width=4):
    points=[xy(x,y) for x,y in points]
    if len(points)>1:d.line(points,fill=color,width=width)
def card(d,text,x,y,label,value,width=306):
    d.rounded_rectangle((x,y,x+width,y+92),10,fill="#1a303b",outline="#3c5662")
    text(x+16,y+12,label,18,"#aac5cb")
    text(x+16,y+43,value,27,"#eaf5f4",True)
def media(images,stem):
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);count=0
        for im in images:
            for _ in range(12):
                im.save(td/f"{count:04d}.png");count+=1
        images[-1].save(OUT/(stem+".png"))
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(td/"%04d.png")]
        subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT/(stem+".mp4"))],check=True)
        subprocess.run(cmd+["-filter_complex","scale=1000:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(OUT/(stem+".gif"))],check=True)
        print("Generated",count,"frames from computed model results.")


def main():
    from rainwater_balance import read_series,simulate,Design
    days,_=read_series(ROOT/"examples/synthetic.csv")
    runs=[simulate(days,Design(100,.85),cap,timeline=True) for cap in (1000,2000,4000)]
    rows=[r["monthly"] for r in runs];n=len(rows[0])
    images=[]
    colors=["#9bb9cf","#f4b876","#62d3b7"]
    for i in range(n):
        im,d,tx=canvas("Monthly storage accounting","Same synthetic year / three candidate tank capacities","Illustrative non-potable demand model; not site-specific advice.")
        ymax=max(1,max(row["unmet_l"] for series in rows for row in series))
        xy=axes(d,tx,(114,270,1020,630),(1,n),(0,ymax),"Month index","Monthly unmet demand (L)")
        for series,color in zip(rows,colors):
            line(d,xy,[(j+1,row["unmet_l"]) for j,row in enumerate(series[:i+1])],color)
            x,y=xy(i+1,series[i]["unmet_l"]);d.ellipse((x-5,y-5,x+5,y+5),fill=color)
        tx(110,190,"1,000 L",22,colors[0],True);tx(300,190,"2,000 L",22,colors[1],True);tx(490,190,"4,000 L",22,colors[2],True)
        card(d,tx,1090,210,"Month",rows[0][i]["month"])
        for j,series in enumerate(rows):
            card(d,tx,1090,319+109*j,f"{runs[j]['capacity_l']:,.0f} L tank / unmet",f"{series[i]['unmet_l']:,.0f} L")
        tx(110,760,"Storage carries forward across month boundaries.",24,bold=True)
        images.append(im)
    media(images,"diagnostics")
if __name__=="__main__":main()
