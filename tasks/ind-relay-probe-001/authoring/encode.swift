import Foundation
import AVFoundation
let W=1600,H=900
let url=URL(fileURLWithPath:CommandLine.arguments[1])
try? FileManager.default.removeItem(at:url)
let writer=try AVAssetWriter(outputURL:url,fileType:.mp4)
let settings:[String:Any]=[AVVideoCodecKey:AVVideoCodecType.h264, AVVideoWidthKey:W,AVVideoHeightKey:H,AVVideoCompressionPropertiesKey:[AVVideoAverageBitRateKey:1120000,AVVideoMaxKeyFrameIntervalKey:48,AVVideoAllowFrameReorderingKey:false] as [String:Any]]
let input=AVAssetWriterInput(mediaType:.video, outputSettings:settings)
let attrs:[String:Any]=[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA,kCVPixelBufferWidthKey as String:W,kCVPixelBufferHeightKey as String:H]
let adapter=AVAssetWriterInputPixelBufferAdaptor(assetWriterInput:input,sourcePixelBufferAttributes:attrs)
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime:.zero)
let stream=FileHandle.standardInput
var frame:Int64=0
func emit(_ n:Int) {
 let data=stream.readData(ofLength:W*H*4)
 precondition(data.count==W*H*4)
 var buf:CVPixelBuffer?
 CVPixelBufferPoolCreatePixelBuffer(nil,adapter.pixelBufferPool!,&buf)
 let b=buf!
 CVPixelBufferLockBaseAddress(b,[])
 precondition(CVPixelBufferGetBytesPerRow(b)==W*4)
 data.copyBytes(to:CVPixelBufferGetBaseAddress(b)!.assumingMemoryBound(to:UInt8.self),count:data.count)
 CVPixelBufferUnlockBaseAddress(b,[])
 for _ in 0..<n {
  while !input.isReadyForMoreMediaData {usleep(1000)}
  precondition(adapter.append(b,withPresentationTime:CMTime(value:frame,timescale:8)))
  frame+=1
 }
}
while true{
 let num=stream.readData(ofLength:1)
 if num.count==0 {break}
 autoreleasepool {emit(Int(num[0]))}
}
input.markAsFinished()
writer.endSession(atSourceTime:CMTime(value:frame,timescale:8))
let sem=DispatchSemaphore(value:0)
writer.finishWriting {sem.signal()}
sem.wait()
precondition(writer.status == .completed)
print(frame)
