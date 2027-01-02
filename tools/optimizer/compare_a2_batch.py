"""Render every A2 candidate, then benchmark 20 samples from the accepted GLBs."""
import argparse
from pathlib import Path
import json
import sys
from time import perf_counter

import numpy as np
from PIL import Image,ImageDraw,ImageFont
import compare_materials as scene

# The inherited renderer is a simplified ES3 shader, not the game renderer.
# PNG-only transparent materials are tested with identical decoded pixels and
# preserved material JSON. The preview of these assets uses opaque shading.
ZH = {'house_brick_old':'老磚厝','market_stall':'市場攤位','stall_old':'老攤位',
      'shop_bimo':'筆墨店','shop_flower':'花店','shop_flower_2f':'雙層花店',
      'shop_generic':'一般店面','shop_jinzhi':'金紙店','shop_noodle':'麵店',
      'shop_noodle_2f':'雙層麵店','shop_sweet':'甜品店','shop_tea':'茶店','shop_tea_2f':'雙層茶店',
      'moai':'摩艾石像','cherry_tree':'櫻花樹','court_tree':'庭院樹','flower_pot_shop':'店面花盆',
      'pine':'松樹','tree_round':'圓冠樹','bench_stone':'石凳','railing':'欄杆',
      'table_wood':'木桌','dragon_column':'龍柱','jinlu_furnace':'金爐','pavilion':'涼亭'}
VIEWS=[(0,10),(32,21),(90,10),(150,25),(-55,-18)]

def render_gate(out):
    rows=json.loads((out/'report.json').read_text())
    scene.W,scene.H=960,768
    scene.context()
    scene.U=scene.program()
    white=scene.texture(Image.new('RGB',(1,1),'white'),{},False)
    previews={};pairs={}
    for path,r in rows.items():
        if r['status']!='candidate' or not path.endswith('.glb'):continue
        dest=out/'assets'/path
        try:
            originals,points=scene.upload(path,white)
            candidates,_=scene.upload(dest,white)
            data=[]
            for az,el in VIEWS:
                transform=scene.matrix(points,az,el)
                before,after=[scene.render(items,transform) for items in (originals,candidates)]
                mask=(before[:,:,3]|after[:,:,3])!=0
                if not mask.any():raise ValueError('empty render')
                diff=np.abs(before[:,:,:3].astype('i2')-after[:,:,:3])[mask]
                mismatch=int(np.count_nonzero(before[:,:,3]!=after[:,:,3]))
                data.append(dict(mask_delta=mismatch,mae=round(float(diff.mean()),6),max_delta=int(diff.max())))
                if az==32: previews[path]=[Image.fromarray(x[:,:,:3]) for x in (before,after)]
            if any(v['mask_delta'] or v['mae']>1 or v['max_delta']>8 for v in data):
                raise ValueError('render tolerance exceeded '+str(data))
            if r['stage']=='A2-1' and any(v['max_delta'] for v in data):
                raise ValueError('PNG-only image difference')
            r['render_views']=data;r['validation']+='; 5-view ES3 pass'
            pairs[path]=(originals,candidates,points)
            print('PASS',path,r['stage'],max(v['max_delta'] for v in data),flush=True)
        except Exception as e:
            dest.unlink(missing_ok=True);previews.pop(path,None)
            r.update(status='rejected',stage='none',reason=str(e),after=r['before'])
            r.pop('output_sha256',None)
            print('REJECT',path,e,flush=True)
    accepted=list(pairs)
    # All geometry batches and a diverse selection of PNG-only candidates.
    selected=sorted(accepted,key=lambda p:(rows[p]['stage']!='A2-2',
        {'bench_stone':0,'table_wood':1,'jinlu_furnace':2,'market_stall':3}.get(Path(p).stem,4),p))[:20]
    assert len(selected)==20, len(selected)
    (out/'report.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    for j in range(0,20,10):
        make_sheet(out/f'comparison-{j//10+1}.jpg',selected[j:j+10],rows,previews,j//10+1)
    return rows,selected,[pairs[p] for p in selected]

def make_sheet(path,paths,rows,previews,page_no):
    page=Image.new('RGB',(1440,2130),'#edf2f4');d=ImageDraw.Draw(page)
    def label(x,y,value,size,fill='#183644',bold=False):
        style='Bold' if bold else 'Regular'
        font=ImageFont.truetype(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc',size,index=3)
        d.text((x,y),value,font=font,fill=fill,anchor='lt')
    d.rectangle((0,0,1440,116),fill='#16313e')
    label(30,20,f'MESHMOOR   /   A2  全庫量產   ·   {page_no} / 2',34,'white',True)
    label(31,72,'每組左原版、右候選  |  同鏡位同光源  |  軟體渲染示意（透明材質簡化）',23,'#bfdae3')
    for j,p in enumerate(paths):
        x,y=26+j%2*704,130+j//2*390
        r=rows[p];a,b=r['before'],r['after']
        d.rounded_rectangle((x,y,x+684,y+373),radius=12,fill='white')
        label(x+15,y+14,ZH.get(Path(p).stem,Path(p).stem),27,bold=True)
        label(x+220,y+18,'材質合併' if r['stage']=='A2-2' else '無損 PNG',22,'#14755f')
        label(x+440,y+18,f"繪製  {a['draws']} → {b['draws']}",22,bold=True)
        for k,im in enumerate(previews[p]):
            dx=x+12+333*k
            d.rectangle((dx,y+57,dx+325,y+325),fill=im.getpixel((0,0)))
            page.paste(im.resize((268,268),Image.Resampling.LANCZOS),(dx+28,y+57))
            label(dx+35,y+337,('原版' if k==0 else '候選')+f"    {(a,b)[k]['file_bytes']/1024:,.1f} KiB",21)
    label(32,2091,'全部候選經過 5 視角檢查，無法證實手機或 WebGPU 實際收益。',21,'#385566')
    for q in range(90,30,-4):
        page.save(path,quality=q,optimize=True)
        if path.stat().st_size<=300000:break

def measure(pairs,rounds=32,frames=20):
    transforms=[[scene.matrix(points,15+k,21) for _,_,points in pairs] for k in range(frames)]
    g=scene.gl
    def frame(v,t):
        g.glClear(0x4100)
        for j,item in enumerate(pairs):
            g.glViewport(j%5*192,j//5*192,192,192)
            scene.draw(item[v],t[j])
        g.glFinish()
    for t in transforms:
        for v in (0,1):frame(v,t)
    blocks=[];timings=[[],[]]
    for r in range(rounds):
        block=[0,0]
        for v in (r%2,1-r%2):
            ts=[]
            for t in transforms:
                start=perf_counter();frame(v,t);ts.append((perf_counter()-start)*1000)
            timings[v].extend(ts);block[v]=round(float(1000/np.mean(ts)),3)
        blocks.append(block)
    assert not g.glGetError()
    deltas=[100*(b/a-1) for a,b in blocks]
    return dict(renderer=g.glGetString(0x1F01).decode(),api=g.glGetString(0x1F02).decode(),
        viewport=[960,768],frames_per_block=frames,ab_ba_fps=blocks,
        fps=[round(float(1000/np.mean(d)),3) for d in timings],
        p95_ms=[round(float(np.percentile(d,95)),3) for d in timings],
        median_paired_percent=round(float(np.median(deltas)),3),
        p10_p90_delta=np.round(np.percentile(deltas,[10,90]),3).tolist(),
        wins=sum(d>0 for d in deltas))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('out',type=Path);args=cli.parse_args()
    rows,selected,pairs=render_gate(args.out)
    timing=measure(pairs)
    static_only=measure([p for name,p in zip(selected,pairs) if rows[name]['stage']=='A2-2'])
    data=dict(samples=selected,timing=timing,static_only=static_only,views=VIEWS)
    (args.out/'benchmark.json').write_text(json.dumps(data,indent=2)+'\n')
    print(timing,flush=True)
