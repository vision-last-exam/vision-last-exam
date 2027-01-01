import Foundation
import Vision
import AppKit
let url=URL(fileURLWithPath:CommandLine.arguments[1]); let img=NSImage(contentsOf:url)!; var r=NSRect(origin:.zero,size:img.size);let cg=img.cgImage(forProposedRect:&r,context:nil,hints:nil)!
let req=VNRecognizeTextRequest();req.recognitionLevel = .accurate; req.recognitionLanguages=["zh-Hans","zh-Hant","en-US"]; req.usesLanguageCorrection=false
try VNImageRequestHandler(cgImage:cg).perform([req])
let rows=(req.results ?? []).map { o -> [String:Any] in
 let t=o.topCandidates(1)[0]; return ["text":t.string,"confidence":t.confidence,"bbox":[o.boundingBox.minX,o.boundingBox.minY,o.boundingBox.width,o.boundingBox.height]]
}
let d=try JSONSerialization.data(withJSONObject:rows,options:[.prettyPrinted,.sortedKeys]);print(String(data:d,encoding:.utf8)!)
