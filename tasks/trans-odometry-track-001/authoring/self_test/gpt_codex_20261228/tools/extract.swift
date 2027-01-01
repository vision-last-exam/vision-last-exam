import Foundation
import AVFoundation
import AppKit
let root = CommandLine.arguments[1]
let asset = AVURLAsset(url: URL(fileURLWithPath: root+"/workspace/input.mp4"))
let duration = CMTimeGetSeconds(asset.duration)
print("duration",duration)
let gen = AVAssetImageGenerator(asset:asset)
gen.appliesPreferredTrackTransform=true
gen.requestedTimeToleranceBefore = .zero
gen.requestedTimeToleranceAfter = .zero
gen.maximumSize=NSSize(width:480,height:300)
for t in stride(from:0.0,to:duration,by:1.0) {
 do { let cg=try gen.copyCGImage(at:CMTime(seconds:t,preferredTimescale:600),actualTime:nil); let rep=NSBitmapImageRep(cgImage:cg); try rep.representation(using:.jpeg,properties:[:])!.write(to:URL(fileURLWithPath:root+"/scratch/f_\(Int(t)).jpg")) } catch { print(error) }
}
