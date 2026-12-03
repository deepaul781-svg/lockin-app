import SwiftUI

@main
struct LockInApp: App {
    @StateObject private var store = HostStore()

    var body: some Scene {
        WindowGroup {
            HomeView()
                .environmentObject(store)
                .tint(Brand.ink)
                .preferredColorScheme(.light)
        }
    }
}
