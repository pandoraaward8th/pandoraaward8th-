"""
Pandora Awards 8th Edition — Generate PNG Tickets from Render Token CSV

Steps:
1. Log in to your Render app
2. Click "Export Ticket Tokens CSV" on the dashboard
3. Save the file as render_ticket_tokens.csv in this project folder
4. Run: python generate_from_tokens.py

Output:
  Pandora_Tickets/Regular/        — REG-001 to REG-200
  Pandora_Tickets/VIP/            — VIP-001 to VIP-100
  Pandora_Tickets/Table_of_Ten/   — TBL-001 to TBL-040
  Pandora_Tickets.zip
"""

import csv
import os
import zipfile

import qrcode
from PIL import Image, ImageDraw, ImageFont

# ── Config ────────────────────────────────────────────────────────────────────
SITE_URL  = 'https://pandoraaward8th-1.onrender.com'
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
IMG_DIR   = os.path.join(BASE_DIR, 'static', 'img')
CSV_PATH  = os.path.join(BASE_DIR, 'render_ticket_tokens.csv')
OUT_DIR   = os.path.join(BASE_DIR, 'Pandora_Tickets')
ZIP_PATH  = os.path.join(BASE_DIR, 'Pandora_Tickets.zip')

TYPE_CONFIG = {
    'Regular': {
        'bg':            'REGULAR (1).PNG',
        'qr_cx_pct':     0.858, 'qr_cy_pct':  0.607,
        'qr_w_pct':      0.1384,'qr_h_pct':   0.2140,
        'serial_y_pct':  0.855,
        'font_size_pct': 0.052,
        'centred':       False,
        'serial_color':  (30, 20, 0, 255),     # dark brown — matches Regular text
        'folder':        'Regular',
    },
    'VIP': {
        'bg':            'VIP.jpeg',
        'qr_cx_pct':     0.870, 'qr_cy_pct':  0.607,
        'qr_w_pct':      0.1384,'qr_h_pct':   0.2140,
        'serial_y_pct':  0.835,
        'font_size_pct': 0.052,
        'centred':       True,
        'serial_color':  (201, 150, 12, 255),  # gold — matches VIP text
        'folder':        'VIP',
    },
    'Table of Ten': {
        'bg':            'Pandora Awards Table for Ten Ticket.png',
        'qr_cx_pct':     0.870, 'qr_cy_pct':  0.607,
        'qr_w_pct':      0.1384,'qr_h_pct':   0.2140,
        'serial_y_pct':  0.870,
        'font_size_pct': 0.052,
        'centred':       True,
        'serial_color':  (201, 150, 12, 255),  # gold — matches Table text
        'folder':        'Table_of_Ten',
    },
}

FONT_PATHS = [
    'C:/Windows/Fonts/georgiab.ttf',
    'C:/Windows/Fonts/georgia.ttf',
    'C:/Windows/Fonts/timesbd.ttf',
    'C:/Windows/Fonts/arialbd.ttf',
    'C:/Windows/Fonts/arial.ttf',
]


def get_font(size):
    for path in FONT_PATHS:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def generate_qr(qr_token, size_px):
    verify_url = f"{SITE_URL}/verify/qr/{qr_token}/"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10, border=2,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert('RGBA')
    return img.resize((size_px, size_px), Image.LANCZOS)


def make_ticket_png(ticket_number, qr_token, ticket_type, serial_number):
    cfg     = TYPE_CONFIG.get(ticket_type, TYPE_CONFIG['Regular'])
    bg_path = os.path.join(IMG_DIR, cfg['bg'])

    bg   = Image.open(bg_path).convert('RGBA')
    w, h = bg.size

    # ── QR code ───────────────────────────────────────────────────────
    qr_size = int(min(w * cfg['qr_w_pct'], h * cfg['qr_h_pct']))
    qr_cx   = int(w * cfg['qr_cx_pct'])
    qr_cy   = int(h * cfg['qr_cy_pct'])
    bg.paste(generate_qr(qr_token, qr_size),
             (qr_cx - qr_size // 2, qr_cy - qr_size // 2))

    # ── Serial number ─────────────────────────────────────────────────
    draw      = ImageDraw.Draw(bg)
    font_size = int(h * cfg['font_size_pct'])
    font      = get_font(font_size)
    sy        = int(h * cfg['serial_y_pct'])
    color     = cfg['serial_color']

    # Measure text for centring
    bbox   = draw.textbbox((0, 0), serial_number, font=font)
    text_w = bbox[2] - bbox[0]

    if cfg['centred']:
        stub_x1 = int(w * 0.755)
        stub_cx = (stub_x1 + w) // 2
        sx      = stub_cx - text_w // 2
    else:
        sx = int(w * 0.762)

    # Shadow then text
    draw.text((sx + 2, sy + 2), serial_number, font=font, fill=(0, 0, 0, 180))
    draw.text((sx, sy),         serial_number, font=font, fill=color)

    return bg.convert('RGB')


def main():
    if not os.path.exists(CSV_PATH):
        print(f"✗ CSV not found: {CSV_PATH}")
        print("  → Log in to Render, click 'Export Ticket Tokens CSV', save as render_ticket_tokens.csv here.")
        return

    with open(CSV_PATH, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    print(f"🎟  Pandora Awards — Generating {len(rows)} numbered ticket PNGs")
    print("=" * 60)

    os.makedirs(OUT_DIR, exist_ok=True)
    for cfg in TYPE_CONFIG.values():
        os.makedirs(os.path.join(OUT_DIR, cfg['folder']), exist_ok=True)

    done = 0
    for row in rows:
        ticket_number = row['ticket_number'].strip()
        qr_token      = row['qr_token'].strip()
        ticket_type   = row['ticket_type'].strip()
        serial_number = row.get('serial_number', '').strip()

        cfg = TYPE_CONFIG.get(ticket_type)
        if not cfg:
            print(f"  ✗ Unknown type: {ticket_type} — skipping {ticket_number}")
            continue

        if not os.path.exists(os.path.join(IMG_DIR, cfg['bg'])):
            print(f"  ✗ Background not found: {cfg['bg']}")
            continue

        img      = make_ticket_png(ticket_number, qr_token, ticket_type, serial_number)
        filename = f"{serial_number}.png" if serial_number else f"{ticket_number}.png"
        img.save(os.path.join(OUT_DIR, cfg['folder'], filename), 'PNG', dpi=(300, 300))

        done += 1
        if done % 50 == 0 or done == len(rows):
            print(f"  [{done}/{len(rows)}] {serial_number} — {ticket_number} ({ticket_type})")

    # Zip
    print(f"\n  Zipping ...")
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(OUT_DIR):
            for file in sorted(files):
                filepath = os.path.join(root, file)
                zf.write(filepath, os.path.relpath(filepath, BASE_DIR))

    zip_mb = os.path.getsize(ZIP_PATH) / (1024 * 1024)
    print(f"\n  ✔ Done! {done} tickets generated.")
    print(f"  ✔ ZIP: Pandora_Tickets.zip ({zip_mb:.1f} MB)")
    print(f"  📁 Folder: {OUT_DIR}")
    print(f"\n  Tickets generated:")
    for t, cfg in TYPE_CONFIG.items():
        count = len([r for r in rows if r['ticket_type'].strip() == t])
        print(f"    {cfg['folder']}: {count} tickets")


if __name__ == '__main__':
    main()
