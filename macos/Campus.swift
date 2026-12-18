import SwiftUI
import AppKit
import UniformTypeIdentifiers

let root = Bundle.main.bundleURL.deletingLastPathComponent()
struct Entry: Decodable {
    let title, detail, due, kind: String
}
struct ResultSet: Decodable {
    let message: String
    var items: [Entry] = []
    var recipient = ""
}
func request(_ args: [String]) -> ResultSet {
    let p = Process(), pipe = Pipe()
    p.currentDirectoryURL = root
    p.executableURL = root.appendingPathComponent(".venv/bin/python")
    p.arguments = ["dashboard.py"] + args
    p.standardOutput = pipe
    p.standardError = FileHandle.nullDevice
    do {
        try p.run()
        let data = pipe.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        return try JSONDecoder().decode(ResultSet.self, from: data)
    } catch {
        return ResultSet(message:"Could not start the project. Check the .venv and dashboard.py in the app folder.")
    }
}

@main struct Campus: App {
    init() {
        if CommandLine.arguments.contains("--self-test") {
            let sample = request(["pdf","","0","0"])
            let history = request(["overview","","0","0"])
            print("Sample rows",sample.items.count,"•",history.message)
            exit(sample.items.count == 3 && history.message.hasPrefix("Saved") ? 0 : 1)
        }
    }
    var body: some Scene {
        Window("Classroom Sync", id:"main") { Dashboard() }
            .defaultSize(width:1060,height:690)
    }
}
typealias Local<Value> = SwiftUI.State<Value>
struct Dashboard: View {
    let names = ["Deadlines","Sync center","PDF scanner","Connections"]
    let symbols = ["calendar","arrow.triangle.2.circlepath","doc.text.viewfinder","person.crop.circle"]
    let accent = Color(red:0.05,green:0.41,blue:0.37)
    @Local var tab = 0
    @Local var data = ResultSet(message:"")
    @Local var busy = false; @Local var confirm = false; @Local var ai = false; @Local var mail = false
    @Local var course = ""; @Local var query = ""; @Local var heading = ""
    @Local var upcoming = true
    @Local var last = "No runs this session"
    var today: String { Date.now.formatted(.iso8601.year().month().day().dateSeparator(.dash)) }
    var visible: [Entry] {
        data.items.filter { e in
            (tab != 0 || !upcoming || String(e.due.prefix(10)) >= today) &&
            (query.isEmpty || (e.title+" "+e.detail).localizedCaseInsensitiveContains(query))
        }
    }
    func load(_ action:String, _ label:String, _ arg:String = "") {
        guard !busy else { return }
        heading = label
        busy = true
        query = ""
        let args = [action,arg,ai ? "1":"0",mail ? "1":"0"]
        Task {
            let response = await Task.detached { request(args) }.value
            data = response
            if action == "sync" || action == "preview" {
                last = label+" • "+Date.now.formatted(date:.omitted,time:.shortened)
            }
            busy = false
        }
    }
    func go(_ index:Int) {
        tab = index
        query = ""
        heading = ""
        data = ResultSet(message:"",recipient:data.recipient)
        if tab == 0 { load("overview","Saved events") }
        if tab == 3 { load("setup","Configuration") }
    }
    func link(_ title:String, _ icon:String, _ url:String) -> some View {
        Button { NSWorkspace.shared.open(URL(string:url)!) } label: { Label(title,systemImage:icon) }
    }
    func metric(_ label:String, _ value:Int, _ icon:String) -> some View {
        VStack(alignment:.leading,spacing:12) {
            Label(label,systemImage:icon).foregroundStyle(accent).fontWeight(.medium)
            Text(String(value)).font(.system(size:28,weight:.semibold,design:.rounded))
        }.frame(maxWidth:.infinity,alignment:.leading).padding(18).background(.white,in:RoundedRectangle(cornerRadius:14))
    }
    @ViewBuilder var tools: some View {
        switch tab {
        case 0:
            HStack(spacing:14) {
                metric("Due today",data.items.filter{$0.due.hasPrefix(today)}.count,"sun.max")
                metric("After today",data.items.filter{String($0.due.prefix(10)) > today}.count,"calendar")
                metric("From PDFs",data.items.filter{$0.kind=="PDF"}.count,"doc.text")
            }
            HStack {
                Picker("",selection:$upcoming) {
                    Text("Upcoming").tag(true)
                    Text("All dates").tag(false)
                }.labelsHidden().pickerStyle(.segmented).frame(width:210)
                Spacer()
                TextField("Search assignments or courses",text:$query).frame(maxWidth:260)
                Button("Refresh"){load("overview","Saved events")}
            }
        case 1:
            VStack(alignment:.leading,spacing:14) {
                Text("Google Classroom → Calendar & Tasks").font(.headline)
                Text("Calendar reminders • 24 hours and 2 hours before each deadline").foregroundStyle(.secondary)
                TextField("Course name contains…  (blank for all active courses)",text:$course)
                Toggle("Send assignment PDF text to Gemini for study guides",isOn:$ai)
                    .onChange(of:ai) { if !ai { mail = false } }
                Toggle("Email new guides to "+(data.recipient.isEmpty ? "recipient in .env" : data.recipient),isOn:$mail).disabled(!ai || data.recipient.isEmpty)
                HStack {
                    Button("Preview changes"){load("preview","Preview",course)}
                    Button("Sync now…"){confirm = true}.buttonStyle(.borderedProminent)
                    Spacer()
                    Button("Open guides"){
                        let folder = root.appendingPathComponent("solutions")
                        NSWorkspace.shared.open(FileManager.default.fileExists(atPath:folder.path) ? folder : root)
                    }
                }
                Text("Preview reads courses and attachments without writing events, generating guides or sending email.").font(.callout).foregroundStyle(.secondary)
            }.padding(20).background(.white,in:RoundedRectangle(cornerRadius:14))
        case 2:
            Text("Check a text-based PDF on this Mac. Scanning does not add calendar events.")
            HStack {
                Button("Choose PDF…"){
                    let panel = NSOpenPanel()
                    panel.allowedContentTypes = [.pdf]
                    if panel.runModal() == .OK, let url = panel.url { load("pdf","Detected deadlines",url.path) }
                }.buttonStyle(.borderedProminent)
                Button("Try sample assignment"){load("pdf","Sample results")}
            }
        default:
            Text("Use your saved sign-in. Standalone Materials require additional read access.")
            HStack {
                Button("Check Google access"){load("courses","Classroom")}.buttonStyle(.borderedProminent)
                Button("Check settings"){load("setup","Configuration")}
                Button("Enable Materials"){load("materials","Materials access")}
                Button("Project folder"){NSWorkspace.shared.open(root)}
            }
        }
    }
    var body: some View {
        HStack(spacing:0) {
            VStack(alignment:.leading,spacing:10) {
                Image(systemName:"graduationcap.fill").font(.largeTitle).foregroundStyle(.mint)
                Text("Classroom Sync").font(.title2.bold()).padding(.bottom,24)
                ForEach(names.indices,id:\.self) { i in
                    Button { go(i) } label: {
                        Label(names[i],systemImage:symbols[i]).font(.headline)
                            .frame(maxWidth:.infinity,alignment:.leading).padding(12)
                            .background(.white.opacity(tab==i ? 0.16:0),in:RoundedRectangle(cornerRadius:10))
                            .contentShape(Rectangle())
                    }
                }
                Spacer()
                link("Classroom","arrow.up.right","https://classroom.google.com/")
                link("Calendar","arrow.up.right","https://calendar.google.com/")
                link("Tasks","arrow.up.right","https://tasks.google.com/")
                Divider().background(.white.opacity(0.3)).padding(.vertical,6)
                Text(last).font(.caption).foregroundStyle(.mint)
            }.buttonStyle(.plain).padding(22).frame(width:215).foregroundStyle(.white)
                .background(Color(red:0.06,green:0.17,blue:0.21))
            VStack(alignment:.leading,spacing:18) {
                HStack {
                    Text(names[tab]).font(.largeTitle.bold())
                    Spacer()
                    if tab == 0 { Button("Open sync center"){go(1)}.buttonStyle(.borderedProminent) }
                }
                tools
                if busy {
                    HStack { ProgressView().controlSize(.small); Text("Working…  Complete Google sign-in if prompted.") }
                } else if !heading.isEmpty {
                    Text(data.message).foregroundStyle(.secondary).textSelection(.enabled)
                    Text(heading+"  ·  "+String(visible.count)).font(.headline)
                    ScrollView {
                        LazyVStack(spacing:8) {
                            if visible.isEmpty {
                                Text(tab == 0 ? "No matching deadlines. Try All dates, sync a course or run the sample PDF." : "No entries to display.").foregroundStyle(.secondary).padding()
                            }
                            ForEach(Array(visible.enumerated()),id:\.offset) { _, e in
                                HStack(spacing:16) {
                                    VStack(alignment:.leading,spacing:6) {
                                        Text(e.title).font(.headline)
                                        Text(e.detail).font(.callout).foregroundStyle(.secondary)
                                    }.frame(maxWidth:.infinity,alignment:.leading)
                                    VStack(alignment:.trailing,spacing:5) {
                                        Text(e.due).monospacedDigit().fontWeight(.medium)
                                        Text(e.kind).foregroundStyle(accent).font(.caption.bold())
                                    }
                                }.padding(16).background(.white,in:RoundedRectangle(cornerRadius:12)).textSelection(.enabled)
                            }
                        }
                    }
                }
                Spacer(minLength:0)
            }.controlSize(.large).padding(30).frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
                .background(Color(red:0.95,green:0.97,blue:0.97))
        }.frame(minWidth:930,minHeight:640).tint(accent).preferredColorScheme(.light).disabled(busy)
        .onAppear { go(0) }
        .confirmationDialog("Apply changes to Google Calendar and Tasks?",isPresented:$confirm,titleVisibility:.visible) {
            Button("Run live sync"){load("sync","Live sync",course)}
            Button("Cancel",role:.cancel){}
        } message: {
            Text((course.trimmingCharacters(in:.whitespaces).isEmpty ? "All active courses" : "Courses matching "+course) + (ai ? " • Send PDF text to Gemini":"") + (mail ? " • Email guides to "+data.recipient:""))
        }
    }
}
