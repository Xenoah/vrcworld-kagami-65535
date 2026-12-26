"""Read-only check of a KAGAMI 65535 M38 archive using the Python standard library.

python Tools/check_delivery.py /path/to/Kagami-6553p5-M38.zip
Use a trusted copy of this script. Check the independent outer digest as well.
"""
import argparse
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path
from fieldguide import field_guide, VIEWS, image_path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_checked(source, inner=False):
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert sum(item.file_size for item in archive.infolist()) < 256 * 1024 * 1024
        hashes = json.loads(archive.read('SHA256.json'))
        assert 'SHA256.json' not in hashes
        expected = set(hashes) | {'SHA256.json'}
        if inner:
            assert len(hashes) == 40
            expected.add('README.md')
            assert all(name.startswith('Assets/Kagami/') for name in hashes)
        assert expected == set(names)
        for name in names:
            assert not set(name.split('/')).intersection(['', '.', '..'])
            assert '\\' not in name and ':' not in name
        data = {name: archive.read(name) for name in names}
        for name, digest in hashes.items():
            assert sha(data[name]) == digest, name
        print('Verified', len(hashes), 'SHA-256 entries')
        return data


def check(source, expected=None):
    digest = sha(source.read_bytes())
    if expected:
        assert expected.lower() == digest, 'Archive digest differs'
    data = read_checked(source)
    payload = data['Kagami-Worlds-Import.zip']
    assets = read_checked(io.BytesIO(payload), True)
    assert assets['README.md'] == data['Source/README.md'] == data['README.md']
    for key, value in assets.items():
        if key.endswith(('.cs', '.shader')):
            assert value == data['Source/Unity/' + key], key
    assert assets['Assets/Kagami/Editor/Stations.csv'] == data['Design/Stations.csv']
    assert sum(key.endswith('.cs') for key in assets) == 16
    assert sum(key.endswith('.wav') for key in assets) == 8
    commit = re.search(rb'/tree/([a-f0-9]{40})\n', data['VERSION.txt']).group(1).decode()
    for index in range(25):
        assert len(data['QA/Positions/phase%02d.tsv' % index]) > 100
    assert data['QA/pack.txt'] == data['QA/repeat.txt']
    assert sha(payload).encode() in data['QA/pack.txt']
    assert len(assets['Assets/Kagami/Editor/Atlas.bytes']) == 2048 * 1024 * 4
    assert b'PASS 2673 camp choices, 1224 returns' in data['QA/entry.txt']
    assert b'PASS 33 CP symbols' in data['QA/atlas.txt']
    assert b'NEAR CP14' in data['QA/pocket.tsv']
    assert b'MAIN   /   UP AHEAD   /   CP15 ~750 m' in data['QA/pocket.tsv']
    assert b'MAIN   /   DOWN BEHIND   /   CP13 ~750 m' in data['QA/pocket.tsv']
    assert b'RETURN   /   L OR HOLD R GRIP 0.8 s' in data['QA/climbmap.tsv']
    assert b'PASS 9880 downhill readings, 33 actual spawn pads' in data['QA/entry.txt']
    assert b'PASS two additional downhill faults' in data['QA/entry.txt']
    assert b'PASS 9880 trail readings, 32 pre-gate readings' in data['QA/entry.txt']
    assert b'PASS 194300 original triangles' in data['QA/massif.txt']
    assert b'PASS 10 massif pieces' in data['QA/entry.txt']
    assert b'PASS 10 massif pieces with matching corner normals' in data['QA/blender.txt']
    assert b'PASS 4 extracted surface-function variants' in data['QA/shader.txt']
    assert b'PASS 39 walking surfaces' in data['QA/blender.txt']
    assert b'PASS 268375 tread samples' in data['QA/treads.txt']
    assert b'PASS 9601 ambient poses' in data['QA/entry.txt']
    assert b'PASS 1275 distinct 16-bit meshes' in data['QA/entry.txt']
    assert b'PASS 117 hill meshes' in data['QA/entry.txt']
    assert b'PASS 4 broad returns' in data['QA/alignment.txt']
    assert b'PASS 39 hillside tiles' in data['QA/hillside.txt']
    assert b'PASS 160 ice formations' in data['QA/seracs.txt']
    assert b'PASS 39 hills with smooth terrain' in data['QA/blender.txt']
    assert len(assets['Assets/Kagami/Editor/Gravel.bytes'])==512*512*2
    assert b'PASS 262144 paired gravel texels' in data['QA/entry.txt']
    assert b'PASS gravel clusters and 10 mips' in data['QA/treads.txt']
    assert b'PASS gravel tile with three Strata channels sampled' in data['QA/blender.txt']
    assert len(assets['Assets/Kagami/Editor/Bough.bytes'])==256*256*4
    assert b'PASS all branches clear the projected main centreline' in data['QA/needles.txt']
    assert b'PASS 21612 folded boughs' in data['QA/needles.txt']
    assert b'PASS 21612 folded boughs' in data['QA/entry.txt']
    assert b'PASS 21612 drooping boughs' in data['QA/blender.txt']
    assert b'PASS 512 lakeside roots' in data['QA/needles.txt']
    for report in ['entry','blender','needles']:
        assert b'PASS 21888 lakeside boughs' in data['QA/'+report+'.txt']
    assert b'PASS 2 bough variants' in data['QA/shader.txt']
    assert b'PASS 446 pairs of terrain-rooted trees' in data['QA/trees.txt']
    assert b'PASS two signal rounds' in data['QA/mono.txt']
    assert b'PASS 3168 ladder chart openings and automatic closures' in data['QA/entry.txt']
    assert b'PASS 132 manual flights, 3168 rung stops, 792 interruptions' in data['QA/entry.txt']
    assert b'PASS 24 cap heights match the 24 local plates' in data['QA/crossings.txt']
    assert b'PASS 132 crossings' in data['QA/entry.txt']
    assert b'PASS 4 shared approaches' in data['QA/crossings.txt']
    assert b'PASS four landing camera heights' in data['QA/blender.txt']
    assert 'Blender/Kagami-6553p5.blend' in data
    assert b'PASS route revision 3, summit 6553.5 m' in data['QA/elevation.txt']
    assert b'PASS full 4.50 by 0.34 m visitor zone' in data['QA/beacons.txt']
    assert b'PASS 217 observation positions' in data['QA/beacons.txt']
    assert b'PASS 75 controls' in data['QA/access.txt']
    assert b'PASS 69 approaches' in data['QA/approach.txt']
    assert b'6553.5 m' in data['QA/active.tsv']
    assert b'1979 m' in data['QA/active.tsv']
    assert sha(data['Design/Stations.csv']) == '73dd70786754a5e67b82a6456c7b12f10e3006849d5098050218315c1132f1e9'
    assert sha(data['Design/Route.csv']) == '5933d9ae41b085f2f1c2a61fccd8b154c9b877e836e2fa01e5ef901bd2589dd8'
    assert b'kagami_route3_6553p5_highest' in assets['Assets/Kagami/KagamiLog.cs']
    images = {key for key in data if key.endswith(('.png','.webp'))}
    assert b'PASS approach and three visitor views at rung 12' in data['QA/blender.txt']
    assert b'UP 12 OF 24' in data['QA/climbmap.tsv']
    for i in range(24):
        pose=data['QA/Positions/step%02d.tsv'%i]
        assert pose.count(b'Foot plate')==1 and ('UP   %d / 24'%(i+1)).encode() in pose
    expected_images = {image_path(key) for key in VIEWS}
    assert b'PASS 225 trail viewpoints and 202500 rays' in data['QA/vistas.txt']
    assert b'PASS 6 bilinear fir levels' in data['QA/needles.txt']
    assert b'PASS 8 fir materials with matched deprojection' in data['QA/blender.txt']
    assert data['index.html'].count(b'name="sky" type="radio"')==3
    assert b'PASS 7 cloud banks, 34992 triangles' in data['QA/clouds.txt']
    assert b'PASS 7 cloud banks, 104976 UV corners' in data['QA/blender.txt']
    assert b'PASS 7 cloud banks, 18275 UVs' in data['QA/entry.txt']
    assert b'PASS corrupted cloud perimeter' in data['QA/entry.txt']
    assert b'PASS 2 shore variants' in data['QA/shader.txt']
    assert b'PASS 6 shore meshes' in data['QA/entry.txt']
    assert b'PASS 7296 island faces' in data['QA/needles.txt']
    assert b'PASS 6 island and foreshore meshes' in data['QA/blender.txt']
    assert b'PASS both lake cameras' in data['QA/blender.txt']
    assert b'PASS 2 cloud fragment variants' in data['QA/shader.txt']
    assert b'Shader "Kagami/Cloud"' in assets['Assets/Kagami/Cloud.shader']
    assert b'PASS 3960 independent' in data['QA/entry.txt']
    assert b'PASS both chart headings' in data['QA/heading.txt']
    for capture in ['pocket','climbmap']:
        assert data['QA/'+capture+'.tsv'].count(b'Arrow face')==2
    assert b'PASS 33 checkpoints and four dismounts' in data['QA/arrivals.txt']
    assert len(data['QA/arrivals.tsv'].splitlines())==37
    assert b'104790 contact checks' in data['QA/talus.txt']
    assert b'PASS 115 rock and ice meshes' in data['QA/blender.txt']
    assert b'PASS 106 scree and 9 layered ice meshes' in data['QA/entry.txt']
    assert b'PASS 115020 first-hit pairs' in data['QA/waymarks.txt']
    assert b'PASS 962 primary shafts' in data['QA/waymarks.txt']
    assert data['index.html'].count(b'name="wand" type="radio"')==2
    assert b'PASS 31 live chart gate crossings' in data['QA/entry.txt']
    assert b'PASS 24075 block searches' in data['QA/entry.txt']
    assert b'PASS three damaged chart blocks' in data['QA/entry.txt']
    assert b'PASS CP14 approach and exit cameras' in data['QA/blender.txt']
    assert b'UP AHEAD   /   CP14 <5 m' in data['QA/pre14.tsv']
    assert b'DOWN BEHIND   /   CP14 <5 m' in data['QA/post14.tsv']
    assert data['index.html'].count(b'name="gate" type="radio"')==2
    assert data['index.html'].count(b'name="islands" type="radio"')==3
    assert b'PASS 38 plates outside every heading' in data['QA/atlas.txt']
    assert b'PASS 22 camp and portable charts' in data['QA/blender.txt']
    assert b'PASS 48 self-lit chart markers' in data['QA/blender.txt']
    assert data['index.html'].count(b'name="chevron" type="radio"')==2
    assert b'PASS 15552 bank sight samples' in data['QA/blender.txt']
    assert data['index.html'].count(b'name="start" type="radio"')==2
    assert b'PASS 3 CP00 camera frames' in data['QA/blender.txt']
    assert b'PASS 38700 CP00 sight segments' in data['QA/blender.txt']
    assert data['QA/rests.txt'].count(b'PASS 6 CP00 lanterns and 2 poles fitted to 522 vertices')==2
    assert data['index.html'].count(b'name="launch" type="radio"')==2
    assert data['index.html'].count(b'name="restart" type="radio"')==2
    assert b'PASS 2160 start, audio and receiver samples' in data['QA/blender.txt']
    assert b'PASS 2 uninterrupted pier cables' in data['QA/rests.txt']
    assert b'PASS 738 inscription vertices, 32 views' in data['QA/rests.txt']
    assert len(assets['Assets/Kagami/Editor/Sedge.bytes'])==512*512*4
    assert b'Shader "Kagami/Sedge"' in assets['Assets/Kagami/Sedge.shader']
    for report in ('heath','entry','blender'):
        assert b'PASS 1631 sedge clumps' in data['QA/'+report+'.txt']
    assert b'PASS 2 sedge variants' in data['QA/shader.txt']
    assert data['index.html'].count(b'name="sedges" type="radio"')==2
    assert len(assets['Assets/Kagami/Editor/Firn.bytes'])==512*512*4
    for report in ('entry','blender','seracs'):
        assert b'PASS 40 ice meshes' in data['QA/'+report+'.txt']
    assert b'PASS 312816 ice edge positions' in data['QA/seracs.txt']
    assert b'PASS 1120 upright crest triangles' in data['QA/seracs.txt']
    assert b'PASS 2 firn variants' in data['QA/shader.txt']
    assert b'PASS 2 CP16 groups' in data['QA/entry.txt']
    assert b'PASS 59400 first hits on 36 ice inclusions' in data['QA/blender.txt']
    assert b'PASS 25 ice-core detents' in data['QA/entry.txt']
    for i,count in enumerate((2,4,8,11,7,4)):
        rows=data['QA/Positions/phase%02d.tsv'%i].decode().splitlines()
        assert sum(('TRAPPED AIR   %d/6    %d BUBBLES'%(i+1,count)) in r for r in rows)==1
        assert sum('\tAir pair\t' in r for r in rows)==(2 if count>=8 else 0)
    assert b'PASS 10 exact crevasse seams' in data['QA/crossings.txt']
    assert b'PASS 60 anti-slip pads' in data['QA/crossings.txt']
    assert b'PASS midspan 1.60 m' in data['QA/blender.txt']
    assert b'PASS one CP17 group for 10 crevasse bands' in data['QA/entry.txt']
    assert b'PASS 264 delayed return inputs' in data['QA/entry.txt']
    assert b'PASS 3168 local ladder legends' in data['QA/entry.txt']
    assert b'PASS 6 desktop and seated VR projections' in data['QA/blender.txt']
    assert b'DOWN   12 / 24|R TAP   NEXT|HOLD 0.8s   BACK' in data['QA/vrdown.tsv']
    for i in range(24):
        pose=data['QA/Positions/step%02d.tsv'%i]
        assert (b'K   EXIT|L   BACK' if i==23 else b'K   NEXT|L   BACK') in pose
    for switch in ['icefield','sample','across','behind','steps','flurry','starplate']:
        assert data['index.html'].count(('name="'+switch+'" type="radio"').encode())==2
    assert data['index.html'].count(b'name="snowtrack" type="radio"')==3
    assert data['index.html'].count(b'name="pebbles" type="radio"')==3
    assert b'PASS 333 arrival probes, 98 bridge and step probes' in data['QA/entry.txt']
    assert b'PASS 10735 route sections, 4946 open flurry reads and 4946 chart pauses' in data['QA/entry.txt']
    assert b'PASS wrong chart and shifted snow shelter' in data['QA/entry.txt']
    assert b'PASS flurry vertex and fragment HLSL' in data['QA/shader.txt']
    assert b'PASS Blender 4.3.2 reopened 1117 meshes and 98 cameras' in data['QA/blender.txt']
    assert b'PASS 4950 sky chart rays' in data['QA/blender.txt']
    assert b'PASS 25 star chart poses' in data['QA/entry.txt']
    assert b'11.81' in data['Source/Tools/Star-chart.md']
    assert b'7 + 1' in data['QA/active.tsv'] and b'Alcor inset' in data['QA/active.tsv']
    assert b'7 STARS' in data['QA/layout.tsv'] and b'Alcor inset' not in data['QA/layout.tsv']
    assert b'PASS 2164 alternating snow step centres' in data['QA/treads.txt']
    assert b'PASS 60 original orange marker heads' in data['QA/treads.txt']
    assert b'PASS 3600 snow profile corners' in data['QA/blender.txt']
    assert b'PASS snow impressions use the same four path reads' in data['QA/shader.txt']
    assert len(data['QA/snowsteps.tsv'].splitlines())==602
    assert len(data['QA/Current-M38.tsv'].splitlines())==1001
    assert b'PASS 2673 Japanese destination prompts' in data['QA/entry.txt']
    assert b'PASS 57792 bank normals' in data['QA/entry.txt']
    assert b'PASS 115200 trail and bank corners' in data['QA/blender.txt']
    assert b'PASS 100 Japanese hints' in data['QA/entry.txt']
    assert b'PASS 2646 rays to readout boxes' in data['QA/blender.txt']
    assert b'PASS smaller median and p90 jumps' in data['QA/shoulders.txt']
    assert b'PASS paired Cycles frames' in data['QA/photometry.txt']
    assert data['QA/photometry.txt'].count(b'Changed pixels')==3
    for cp in range(0,33,4):
        group=f'name="lab{cp:02d}"'.encode()
        assert data['index.html'].count(group)==2
        for state in ['idle','read']:
            assert f'Blender/Views/Kagami-M37-{state}{cp:02d}.webp' in images
    for group in ('reply','amber','lowblue'):
        assert data['index.html'].count(f'name="{group}"'.encode())==2
    assert b'PASS five round trips, 325 spatial gate entries' in data['QA/journey.txt']
    assert b'PASS displaced CP14 prevented credit at CP15' in data['QA/journey.txt']
    assert b'PASS 10 matched fork labels' in data['QA/mouths.txt']
    assert b'PASS 20 junction frames' in data['QA/forkviews.txt']
    assert b'PASS 9600 main map readings' in data['QA/entry.txt']
    assert b'PASS 2808 late starts' in data['QA/mono.txt']
    assert b'PASS four miswired optical' in data['QA/entry.txt']
    for k in 'ABCDE':
        assert data['index.html'].count(f'name="fork{k}"'.encode())==4
        for d in ('up','down'):
            table=data[f'QA/Positions/fork{k}{d}.tsv'].decode().splitlines()
            assert len(table)==14 and 'Fork strip' in table[-2]
            assert f'FACING {d.upper()}  /  {k}' in table[-1]
            for suffix in ('','map'):
                assert f'Blender/Views/Kagami-M38-{k}{d}{suffix}.webp' in images
    assert len(images)==109 and images==expected_images
    for key in images:
        raw = data[key]
        if key.endswith('.webp'):
            assert raw[:4]==b'RIFF' and raw[8:16]==b'WEBPVP8 '
            size=int.from_bytes(raw[16:20],'little')
            assert int.from_bytes(raw[4:8],'little')+8==len(raw)==20+size+size%2
            assert raw[23:26]==bytes.fromhex('9d012a')
            resolution=struct.unpack('<HH',raw[26:30])
        else:
            assert raw[:8]==bytes.fromhex('89504e470d0a1a0a')
            resolution=struct.unpack('>II',raw[16:24])
        assert resolution == ((1440,810) if '-M38-' in key or ('-M37-' in key and key.endswith('.webp')) else (1920,1080) if '-M37-' in key or '-M36-' in key or '-M35-' in key or '-M34-' in key or '-M33-' in key or '-M32-' in key or '-M31-' in key or '-M30-' in key or key.endswith('M29-icefall.webp') or '-M28-' in key or '-M27-' in key or '-M26-' in key or '-M24-' in key or '-M15-' in key else (1440,810) if '-M25-' in key or '-M18-' in key else (1280,720))
        assert data['index.html'].count(('src="' + key + '"').encode()) == 1
    assert b'PASS 3 complete loops' in data['QA/forks.txt']
    assert b'PASS 31 guarded rest stops' in data['QA/rests.txt']
    assert data['index.html'].count(b'<svg ')==16
    assert field_guide(data, commit) == data['index.html'], 'Guide mismatch'
    print('Verified route 3, 9 sites, 109 Cycles views, 16 charts, 25 states, guide and Worlds payload')
    print('Source revision', commit)
    print('Worlds SHA-256', sha(payload))
    print('Delivery SHA-256', digest)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--sha256', help='Independent digest of the release zip')
    args = parser.parse_args()
    check(args.archive, args.sha256)
