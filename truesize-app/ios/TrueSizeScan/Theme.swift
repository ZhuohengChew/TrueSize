import SwiftUI

/// The website's colours (web/app/globals.css).
extension Color {
    static let tsInk = Color(red: 0x1F / 255, green: 0x24 / 255, blue: 0x33 / 255)
    static let tsBrand = Color(red: 0xBF / 255, green: 0x44 / 255, blue: 0x10 / 255)
    static let tsPage = Color(red: 0xF2 / 255, green: 0xF1 / 255, blue: 0xEC / 255)
    static let tsMuted = Color(red: 0x5A / 255, green: 0x5F / 255, blue: 0x6B / 255)
    static let tsOk = Color(red: 0x3E / 255, green: 0x7B / 255, blue: 0x57 / 255)
    static let tsOkOnDark = Color(red: 0x7B / 255, green: 0xE0 / 255, blue: 0xB0 / 255)
    static let tsBad = Color(red: 0xB3 / 255, green: 0x26 / 255, blue: 0x1E / 255)
    static let tsTape = Color(red: 0xF5 / 255, green: 0xC4 / 255, blue: 0x00 / 255)
}

struct PrimaryButton: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.system(size: 17, weight: .bold))
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity, minHeight: 52)
            .background(Color.tsBrand.opacity(configuration.isPressed ? 0.8 : 1), in: RoundedRectangle(cornerRadius: 14))
    }
}

struct SecondaryButton: ButtonStyle {
    var dark = false
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.system(size: 16, weight: .semibold))
            .foregroundStyle(dark ? Color.white : Color.tsInk)
            .frame(maxWidth: .infinity, minHeight: 48)
            .background(dark ? Color.white.opacity(configuration.isPressed ? 0.25 : 0.15) : Color.white.opacity(configuration.isPressed ? 0.7 : 1),
                        in: RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).strokeBorder(dark ? Color.clear : Color.tsInk.opacity(0.15)))
    }
}

/// "52.0 × 40.0 × 80.0 cm" from [L, W, H] in mm
func sizeLine(_ mm: [Double]) -> String {
    mm.map { String(format: "%.1f", $0 / 10) }.joined(separator: " × ") + " cm"
}

/// The camera bump of a LiDAR iPhone: three lenses and the LiDAR dot (filled)
struct LidarPhone: View {
    var crossed = false
    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 22).strokeBorder(Color.tsInk, lineWidth: 4).frame(width: 96, height: 176)
            RoundedRectangle(cornerRadius: 14).fill(Color.tsInk.opacity(0.08)).frame(width: 56, height: 56).offset(x: -14, y: -50)
            ForEach(0..<3) { i in
                Circle().strokeBorder(Color.tsInk, lineWidth: 3).frame(width: 17, height: 17)
                    .offset(x: [-26, -26, -4][i], y: [-62, -38, -50][i])
            }
            Circle().fill(Color.tsInk).frame(width: 9, height: 9).offset(x: -4, y: -32)
            if crossed {
                Capsule().fill(Color.tsBad).frame(width: 150, height: 6).rotationEffect(.degrees(-35))
            }
        }
        .frame(width: 160, height: 190)
        .accessibilityHidden(true)
    }
}
