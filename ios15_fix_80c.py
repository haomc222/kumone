import pathlib, re, subprocess

B = pathlib.Path('.')
def rd(p): return (B / p).read_text(encoding='utf-8')
def wr(p, t): (B / p).write_text(t, encoding='utf-8')
def exists(p): return (B / p).exists()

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

LRC = '''    static func parseLRC(_ lrc: String) -> [(time: TimeInterval, text: String)] {
        var result: [(TimeInterval, String)] = []
        let timeTag = try! NSRegularExpression(pattern: "\\\\[(\\\\d+):(\\\\d+)(?:[.:](\\\\d+))?\\\\]")
        for rawLine in lrc.components(separatedBy: .newlines) {
            let line = rawLine.trimmingCharacters(in: .whitespaces)
            guard !line.isEmpty else { continue }
            let ns = line as NSString
            let full = NSRange(location: 0, length: ns.length)
            let matches = timeTag.matches(in: line, range: full)
            guard let last = matches.last else { continue }
            let content = ns.substring(from: last.range.location + last.range.length)
                .trimmingCharacters(in: .whitespaces)
            for m in matches {
                let min = Double(ns.substring(with: m.range(at: 1))) ?? 0
                let sec = Double(ns.substring(with: m.range(at: 2))) ?? 0
                var frac = 0.0
                if m.range(at: 3).location != NSNotFound {
                    let msStr = ns.substring(with: m.range(at: 3))
                    if let ms = Double(msStr) { frac = ms / pow(10, Double(msStr.count)) }
                }
                result.append((min * 60 + sec + frac, content))
            }
        }
        return result.sorted { $0.0 < $1.0 }
    }'''

YRC = '''    static func parseYRC(_ yrc: String) -> [LyricLine] {
        let lineTag = try! NSRegularExpression(pattern: "^\\\\[(\\\\d+),(\\\\d+)\\\\]")
        let wordTag = try! NSRegularExpression(pattern: "\\\\((\\\\d+),(\\\\d+),\\\\d+\\\\)([^(]*)")
        var lines: [LyricLine] = []
        for raw in yrc.components(separatedBy: .newlines) {
            let line = raw.trimmingCharacters(in: .whitespaces)
            let ns = line as NSString
            let full = NSRange(location: 0, length: ns.length)
            guard let head = lineTag.firstMatch(in: line, range: full) else { continue }
            let lineStart = (Double(ns.substring(with: head.range(at: 1))) ?? 0) / 1000
            let lineDuration = (Double(ns.substring(with: head.range(at: 2))) ?? 0) / 1000
            var words: [LyricWord] = []
            for w in wordTag.matches(in: line, range: full) {
                let piece = ns.substring(with: w.range(at: 3))
                if piece.allSatisfy(\\.isWhitespace) {
                    if let last = words.indices.last {
                        words[last] = words[last].replacingText(words[last].text + piece)
                    }
                    continue
                }
                let start = (Double(ns.substring(with: w.range(at: 1))) ?? 0) / 1000
                let duration = (Double(ns.substring(with: w.range(at: 2))) ?? 0) / 1000
                words.append(LyricWord(text: piece, start: start, duration: duration))
            }
            if let first = words.indices.first {
                words[first] = words[first].replacingText(String(words[first].text.drop(while: \\.isWhitespace)))
            }
            if let last = words.indices.last {
                words[last] = words[last].replacingText(trimmingTrailingWhitespace(words[last].text))
            }
            words.removeAll { $0.text.isEmpty }
            let text = words.map(\\.text).joined()
            guard !text.isEmpty else { continue }
            let end = lineDuration > 0 ? lineStart + lineDuration : (words.last?.end ?? lineStart)
            lines.append(LyricLine(id: lines.count, time: lineStart, end: end, text: text, words: words))
        }
        return lines
    }'''

p = 'Sources/Kumone/Core/Models/LyricsParser.swift'
if exists(p):
    try:
        subprocess.run(['git', 'checkout', 'HEAD', '--', p], capture_output=True, text=True)
    except Exception:
        pass
    t = rd(p)
    t, ok1 = replace_func(t, 'static func parseLRC(', LRC)
    t, ok2 = replace_func(t, 'static func parseYRC(', YRC)
    wr(p, t)
    print('OK lyrics parser surgical:', ok1, ok2, '| parseUnsynced kept:', 'parseUnsynced' in t)

BILINGUAL = '''    static func splitBilingual(_ text: String) -> (main: String, translation: String?) {
        let lines = text.components(separatedBy: "\n")
        let stamp = try! NSRegularExpression(pattern: "^\\\\s*(\\\\[\\\\d+:\\\\d+(?:[.:]\\\\d+)?\\\\])+")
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
        return (main.joined(separator: "\\n"), translation.joined(separator: "\\n"))
    }'''

p = 'Sources/Kumone/Core/Player/EmbeddedLyrics.swift'
if exists(p):
    t = rd(p)
    t, ok = replace_func(t, 'static func splitBilingual(', BILINGUAL)
    wr(p, t)
    print('OK embedded lyrics bilingual:', ok)

print('done part c')
