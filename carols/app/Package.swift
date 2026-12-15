// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "CarolSlides",
    platforms: [.macOS(.v13)],
    targets: [.executableTarget(name: "CarolSlides", linkerSettings: [.linkedFramework("Carbon"), .linkedFramework("WebKit")])]
)
