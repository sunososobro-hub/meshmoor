"""The comparison sheet of one farm plant: low-poly and real, same camera, same light, beside the giant taro of the wood.
  THREE_DIR=<three@0.128> python3 tools/nature/plants/farm/compare.py <kind> <out.jpg>      draws with compare.mjs"""
import glob, json, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
NAMES = dict(betel_palm='檳榔樹', rice_patch='水稻田塊', acacia='相思樹', banana='香蕉叢')
# where the camera stands, what it looks at, how wide it sees (and where the taro is)
V=dict(betel_palm=dict(stand=([0,1.65,11],[0,4.6,0],58,[2.3,0,2.5]),near=([.75,1.6,1.3],[.05,1.35,0],55,[-.9,0,-.5]),extra=('樹冠',[2.6,7.4,4.6],[0,8.25,0],45),extra2=('由下往上',[.6,1.6,1.5],[0,8,0],52),lv=(6.5,8.4,4.6,12),field=([0,1.7,0],[0,4.2,-30],60,4.2,70)),
 rice_patch=dict(stand=([0,1.65,3.2],[0,.25,0],50,[1.9,0,.0]),near=([.3,.95,1.5],[0,.35,0],50,[1.5,0,-.6]),extra=('由上往下',[0,3.2,.9],[0,.2,0],45),extra2=('背光側',[-1.2,1.1,-2.0],[0,.3,0],50),lv=(0,0,0,0),field=([0,1.7,2.5],[0,.1,-9],58,2.0,90)),
 acacia=dict(stand=([0,1.65,10],[0,3.8,0],56,[2.6,0,2.5]),near=([.9,1.6,2.9],[0,4.3,0],62,[-1.2,0,.4]),extra=('樹冠',[2.0,5.6,4.6],[0,5.3,0],48),extra2=('背光側',[-5,1.65,-7.5],[0,3.9,0],56),lv=(0,0,0,0),field=([0,1.7,0],[0,3,-30],60,6.5,110)),
 banana=dict(stand=([0,1.65,5],[0,1.6,0],52,[2.3,0,.3]),near=([.7,1.6,2.1],[0,1.55,0],58,[1.5,0,-.6]),extra=('由上往下',[1.0,5.2,3.2],[0,1.6,0],45),extra2=('背光側',[-2.2,1.6,-4.2],[0,1.6,0],52),lv=(0,0,0,0),field=([0,1.7,0],[0,1.4,-20],58,3.4,80)))

def views(n):
    L='styles/taiwan/lowpoly/nature/'+n;R='styles/modern/realistic/nature/farm/'+n;T='styles/modern/realistic/nature/forest/giant_taro'; V = globals()['V'][n]
    g='#4f4630' if n=='rice_patch' else '#7c7350';o=[]
    for k,f in(('low',L),('new',R)):
        for v in('stand','near'):
            c,l,fov,t=V[v];o.append(dict(name=f'{v}_{k}',w=640,h=640,cam=c,look=l,fov=fov,size=9,ground=g,put=[[f+'.glb',0,0,0,0],[T+'.glb',*t,1.0]]))
        for v in('extra','extra2'):
            _,c,l,fov=V[v];o.append(dict(name=f'{v}_{k}',w=640,h=640,cam=c,look=l,fov=fov,size=9,ground=g,put=[[f+'.glb',0,0,0,0]]))
        for lev in('_mid','_far'):
            c,l,fov,t=V['stand'];o.append(dict(name=f'{lev[1:]}_{k}',w=640,h=640,cam=c,look=l,fov=fov,size=9,ground=g,put=[[f+lev+'.glb',0,0,0,0],[T+lev+'.glb',*t,1.0]]))
        c,l,fov,st,far=V['field'];rnd=random.Random(4);put=[];a,b=(14,40) if n!='rice_patch' else (10,26)
        nz=int(far*.6/st)
        for iz in range(1,nz):
            for ix in range(-int(14/st*(1 if n!='rice_patch' else .8))-2,int(14/st*(1 if n!='rice_patch' else .8))+3):
                j=0 if n=='rice_patch' else .28;x=(ix+.5+rnd.uniform(-j,j))*st;z=-(iz+rnd.uniform(-j,j))*st+(2.5 if n=='rice_patch' else 0);d=math.hypot(x-c[0],z-c[2]);t=rnd.randrange(4)*math.pi/2 if n=='rice_patch' else rnd.uniform(0,6.28);s=1 if n=='rice_patch' else rnd.uniform(.88,1.08)
                put.append([f+('' if d<a else '_mid' if d<b else '_far')+'.glb',x,0,z,t,s])
        put.append([T+'.glb',1.1,0,(-4.6 if n!='rice_patch' else .1),1,1])
        o.append(dict(name=f'field_{k}',w=1280,h=640,cam=c,look=l,fov=fov,size=26,ground=g,put=put))
    return o
def sheet(n, work, out):
    zh = NAMES[n]; F=[f for f in glob.glob('/usr/share/fonts/**/*',recursive=True) if 'CJK' in f and 'Bold' in f and f.endswith(('ttc','otf','ttf'))][0];ft=ImageFont.truetype(F,15);fb=ImageFont.truetype(F,22)
    ex=dict(betel_palm=('樹冠','由下往上'),rice_patch=('由上往下','背光側'),acacia=('樹冠','背光側'),banana=('由上往下','背光側'))[n]
    rows=[[('stand','站著看'),('near','近看 1.5 m')],[('extra',ex[0]),('extra2',ex[1])],[('mid','中級 _mid'),('far','遠級 _far')]]
    W=1600;c=400;o=Image.new('RGB',(W,40+3*(c-40+26)+430),'white');d=ImageDraw.Draw(o);d.text((10,6),f'{zh} {n}　低模（舊）／寫實（新）　旁邊的大葉子是寫實姑婆芋',font=fb,fill='#222');y=40
    for r in rows:
        x=0
        for v,t in r:
            for k,kk in(('low','低模'),('new','寫實')):
                i=Image.open(f'{work}/{v}_{k}.jpg').resize((c-4,c-4)).crop((0,18,c-4,c-22));o.paste(i,(x+2,y));d.text((x+6,y+c-40),f'{t}　{kk}',font=ft,fill='#222');x+=c
        y+=c-40+26
    for q,(k,kk) in enumerate((('low','低模'),('new','寫實'))):i=Image.open(f'{work}/field_{k}.jpg').resize((796,398));o.paste(i,(2+q*800,y));d.text((6+q*800,y+400),f'一片（近→中→遠三級）　{kk}',font=ft,fill='#222')
    q=88
    while True:
        o.save(out,quality=q,optimize=True)
        if os.path.getsize(out)<300000 or q<50:break
        q-=4
    print(out,os.path.getsize(out),q)
if __name__ == '__main__':
    n, out = sys.argv[1:3]; work = tempfile.mkdtemp(); json.dump(views(n), open(work + '/list.json', 'w')); subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compare.mjs'), work, work + '/list.json'], check=True); sheet(n, work, out)
