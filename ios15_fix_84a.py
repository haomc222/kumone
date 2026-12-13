import pathlib

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')

p = 'Sources/Kumone/NativeUI/iOS/SettingsList+iOS.swift'
if (B / p).exists():
    t = rd(p)
    old = '''        if let tap = row.tapAction {
            accessories.insert(.detail(displayed: .always, actionHandler: tap), at: 0)
        }'''
    new = '''        if let tap = row.tapAction {
            if #available(iOS 15.4, *) {
                accessories.insert(.detail(displayed: .always, actionHandler: tap), at: 0)
            }
        }'''
    if '#available(iOS 15.4, *)' in t:
        print('SKIP already guarded')
    elif old in t:
        wr(p, t.replace(old, new, 1))
        print('OK accessory detail guarded')
    else:
        print('MISSING pattern')
else:
    print('MISSING file')
print('done')
