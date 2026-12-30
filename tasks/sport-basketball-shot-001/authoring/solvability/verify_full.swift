import Foundation
import AVFoundation
import AppKit
let base=CommandLine.arguments[1],out=CommandLine.arguments[2]
try FileManager.default.createDirectory(atPath:out,withIntermediateDirectories:true)
for file in try FileManager.default.contentsOfDirectory(atPath:base).filter({$0.hasSuffix(".mp4")}).sorted(){
 let a=AVURLAsset(url:URL(fileURLWithPath:base+"/"+file));let gen=AVAssetImageGenerator(asset:a)
 gen.requestedTimeToleranceBefore = .zero;gen.requestedTimeToleranceAfter = .zero
 for j in 0...44 {let t=Double(j)/20; var actual=CMTime.zero
 do{let cg=try gen.copyCGImage(at:CMTime(seconds:t,preferredTimescale:60000),actualTime:&actual);let rep=NSBitmapImageRep(cgImage:cg)
 let name=file.prefix(7)+String(format:"_%03d.png",j)
 try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:out+"/"+name));print("\(name),\(t),\(CMTimeGetSeconds(actual))")
 }catch{print("error",file,t)} }
}
