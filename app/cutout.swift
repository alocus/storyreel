// The cut-out helper for the acted-out animation: it lifts the people, animals and things out of a scene's
// picture with the Mac's own subject cut-out (Vision, macOS 14 or newer), so each one can move on its own.
//
//   cutout <picture.png> <out folder>
//
// writes into the out folder:
//   p1.png, p2.png, …  each subject on a clear background, cropped to its own box (at most MAX_PIECES, biggest first)
//   plate.png          the picture with those subjects filled in from the colours around them, so nothing shows
//                      twice when a subject moves
// and prints one line of JSON: {"ok":true,"width":…,"height":…,"pieces":[{"file":"p1.png","box":[x,y,w,h],"share":…}]}
// (box in 0..1 of the picture, from the top left) or {"ok":false,"why":"…"}. app/acting.py compiles and runs it.
import CoreImage
import CoreImage.CIFilterBuiltins
import Foundation
import Vision

let MAX_PIECES = 3
let MIN_SHARE = 0.004     // smaller than this (a leaf, a speck) stays painted on the background
let MAX_TOTAL = 0.55      // subjects that fill most of the picture leave nothing to move them against

func fail(_ why: String) -> Never { print("{\"ok\":false,\"why\":\"\(why)\"}"); exit(0) }

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: cutout <picture> <out folder>"); exit(2) }
let outDir = URL(fileURLWithPath: args[2], isDirectory: true)
guard let picture = CIImage(contentsOf: URL(fileURLWithPath: args[1])) else { fail("unreadable picture") }
let ext = picture.extent
let W = Int(ext.width), H = Int(ext.height)
let ctx = CIContext()
let srgb = CGColorSpace(name: CGColorSpace.sRGB)!

let handler = VNImageRequestHandler(ciImage: picture)
let request = VNGenerateForegroundInstanceMaskRequest()
do { try handler.perform([request]) } catch { fail("vision") }
guard let found = request.results?.first, !found.allInstances.isEmpty else { fail("no subject") }

// Each subject's mask at the picture's size, its box and its share of the picture.
struct Piece { let index: Int; let mask: CIImage; let px: [UInt8]; let mw: Int; let mh: Int; let box: (Int, Int, Int, Int); let share: Double }
var pieces: [Piece] = []
for i in found.allInstances {
    guard let buf = try? found.generateScaledMaskForImage(forInstances: IndexSet(integer: i), from: handler) else { continue }
    let mask = CIImage(cvPixelBuffer: buf)
    let mw = Int(mask.extent.width), mh = Int(mask.extent.height)
    var px = [UInt8](repeating: 0, count: mw * mh)
    ctx.render(mask, toBitmap: &px, rowBytes: mw, bounds: mask.extent, format: .L8, colorSpace: nil)
    var x0 = mw, y0 = mh, x1 = -1, y1 = -1, n = 0
    for y in 0..<mh {
        for x in 0..<mw where px[y * mw + x] > 127 {
            n += 1; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
        }
    }
    let share = Double(n) / Double(mw * mh)
    if n == 0 || share < MIN_SHARE { continue }
    // rendered top row first; scale to the picture in case the mask is a different size
    let sx = Double(W) / Double(mw), sy = Double(H) / Double(mh)
    pieces.append(Piece(index: i, mask: mask.transformed(by: CGAffineTransform(scaleX: sx, y: sy)), px: px, mw: mw, mh: mh,
                        box: (Int(Double(x0) * sx), Int(Double(y0) * sy),
                              Int(Double(x1 - x0 + 1) * sx), Int(Double(y1 - y0 + 1) * sy)), share: share))
}
pieces.sort { $0.share > $1.share }
pieces = Array(pieces.prefix(MAX_PIECES))
if pieces.isEmpty { fail("no subject") }
if pieces.reduce(0, { $0 + $1.share }) > MAX_TOTAL { fail("subject fills the picture") }
pieces.sort { $0.box.0 < $1.box.0 }   // p1 is the leftmost

func write(_ image: CIImage, _ name: String) {
    try! ctx.writePNGRepresentation(of: image, to: outDir.appendingPathComponent(name), format: .RGBA8, colorSpace: srgb)
}

// Each piece: the picture where its mask is, clear elsewhere, cropped to its box with a little room.
var listed: [String] = []
for (k, p) in pieces.enumerated() {
    let (x, y, w, h) = p.box
    let pad = max(8, Int(Double(max(w, h)) * 0.03))
    let cx = max(0, x - pad), cy = max(0, y - pad)
    let cw = min(W, x + w + pad) - cx, ch = min(H, y + h + pad) - cy
    let cut = picture.applyingFilter("CIBlendWithMask", parameters: [
        kCIInputBackgroundImageKey: CIImage(color: .clear).cropped(to: ext), kCIInputMaskImageKey: p.mask])
    // CoreImage counts rows from the bottom
    let rect = CGRect(x: cx, y: H - cy - ch, width: cw, height: ch)
    write(cut.cropped(to: rect).transformed(by: CGAffineTransform(translationX: -rect.minX, y: -rect.minY)), "p\(k + 1).png")
    let f = { (v: Int, d: Int) in String(format: "%.4f", Double(v) / Double(d)) }
    listed.append("{\"file\":\"p\(k + 1).png\",\"box\":[\(f(cx, W)),\(f(cy, H)),\(f(cw, W)),\(f(ch, H))],"
                  + "\"share\":\(String(format: "%.4f", p.share))}")
}

// The plate: where the pieces were (grown a little, so their soft edges and anything the cut-out missed close
// by are covered too) is filled with the colours around it, spreading inwards from the edge of the hole
// ("push-pull": average the known pixels at ever coarser sizes, then fill each hole from the coarser level).
var rgba = [UInt8](repeating: 0, count: W * H * 4)
ctx.render(picture, toBitmap: &rgba, rowBytes: W * 4, bounds: ext, format: .RGBA8, colorSpace: srgb)
var hole = [Bool](repeating: false, count: W * H)
for p in pieces {
    for y in 0..<H {
        let my = min(p.mh - 1, y * p.mh / H)
        for x in 0..<W where p.px[my * p.mw + min(p.mw - 1, x * p.mw / W)] > 40 { hole[y * W + x] = true }
    }
}
let grow = max(4, min(W, H) / 40)
func spread(_ m: [Bool], _ dx: Int, _ dy: Int) -> [Bool] {   // grow the hole along one direction
    var out = m
    for y in 0..<H {
        for x in 0..<W where m[y * W + x] {
            for k in 1...grow {
                let xx = x + dx * k, yy = y + dy * k
                if xx < 0 || yy < 0 || xx >= W || yy >= H { break }
                out[yy * W + xx] = true
            }
        }
    }
    return out
}
hole = spread(spread(spread(spread(hole, 1, 0), -1, 0), 0, 1), 0, -1)

// level 0: known colour (weight 1) outside the hole
var levels: [(w: Int, h: Int, c: [Float], n: [Float])] = []
var c0 = [Float](repeating: 0, count: W * H * 3), n0 = [Float](repeating: 0, count: W * H)
for i in 0..<(W * H) where !hole[i] {
    n0[i] = 1
    for k in 0..<3 { c0[i * 3 + k] = Float(rgba[i * 4 + k]) }
}
levels.append((W, H, c0, n0))
while levels.last!.w > 1 || levels.last!.h > 1 {
    let L = levels.last!, w2 = max(1, (L.w + 1) / 2), h2 = max(1, (L.h + 1) / 2)
    var c = [Float](repeating: 0, count: w2 * h2 * 3), n = [Float](repeating: 0, count: w2 * h2)
    for y in 0..<L.h {
        for x in 0..<L.w {
            let i = y * L.w + x, j = (y / 2) * w2 + x / 2
            n[j] += L.n[i]
            for k in 0..<3 { c[j * 3 + k] += L.c[i * 3 + k] }
        }
    }
    for j in 0..<(w2 * h2) where n[j] > 0 {   // keep colour as an average and weight as "known" (0..1)
        for k in 0..<3 { c[j * 3 + k] /= n[j] }
        n[j] = min(1, n[j])
    }
    levels.append((w2, h2, c, n))
}
// back down: where a level is not fully known, mix in the coarser level's colour (sampled smoothly, so the
// fill has no blocks)
func sample(_ L: (w: Int, h: Int, c: [Float], n: [Float]), _ fx: Float, _ fy: Float, _ k: Int) -> Float {
    let x = max(0, min(Float(L.w - 1), fx)), y = max(0, min(Float(L.h - 1), fy))
    let x0 = Int(x), y0 = Int(y), x1 = min(L.w - 1, x0 + 1), y1 = min(L.h - 1, y0 + 1)
    let ax = x - Float(x0), ay = y - Float(y0)
    let top = L.c[(y0 * L.w + x0) * 3 + k] * (1 - ax) + L.c[(y0 * L.w + x1) * 3 + k] * ax
    let bottom = L.c[(y1 * L.w + x0) * 3 + k] * (1 - ax) + L.c[(y1 * L.w + x1) * 3 + k] * ax
    return top * (1 - ay) + bottom * ay
}
for l in stride(from: levels.count - 2, through: 0, by: -1) {
    let up = levels[l + 1]
    var L = levels[l]
    for y in 0..<L.h {
        for x in 0..<L.w {
            let i = y * L.w + x, a = L.n[i]
            if a >= 1 { continue }
            let fx = (Float(x) + 0.5) / 2 - 0.5, fy = (Float(y) + 0.5) / 2 - 0.5
            for k in 0..<3 { L.c[i * 3 + k] = (a > 0 ? L.c[i * 3 + k] * a : 0) + sample(up, fx, fy, k) * (1 - a) }
            L.n[i] = 1
        }
    }
    levels[l] = L
}
let filled = levels[0].c
var out = rgba
for i in 0..<(W * H) where hole[i] {
    for k in 0..<3 { out[i * 4 + k] = UInt8(max(0, min(255, filled[i * 3 + k].rounded()))) }
    out[i * 4 + 3] = 255
}
let plate = CIImage(bitmapData: Data(out), bytesPerRow: W * 4, size: CGSize(width: W, height: H), format: .RGBA8, colorSpace: srgb)
write(plate, "plate.png")

print("{\"ok\":true,\"width\":\(W),\"height\":\(H),\"pieces\":[\(listed.joined(separator: ","))]}")
