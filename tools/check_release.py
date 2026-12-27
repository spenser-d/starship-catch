"""Check the native and web releases without overwriting saves or test evidence."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from check_graphics import check

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/starship-flight'
ROM = ROOT / 'build/rom/starship-catch.gb'
DEBUG = ROM.with_suffix('.gb.debug')
WEB = ROOT / 'build/web/rom/starship-catch.gbc'


def check_exports():
    # GB Studio assigns a separate four-byte save signature to each build.
    symbols = (DEBUG / 'symbols.noi').read_text()
    signature = int(re.search(r'^DEF _save_signature 0x([0-9a-fA-F]+)$', symbols, re.M)[1], 16)
    assert 0x150 <= signature <= 0x3ffc
    images = []
    for path in (ROM, WEB):
        image = bytearray(path.read_bytes())
        assert len(image) == 0x40000, path
        assert image[0x143] == 0xc0 and image[0x147:0x14a] == bytes([0x1e, 3, 3]), path
        assert image[0x14d] == (-sum(image[0x134:0x14d]) - 25) & 0xff, path
        checksum = int.from_bytes(image[0x14e:0x150], 'big')
        image[0x14e:0x150] = bytes(2)
        assert sum(image) & 0xffff == checksum, path
        image[signature:signature + 4] = bytes(4)
        images.append(image)
    assert images[0] == images[1], 'Native and web builds differ beyond the save signature'
    graphics = check(ROM)
    print('ROM checksums, web parity and tile allocation passed:', graphics['romSha256'], flush=True)


def check_host(work):
    data = work / 'data'
    data.mkdir()
    names = re.findall(r'^(VAR_\w+) = (\d+)$', (DEBUG / 'globals.i').read_text(), re.M)
    (data / 'game_globals.h').write_text(''.join(f'#define {key} {n}\n' for key, n in names))
    for source in (PLUGIN / 'tests/hud_test.c', PLUGIN / 'tests/sound_test.c',
                   ROOT / 'tools/check_flight_log.c'):
        exe = work / source.stem
        subprocess.run(['cc', '-std=c99', '-DSTARSHIP_HOST_TEST', '-I', work,
                        '-I', PLUGIN / 'engine/include', source, '-o', exe], check=True)
        subprocess.run([exe], check=True)


def main():
    if not __debug__:
        sys.exit('Run without Python optimization so all assertions are enabled.')
    if not all((DEBUG / file).is_file() for file in ('symbols.noi', 'globals.i')):
        sys.exit('Rebuild build/rom/starship-catch.gb with debug artifacts first.')
    check_exports()
    with tempfile.TemporaryDirectory(prefix='starship-check-') as directory:
        work = Path(directory)
        check_host(work)
        # The pilot writes screenshots relative to its working directory.
        rom = work / ROM.relative_to(ROOT)
        rom.parent.mkdir(parents=True)
        shutil.copyfile(ROM, rom)
        shutil.copytree(DEBUG, rom.with_suffix('.gb.debug'))
        for script in ('check_pilot.py', 'check_recorder.py'):
            subprocess.run([sys.executable, ROOT / 'tools' / script], cwd=work, check=True)
    print('Release checks passed.')


if __name__ == '__main__':
    main()
