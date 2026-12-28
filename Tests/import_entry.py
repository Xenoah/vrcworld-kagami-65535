"""Unpack and exercise the actual Worlds import archive with Mono stand-ins.
Only run code verified byte-for-byte against the local working tree.
No Editor, Udon translator, physics or client is started.
"""
import sys,json,os,subprocess,hashlib,csv,zipfile,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
output=root/'work'
kit=output/'Kagami-Worlds-Import.zip'
runtime=os.environ.get('KAGAMI_MONO','mono')
def compiler():
    if 'KAGAMI_MCS_DLL' in os.environ:
        compiler_dll=Path(os.environ['KAGAMI_MCS_DLL'])
        return [runtime,str(compiler_dll),'-lib:'+str(compiler_dll.parent)]
    return ['mcs']

with tempfile.TemporaryDirectory(prefix='Kagami-Import-') as temp:
    stage=Path(temp)
    with zipfile.ZipFile(kit) as z:
        assert not z.testzip()
        names=z.namelist()
        assert len(names)==len(set(names))
        files=json.loads(z.read('SHA256.json'))
        assert set(names)==set(files)|{'SHA256.json','README.md'}
        for key,digest in files.items():
            assert key.startswith('Assets/Kagami/') and '..' not in key and '\\' not in key
            data=z.read(key)
            assert hashlib.sha256(data).hexdigest()==digest
            assert (root/'Unity'/key).read_bytes()==data
            p=stage/key;p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(data)
        assert z.read('README.md')==(root/'README.md').read_bytes()
    scripts=sorted(stage.glob('Assets/Kagami/**/*.cs'))
    assert len(scripts)==24
    assert (stage/'Assets/Kagami/Editor/KagamiLeaves.cs') in scripts
    assert (stage/'Assets/Kagami/Editor/KagamiProgramAssets.cs') in scripts
    print('PASS',len(files),'verified import files and',len(scripts),'C# sources in a fresh Assets folder.',flush=True)
    exe=stage/'Layout.exe'
    if sys.argv[1:] not in ([],['--journey'],['--party']):raise SystemExit("Expected no flags, --party or --journey")
    journey=sys.argv[1:]==['--journey']
    party=sys.argv[1:]==['--party']
    command=compiler()+['-define:LAYOUT','-out:'+str(exe),str(root/'Tests/Offline.cs'),str(root/'Tests/SceneModel.cs')]+list(map(str,scripts))
    if journey:command+=['-main:KagamiJourney',str(root/'Tests/Journey.cs')]
    if party:command+=['-main:KagamiPartyCheck',str(root/'Tests/Party.cs')]
    subprocess.run(command,cwd=stage,check=True)
    subprocess.run([runtime,str(exe),str(stage)],cwd=stage,check=True)
    if party:
        folder=output/'m39'
        folder.mkdir(exist_ok=True)
        for name in ('relief.bin','crew.tsv','group.tsv','crowd.tsv'):
            (folder/name).write_bytes((stage/name).read_bytes())
        raise SystemExit(0)
    if journey:raise SystemExit(0)
    for name in ['arrivals.tsv','layout.tsv','active.tsv','budget.tsv','pocket.tsv','climbmap.tsv','vrdown.tsv','treads.tsv','snowsteps.tsv','pre14.tsv','post14.tsv']+['fork'+k+d+'.tsv' for k in 'ABCDE' for d in ('up','down')]+['phase%02d.tsv'%i for i in range(25)]+['step%02d.tsv'%i for i in range(24)]:
        data=(stage/name).read_bytes()
        assert len(data)>100
        (output/name).write_bytes(data)
    print('PASS scene bindings, interaction and visibility inputs from packaged assets. PhysX intentionally unavailable.')
