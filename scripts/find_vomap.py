import os, sys, ctypes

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
    if ret <= 0:
        return b''
    return buf.raw[:ret]

arc = os.path.join(game_dir, 'archive', 'pc', 'mod', 'Rus_Dub_by_DreamVoice_v5.3.1.archive')
recs, segs = read_archive_metadata(arc)
print(f"Scanning {len(recs)} records in DreamVoice...")

found = 0
with open(arc, 'rb') as f:
    for rec in recs:
        nh, _, _, _, start_idx, end_idx, _, _ = rec
        seg0 = segs[start_idx]
        data = unpack_segment(f, seg0)
        if data[:4] == b'CR2W':
            if b'VoiceOverMap' in data or b'femaleResPath' in data:
                print(f"FOUND VoiceOverMap! hash={hex(nh)}, segs={end_idx-start_idx}, size0={len(data)}")
                found += 1
print(f"Total found: {found}")
