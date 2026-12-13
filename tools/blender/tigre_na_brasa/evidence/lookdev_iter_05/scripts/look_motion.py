"""Renders do GLB nos 62 quadros distintos das trilhas. Pranchas e comparação em movimento."""
from pathlib import Path
import sys,shutil,subprocess,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from look_C import clean,lighting,activate,heat,scale_fog,detail,capture,panel,sha,write,evidence,ASSET,bpy,np,points
W,H=960,1080
PLAN=[('Idle_Combat',(14,14),'C3_idle'),('Run',(-46,54),'C4_run'),('AA1_JabCross',(-54,55),'C5_jab_cross')]

def frame_camera(s,obs,poses,angle):
    detail(s,angle,10,at=(0,0,0),size=(W,H),scale=2.104)
    R=np.array(s.camera.matrix_world.to_3x3())
    p=np.concatenate(poses)@R
    center=.5*(p.max(0)+p.min(0));center[2]=0
    w,h=np.ptp(p[:,:2],axis=0)
    target=R@center
    detail(s,angle,10,at=target,size=(W,H),scale=2.104)
    return dict(yaw=angle,pitch=10,ortho=s.camera.data.ortho_scale,at=target.tolist(),
        projected_width=float(w/2.104*H/W),projected_height=float(h/2.104))
def encode(sequence,out):
    ffmpeg=shutil.which('ffmpeg') or str(Path.home()/'.local/bin/ffmpeg.exe')
    command=[ffmpeg,'-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','1920x1080','-framerate','24','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
        '-c:v','libx264','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
        '-preset','medium','-crf','15','-movflags','+faststart',str(out)]
    with subprocess.Popen(command,stdin=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        for p in sequence:proc.stdin.write(p.read_bytes())
        proc.stdin.close();assert not proc.wait()
def movie(it):
    out=evidence(it)
    glb=ASSET/'tigre_na_brasa.glb'
    s,r,obs,socks,empty,settings=clean(glb)
    lighting(s);s.cycles.samples=48;s.cycles.adaptive_threshold=.014
    s.render.use_persistent_data=True
    scale_fog(s,31.)
    meta=dict(sha256=sha(glb),empty=empty,scene_import=settings,clips={},fps=s.render.fps,samples=s.cycles.samples,
            views=['cold','hot'],frame_size=[2*W,H])
    files={};keys={}
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        for name,angles,stem in PLAN:
            files[name]=[]
            lo,hi=map(int,bpy.data.actions[name].frame_range)
            poses=[]
            for f in range(lo,hi+1):
                activate(s,r,name,f);poses.append(points(obs))
            overview=[];perclip=dict(cameras=[],interval=[lo,hi],frames=[])
            meta['clips'][name]=perclip
            for a in angles:perclip['cameras'].append(frame_camera(s,obs,poses,a))
            assert all(max(c['projected_height'],c['projected_width'])<.98 for c in perclip['cameras'])
            for f in range(lo,hi+1):
                activate(s,r,name,f);row=[];values=[]
                for j,(level,cam) in enumerate(zip([.49,.5],perclip['cameras'])):
                    detail(s,cam['yaw'],10,at=cam['at'],size=(W,H),scale=cam['ortho'])
                    values.append(heat(s,level))
                    img=capture(s)
                    assert np.isfinite(img).all()
                    row.append(img)
                    if (name,f,j) in [('Idle_Combat',8,0),('Run',1,1),('AA1_JabCross',5,1),('AA1_JabCross',12,0)]:
                        keys[name,f]=img.copy()
                both=np.concatenate(row,axis=1)
                overview.append(both.reshape(H//5,5,2*W//5,5,4).mean(axis=(1,3)))
                # A cena usa Standard sRGB, exposição e gamma neutros.
                x=np.clip(both[::-1,:,:3],0.,1.)
                rgb=np.rint(255*np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)).astype('uint8')
                p=work/(name+str(f)+'.rgb')
                p.write_bytes(rgb.tobytes());files[name].append(p)
                perclip['frames'].append(dict(frame=f,strength=values,rgb_sha256=sha(p)))
                print('PAR',name,f,flush=True)
            cols=5 if name=='Idle_Combat' else 4
            while len(overview)%cols:
                bg=np.zeros_like(overview[0]);bg[:,:,:3]=.074;bg[:,:,3]=1.
                overview.append(bg)
            path=out/(stem+'.png')
            panel(s,path,[overview[i:i+cols] for i in range(0,len(overview),cols)])
            perclip.update(sheet=path.name,sheet_sha256=sha(path),columns=cols)
        path=out/'C2_reimport_clips.png'
        panel(s,path,[[keys['Idle_Combat',8],keys['Run',1]],[keys['AA1_JabCross',5],keys['AA1_JabCross',12]]])
        meta['peaks']=dict(file=path.name,sha256=sha(path),layout=[['Idle_Combat 8 cold','Run 1 hot'],['AA1_JabCross 5 hot','AA1_JabCross 12 cold']])
        idle,run,aa=files.values()
        seq=idle[:-1]*2+run[:-1]*4+aa*2+[p for p in aa for _ in range(2)]
        mp4=out/'C6_tigre_na_brasa.mp4'
        encode(seq,mp4)
        meta['video']=dict(file=mp4.name,sha256=sha(mp4),frames=len(seq),seconds=len(seq)/24,
            sequence=['Idle_Combat x2','Run x4','AA1_JabCross x2','AA1_JabCross 0.5x'])
        write(out/'C_motion.json',meta)
if __name__=='__main__':movie(sys.argv[-1])

