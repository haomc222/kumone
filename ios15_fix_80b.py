import pathlib, re, subprocess

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')
def exists(p): return (B / p).exists()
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
    return text[:i] + new + text[k + 1:]

def drop_block(text, sig):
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
    return text[:i] + text[k + 1:], True

# 1) global renames
shim_files = {'iOS15Shims.swift', 'iOS15NavCompat.swift', 'iOS15CompatMore.swift', 'iOS15NavLinkCompat.swift'}
sleep_any = re.compile(r'Task\.sleep\(for: \.seconds\((.+?)\)\)\s*$')
for f in B.rglob('*.swift'):
    if '.build' in str(f) or f.name in shim_files:
        continue
    t = rd(f)
    o = t
    t = t.replace('CompatClock.Instant', 'CompatInstant')
    t = t.replace('CompatClock.now', 'CompatInstant.now')
    t = t.replace('ContinuousClock.now', 'CompatInstant.now')
    t = t.replace('ContinuousClock', 'CompatClock')
    if t != o:
        wr(f, t)
print('global renames done')

# 2) PlayerServiceIOS checkpoint type
p = 'Sources/Kumone/Core/Player/PlayerServiceIOS.swift'
if exists(p):
    t = rd(p)
    t = t.replace('private var lastPlaybackCheckpoint = ProcessInfo.processInfo.systemUptime',
                  'private var lastPlaybackCheckpoint = CompatInstant.now')
    t = t.replace('ProcessInfo.processInfo.systemUptime - self.lastPlaybackCheckpoint >= 20',
                  'self.lastPlaybackCheckpoint.duration(to: .now) >= CompatDuration.seconds(20)')
    wr(p, t)
    print('OK playerservice checkpoint')

# 3) QueueOrderSelector: drop the Duration extension (shim provides milliseconds)
p = 'Sources/Kumone/Core/Player/QueueOrderSelector.swift'
if exists(p):
    t = rd(p)
    t, ok = drop_block(t, 'extension Duration {')
    wr(p, t)
    print('OK queueordersel duration ext dropped:', ok)

# 4) SearchSuggestionsModel durations
p = 'Sources/Kumone/Core/Storage/SearchSuggestionsModel.swift'
if exists(p):
    t = rd(p)
    t = t.replace('private let debounce: Duration', 'private let debounce: TimeInterval')
    t = t.replace('init(debounce: Duration = .milliseconds(250)', 'init(debounce: TimeInterval = 0.25')
    t = t.replace('debounce > .zero', 'debounce > 0')
    t = t.replace('Task.sleep(for: debounce)', 'Task.sleep(nanoseconds: UInt64(max(0, debounce) * 1_000_000_000))')
    wr(p, t)
    print('OK searchsuggestions durations')

# 5) remaining sleep(for: .seconds(<expr>))
for f in B.rglob('*.swift'):
    if '.build' in str(f):
        continue
    t = rd(f)
    o = t
    t = re.sub(r'Task\.sleep\(for: \.seconds\((.+)\)\)', r'Task.sleep(nanoseconds: UInt64(max(0, \1) * 1_000_000_000))', t)
    t = re.sub(r'Task\.sleep\(for: \.milliseconds\((.+)\)\)', r'Task.sleep(nanoseconds: UInt64(max(0, \1) * 1_000_000))', t)
    if t != o:
        wr(f, t)
        print('OK sleep', f.name)
print('done part b')
