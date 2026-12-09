import os, sys, ctypes, re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from build_patch import read_archive_metadata

def fnv1a64(s):
    h = 0xcbf29ce484222325
    for b in s.lower().encode('utf-8'):
        h = ((h ^ b) * 0x100000001b3) & 0xffffffffffffffff
    return h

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

dv_recs, _ = read_archive_metadata(os.path.join(game_dir, 'archive', 'pc', 'mod', 'Rus_Dub_by_DreamVoice_v5.3.1.archive'))
dv_hashes = set(r[0] for r in dv_recs)

for sub in ['ep1', 'content']:
    en_arc = os.path.join(game_dir, 'archive', 'pc', sub, 'lang_en_voice.archive')
    ru_arc = os.path.join(game_dir, 'archive', 'pc', sub, 'lang_ru_voice.archive')
    
    en_recs, en_segs = read_archive_metadata(en_arc)
    ru_recs, _ = read_archive_metadata(ru_arc)
    
    en_hashes = set(r[0] for r in en_recs)
    ru_all = set(r[0] for r in ru_recs) | dv_hashes
    
    vomaps = []
    missing_wems = []
    
    with open(en_arc, 'rb') as f:
        for rec in en_recs:
            nh, _, _, _, start_idx, end_idx, _, _ = rec
            if start_idx >= len(en_segs):
                continue
            data = unpack_segment(f, en_segs[start_idx])
            if data[:4] == b'CR2W' and (b'VoiceOverMap' in data or b'femaleResPath' in data):
                vomaps.append(nh)
                wems = set(w.decode('ascii', errors='ignore') for w in re.findall(rb'[a-zA-Z0-9_\\/-]+\.wem', data))
                for w in wems:
                    w_ru = w.replace('en-us', 'ru-ru').replace('EN-US', 'ru-ru')
                    h_en = fnv1a64(w)
                    h_ru = fnv1a64(w_ru)
                    if h_en in en_hashes and h_ru not in ru_all:
                        missing_wems.append((w, h_en, h_ru))
                        
    print(f"[{sub}] VoiceOverMaps found: {len(vomaps)}, Missing RU .wem (present in EN): {len(missing_wems)}")
    if missing_wems:
        print("  Samples:")
        for w, _, _ in missing_wems[:5]:
            print("   ", w)
