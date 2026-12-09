import os, sys, ctypes, re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from build_patch import read_archive_metadata

game_dir = r'E:\game\Cyberpunk.2077.Repack.by.HardwareMining\by Decepticon\Cyberpunk 2077'
dll = ctypes.cdll.LoadLibrary(os.path.join(game_dir, 'bin', 'x64', 'oo2ext_7_win64.dll'))
decompress = dll.OodleLZ_Decompress
decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
decompress.restype = ctypes.c_int

def unpack_segment(f, seg):
    off, zsz, sz = seg
    f.seek(off)
    raw = f.read(zsz)
    if zsz == sz:
        return raw
    if raw[:4] == b'KARK':
        raw = raw[8:]
        zsz -= 8
    buf = ctypes.create_string_buffer(sz)
    ret = decompress(raw, zsz, buf, sz, 0, 0, 0, None, 0, None, None, None, 0, 0)
    return buf.raw[:ret] if ret > 0 else b''

arc = os.path.join(game_dir, 'archive', 'pc', 'ep1', 'lang_ru_voice.archive')
recs, segs = read_archive_metadata(arc)
target = 0x25447cef4f24acc3

with open(arc, 'rb') as f:
    for rec in recs:
        if rec[0] == target:
            # rec[1] is start_seg, rec[2] is end_seg? Let's check build_patch.py format
            # Actually in find_vomap.py rec[4] was start_idx
            data = unpack_segment(f, segs[rec[4]])
            wems = re.findall(rb'[a-zA-Z0-9_\\/-]+\.wem', data)
            print(f"Found {len(wems)} .wem paths. First 10:")
            for w in wems[:10]:
                print(" ", w.decode('ascii', errors='ignore'))
            break
