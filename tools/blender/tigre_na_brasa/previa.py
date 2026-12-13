"""Vídeo de revisão dos clipes do binário, sem interpolação de imagem ou retoque."""
from pathlib import Path
import sys,tempfile,shutil,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from reimportar import *
def movie(it):
    out=BASE/'evidence'/it
    glb=ASSET/'tigre_na_brasa.glb'
    s=fresh();s.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(glb),disable_bone_shape=True)
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    ground=studio(s)
    ground.active_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.089,.086,.10,1)
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=-.55
    s.cycles.samples=10
    s.render.image_settings.file_format='JPEG'
    s.render.image_settings.quality=98
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg:ffmpeg=str(Path.home()/'.local/bin/ffmpeg.exe')
    def encode(*args):
        subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-n',*args],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        files={}
        i=0
        for name,angle in [('Idle_Combat',14),('Run',53),('AA1_JabCross',41)]:
            files[name]=[]
            ac=bpy.data.actions[name]
            detail(s,angle,11,at=(0,-.104 if name=='AA1_JabCross' else -.03,.902),size=(960,896),scale=2.10)
            for f in range(int(ac.frame_range[0]),int(ac.frame_range[1])+1):
                activate(s,rig,name,f)
                path=tmp/('src_%03d.jpg'%i)
                render(s,path)
                files[name].append(path)
                i+=1
        for j in range(2):
            encode('-start_number',str(32*j),'-i',str(tmp/'src_%03d.jpg'),'-vf','scale=240:224,tile=6x6:nb_frames='+str(min(32,i-j*32)), '-frames:v','1','-q:v','2',str(out/('12_amostras_%s.jpg'%(j+1))))
        idle,run,aa=files.values()
        seq=idle[:-1]*2+run[:-1]*3+aa[:-1]*2+[p for p in aa for _ in range(2)]+[aa[-1]]*6
        for i,p in enumerate(seq):shutil.copyfile(p,tmp/('v%03d.jpg'%i))
        encode('-framerate','24','-i',str(tmp/'v%03d.jpg'),'-pix_fmt','yuv420p','-c:v','libx264','-crf','16','-movflags','+faststart',str(out/'12_movimento_glb.mp4'))
        write(out/'previa.json',dict(glb_sha256=sha(glb),fps=24,frames=len(seq),order=['Idle_Combat ×2','Run ×3','AA1_JabCross ×2','AA1_JabCross 0.5×','6 quadros finais'],src_counts={k:len(v) for k,v in files.items()}))
if __name__=='__main__':movie(sys.argv[-1])

