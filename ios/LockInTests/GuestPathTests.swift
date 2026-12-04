import XCTest
@testable import LockIn

/// Checks the host side of the guest path without the network (on-phone demo store,
/// which follows the same rules as supabase/schema.sql).
final class GuestPathTests: XCTestCase {
    private let adelaide = TimeZone(identifier: "Australia/Adelaide")!
    private let perth = TimeZone(identifier: "Australia/Perth")!
    /// 4:00 pm in Adelaide on Australia Day 2027 (05:30 UTC).
    private let party = DateParse.iso("2027-01-26T05:30:00Z")!

    override func setUp() { Config.forceDemo = true }
    override func tearDown() { Config.forceDemo = false }

    private func newEvent(tz: String = "Australia/Adelaide") -> NewEvent {
        NewEvent(title: "Arvo BBQ", hostName: "Deep", startsAt: party, location: "Glenelg SA", details: "",
                 theme: "bbq", items: ["Ice"], chipIn: "", sweepEnabled: false, classic: false, timeZone: tz)
    }

    func testTimeShowsInThePartysOwnZone() {
        let fromPerth = party.aussieLong(in: adelaide, here: perth)
        XCTAssertTrue(fromPerth.contains("4:00"), fromPerth)
        XCTAssertTrue(fromPerth.contains("ACDT") || fromPerth.contains("10:30"), "names the party's zone: \(fromPerth)")
        let fromAdelaide = party.aussieShort(in: adelaide, here: adelaide)
        XCTAssertTrue(fromAdelaide.contains("4:00"), fromAdelaide)
        XCTAssertFalse(fromAdelaide.contains("ACDT") || fromAdelaide.contains("10:30"), "no zone name when it's the same clock: \(fromAdelaide)")
    }

    func testOlderInvitesWithoutAZoneStillDecode() throws {
        let json = #"{"slug":"abc1234","title":"T","host_name":"H","details":"","starts_at":"2027-01-26T05:30:00+00:00","location":"","theme":"bbq","rsvp_style":"aussie","chip_in":"","sweep_enabled":false,"sweep":null,"is_host":true,"me":null,"counts":{"going":1,"maybe":0,"no":0},"guests":[],"items":[],"comments":[]}"#
        let d = JSONDecoder(); d.keyDecodingStrategy = .convertFromSnakeCase
        let e = try d.decode(EventView.self, from: Data(json.utf8))
        XCTAssertNil(e.tz)
        XCTAssertEqual(e.date, party)
        let saved = #"[{"slug":"abc1234","hostToken":"x","title":"T","startsAt":0,"theme":"bbq"}]"#
        let list = try JSONDecoder().decode([HostedEvent].self, from: Data(saved.utf8))
        XCTAssertNil(list[0].replyToken, "older saved events keep using this phone's token")
        XCTAssertEqual(API.shared.replyToken(for: list[0]), API.shared.guestToken)
    }

    func testHostIsRecognisedFromTheHostLinkAndRepliesNeverDuplicate() async throws {
        let api = API.shared
        let r = try await api.createEvent(newEvent())
        defer { Task { try? await api.delete(r.slug, hostToken: r.hostToken) } }
        let hostTok = API.hostReplyToken(r.hostToken)

        var e = try await api.getEvent(r.slug, hostToken: r.hostToken, token: hostTok)
        XCTAssertTrue(e.isHost)
        XCTAssertEqual(e.me?.status, "going", "host shows as going on any device that has the host link")
        XCTAssertEqual(e.counts.going, 1)
        XCTAssertEqual(e.tz, "Australia/Adelaide")
        XCTAssertTrue(e.whenLong.contains("4:00") || TimeZone.current.secondsFromGMT(for: party) != adelaide.secondsFromGMT(for: party))

        let guest = randomHex(16)
        try await api.rsvp(r.slug, token: guest, name: "Sam", status: "going", plusOnes: 2)
        try await api.rsvp(r.slug, token: guest, name: "Sam", status: "maybe", plusOnes: 0)
        e = try await api.getEvent(r.slug, hostToken: r.hostToken, token: hostTok)
        XCTAssertEqual(e.guests.filter { $0.name == "Sam" }.count, 1, "editing a reply must not add a second one")
        XCTAssertEqual(e.counts.going, 1); XCTAssertEqual(e.counts.maybe, 1)

        try await api.rsvp(r.slug, token: guest, name: "Sam", status: "going", plusOnes: 2)
        e = try await api.getEvent(r.slug, hostToken: r.hostToken, token: hostTok)
        XCTAssertEqual(e.counts.going, 4, "host count follows the latest reply (1 + Sam + 2)")

        do { try await api.rsvp(r.slug, token: "short", name: "X", status: "going", plusOnes: 0); XCTFail("short token accepted") }
        catch { XCTAssertEqual(error.localizedDescription, "Bad guest token") }
    }

    func testABadZoneIsIgnored() async throws {
        let r = try await API.shared.createEvent(newEvent(tz: "Mars/Olympus"))
        let e = try await API.shared.getEvent(r.slug, hostToken: r.hostToken, token: API.hostReplyToken(r.hostToken))
        XCTAssertNil(e.tz)
        try await API.shared.delete(r.slug, hostToken: r.hostToken)
    }
}
