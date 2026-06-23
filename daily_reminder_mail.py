#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import mimetypes
import os
import random
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent
IMAGE_DIRS = [
	ROOT / "BOOTCMP_GONG" / "images",
	ROOT / "practicum" / "images",
]

SUBJECT = "תזכורת יומית: לשלוח עדכון מהשב\"ס או מגונג"
SENDER_DISPLAY_NAME = "האהובות!!!!!! ♥️💗🌸🏆♥️🩷"
DEFAULT_TO: list[str] = []
DEFAULT_CC: list[str] = []
PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
QUOTES = [
	"Build things. Learn fast. Keep moving.",
	"Small progress every day beats perfect plans.",
	"Consistency creates confidence.",
	"Ship the update. Celebrate the effort.",
	"One clean daily update keeps the momentum alive.",
]


def parse_args() -> argparse.Namespace:
	p = argparse.ArgumentParser(description="Send daily reminder mail")
	p.add_argument("--mode", choices=["smtp-html", "gmail-compose"], default="smtp-html")
	p.add_argument("--to", nargs="*", default=DEFAULT_TO)
	p.add_argument("--cc", nargs="*", default=DEFAULT_CC)
	p.add_argument("--date", default=None)
	p.add_argument("--dry-run", action="store_true")
	return p.parse_args()


def parse_target_date(value: str | None) -> dt.date:
	if not value:
		return dt.date.today()
	return dt.datetime.strptime(value, "%Y-%m-%d").date()


def list_images(directories: Iterable[Path]) -> list[Path]:
	images: list[Path] = []
	for folder in directories:
		if not folder.exists():
			continue
		for p in folder.rglob("*"):
			if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS:
				images.append(p)
	return sorted(images, key=lambda x: str(x).lower())


def pick_daily_image(target_date: dt.date, images: list[Path]) -> Path | None:
	if not images:
		return None
	idx = int(target_date.strftime("%Y%m%d")) % len(images)
	return images[idx]


def find_logo_path(folder: Path) -> Path | None:
	if not folder.exists():
		return None
	for ext in (".png", ".jpg", ".jpeg", ".webp"):
		p = folder / f"logo{ext}"
		if p.exists():
			return p
	return None


def pick_theme(target_date: dt.date) -> dict[str, str]:
	if target_date.toordinal() % 2 == 0:
		return {
			"name": "Purple",
			"bg": "#f8f5ff",
			"card": "#ffffff",
			"border": "#2b1d59",
			"accent": "#6f3dff",
			"text": "#241a47",
			"muted": "#6d6292",
			"input": "#f1ebff",
			"quote_text": "#d4c6ff",
			"tape": "rgba(111,61,255,0.30)",
		}
	return {
		"name": "Orange",
		"bg": "#fdf8f0",
		"card": "#ffffff",
		"border": "#2d2d2d",
		"accent": "#f4a261",
		"text": "#2d2d2d",
		"muted": "#8a7d73",
		"input": "#fff4e8",
		"quote_text": "#ffd7b6",
		"tape": "rgba(244,162,97,0.55)",
	}


def build_plain_text(target_date: dt.date, image_name: str | None) -> str:
	q = random.Random(int(target_date.strftime("%Y%m%d"))).choice(QUOTES)
	return (
		"Daily Reminder\n"
		f"{SUBJECT}\n"
		f"Date: {target_date.isoformat()}\n"
		"Send an update from Shabas OR GONG.\n"
		f"Quote: {q}\n"
		f"Photo: {image_name or 'No image'}\n"
	)


def build_html(target_date: dt.date, image_name: str | None, quote: str, has_gong_logo: bool, has_shabas_logo: bool) -> str:
	day_label = target_date.strftime("%d/%m/%Y")
	theme = pick_theme(target_date)
	image_block = (
		'<img src="cid:daily-photo" alt="photo of the day" style="display:block;width:100%;height:260px;object-fit:cover;border:1px solid #ddd;background:#e8e0d8;" />'
		if image_name
		else '<div style="padding:28px;border:2px dashed #bbb;color:#777;text-align:center;background:#fff;">No photo found for today.</div>'
	)
	gong_logo = '<img src="cid:gong-logo" alt="GONG logo" style="width:58px;height:58px;object-fit:contain;display:block;" />' if has_gong_logo else '<div style="width:58px;height:58px;border:1.5px dashed #b8b8b8;border-radius:10px;line-height:58px;text-align:center;font-size:12px;color:#8a8a8a;">G</div>'
	shabas_logo = '<img src="cid:shabas-logo" alt="SHABAS logo" style="width:58px;height:58px;object-fit:contain;display:block;" />' if has_shabas_logo else '<div style="width:58px;height:58px;border:1.5px dashed #b8b8b8;border-radius:10px;line-height:58px;text-align:center;font-size:12px;color:#8a8a8a;">S</div>'

	return f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>{SUBJECT}</title></head>
<body style="margin:0;padding:0;background:{theme['bg']};font-family:Inter,Segoe UI,Arial,sans-serif;color:{theme['text']};">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{theme['bg']};padding:22px 12px;"><tr><td align="center">
<table role="presentation" width="680" cellspacing="0" cellpadding="0" style="width:100%;max-width:680px;background:{theme['card']};border:3px solid {theme['border']};box-shadow:7px 7px 0 rgba(0,0,0,0.12);">
<tr><td style="padding:20px 20px 16px;text-align:center;border-bottom:3px solid {theme['border']};background:{theme['card']};">
<table role="presentation" cellspacing="0" cellpadding="0" style="margin:0 auto 8px;"><tr><td>{shabas_logo}</td><td width="12"></td><td>{gong_logo}</td></tr></table>
<div style="font-size:12px;color:{theme['muted']};letter-spacing:0.2px;">Daily Update · Shabas OR GONG · {theme['name']} Theme</div>
<div style="font-family:Caveat,Segoe Script,cursive;font-size:48px;line-height:1.05;color:{theme['text']};font-weight:700;margin-top:6px;">📓 Daily Reminder</div>
<div style="font-size:14px;color:{theme['muted']};margin-top:6px;">Date: {day_label}</div>
</td></tr>
<tr><td style="background:{theme['border']};color:{theme['quote_text']};font-family:Caveat,Segoe Script,cursive;font-size:28px;text-align:center;padding:12px 14px;">{quote}</td></tr>
<tr><td style="padding:22px 20px 8px;">
<div style="margin-bottom:16px;background:linear-gradient(180deg,{theme['input']} 0%,#ffffff 100%);border:1.5px solid rgba(43,29,89,0.26);border-radius:16px;padding:14px 16px 13px;text-align:left;box-shadow:0 2px 0 rgba(0,0,0,0.06);">
<div style="font-family:Caveat,Segoe Script,cursive;font-size:36px;line-height:1.1;color:{theme['text']};margin-bottom:8px;font-weight:700;">✨ Open your journal and update</div>
<div style="height:2px;width:120px;background:{theme['accent']};border-radius:6px;margin:0 0 9px 0;opacity:0.75;"></div>
<div style="font-family:'Trebuchet MS','Segoe UI',Arial,sans-serif;font-size:15px;line-height:1.75;color:{theme['muted']};">📌 Send an update from Shabas OR GONG.<br>✅ Add what you finished today.<br>🚀 Write the next step and keep your momentum.</div>
</div>
<div style="margin:0 auto 18px;max-width:360px;text-align:center;">
<div style="font-family:Caveat,Segoe Script,cursive;font-size:30px;color:{theme['accent']};margin-bottom:8px;transform:rotate(-1deg);display:inline-block;">📸 photo of the day</div>
<div style="display:block;background:{theme['card']};padding:10px 10px 34px;box-shadow:3px 4px 0 {theme['border']},6px 7px 0 rgba(0,0,0,0.1);transform:rotate(1.5deg);position:relative;">
<div style="position:absolute;width:52px;height:18px;background:{theme['tape']};top:-9px;left:50%;transform:translateX(-50%) rotate(-1deg);"></div>
{image_block}
<div style="font-family:Caveat,Segoe Script,cursive;font-size:20px;color:{theme['muted']};position:absolute;bottom:8px;left:0;right:0;text-align:center;">{day_label}</div>
</div></div>
</td></tr>
<tr><td style="padding:14px 20px;border-top:2px dashed {theme['accent']};font-size:12px;color:{theme['muted']};background:{theme['card']};">Automated message • Shabas OR GONG update • Theme: {theme['name']}</td></tr>
</table></td></tr></table></body></html>"""


def create_message(sender: str, to_list: list[str], cc_list: list[str], subject: str, plain_text: str, html_text: str, image_path: Path | None, gong_logo_path: Path | None, shabas_logo_path: Path | None) -> EmailMessage:
	msg = EmailMessage()
	msg["Subject"] = subject
	msg["From"] = f"{SENDER_DISPLAY_NAME} <{sender}>"
	msg["To"] = ", ".join(to_list)
	if cc_list:
		msg["Cc"] = ", ".join(cc_list)
	msg.set_content(plain_text)
	msg.add_alternative(html_text, subtype="html")

	def attach_inline(path: Path, cid: str, default_subtype: str) -> None:
		mime_type, _ = mimetypes.guess_type(str(path))
		if mime_type is None:
			maintype, subtype = "image", default_subtype
		else:
			maintype, subtype = mime_type.split("/", 1)
		with path.open("rb") as f:
			data = f.read()
		html_part = msg.get_payload()[1]
		html_part.add_related(data, maintype=maintype, subtype=subtype, cid=f"<{cid}>", filename=path.name)

	if image_path:
		attach_inline(image_path, "daily-photo", "jpeg")
	if gong_logo_path:
		attach_inline(gong_logo_path, "gong-logo", "png")
	if shabas_logo_path:
		attach_inline(shabas_logo_path, "shabas-logo", "png")

	return msg


def send_via_gmail_smtp(sender: str, app_password: str, msg: EmailMessage) -> None:
	with smtplib.SMTP("smtp.gmail.com", 587, timeout=60) as smtp:
		smtp.starttls()
		smtp.login(sender, app_password)
		smtp.send_message(msg)


def main() -> int:
	args = parse_args()

	# Skip Friday (4) and Saturday (5) — no mail on weekend
	if not args.dry_run and dt.date.today().weekday() in (4, 5):
		print(f"Skipping — today is {dt.date.today().strftime('%A')}. No mail on Friday or Saturday.")
		return 0

	mail_user = os.getenv("MAIL_USER", "").strip()
	app_password = os.getenv("MAIL_APP_PASSWORD", "").strip()
	to_list = args.to if args.to else ([mail_user] if mail_user else ["thelovelyladies@googlegroups.com"])
	if not to_list:
		raise SystemExit("No recipients available. Pass --to recipient@example.com")

	target_date = parse_target_date(args.date)
	images = list_images(IMAGE_DIRS)
	image_path = pick_daily_image(target_date, images)
	image_name = image_path.name if image_path else None
	gong_logo_path = find_logo_path(ROOT / "BOOTCMP_GONG" / "images")
	shabas_logo_path = find_logo_path(ROOT / "practicum" / "images")
	quote = random.Random(int(target_date.strftime("%Y%m%d"))).choice(QUOTES)
	plain = build_plain_text(target_date, image_name)
	html = build_html(target_date, image_name, quote, gong_logo_path is not None, shabas_logo_path is not None)

	if args.dry_run:
		print("DRY RUN")
		print(f"Date: {target_date.isoformat()}")
		print(f"To: {', '.join(to_list)}")
		print(f"Mode: {args.mode}")
		print(f"Subject: {SUBJECT}")
		print(f"Chosen image: {image_path if image_path else 'None'}")
		print(f"GONG logo: {gong_logo_path if gong_logo_path else 'None'}")
		print(f"SHABAS logo: {shabas_logo_path if shabas_logo_path else 'None'}")
		return 0

	if args.mode == "gmail-compose":
		raise SystemExit("gmail-compose mode is disabled in this restored version. Use --mode smtp-html")

	if not mail_user or not app_password:
		raise SystemExit("For styled HTML send, set MAIL_USER and MAIL_APP_PASSWORD first.")

	message = create_message(
		sender=mail_user,
		to_list=to_list,
		cc_list=args.cc,
		subject=SUBJECT,
		plain_text=plain,
		html_text=html,
		image_path=image_path,
		gong_logo_path=gong_logo_path,
		shabas_logo_path=shabas_logo_path,
	)
	send_via_gmail_smtp(mail_user, app_password, message)
	print("Styled HTML email sent successfully.")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
