"""Decodifica o H.264 entregue e confronta cada quadro com as pranchas e quatro vistas grandes."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from look_pack import BASE,np,Image,read,write,digest
def check(out):
    import av
    meta=read(out/'C_motion.json')
    movie=out/meta['video']['file']
    assert digest(movie)==meta['video']['sha256']
    reference={};sheets=meta['clips']
    for name,doc in sheets.items():
        pic=np.array(Image.open(out/doc['sheet']).convert('RGB'))
        for k in range(len(doc['frames'])):
            j,i=divmod(k,doc['columns'])
            reference[name,k]=pic[216*j:216*(j+1),384*i:384*(i+1)]
    stills=np.array(Image.open(out/meta['peaks']['file']).convert('RGB'))
    large={8:(0,0,0),49:(0,1,1),117:(1,0,1),124:(1,1,0)}
    seq=[('Idle_Combat',i) for i in range(24)]*2+[('Run',i) for i in range(16)]*4
    seq+=[('AA1_JabCross',i) for i in range(20)]*2+[('AA1_JabCross',i) for i in range(20) for _ in range(2)]
    cap=av.open(str(movie));stream=cap.streams.video[0]
    result=dict(codec=stream.codec_context.name,width=stream.width,height=stream.height,fps=float(stream.average_rate),
        pixel_format=stream.pix_fmt,sha256=digest(movie),pyav=av.__version__,samples=[],keyframes={})
    for i,frame in enumerate(cap.decode(stream)):
        label=seq[i];pix=frame.to_ndarray(format='rgb24')
        small=frame.reformat(width=384,height=216,format='rgb24',interpolation='AREA').to_ndarray()
        err=np.abs(small.astype(np.float32)-reference[label])
        result['samples'].append(dict(frame=i,source=list(label),seconds=float(frame.pts*frame.time_base),
            thumbnail_mae=float(err.mean()),stdev=float(small.std())))
        if i in large:
            row,col,side=large[i]
            img=stills[1080*row:1080*(row+1),960*col:960*(col+1)]
            delta=np.abs(pix[:,960*side:960*(side+1)].astype(np.float32)-img)
            result['keyframes'][str(i)]=dict(still_average_error=float(delta.mean()),p99_abs=float(np.percentile(delta,99)))
    cap.close()
    result['frames']=len(result['samples'])
    result['duration']=result['frames']/result['fps']
    result['max_thumbnail_mae']=max(x['thumbnail_mae'] for x in result['samples'])
    result['max_pts_error']=max(abs(x['seconds']-x['frame']/result['fps']) for x in result['samples'])
    return result
if __name__=='__main__':
    out=BASE/'evidence'/sys.argv[-1]
    write(out/'C6_decode.json',check(out))

