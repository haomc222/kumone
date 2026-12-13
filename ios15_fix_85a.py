import pathlib

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')

# 1) shortcuts provider: AppIntents is iOS 16+
p = 'Sources/KumoneLauncher/KumoneAppShortcuts.swift'
if (B / p).exists():
    t = rd(p)
    if 'KUMONE_IOS15' in t:
        print('SKIP shortcuts already wrapped')
    else:
        wr(p, '#if !KUMONE_IOS15\n' + t + '\n#endif\n')
        print('OK shortcuts wrapped')

# 2) its registration call at launch
p = 'ios/KumoneIOS/KumoneIOSApp.swift'
if (B / p).exists():
    t = rd(p)
    old = '        AppShortcutsRegistration.install(KumoneAppShortcuts.self)'
    new = '''        #if !KUMONE_IOS15
        AppShortcutsRegistration.install(KumoneAppShortcuts.self)
        #endif'''
    if 'KUMONE_IOS15' in t:
        print('SKIP app entry already guarded')
    elif old in t:
        wr(p, t.replace(old, new, 1))
        print('OK app entry guarded')
    else:
        print('MISSING app entry pattern')
print('done')
