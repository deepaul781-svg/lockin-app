import Foundation

struct EventView: Codable, Equatable {
    var slug: String
    var title: String
    var hostName: String
    var details: String
    var startsAt: String
    var location: String
    var theme: String
    var rsvpStyle: String
    var chipIn: String
    var sweepEnabled: Bool
    var sweep: Sweep?
    var isHost: Bool
    var me: Guest?
    var counts: Counts
    var guests: [Guest]
    var items: [Item]
    var comments: [Comment]
    /// The party's own IANA time zone (e.g. "Australia/Adelaide"). Nil for invites made before it was stored.
    var tz: String? = nil

    var date: Date { DateParse.iso(startsAt) ?? Date() }
    var timeZone: TimeZone? { tz.flatMap(TimeZone.init(identifier:)) }
    /// When it is, in the party's local time (with the zone name if this phone is elsewhere).
    var whenLong: String { date.aussieLong(in: timeZone) }
    var whenShort: String { date.aussieShort(in: timeZone) }
    var themeInfo: Theme { Theme.of(theme) }
    var labels: RSVPLabels { rsvpStyle == "classic" ? .classic : .aussie }
}

struct Counts: Codable, Equatable { var going: Int; var maybe: Int; var no: Int }

struct Guest: Codable, Equatable, Hashable {
    var name: String
    var status: String
    var plusOnes: Int
}

struct Item: Codable, Equatable, Identifiable {
    var id: String
    var name: String
    var claimedBy: String?
    var mine: Bool
}

struct Comment: Codable, Equatable, Hashable {
    var name: String
    var body: String
    var createdAt: String
}

struct Sweep: Codable, Equatable {
    var drawnAt: String
    var runners: Int
    var picks: [Pick]
    struct Pick: Codable, Equatable, Hashable { var runner: Int; var name: String }
}

struct Created: Codable { var slug: String; var hostToken: String }

struct NewEvent {
    var title: String
    var hostName: String
    var startsAt: Date
    var location: String
    var details: String
    var theme: String
    var items: [String]
    var chipIn: String
    var sweepEnabled: Bool
    var classic: Bool
    /// Where the party is happening; the picked date and time are read in this zone.
    var timeZone: String = TimeZone.current.identifier
}

struct RSVPLabels {
    let going, maybe, no, goingShort: String
    static let aussie = RSVPLabels(going: "Lock it in 🔒", maybe: "Nah yeah, maybe 🤔", no: "Yeah nah 😢", goingShort: "locked in")
    static let classic = RSVPLabels(going: "Going ✅", maybe: "Maybe", no: "Can't go", goingShort: "going")
}

enum DateParse {
    private static let plain: ISO8601DateFormatter = {
        let f = ISO8601DateFormatter(); f.formatOptions = [.withInternetDateTime]; return f
    }()
    private static let fractional: ISO8601DateFormatter = {
        let f = ISO8601DateFormatter(); f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]; return f
    }()
    static func iso(_ s: String) -> Date? { plain.date(from: s) ?? fractional.date(from: s) }
    static func string(_ d: Date) -> String { plain.string(from: d) }
}

extension Date {
    var aussieLong: String { aussieLong(in: nil) }
    var aussieShort: String { aussieShort(in: nil) }

    func aussieLong(in tz: TimeZone?, here: TimeZone = .current) -> String {
        format(.dateTime.weekday(.wide).day().month(.wide).hour().minute(), tz, here)
    }
    func aussieShort(in tz: TimeZone?, here: TimeZone = .current) -> String {
        format(.dateTime.weekday(.abbreviated).day().month(.abbreviated).hour().minute(), tz, here)
    }
    private func format(_ style: Date.FormatStyle, _ tz: TimeZone?, _ here: TimeZone) -> String {
        var s = style.locale(Locale(identifier: "en_AU"))
        let zone = tz ?? here
        s.timeZone = zone
        let text = formatted(s)
        // Same clock reading here and there: no need to name the zone.
        guard zone.secondsFromGMT(for: self) != here.secondsFromGMT(for: self) else { return text }
        let style: NSTimeZone.NameStyle = zone.isDaylightSavingTime(for: self) ? .shortDaylightSaving : .shortStandard
        let abbr = zone.localizedName(for: style, locale: Locale(identifier: "en_AU")) ?? zone.abbreviation(for: self) ?? zone.identifier
        return "\(text) \(abbr)"
    }
}
