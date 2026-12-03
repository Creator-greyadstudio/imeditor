"""Join finished pieces (each with base_ov.mp4, voice_cut.wav, sfx.wav) into one version, in order.
usage: python3 join.py <out_name> <piece_dir> <piece_dir> ...   e.g. join.py v1 ~/pieces/hook1/edit ~/pieces/body/edit
Writes ~/pieces/<out_name>/edit/{base_ov.mp4,voice_cut.wav,sfx.wav}; then run
HOME=~/pieces/<out_name> python3 $S/finish.py <file-name>"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from envlib import FF
name,dirs=sys.argv[1],[os.path.abspath(os.path.expanduser(d)) for d in sys.argv[2:]]
out=os.path.expanduser(f'~/pieces/{name}/edit'); os.makedirs(out,exist_ok=True)
e=json.load(open(os.path.expanduser('~/edit/env.json'))); e['home']=out; json.dump(e,open(out+'/env.json','w'))
open(out+'/list.txt','w').write(''.join(f"file '{d}/base_ov.mp4'\n" for d in dirs))
subprocess.run([FF,'-v','error','-y','-f','concat','-safe','0','-i',out+'/list.txt','-c','copy',out+'/base_ov.mp4'],check=True)
for f in ['voice_cut.wav','sfx.wav']:
    parts=[]
    for d in dirs:
        a,sr=sf.read(f'{d}/{f}')
        if a.ndim==1: a=np.stack([a,a],1)
        parts.append(a)
    sf.write(f'{out}/{f}',np.concatenate(parts),sr,subtype='FLOAT')
print('joined',len(dirs),'pieces ->',out)
