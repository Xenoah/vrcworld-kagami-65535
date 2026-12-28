"""Repeat the offline route, interaction and distribution checks from the checkout."""
import argparse,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=root/'work'
logs=work/'review'
python=sys.executable

def run(label,*command):
    print('Checking',label,flush=True)
    result=subprocess.run(list(map(str,command)),cwd=root,env={**os.environ,'PWD':str(root)},capture_output=True)
    output=result.stdout+result.stderr
    (logs/(label+'.log')).write_bytes(output)
    if result.returncode:
        sys.stderr.buffer.write(output[-2500:])
        result.check_returncode()
    print(output.decode('utf8','replace').strip().splitlines()[-1] if output.strip() else 'OK',flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',action='store_true',help='Regenerate all park data before checking')
    parser.add_argument('--reference',type=Path,help='Earlier budget.tsv for per-site comparison')
    parser.add_argument('--study',type=Path,help='Dual-state Blender file to inspect')
    parser.add_argument('--shader',action='store_true',help='Validate the Landscape surf function with glslang and SPIR-V Tools')
    parser.add_argument('--sdk',nargs=2,type=Path,metavar=('WORLDS','BASE'),help='SDK zip files for the optional static surface check')
    args=parser.parse_args()
    if not __debug__ or os.getenv('PYTHONOPTIMIZE'):
        raise RuntimeError('Run with Python assertions enabled')
    logs.mkdir(exist_ok=True,parents=True)
    if args.rebuild:run('build',python,'Tools/build.py')
    run('pack',python,'Tools/package.py')
    bundle=work/'Kagami-Worlds-Import.zip'
    digest=hashlib.sha256(bundle.read_bytes()).hexdigest()
    run('repeat',python,'Tools/package.py')
    assert digest==hashlib.sha256(bundle.read_bytes()).hexdigest()
    runtime=os.environ.get('KAGAMI_MONO','mono')
    compiler=['mcs']
    if 'KAGAMI_MCS_DLL' in os.environ:
        dll=Path(os.environ['KAGAMI_MCS_DLL']).resolve()
        compiler=[runtime,dll,'-lib:'+str(dll.parent)]
    with tempfile.TemporaryDirectory(dir=work) as path:
        exe=Path(path)/'Offline.exe'
        run('compile',*compiler,'-out:'+str(exe),'Tests/Offline.cs',*sorted((root/'Unity/Assets/Kagami').glob('*.cs')))
        run('mono',runtime,exe)
    run('entry',python,'Tests/import_entry.py')
    run('party',python,'Tests/import_entry.py','--party')
    run('party-projection',python,'Tests/party_projection.py')
    run('journey',python,'Tests/import_entry.py','--journey')
    run('clouds',python,'Tests/clouds.py')
    run('heading',python,'Tests/heading.py')
    run('heath',python,'Tests/heath.py')
    run('talus',python,'Tests/talus.py')
    run('arrivals',python,'Tests/arrivals.py')
    run('treads',python,'Tests/treads.py')
    run('needles',python,'Tests/needles.py')
    run('massif',python,'Tests/massif.py')
    run('alignment',python,'Tests/alignment.py')
    run('sun',python,'Tests/sun.py')
    run('obstacles',python,'Tests/obstacles.py')
    if args.shader:run('meadow',python,'Tests/meadow.py')
    if args.shader:run('lake',python,'Tests/lake_shader.py')
    if args.shader:run('shader',python,'Tests/terrain_shader.py')
    if args.shader:run('grains',python,'Tests/grains.py')
    if args.shader:run('workshop',python,'Tests/workshop_shader.py')
    if args.shader:run('foliage',python,'Tests/foliage_shader.py')
    if args.shader:run('relief-shader',python,'Tests/relief_shader.py')
    if args.sdk:run('sdk',python,'Tests/sdk_surface.py',*[p.resolve() for p in args.sdk])
    if args.study:
        run('terrain-support',os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec',
            '--python-exit-code','1','-P',root/'Tests/terrain_support.py')
        run('waymarks',os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec','-t','2',
            '--python-exit-code','1','-P',root/'Tests/waymarks.py')
        run('mouths',os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec','-t','2',
            '--python-exit-code','1','-P',root/'Tests/mouths.py')
        run('forkviews',os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec','-t','2',
            args.study.resolve(),'--python-exit-code','1','-P',root/'Generator/forkviews.py','--','check')
        run('blender',os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec','-t','4',
            args.study.resolve(),'--python-exit-code','1','-P',root/'Tests/blender_entry.py','-P',root/'Tests/visitors.py')
    run('cost',python,'Tests/budget.py',*([args.reference.resolve()] if args.reference else []))
    run('scan',python,'Tools/traverse.py')
    for name in ['elevation','visibility','hillside','trees','seracs','volume','lookout','access','summit','approach','rests','atlas','forks','crossings','transitions','sightlines','optics','beacons']:
        run(name,python,'Tests/'+name+'.py')
    print('PASS offline checks. Import SHA-256',digest)
    print('Logs in work/review. Unity Editor, PhysX, Udon compilation, VRChat and network transport were not run.')
if __name__=='__main__':main()
