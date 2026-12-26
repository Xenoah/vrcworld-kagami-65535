"""Read-only check of a KAGAMI 8849 M8 archive using the Python standard library.

python Tools/check_delivery.py /path/to/Kagami-8849-M8.zip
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
from fieldguide import field_guide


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
            assert len(hashes) == 33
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
    assert b'PASS 132 crossings' in data['QA/entry.txt']
    assert b'PASS 4 shared approaches' in data['QA/crossings.txt']
    assert b'PASS four landing camera heights' in data['QA/blender.txt']
    for status in ['pocket', 'map00', 'map08', 'open08', 'map32', 'bridge', 'return', 'cliff', 'lip']:
        key = 'Blender/Navigation/Kagami-M8-' + status + '.png'
        assert struct.unpack('>II', data[key][16:24]) == (1600, 900)
        assert data['index.html'].count(('src="' + key + '"').encode()) == 1
    images = [key for key in data if key.startswith('Blender/Views/') and key.endswith('.png')]
    assert len(images) == 18
    for key in images:
        raw = data[key]
        assert raw[:8] == bytes.fromhex('89504e470d0a1a0a')
        assert struct.unpack('>II', raw[16:24]) == (1280, 720)
        assert data['index.html'].count(('src="' + key + '"').encode()) == 1
    field = [key for key in data if key.startswith('Blender/Trail/') and key.endswith('.png')]
    assert len(field) == 21
    pairs = [key for key in field if 'M5ref-' in key]
    assert len(pairs) == 6
    for key in pairs: assert key.replace('M5ref-', 'M6-') in field
    for key in field:
        assert struct.unpack('>II', data[key][16:24]) == (1440, 810)
        assert data['index.html'].count(('src="' + key + '"').encode()) == 1
    assert b'PASS 3 complete loops' in data['QA/forks.txt']
    assert b'PASS 31 guarded rest stops' in data['QA/rests.txt']
    for status in ['auto', 'reply']:
        name = 'QA/Kagami-M6-' + status + '.png'
        assert struct.unpack('>II', data[name][16:24]) == (1920, 1080)
        assert ('href="' + name + '"').encode() in data['index.html']
    assert b'PASS paired Cycles frames' in data['QA/photometry.txt']
    assert field_guide(data, commit) == data['index.html'], 'Guide mismatch'
    print('Verified 9 navigation and crossing views, 9 sites, 18 exhibition views, 21 trail views, 2 signal frames, 25 states, guide and Worlds payload')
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
