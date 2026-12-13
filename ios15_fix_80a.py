import pathlib, re, subprocess

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')
def restore(p):
    try:
        subprocess.run(['git', 'checkout', 'HEAD', '--', p], capture_output=True, text=True)
    except Exception:
        pass

def replace_func(text, sig, new):
    i = text.find(sig)
    if i < 0:
        return text, False
    j = text.index('{', i)
    depth = 0
    k = j
    while k < len(text):
        if text[k] == '{':
            depth += 1
        elif text[k] == '}':
            depth -= 1
            if depth == 0:
                break
        k += 1
    return text[:i] + new + text[k + 1:], True

# ---------- shim rewrite ----------
SHIM = '''import SwiftUI

struct CompatInstant: Comparable {
    static var now: CompatInstant { CompatInstant(t: ProcessInfo.processInfo.systemUptime) }
    let t: TimeInterval

    func duration(to other: CompatInstant) -> CompatDuration {
        CompatDuration(t: other.t - t)
    }

    static func - (lhs: CompatInstant, rhs: CompatInstant) -> CompatDuration {
        CompatDuration(t: lhs.t - rhs.t)
    }

    static func < (a: CompatInstant, b: CompatInstant) -> Bool { a.t < b.t }
}

struct CompatDuration: Comparable {
    static func seconds(_ value: Double) -> CompatDuration { CompatDuration(t: value) }
    static func milliseconds(_ value: Double) -> CompatDuration { CompatDuration(t: value / 1000) }
    static var zero: CompatDuration { CompatDuration(t: 0) }

    let t: TimeInterval

    var seconds: Double { t }
    var milliseconds: Double { t * 1000 }

    static func < (a: CompatDuration, b: CompatDuration) -> Bool { a.t < b.t }
    static func >= (a: CompatDuration, b: CompatDuration) -> Bool { a.t >= b.t }
    static func > (a: CompatDuration, b: CompatDuration) -> Bool { a.t > b.t }
}

struct CompatClock {
    typealias Instant = CompatInstant

    static var now: CompatInstant { CompatInstant.now }

    func duration(to other: CompatInstant) -> CompatDuration {
        CompatDuration(t: other.t - ProcessInfo.processInfo.systemUptime)
    }
}

struct CompatProposedViewSize {
    var width: CGFloat?
    var height: CGFloat?

    init(width: CGFloat? = nil, height: CGFloat? = nil) {
        self.width = width
        self.height = height
    }

    init(_ size: CGSize) {
        self.width = size.width
        self.height = size.height
    }

    init(replacing proposal: CompatProposedViewSize) {
        self = proposal
    }
}

struct CompatViewThatFits<Content: View>: View {
    let axes: Axis.Set
    let content: Content

    init(in axes: Axis.Set = [.horizontal, .vertical], @ViewBuilder content: () -> Content) {
        self.axes = axes
        self.content = content()
    }

    var body: some View {
        if #available(iOS 16.0, macOS 13.0, *) {
            ViewThatFits(in: axes) { content }
        } else {
            content
        }
    }
}

struct CompatLabeledContent<Label: View, Content: View>: View {
    let label: Label
    let content: Content

    init(@ViewBuilder label: () -> Label, @ViewBuilder content: () -> Content) {
        self.label = label()
        self.content = content()
    }

    init(@ViewBuilder content: () -> Content, @ViewBuilder label: () -> Label) {
        self.label = label()
        self.content = content()
    }

    init(_ title: String, @ViewBuilder content: () -> Content) where Label == Text {
        self.label = Text(title)
        self.content = content()
    }

    init<V>(_ title: String, value: V) where Label == Text, Content == Text {
        self.label = Text(title)
        self.content = Text(String(describing: value))
    }

    var body: some View {
        HStack {
            label
            Spacer()
            content.foregroundStyle(.secondary)
        }
    }
}

extension View {
    func compatOnGeometryChange<T: Equatable>(
        for type: T.Type,
        transform: @escaping (GeometryProxy) -> T,
        action: @escaping (T) -> Void
    ) -> some View {
        background(
            GeometryReader { proxy in
                Color.clear.onAppear { action(transform(proxy)) }
            }
        )
    }

    @ViewBuilder
    func compatNoopToolbarBackground<A, B>(_ background: A, for bars: B) -> some View { self }

    @ViewBuilder
    func compatNoopToolbarBackground<A>(_ background: A) -> some View { self }
}

struct CompatSplitViewVisibility: Equatable {
    var raw: Int = 0
    static let all = CompatSplitViewVisibility(raw: 0)
    static let doubleColumn = CompatSplitViewVisibility(raw: 1)
    static let detailOnly = CompatSplitViewVisibility(raw: 2)
    init(raw: Int = 0) { self.raw = raw }
}

struct CompatNavigationSplitView<Sidebar: View, Detail: View>: View {
    let sidebar: Sidebar
    let detail: Detail

    init(columnVisibility: Binding<CompatSplitViewVisibility>, @ViewBuilder sidebar: () -> Sidebar, @ViewBuilder detail: () -> Detail) {
        self.sidebar = sidebar()
        self.detail = detail()
    }

    init(@ViewBuilder sidebar: () -> Sidebar, @ViewBuilder detail: () -> Detail) {
        self.sidebar = sidebar()
        self.detail = detail()
    }

    var body: some View {
        if #available(iOS 16.0, macOS 13.0, *) {
            NavigationSplitView { sidebar } detail: { detail }
        } else {
            HStack(spacing: 0) {
                sidebar.frame(width: 250)
                Divider()
                detail
            }
        }
    }
}
'''
target = B / 'Sources/Kumone/Features/Shared/iOS15CompatMore.swift'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(SHIM, encoding='utf-8')
print('OK shim rewritten')
