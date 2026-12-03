import Foundation

/// One place to change the name and connect the database (same values as web/config.js).
/// Leave `supabaseURL` empty to run in demo mode (events are saved on this phone only).
enum Config {
    static let appName = "LockIn"
    static let supabaseURL = "https://afvnbkomugjthqpomflr.supabase.co"
    static let supabaseAnonKey = "sb_publishable_gravxAOSHbvll-ynGZpsdw_l0zy7TR2"  // publishable key (safe to be public)
    static let siteURL = "https://deepaul781-svg.github.io/lockin-app/"  // where the website lives (must end with /)

    static var isDemo: Bool { supabaseURL.isEmpty || ProcessInfo.processInfo.arguments.contains("-demo") }
    /// Used only by the screenshot workflow: opens a sample event on launch.
    static var screenshotMode: Bool { ProcessInfo.processInfo.arguments.contains("-screenshotEvent") }

    static func eventURL(_ slug: String) -> URL {
        URL(string: "\(siteURL)e.html?s=\(slug)")!
    }
    static func hostURL(_ slug: String, token: String) -> URL {
        URL(string: "\(siteURL)e.html?s=\(slug)#host=\(token)")!
    }
}
