import Foundation
import AVFoundation
import AppKit
let root = CommandLine.arguments[1]
let asset = AVURLAsset(url: URL(fileURLWithPath: root + "/workspace/input.mp4"))
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero
gen.requestedTimeToleranceAfter = .zero
for i in 0..<112 {
 let t = Double(i)/10.0
 do {
 let cg = try gen.copyCGImage(at: CMTime(seconds:t,preferredTimescale:600), actualTime:nil)
 let rep = NSBitmapImageRep(cgImage:cg)
 let data = rep.representation(using:.jpeg,properties:[:])!
 try data.write(to:URL(fileURLWithPath:root + String(format:"/scratch/frame_%03d.jpg",i)))
 } catch { print("error",t,error) }
}
