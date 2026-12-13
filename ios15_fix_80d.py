import pathlib

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')
def exists(p): return (B / p).exists()

# 1) our glass tab bar referenced Theme.accent (upstream moved/renamed it)
p = 'Sources/Kumone/Features/GlassTabBar.swift'
if exists(p):
    t = rd(p)
    t = t.replace('Theme.accent', 'Color.accentColor')
    wr(p, t)
    print('OK glassbar accent')

# 2) our tab page wrapper used IOSMiniPlayerBar, removed upstream
PAGE = '''import SwiftUI

struct IOSLegacyTabPage<Content: View>: View {
    private let content: Content

    init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }

    var body: some View {
        content
    }
}
'''
p = 'Sources/Kumone/Features/Shared/IOSLegacyTabPage.swift'
if exists(p):
    wr(p, PAGE)
    print('OK tab page simplified')

# 3) sheet detents .custom is iOS 16+
p = 'Sources/Kumone/Features/Pages/IOSUpdaterViewController+iOS.swift'
if exists(p):
    t = rd(p)
    t = t.replace('''        if let sheet = sheetPresentationController {
            sheet.detents = [.custom { _ in 360 }]
        }''', '''        if let sheet = sheetPresentationController {
            if #available(iOS 16.0, *) {
                sheet.detents = [.custom { _ in 360 }]
            }
        }''')
    wr(p, t)
    print('OK updater detents')

# 4) UIPasteControl is iOS 16+ -> plain UIButton
p = 'Sources/Kumone/Features/Pages/SearchViewController+iOS.swift'
if exists(p):
    t = rd(p)
    t = t.replace('    private var pasteControl: UIPasteControl!',
                  '    private var pasteControl: UIButton!')
    t = t.replace('''        let configuration = UIPasteControl.Configuration()
        configuration.displayMode = .iconAndLabel
        configuration.cornerStyle = .capsule
        configuration.baseBackgroundColor = NativeTheme.accent
        configuration.baseForegroundColor = .white
        pasteControl = UIPasteControl(configuration: configuration)
        pasteControl.target = self''', '''        let pasteButton = UIButton(type: .system)
        pasteButton.setImage(UIImage(systemName: "doc.on.clipboard"), for: .normal)
        pasteButton.tintColor = .white
        pasteButton.backgroundColor = NativeTheme.accent
        pasteButton.layer.cornerRadius = 17
        pasteButton.layer.cornerCurve = .continuous
        pasteButton.addTarget(self, action: #selector(pasteFromClipboard), for: .touchUpInside)
        pasteControl = pasteButton''')
    t = t.replace('''    override func canPaste(_ itemProviders: [NSItemProvider]) -> Bool { true }''',
                  '''    @objc private func pasteFromClipboard() {
        if let url = UIPasteboard.general.url {
            onPaste?(url.absoluteString)
        } else if let text = UIPasteboard.general.string, !text.isEmpty {
            onPaste?(text)
        }
    }

    override func canPaste(_ itemProviders: [NSItemProvider]) -> Bool { true }''')
    wr(p, t)
    print('OK search paste control -> button')

print('done part d')
