import Foundation
import AVFoundation
import AppKit
let src=CommandLine.arguments[1],out=CommandLine.arguments[2],start=Double(CommandLine.arguments[3])!,end=Double(CommandLine.arguments[4])!
try FileManager.default.createDirectory(atPath:out,withIntermediateDirectories:true)
let a=AVURLAsset(url:URL(fileURLWithPath:src));let gen=AVAssetImageGenerator(asset:a)
gen.requestedTimeToleranceBefore = .zero;gen.requestedTimeToleranceAfter = .zero
// Exact seeks, full source resolution, and returned presentation timestamps.
print("index,requested,actual")
for i in 0...Int((end-start)*60) {let t=start+Double(i)/60; var actual=CMTime.zero
 do{let cg=try gen.copyCGImage(at:CMTime(seconds:t,preferredTimescale:60000),actualTime:&actual)
 let rep=NSBitmapImageRep(cgImage:cg);try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:out+String(format:"/%04d.png",i)));print("\(i),\(t),\(CMTimeGetSeconds(actual))")
 }catch{print("error",i,error)} }
