with open('README.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

idx = 0
for i, l in enumerate(lines):
    if l.startswith('# Cyberpunk 2077'):
        idx = i
        break

header = """<p align="center">
  <img src="assets/banner.jpg" alt="Cyberpunk 2077 DreamVoice Text Fix and Dogtown Sync" width="100%">
</p>

"""
new_content = header + ''.join(lines[idx:])

with open('README.md', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Successfully resolved README.md")

