import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from build_patch import read_archive_metadata

def fnv1a64(string):
    hash_val = 0xcbf29ce484222325
    for b in string.lower().encode('utf-8'):
        hash_val ^= b
        hash_val = (hash_val * 0x100000001b3) & 0xffffffffffffffff
    return hash_val

paths = [
    r"base\localization\en-us\voiceovermap\voiceovermap.json",
    r"base\localization\ru-ru\voiceovermap\voiceovermap.json",
    r"ep1\localization\en-us\voiceovermap\voiceovermap.json",
    r"ep1\localization\ru-ru\voiceovermap\voiceovermap.json",
]

hashes = {fnv1a64(p): p for p in paths}
for h, p in hashes.items():
    print(f"{hex(h)} -> {p}")

game_dir = r'E:\game\Cyberpunk.2077.Repack.by.HardwareMining\by Decepticon\Cyberpunk 2077'
archives = [
    os.path.join(game_dir, 'archive', 'pc', 'mod', 'Rus_Dub_by_DreamVoice_v5.3.1.archive'),
    os.path.join(game_dir, 'archive', 'pc', 'content', 'lang_ru_voice.archive'),
    os.path.join(game_dir, 'archive', 'pc', 'content', 'lang_en_voice.archive'),
    os.path.join(game_dir, 'archive', 'pc', 'ep1', 'lang_ru_voice.archive'),
    os.path.join(game_dir, 'archive', 'pc', 'ep1', 'lang_en_voice.archive'),
]

for arc in archives:
    if not os.path.exists(arc):
        print("MISSING:", arc)
        continue
    recs, _ = read_archive_metadata(arc)
    rec_hashes = set(r[0] for r in recs)
    found = [hashes[h] for h in hashes if h in rec_hashes]
    print(f"\n{os.path.basename(arc)} ({len(recs)} files):")
    for f in found:
        print("  FOUND:", f)
