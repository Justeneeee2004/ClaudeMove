import Foundation
import Vision
import ImageIO
for p in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: p) as CFURL
    guard let src = CGImageSourceCreateWithURL(url, nil), let im = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("\(p)\t?"); continue }
    let r = VNRecognizeTextRequest()
    r.recognitionLevel = .accurate
    r.usesLanguageCorrection = false
    r.recognitionLanguages = ["en-US"]
    try? VNImageRequestHandler(cgImage: im, options: [:]).perform([r])
    var rows: [(CGFloat, CGFloat, String)] = []
    for o in (r.results ?? []) { if let t = o.topCandidates(1).first { rows.append((o.boundingBox.midY, o.boundingBox.minX, t.string)) } }
    rows.sort { abs($0.0 - $1.0) > 0.12 ? $0.0 > $1.0 : $0.1 < $1.1 }
    print("\((p as NSString).lastPathComponent)\t\(rows.map { $0.2 }.joined(separator: " "))")
}
