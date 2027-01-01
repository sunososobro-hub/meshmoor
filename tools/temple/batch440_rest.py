"""#440 batches 2–3: reuse batch1 components, original CC0 modular assets.
Run from repo root: blender -b -t 8 -P tools/temple/batch440_rest.py -- --build-only
Then bake each new GLB with tools/bake.py; --render-only renders the baked assets.
"""
from pathlib import Path
exec(compile(Path('tools/temple/batch440.py').read_text().split("if '--render-only' not in sys.argv:build()")[0], 'batch440.py','exec'))
BASE=ROOT/'styles/taiwan/realistic'
def wing(l):
    b=mat('brick',l);s=mat('stone',l);w=mat('redwood',l)
    # 3.2 m bay. Openable-window appearance, solid below; enter through reused portal.
    box('granite_skirt',(0,0,.35),(3.2,.32,.7),s,.025)
    for x in (-1.22,1.22):box('brick_pier',(x,0,1.95),(.76,.28,2.50),b,.018)
    box('brick_sill',(0,0,.93),(1.7,.28,.46),b)
    box('lintel',(0,0,3.25),(3.20,.37,.34),w,.018)
    for x in (-.86,.86):box('window_frame',(x,-.06,1.95),(.11,.26,1.84),w,.012)
    for z in (1.18,2.84):box('window_frame',(0,-.06,z),(1.83,.26,.13),w,.012)
    for i in range((9,6,3)[l]):
        x=-.68+1.36*i/((9,6,3)[l]-1);box('vertical_lattice',(x,-.07,2.01),(.05,.11,1.54),w)
    for z in (1.65,2.26):box('horizontal_lattice',(0,-.075,z),(1.67,.12,.055),w)
def gate(l):
    s=mat('stone',l);w=mat('redwood',l);b=mat('brick',l)
    for x in (-2.2,2.2):
        box('stone_plinth',(x,0,.33),(.82,.86,.66),s,.04)
        box('brick_pier',(x,0,2.0),(.68,.67,2.76),b,.025)
        box('capital',(x,0,3.47),(.86,.90,.20),s,.025)
        box('door_post',(x*.78,0,1.7),(.19,.30,3.40),w,.015)
        box('open_leaf',(x*.81,.52,1.59),(.13,1.14,2.93),w,.025)
        for zz in (1.10,2.2):box('leaf_crossrail',(x*.80,.52,zz),(.18,1.15,.12),w)
    for z,h,d in [(3.56,.2,.82),(3.83,.34,.96),(4.1,.18,.85)]:
        box('gate_crossbeam',(0,0,z),(5.25,d,h),w,.025)
    for x in (-1.65,0,1.65):
        box('bracket_upper',(x,-.03,4.29),(.42,.65,.20),w,.015)
        box('bracket_lower',(x,-.03,4.14),(.26,.48,.17),w,.015)
def gate_roof(l):
    roof(l)
    # Same tile family, distinct shallow eaved gate dimensions. Keep origin at support plane.
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            o.location.x*=.38;o.location.y*=.29;o.location.z*=.43
            o.scale.x*=.38;o.scale.y*=.29;o.scale.z*=.43
def statue(l,kind):
    guanyin(l)
    g=mat('gilt',l);b=mat('robe',l);h=mat('darkwood',l)
    for o in list(bpy.context.scene.objects):
        if o.name.startswith('water_vase'):bpy.data.objects.remove(o,do_unlink=True)
    # Same seated anatomy, same finish and resolution. Alter crowns and attributes for each identity.
    if kind=='ksitigarbha_statue':
        for o in list(bpy.context.scene.objects):
            if o.name.startswith(('topknot','crown_lotus_leaf','central_crown_cartouche','crown_band','hair_band','temple_hair','necklace','pendant','sculpted_back_hair')):
                bpy.data.objects.remove(o,do_unlink=True)
        ell('shaven_carved_head',(0,-.055,2.22),(.249,.25,.365),g,20 if l==0 else 12,10 if l==0 else 6)
        # tall ringed pilgrim staff and wish-fulfilling jewel
        cyl('staff',(-.64,-.48,.20),(-.64,-.48,2.52),.037,g,10)
        pts=[(-.64+.19*cos(2*pi*i/18),-.48,2.66+.22*sin(2*pi*i/18)) for i in range(19)]
        sweep('staff_ring',pts,[.024]*19,g,6)
        for x in (-.74,-.54):
            pts=[(x+.065*cos(2*pi*i/10),-.49,2.64+.10*sin(2*pi*i/10)) for i in range(11)]
            sweep('ringlet',pts,[.014]*11,g,5)
        ell('wish_fulfilling_jewel',(.25,-.57,1.01),(.14,.14,.15),g,16,8)
    elif kind=='manjusri_statue':
        # ceremonial wisdom sword (iconography) and sutra on palm
        cyl('sword_grip',(-.59,-.48,1.18),(-.59,-.48,1.62),.055,h,10)
        box('sword_guard',(-.59,-.48,1.65),(.30,.10,.065),g,.015)
        mesh('wisdom_blade',[(-.67,-.48,1.68),(-.51,-.48,1.68),(-.53,-.48,2.58),(-.59,-.48,2.90),(-.65,-.48,2.58),(-.59,-.52,2.1),(-.59,-.44,2.1)],[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5),(1,0,6),(2,1,6),(3,2,6),(4,3,6),(0,4,6)],g)
        box('sutra_book',(.24,-.60,.99),(.37,.25,.075),b,.015)
        box('sutra_binding',(.24,-.71,1.04),(.34,.035,.024),g)
    else:
        # Lotus stem and blossom, held at chest from raised hand; scripture scroll in left.
        sweep('lotus_stem',[(-.59,-.48,1.29),(-.65,-.46,1.64),(-.49,-.40,2.07)],[.028]*3,g,8)
        ell('lotus_core',(-.49,-.40,2.08),(.10,.10,.075),g,12,6)
        for i in range(8):
            a=2*pi*i/8; o=ell('lotus_petal',(-.49+.10*cos(a),-.40+.10*sin(a),2.11),(.08,.035,.14),g,10,5)
            o.rotation_euler=(.40*sin(a),-.40*cos(a),a)
        cyl('scroll',(.07,-.58,1.02),(.44,-.58,1.02),.065,b,12)
        for x in (.07,.44):ell('scroll_end',(x,-.58,1.02),(.032,.082,.082),g,10,6)
def incense(l,count):
    # Reference: horizontal sticks, brown aromatic coating and red wood exposed at one end.
    for i in range(count):
        a=i*2.39996;r=.012*math.sqrt((i+.5)/count) if count>1 else 0
        x,y=r*cos(a),r*sin(a)
        # upright Y-up asset, flat insertion point; 30cm total
        cyl('red_wood_stem',(x,y,0),(x,y,.092),.0017,mat('redwood',l),8 if l==0 else 5)
        cyl('incense_coating',(x,y,.092),(x,y,.30),.0025,mat('cupwood',l),8 if l==0 else 5)
def cushion(l):
    m=mat('rope',l)
    # dedicated red fabric tint instead of wood; derive from existing fabric surface
    key='cushion_red'
    SURF[key]=('surface/fabric_plain_1024_c.webp','surface/fabric_plain_1024_n.webp',(.72,.24,.23),.88,0,'fabric_plain')
    m=mat(key,l)
    box('padded_body',(0,0,.071),(.54,.42,.14),m,.045 if l<2 else .02)
    for z in (.034,.112):
        pts=[(-.22,-.205,z),(.22,-.205,z),(.265,-.16,z),(.265,.16,z),(.22,.205,z),(-.22,.205,z),(-.265,.16,z),(-.265,-.16,z),(-.22,-.205,z)]
        sweep('piped_seam',pts,[.005]*len(pts),m,5)
def table(l):
    m=mat('redwood',l)
    box('table_top',(0,0,.95),(1.75,.73,.105),m,.025)
    for x in (-.72,.72):
        for y in (-.27,.27):
            box('leg',(x,y,.455),(.12,.12,.91),m,.015)
    for y in (-.29,.29):
        box('apron',(0,y,.83),(1.56,.075,.16),m,.015)
        box('lower_stretcher',(0,y,.28),(1.50,.083,.085),m,.01)
    for x in (-.72,.72):box('end_stretcher',(x,0,.28),(.08,.54,.08),m)
def lamp(l):
    # Stackable single niche, solid wooden back and golden lamp; repeated asset <400 tris.
    m=mat('redwood',l);g=mat('gold',l)
    light=bpy.data.materials.new('amber_lamp_lens');light.use_nodes=True
    light['surface_id']='emissive_lamp_diffuser';light['surface_mode']='EXEMPT_REVIEW';light['source']='original solid amber diffuser, emissive surface'
    p=light.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(1,.29,.025,1);p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=.4;p.inputs['Emission Color'].default_value=(1,.37,.035,1);p.inputs['Emission Strength'].default_value=1.7
    for x in (-.105,.105):box('side',(x,0,.15),(.024,.16,.30),m)
    for z in (.012,.288):box('horizontal',(0,0,z),(.23,.16,.024),m)
    box('back',(0,.068,.15),(.23,.024,.30),m)
    cyl('lamp_base',(0,0,.025),(0,0,.056),.045,g,8)
    loft('lamp_lens',[(0,0,.056,.037,.037,0),(0,0,.09,.055,.055,0),(0,0,.18,.045,.045,0),(0,0,.202,.018,.018,0)],light,8 if l==0 else 5)
    cyl('cap',(0,0,.202),(0,0,.225),.025,g,8,r2=.005)
NEW={
'temple_architecture/wing_window_wall':(wing,'護龍窗牆'),
'temple_architecture/mountain_gate_portal':(gate,'山門門架'),
'temple_architecture/mountain_gate_roof':(gate_roof,'山門燕尾瓦頂'),
'statues/ksitigarbha_statue':(lambda l:statue(l,'ksitigarbha_statue'),'地藏菩薩'),
'statues/manjusri_statue':(lambda l:statue(l,'manjusri_statue'),'文殊菩薩'),
'statues/samantabhadra_statue':(lambda l:statue(l,'samantabhadra_statue'),'普賢菩薩'),
'ritual/incense_stick':(lambda l:incense(l,1),'線香單支'),
'ritual/incense_bundle':(lambda l:incense(l,(16,10,6)[l]),'線香一把'),
'ritual/kneeling_cushion':(cushion,'跪墊'),
'ritual/devotional_lamp_cell':(lamp,'光明燈單格'),
'furniture/offering_table':(table,'供桌')
}
def build_rest():
    for path,(fn,zh) in NEW.items():
        name=path.split('/')[-1]
        if '--only' in sys.argv and name not in sys.argv[sys.argv.index('--only')+1].split(','):continue
        for l,sfx in enumerate(('','_mid','_far')):
            clear();fn(l)
            combine('guanyin_statue' if name.endswith('_statue') else name,l)
            p=BASE/(path+sfx+'.glb');p.parent.mkdir(exist_ok=True)
            bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_extras=True,export_yup=True,export_image_format='JPEG',export_jpeg_quality=86,export_apply=True)
def show(path,p=(0,0,0),r=0,scale=1):
    o=import_at(BASE/(path+'.glb'),p,r,scale if isinstance(scale,(int,float)) else 1)
    if not isinstance(scale,(int,float)):o.scale=scale
    return o
def hall():
    for v in json.loads((ROOT/'docs/temple/440-hall-assembly.json').read_text())['placements']:
        path=v['asset'].replace('.glb','')
        if not path.startswith('temple/hall_'):continue
        x,y,z=v['position'];sx,sy,sz=v['scale']
        show(path,(x,-z,y),v['rotation_y_rad'],(sx,sz,sy))
def compound(full):
    hall()
    if full:
        for sg in (-1,1):
            # side wing long axis runs front to back, opening towards courtyard.
            cx=sg*7.6;cy=-5.3;rot= -sg*pi/2
            # reused base and pitched roof, modular walls/doors and columns.
            show('temple/hall_plinth',(cx,cy,0),rot,(.92,.55,.75))
            for i in (-1,0,1):
                y=cy+i*3.0
                show('temple/hall_wall',(cx+sg*1.95,y,.29),rot,(.91,.75,.72))
                show('temple_architecture/wing_window_wall' if i else 'temple/hall_portal',(cx-sg*1.4,y,.29),rot,1 if i else (.91,.8,.72))
            for sign in (-1,1):
                show('temple/hall_wall',(cx,cy+sign*4.45,.29),0,(1.10,.8,.72))
            for i in (-1,0,1):
                show('temple/hall_round_column',(cx-sg*1.75,cy+i*3.8,.29),0,(.75,.75,.75))
                show('temple/hall_eave_bracket',(cx-sg*1.75,cy+i*3.8,3.15),rot,.7)
            show('temple/hall_roof',(cx,cy,3.62),rot,(.90,.54,.66))
        show('temple_architecture/mountain_gate_portal',(0,-12.0,0))
        show('temple_architecture/mountain_gate_roof',(0,-12.0,4.39))
        for sg in (-1,1):
            show('temple/hall_wall',(sg*4.8,-12,.0),0,(1.35,.65,.72))
    box('ground',(0,0,-.07),(55,55,.14),mat('cream'))
def render_rest():
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=False
    scene.render.resolution_x=1200;scene.render.resolution_y=780;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=86;scene.world.color=(.55,.55,.55)
    dst=ROOT/'docs/shots/refine';dst.mkdir(exist_ok=True,parents=True)
    def shot(name,pos,target,lens,scale=1):
        for xyz,power,size in [((-8,-12,15),4800,9),((12,-3,12),2800,7),((0,12,13),2200,7)]:
            data=bpy.data.lights.new('softbox','AREA');data.energy=power*scale;data.shape='DISK';data.size=size*scale**.5
            o=bpy.data.objects.new('softbox',data);scene.collection.objects.link(o);o.location=Vector(target)+Vector(xyz)*scale**.5;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
        scene.render.filepath=str(dst/(name+'.jpg'));bpy.ops.render.render(write_still=True)
    for full in (False,True):
        clear();compound(full);shot('440-rest-court-'+('after' if full else 'before'),(25,-32,24),(0,-5,2),43)
    clear();compound(True);shot('440-rest-gate',(0,-25,5.5),(0,-4,3.4),40)
    clear()
    for i,path in enumerate(['temple/guanyin_statue','statues/ksitigarbha_statue','statues/manjusri_statue','statues/samantabhadra_statue']):
        show(path,((i-1.5)*1.53,0,0))
    box('ground',(0,0,-.04),(14,8,.08),mat('cream'))
    shot('440-rest-statues-front',(0,-9,2.55),(0,0,.81),47,.09)
    shot('440-rest-statues-side',(4,-8,2.35),(0,0,.81),47,.09)
    clear()
    show('furniture/offering_table',(0,0,0))
    show('temple/fortune_stick_cup',(-.55,0,1.003));show('temple/moon_blocks',(-.1,0,1.003))
    show('ritual/incense_stick',(.20,0,1.003),0);show('ritual/incense_bundle',(.28,.06,1.003))
    show('ritual/devotional_lamp_cell',(.55,0,1.003))
    show('ritual/kneeling_cushion',(0,-.76,0))
    box('ground',(0,0,-.04),(8,8,.08),mat('cream'))
    shot('440-rest-props',(3,-5,3.4),(0,-.1,.66),50,.045)
    clear()
    for i,p in enumerate(['ritual/incense_stick','ritual/incense_bundle','ritual/devotional_lamp_cell']):
        show(p,((i-1)*.19,.12,0))
    show('ritual/kneeling_cushion',(0,-.2,0));box('ground',(0,0,-.025),(3,3,.05),mat('cream'))
    shot('440-rest-props-close',(.7,-1.7,1.05),(0,0,.15),54,.008)
if '--render-only' not in sys.argv:build_rest()
if '--build-only' not in sys.argv:render_rest()
