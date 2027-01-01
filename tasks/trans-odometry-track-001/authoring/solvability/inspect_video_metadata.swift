import Foundation
import AVFoundation
let paths=Array(CommandLine.arguments.dropFirst())
var results:[[String:Any]]=[]
for path in paths {
 let asset=AVURLAsset(url:URL(fileURLWithPath:path))
 var item:[String:Any]=["filename":URL(fileURLWithPath:path).lastPathComponent,"duration_sec":CMTimeGetSeconds(asset.duration),"audio_track_count":asset.tracks(withMediaType:.audio).count]
 if let v=asset.tracks(withMediaType:.video).first {
  item["width"]=v.naturalSize.width;item["height"]=v.naturalSize.height;item["nominal_fps"]=v.nominalFrameRate
 }
 results.append(item)
}
let data=try JSONSerialization.data(withJSONObject:results,options:[.prettyPrinted,.sortedKeys]);FileHandle.standardOutput.write(data)
