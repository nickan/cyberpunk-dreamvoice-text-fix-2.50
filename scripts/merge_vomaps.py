import os, sys, ctypes, json, subprocess, glob

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from build_patch import read_archive_metadata

game_dir = r'E:\game\Cyberpunk.2077.Repack.by.HardwareMining\by Decepticon\Cyberpunk 2077'
proj_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
wk_cli = r'C:\Users\jekak\.gemini\antigravity\scratch\wolvenkit-cli\WolvenKit.CLI.exe'

dll = ctypes.cdll.LoadLibrary(os.path.join(game_dir, 'bin', 'x64', 'oo2ext_7_win64.dll'))
decompress = dll.OodleLZ_Decompress
decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
decompress.restype = ctypes.c_int

def unpack_segment(f, seg):
    off, zsz, sz = seg
    f.seek(off)
    raw = f.read(zsz)
    if zsz == sz: return raw
    if raw[:4] == b'KARK': raw = raw[8:]; zsz -= 8
    buf = ctypes.create_string_buffer(sz)
    ret = decompress(raw, zsz, buf, sz, 0, 0, 0, None, 0, None, None, None, 0, 0)
    return buf.raw[:ret] if ret > 0 else b''

def read_full_file(f, rec, segs):
    start_idx, end_idx = rec[4], rec[5]
    if end_idx <= start_idx or end_idx > len(segs):
        return unpack_segment(f, segs[start_idx])
    out = bytearray()
    for i in range(start_idx, end_idx):
        out.extend(unpack_segment(f, segs[i]))
    return bytes(out)

raw_dir = os.path.join(proj_dir, 'work', 'vomaps_raw')
os.makedirs(raw_dir, exist_ok=True)
for old in glob.glob(os.path.join(raw_dir, '*')):
    os.remove(old)

# 1. Extract all VoiceOverMaps from content and ep1 (both EN and RU)
for sub in ['ep1', 'content']:
    for lang in ['en', 'ru']:
        arc = os.path.join(game_dir, 'archive', 'pc', sub, f'lang_{lang}_voice.archive')
        recs, segs = read_archive_metadata(arc)
        cnt = 0
        with open(arc, 'rb') as f:
            for rec in recs:
                if rec[4] >= len(segs): continue
                seg0 = unpack_segment(f, segs[rec[4]])
                if seg0[:4] == b'CR2W' and (b'VoiceOverMap' in seg0 or b'femaleResPath' in seg0):
                    data = read_full_file(f, rec, segs)
                    out_p = os.path.join(raw_dir, f'{sub}_{lang}_{hex(rec[0])}.json')
                    with open(out_p, 'wb') as out_f:
                        out_f.write(data)
                    cnt += 1
        print(f"[*] Extracted {cnt} VoiceOverMaps from {sub}/{lang}")

# 2. Serialize all CR2W -> JSON
print("[*] Serializing CR2W to JSON via WolvenKit.CLI...")
subprocess.run([wk_cli, 'convert', 's', raw_dir], check=True)

# 3. Merge EN entries missing in RU for each sub (ep1, content)
for sub in ['ep1', 'content']:
    ru_jsons = sorted(glob.glob(os.path.join(raw_dir, f'{sub}_ru_*.json.json')))
    en_jsons = sorted(glob.glob(os.path.join(raw_dir, f'{sub}_en_*.json.json')))
    
    ru_ids = set()
    for rj in ru_jsons:
        with open(rj, 'r', encoding='utf-8') as f:
            d = json.load(f)
        entries = d['Data']['RootChunk']['root']['Data']['entries']
        for e in entries:
            sid = e.get('stringId')
            if sid:
                ru_ids.add(sid)
                
    missing_entries = []
    for ej in en_jsons:
        with open(ej, 'r', encoding='utf-8') as f:
            d = json.load(f)
        entries = d['Data']['RootChunk']['root']['Data']['entries']
        for e in entries:
            sid = e.get('stringId')
            if sid and sid not in ru_ids:
                ru_ids.add(sid)
                # Replace en-us -> ru-ru in paths
                for k in ('femaleResPath', 'maleResPath'):
                    if k in e and isinstance(e[k], dict) and 'DepotPath' in e[k]:
                        dp = e[k]['DepotPath']
                        if isinstance(dp, dict) and '$value' in dp:
                            dp['$value'] = dp['$value'].replace('en-us', 'ru-ru').replace('EN-US', 'ru-ru')
                        elif isinstance(dp, str):
                            e[k]['DepotPath'] = dp.replace('en-us', 'ru-ru').replace('EN-US', 'ru-ru')
                missing_entries.append(e)
                
    print(f"[*] [{sub}] Found {len(missing_entries)} missing stringId entries in RU VoiceOverMaps!")
    if missing_entries and ru_jsons:
        # Append all missing entries to the largest RU VoiceOverMap (main vo map)
        target_rj = max(ru_jsons, key=lambda p: os.path.getsize(p))
        with open(target_rj, 'r', encoding='utf-8') as f:
            d = json.load(f)
        d['Data']['RootChunk']['root']['Data']['entries'].extend(missing_entries)
        d['Data']['RootChunk']['root']['Data']['entries'].sort(key=lambda e: int(e.get('stringId', 0)))
        with open(target_rj, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        print(f"[+] Appended {len(missing_entries)} entries to {os.path.basename(target_rj)}")
        
        # Deserialize back to CR2W
        subprocess.run([wk_cli, 'convert', 'd', target_rj], check=True)
        print(f"[+] Deserialized {os.path.basename(target_rj)} back to CR2W!")
