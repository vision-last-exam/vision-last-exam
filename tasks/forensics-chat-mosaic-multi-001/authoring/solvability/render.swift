import AppKit
let out = CommandLine.arguments[1]
let text = CommandLine.arguments[2]
let family = CommandLine.arguments[3]
let size = Double(CommandLine.arguments[4])!
let font = family == "system" ? NSFont.systemFont(ofSize:size) : NSFont(name:family,size:size)!
let rep = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:900,pixelsHigh:100,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep:rep)
NSColor.white.setFill(); NSRect(x:0,y:0,width:900,height:100).fill()
(text as NSString).draw(at:NSPoint(x:20,y:20),withAttributes:[.font:font,.foregroundColor:NSColor.black])
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:out))
