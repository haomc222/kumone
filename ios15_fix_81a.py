import pathlib, subprocess

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')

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

BS = chr(92)
SEP_N = '"' + BS + 'n"'
NEWLINE = BS + 'n'

BIL = '''    static func splitBilingual(_ text: String) -> (main: String, translation: String?) {
        let lines = text.components(separatedBy: SEP_N)
        let stamp = try! NSRegularExpression(pattern: "^BSBSs*(BSBS[BSBSd+:BSBSd+(?:[.:]BSBSd+)?BSBS])+")
        var seen: [String: Int] = [:]
        var stamped = 0
        for line in lines {
            let ns = line as NSString
            let full = NSRange(location: 0, length: ns.length)
            guard let match = stamp.firstMatch(in: line, range: full) else { continue }
            let content = ns.substring(from: match.range.location + match.range.length)
                .trimmingCharacters(in: .whitespaces)
            guard !content.isEmpty else { continue }
            stamped += 1
            seen[ns.substring(with: match.range).trimmingCharacters(in: .whitespaces), default: 0] += 1
        }
        let pairs = seen.values.filter { $0 == 2 }.count
        guard stamped > 0, pairs * 2 * 10 >= stamped * 6 else { return (text, nil) }
        var main: [String] = []
        var translation: [String] = []
        var counts: [String: Int] = [:]
        for line in lines {
            let ns = line as NSString
            let full = NSRange(location: 0, length: ns.length)
            guard let match = stamp.firstMatch(in: line, range: full) else {
                main.append(line)
                continue
            }
            let key = ns.substring(with: match.range).trimmingCharacters(in: .whitespaces)
            let content = ns.substring(from: match.range.location + match.range.length)
                .trimmingCharacters(in: .whitespaces)
            counts[key, default: 0] += 1
            if counts[key] == 2, !content.isEmpty, seen[key] == 2 {
                translation.append(line)
            } else {
                main.append(line)
            }
        }
        return (main.joined(separator: SEP_N), translation.joined(separator: SEP_N))
    }'''

BIL = BIL.replace('SEP_N', SEP_N).replace('BS', BS)

p = 'Sources/Kumone/Core/Player/EmbeddedLyrics.swift'
if (B / p).exists():
    try:
        subprocess.run(['git', 'checkout', 'HEAD', '--', p], capture_output=True, text=True)
    except Exception:
        pass
    t = rd(p)
    t, ok = replace_func(t, 'static func splitBilingual(', BIL)
    wr(p, t)
    print('OK embedded lyrics bilingual v2:', ok)
print('done')
