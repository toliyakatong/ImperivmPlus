"""Run with a supported unmodified English game directory. Writes only to a temporary copy."""
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path
from core import e, run, scan, listing
from patches import PATCHES


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def exercise(game):
    files = ['gbr.exe', 'Packs/data.pak', 'local/english.pak']
    with tempfile.TemporaryDirectory() as tmp:
        r = Path(tmp).resolve()
        for f in files:
            (r/f).parent.mkdir(exist_ok=True)
            shutil.copyfile(game/f, r/f)
        original = [e.sha256_of(r/f) for f in files]
        check([s for s,_ in scan(r)['rows']] == ['todo']*5, 'Expected a clean supported installation')
        run(r, 'apply', list(range(5)))
        check([s for s,_ in scan(r)['rows']] == ['ok']*5, 'Repair verification failed')
        backup = listing(r)[0]
        pak = r/files[1]
        raw = pak.read_bytes()
        index = {x['name']: x for x in e.pak_parse(raw)[2]}
        check(len(PATCHES)==14, 'Patch set incomplete')
        for edit in PATCHES:
            x = index[edit['name']]
            blob = raw[x['off']:x['off']+x['size']]
            check(hashlib.sha256(blob).hexdigest()==edit['sha256'],edit['name'])
        run(r, 'laa', True)
        check(scan(r)['on'], 'LAA')
        run(r, 'laa', False)
        check(not scan(r)['on'], 'LAA restore')
        run(r, 'verify')
        rel = str(Path(files[1]))
        run(r, 'extract', rel)
        work = Path(e.work_dir_for(str(r), str(pak)))
        xml = next((work/'files').rglob('*.XML'))
        xml.write_bytes(xml.read_bytes()+b'\n')
        run(r, 'pack', rel)
        check(pak.read_bytes()!=raw, 'PAK not updated')
        run(r, 'restore', listing(r)[0])
        check(pak.read_bytes()==raw, 'PAK restore')
        changed = bytearray(raw)
        changed[index[PATCHES[-1]['name']]['off']] ^= 1
        pak.write_bytes(changed)
        check(scan(r)['rows'][4][0]=='warn','Conflict not detected')
        try:
            run(r, 'apply', [4])
        except ValueError:
            pass
        else:
            raise RuntimeError('Conflict was not blocked')
        check(pak.read_bytes()==changed,'Conflict overwritten')
        run(r, 'restore', backup)
        check(original==[e.sha256_of(r/f) for f in files], 'Restore mismatch')


if __name__ == '__main__':
    exercise(Path(sys.argv[1]).resolve())
    print('PASS: five groups, 14 edits, LAA, PAK, conflict protection, complete restore')

