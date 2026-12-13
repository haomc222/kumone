import pathlib

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')

p = 'Package.swift'
if (B / p).exists():
    t = rd(p)
    old = '''            path: "Sources/Kumone",
            exclude: ["Resources"],'''
    new = '''            path: "Sources/Kumone",
            exclude: ["Resources", "Intents"],'''
    if 'exclude: ["Resources", "Intents"]' in t:
        print('SKIP already excluded')
    elif old in t:
        t = t.replace(old, new, 1)
        wr(p, t)
        print('OK intents excluded from KumoneCore')
    else:
        print('MISSING exclude pattern')
else:
    print('MISSING Package.swift')
print('done')
