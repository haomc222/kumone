import pathlib

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')

# 1) define KUMONE_IOS15 for the iOS build so iOS16-only subsystems can opt out
p = 'ios/Config/Shared.xcconfig'
if (B / p).exists():
    t = rd(p)
    if 'KUMONE_IOS15' not in t:
        t = t.replace('IPHONEOS_DEPLOYMENT_TARGET = 15.0',
                      'IPHONEOS_DEPLOYMENT_TARGET = 15.0\nOTHER_SWIFT_FLAGS = $(inherited) -DKUMONE_IOS15')
        if 'KUMONE_IOS15' not in t:
            t += '\nOTHER_SWIFT_FLAGS = $(inherited) -DKUMONE_IOS15\n'
        wr(p, t)
        print('OK xcconfig flag')

# 2) App Intents are iOS 16+; compile them out of the iOS 15 build
INTENTS = ['Sources/Kumone/Intents/AppShortcutsRegistration.swift',
           'Sources/Kumone/Intents/IntentMediaMatcher.swift',
           'Sources/Kumone/Intents/IntentPlayback.swift',
           'Sources/Kumone/Intents/KumoneAppIntents.swift',
           'Sources/Kumone/Intents/PlaylistEntity.swift']
for p in INTENTS:
    if not (B / p).exists():
        print('MISSING', p)
        continue
    t = rd(p)
    if 'KUMONE_IOS15' in t:
        print('SKIP wrapped', p)
        continue
    wr(p, '#if !KUMONE_IOS15\n' + t + '\n#endif\n')
    print('OK wrapped', p)

# 3) UISheetPresentationController.Detent.identifier is iOS 16+
p = 'Sources/Kumone/Features/Shared/SongCommentsViewController+iOS.swift'
if (B / p).exists():
    t = rd(p)
    old = '''        let detent = sheetPresentationController?.selectedDetentIdentifier
        toastOverlay.isHidden = detent == .medium
            || (detent == nil && sheetPresentationController?.detents.first?.identifier == .medium
                && traitCollection.horizontalSizeClass == .compact)'''
    new = '''        let stacked = (sheetPresentationController?.detents.count ?? 0) > 1
        toastOverlay.isHidden = stacked && traitCollection.horizontalSizeClass == .compact'''
    if old in t:
        wr(p, t.replace(old, new, 1))
        print('OK sheet detent identifier')
    else:
        print('SKIP detent pattern')
print('done')
