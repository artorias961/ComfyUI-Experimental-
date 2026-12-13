import argparse, importlib.util, json, os, pathlib, shutil, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path

BASE = 'https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/'
SOURCE = 'animation_4k_60fps_silent_no_loop.mp4'
MODELS = [('diffusion_models','wan2.1_vace_1.3B_fp16.safetensors'), ('vae','wan_2.1_vae.safetensors'), ('text_encoders','umt5_xxl_fp8_e4m3fn_scaled.safetensors')]
REPOS = [('ComfyUI-Wan-VACE-Prep','stuttlepress/ComfyUI-Wan-VACE-Prep'), ('ComfyUI-VideoHelperSuite','Kosinkadink/ComfyUI-VideoHelperSuite')]

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def paths(comfy, cfg, key):
    import yaml
    alias = {'diffusion_models': ['diffusion_models','unet'], 'text_encoders':['text_encoders','clip']}.get(key,[key])
    default = [comfy/'custom_nodes'] if key=='custom_nodes' else [comfy/'models'/k for k in alias]
    preferred, additional = [], []
    for file in [comfy/'extra_model_paths.yaml', cfg]:
        if not file.is_file(): continue
        data = yaml.safe_load(file.read_text(encoding='utf-8-sig')) or {}
        for section in data.values():
            if not isinstance(section,dict): continue
            base = Path(os.path.expandvars(os.path.expanduser(str(section.get('base_path') or file.parent))))
            if not base.is_absolute(): base = file.parent/base
            for k in alias:
                for val in str(section.get(k) or '').splitlines():
                    if not val.strip(): continue
                    p = base/val.strip()
                    (preferred if section.get('is_default') else additional).append(p.resolve())
    return list(dict.fromkeys(preferred+additional+default))

def valid_tensor(p):
    try:
        with p.open('rb') as f:
            n = struct.unpack('<Q',f.read(8))[0]
            if not 0<n<=100_000_000: return False
            h=json.loads(f.read(n)); end=max(v['data_offsets'][1] for k,v in h.items() if k!='__metadata__')
            return p.stat().st_size == 8+n+end
    except (OSError,ValueError,KeyError,TypeError,struct.error): return False

def download(url, dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    part=dest.with_name(dest.name+'.part')
    cmd=['curl.exe','--fail','--location','--retry','3','--output',str(part)]
    if part.exists(): cmd += ['--continue-at','-']
    run(*cmd,url)
    if not valid_tensor(part): raise RuntimeError(f'Incomplete or invalid safetensors: {part}. Inspect or remove the .part file before retrying.')
    part.replace(dest)

def model(comfy,cfg,kind,name):
    dirs=paths(comfy,cfg,kind)
    for d in dirs:
        if not d.is_dir(): continue
        for p in d.rglob(name):
            if valid_tensor(p):
                print('Already present:',p,flush=True)
                return str(p.relative_to(d))
    dest=next((d for d in dirs if d.is_dir()),dirs[0])/name
    if dest.exists(): raise RuntimeError(f'Existing model appears invalid; not overwriting: {dest}')
    print('Downloading:',dest,flush=True)
    download(BASE+kind+'/'+name,dest)
    return name

def extension(comfy,cfg,name,repo):
    dirs=paths(comfy,cfg,'custom_nodes')
    for d in dirs:
        if not d.is_dir(): continue
        for p in d.iterdir():
            if p.is_dir() and p.name.lower().replace('-','').replace('_','')==name.lower().replace('-','').replace('_','') and (p/'__init__.py').exists():
                print('Already installed:',p,flush=True); return p
    d=next((d for d in dirs if d.is_dir()),dirs[0]); d.mkdir(parents=True,exist_ok=True)
    dest=d/name
    if dest.exists(): raise RuntimeError(f'Unexpected existing folder: {dest}')
    print('Installing:',repo,'->',dest,flush=True)
    with tempfile.TemporaryDirectory(dir=d) as t:
        z=Path(t)/'source.zip'; run('curl.exe','--fail','--location','--retry','3','--output',z,'https://github.com/'+repo+'/archive/refs/heads/main.zip')
        with zipfile.ZipFile(z) as f:
            for item in f.infolist():
                target=(Path(t)/item.filename).resolve()
                if not target.is_relative_to(Path(t).resolve()): raise RuntimeError('Unsafe archive path')
            f.extractall(t)
        root=next(p for p in Path(t).iterdir() if p.is_dir())
        if not (root/'__init__.py').exists(): raise RuntimeError('Extension archive missing __init__.py')
        root.rename(dest)
    return dest

def dependencies(comfy):
    missing=[pkg for mod,pkg in [('cv2','opencv-python'),('imageio_ffmpeg','imageio-ffmpeg')] if importlib.util.find_spec(mod) is None]
    if not missing: print('VideoHelperSuite dependencies present.',flush=True); return
    print('Installing only missing dependencies:',missing,flush=True)
    if importlib.util.find_spec('pip') is not None:
        run(sys.executable,'-m','pip','install',*missing)
    else:
        uv=shutil.which('uv') or next(iter(comfy.parent.parent.rglob('uv.exe')),None)
        if not uv: raise RuntimeError('pip and uv not found. Install VideoHelperSuite using ComfyUI Manager or its built-in terminal.')
        run(uv,'pip','install','--python',sys.executable,*missing)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--comfy',type=Path,required=True); ap.add_argument('--project',type=Path,required=True); a=ap.parse_args()
    comfy=a.comfy; project=a.project
    cfg=Path(os.environ['APPDATA'])/'Comfy Desktop'/'instance-model-paths'/'inst-1797125831585.yaml'
    if not (comfy/'main.py').is_file(): raise RuntimeError(f'Invalid ComfyUI root: {comfy}')
    if not cfg.is_file(): raise RuntimeError(f'Expected instance configuration not found: {cfg}. Stopping to avoid installing to the wrong instance.')
    print('Python:',sys.executable,'\nComfyUI:',comfy,'\nModel config:',cfg,flush=True)
    for p in ['input','workflows','output','final','scripts']: (project/p).mkdir(parents=True,exist_ok=True)
    input_dir=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop'/'ComfyUI-Shared'/'input'; input_dir.mkdir(parents=True,exist_ok=True)
    dest=input_dir/SOURCE
    if not dest.exists():
        src=next((p for p in [project/'input'/SOURCE,project/SOURCE] if p.is_file()),None)
        if src: shutil.copy2(src,dest); print('Copied original into ComfyUI input:',dest,flush=True)
        else: print('NOTE: Original not found in project root/input. Upload it in Load Video after restart.',flush=True)
    print('Free disk space on ComfyUI drive:',round(shutil.disk_usage(comfy).free/1e9,1),'GB',flush=True)
    for kind,name in REPOS: extension(comfy,cfg,kind,name)
    dependencies(comfy)
    selected=[model(comfy,cfg,k,n) for k,n in MODELS]
    template=Path(__file__).with_name('vace_video_extension.json')
    workflow=json.loads(template.read_text(encoding='utf-8'))
    for node in workflow['nodes']:
        if node['type']=='UNETLoader': node['widgets_values'][0]=selected[0]
        if node['type']=='VAELoader': node['widgets_values'][0]=selected[1]
        if node['type']=='CLIPLoader': node['widgets_values'][0]=selected[2]
    out=project/'workflows'/template.name
    if out.exists():
        i=1
        while (project/'workflows'/f'vace_video_extension_{i}.json').exists(): i+=1
        out=project/'workflows'/f'vace_video_extension_{i}.json'
    out.write_text(json.dumps(workflow,indent=2),encoding='utf-8')
    print('\nSETUP COMPLETE. Restart ComfyUI and open:',out,flush=True)
    print('Generated clips will be in ComfyUI-Shared\\output\\video. No generation has been run.',flush=True)

if __name__=='__main__': main()
