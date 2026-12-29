// macOS. Only the order editor's dedicated Paste button receives an AXPress.
// No simulated global keystrokes, mouse coordinates, or activation of other apps.
import AppKit
import ApplicationServices

func finish(_ status:String) -> Never {
    print("{\"status\":\"\(status)\"}")
    exit(0)
}
func attr(_ e:AXUIElement, _ key:String)->CFTypeRef? {
    var v:CFTypeRef?
    guard AXUIElementCopyAttributeValue(e,key as CFString,&v) == .success else { return nil }
    return v
}
func children(_ e:AXUIElement,_ key:String="AXChildren")->[AXUIElement] {
    attr(e,key) as? [AXUIElement] ?? []
}
func text(_ e:AXUIElement,_ k:String)->String { attr(e,k) as? String ?? "" }
func named(_ e:AXUIElement,_ names:[String])->Bool {
    names.contains(text(e,"AXDescription")) || names.contains(text(e,"AXTitle"))
}
func role(_ e:AXUIElement,_ r:String)->Bool {text(e,"AXRole")==r}
func find(_ e:AXUIElement,_ r:String,depth:Int)->[AXUIElement] {
    if role(e,r){return [e]}
    if depth==0{return []}
    return children(e).flatMap{find($0,r,depth:depth-1)}
}
let input=FileHandle.standardInput.readDataToEndOfFile()
guard let ticket=String(data:input,encoding:.utf8),
      ticket.range(of:#"\ABUY \+[1-9][0-9]* (?:VERTICAL )?[A-Z]{1,6}(?: 100 (?:\(Weeklys\) )?\d{1,2} [A-Z]{3} \d\d \d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)? (?:CALL|PUT))? @\d+\.\d\d LMT\z"#,options:.regularExpression) != nil
else {finish("invalid_ticket")}
if CommandLine.arguments.contains("--check"){finish("valid_text")}
guard AXIsProcessTrusted() else {finish("accessibility_required")}
let apps=NSWorkspace.shared.runningApplications.filter{$0.bundleURL?.lastPathComponent=="thinkorswim.app"}
guard apps.count==1 else{finish("open_one_thinkorswim")}
let app=AXUIElementCreateApplication(apps[0].processIdentifier)
AXUIElementSetMessagingTimeout(app,1)
let windows=children(app,"AXWindows")
let targets=windows.filter { w in
    let name=text(w,"AXTitle")
    return name.contains("thinkorswim") && (name.hasPrefix("所有金融产品") || name.hasPrefix("All Products"))
}
guard targets.count==1,let win=targets.first,attr(win,"AXMinimized") as? Bool == false else {finish("detach_all_products")}
let editors=children(win).filter{role($0,"AXTabGroup") && named($0,["订单输入","Order Entry"])}
guard editors.count==1,let editor=editors.first else{finish("editor_not_found")}
let pastes=children(editor).filter{role($0,"AXButton") && ["从剪贴板粘贴订单","Paste order from clipboard","Paste Order from Clipboard"].contains(text($0,"AXHelp"))}
guard pastes.count==1,let paste=pastes.first else{finish("paste_button_missing")}
func ready()->Bool {
    let tables=find(editor,"AXTable",depth:3)
    guard tables.count==1,let table=tables.first,
          let rows=attr(table,"AXChildren") as? [AXUIElement],rows.isEmpty,
          let review=children(editor).first(where:{role($0,"AXButton") && named($0,["确认并发送","Confirm and Send"])}),
          attr(review,"AXEnabled") as? Bool==false,attr(paste,"AXEnabled") as? Bool==true else{return false}
    return true
}
guard ready() else {finish("check_existing_draft_or_layout")}
let board=NSPasteboard.general
let revision=board.changeCount
var old=[NSPasteboardItem]()
for item in board.pasteboardItems ?? [] {
    let saved=NSPasteboardItem()
    for type in item.types {
        guard !type.rawValue.lowercased().contains("concealed"),let data=item.data(forType:type),
              saved.setData(data,forType:type) else {finish("clipboard_busy")}
    }
    old.append(saved)
}
func pasteOnce()->String {
    guard ready(),board.changeCount==revision else{return "editor_changed"}
    board.clearContents()
    let tmp=NSPasteboardItem()
    tmp.setString(ticket,forType:.string)
    tmp.setString("1",forType:NSPasteboard.PasteboardType("org.nspasteboard.TransientType"))
    let written=board.writeObjects([tmp])
    let current=board.changeCount
    defer {
        if board.changeCount==current {
            board.clearContents()
            if !old.isEmpty {board.writeObjects(old)}
        }
    }
    guard written,ready(),board.changeCount==current,board.string(forType:.string)==ticket else{return "clipboard_changed"}
    let result=AXUIElementPerformAction(paste,"AXPress" as CFString)
    usleep(550000)
    if result != .success {return "inspect_before_retry"}
    let tables=find(editor,"AXTable",depth:3)
    guard let grid=tables.first,!children(grid).isEmpty else{return "inspect_before_retry"}
    return "rows_visible_verify_manually"
}
finish(pasteOnce())
