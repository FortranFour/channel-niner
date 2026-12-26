"""Draws the icon and logo. Needs playwright. Run from the repository root."""
from playwright.sync_api import sync_playwright

JET = "M12,0.6C13.2,0.6 13.8,2.4 13.8,4.2V8.2L16,9.6V7.6H18.2V11L23.2,14.2V16L13.8,13.2V18.4L16.8,20.8V22.2L12,21.2L7.2,22.2V20.8L10.2,18.4V13.2L0.8,16V14.2L5.8,11V7.6H8V9.6L10.2,8.2V4.2C10.2,2.4 10.8,0.6 12,0.6Z"
SHIP = "M-50,-22H52L38,2Q36,5 32,5H-38Q-43,5 -44,1Z M-36,-40H18Q22,-40 24,-37L31,-27H-36Z M-26,-56H4L10,-45H-26Z"
WAVES = "q16.5,-14 33,0" + "t33,0" * 7 + "V260H-4Z"
ICON = f"""<defs><clipPath id="tile"><rect width="256" height="256" rx="56"/></clipPath></defs>
<g clip-path="url(#tile)"><rect width="256" height="256" fill="#17324d"/>
<path d="M-4,214{WAVES}" fill="#7fb2d6"/>
<g transform="translate(-14 -16) scale(0.9)"><g fill="none" stroke-linecap="round" stroke="#f28c28" stroke-width="22"><circle cx="122" cy="102" r="60"/>
<path d="M182,102 C182,160 160,200 104,216"/></g>
<g transform="translate(122 102) rotate(45) scale(3.2) translate(-12 -11.6)" fill="#fff"><path d="{JET}"/></g></g>
<g transform="translate(190 219) scale(0.92)"><path d="{SHIP}" fill="#fff"/><path d="M-20,-72H-6V-60H-20Z" fill="#f28c28"/></g>
<path d="M-4,226{WAVES}" fill="#4f86ad"/></g>"""


def logo(ink):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 256">{ICON}
<text x="300" y="164" font-family="Roboto,Helvetica,Arial,sans-serif" font-size="112" font-weight="500" letter-spacing="-2" fill="{ink}">Channel Niner</text></svg>"""


icon = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">{ICON}</svg>'
home = "custom_components/channel_niner/brand/"
with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1100, "height": 600})

    def save(svg, height, *paths):
        w, h = map(float, svg.split('viewBox="0 0 ')[1].split('"')[0].split())
        page.set_content(f'<body style="margin:0;background:none"><div id="x" style="width:{height * w / h}px;height:{height}px">{svg}</div>')
        for path in paths:
            page.locator("#x").screenshot(path=path, omit_background=True)

    save(icon, 256, home + "icon.png", "brand/icon.png")
    save(icon, 512, home + "icon@2x.png")
    save(logo("#17324d"), 128, home + "logo.png")
    save(logo("#17324d"), 256, home + "logo@2x.png", "brand/logo.png")
    save(logo("#ffffff"), 128, home + "dark_logo.png")
    save(logo("#ffffff"), 256, home + "dark_logo@2x.png")
open("brand/icon.svg", "w").write(icon)
