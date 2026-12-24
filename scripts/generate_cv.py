"""Generate resume PDF from content/portfolio.json (single source of truth).

Public build (default):  python scripts/generate_cv.py
  -> public/Talha_Bilal_CV.pdf, published with the site. No phone number.

Private build:           python scripts/generate_cv.py --private
  -> private/Talha_Bilal_CV.pdf, for sending to recruiters directly.
  Adds the phone number from content/private.json ({"phone": "..."}) or the
  CV_PHONE environment variable. Both the file and the output folder are
  gitignored, so the number never reaches the public repo or site.
"""
import argparse
import json
import os
from pathlib import Path

try:
    from fpdf import FPDF
except ImportError:
    raise SystemExit("Run: pip install -r requirements-cv.txt")

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "portfolio.json"
OUT = ROOT / "public" / "Talha_Bilal_CV.pdf"
PRIVATE_CONTENT = ROOT / "content" / "private.json"
PRIVATE_OUT = ROOT / "private" / "Talha_Bilal_CV.pdf"
FONTS = ROOT / "scripts" / "assets" / "fonts"

FONT = "Plex"
INK = (17, 24, 39)        # body text
MUTED = (90, 98, 112)     # dates, secondary lines
ACCENT = (30, 64, 110)    # name, headings, rules

BULLET_INDENT = 4         # mm from margin to bullet text


def load_content() -> dict:
    with CONTENT.open(encoding="utf-8") as f:
        return json.load(f)


def load_phone() -> str:
    phone = os.environ.get("CV_PHONE", "").strip()
    if not phone and PRIVATE_CONTENT.exists():
        with PRIVATE_CONTENT.open(encoding="utf-8") as f:
            phone = str(json.load(f).get("phone", "")).strip()
    if not phone:
        raise SystemExit(
            f"Private CV needs a phone number: create {PRIVATE_CONTENT.relative_to(ROOT)} "
            'with {"phone": "+92..."} or set CV_PHONE.'
        )
    return phone


class CV(FPDF):
    def setup_fonts(self):
        self.add_font(FONT, "", str(FONTS / "IBMPlexSans-Regular.ttf"))
        self.add_font(FONT, "B", str(FONTS / "IBMPlexSans-Bold.ttf"))
        self.add_font(FONT, "I", str(FONTS / "IBMPlexSans-Italic.ttf"))
        self.add_font(f"{FONT}Semi", "", str(FONTS / "IBMPlexSans-SemiBold.ttf"))

    @property
    def content_width(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def color(self, rgb):
        self.set_text_color(*rgb)

    def header_block(self, data: dict):
        site = data["site"]
        cv = data["cv"]

        self.set_font(FONT, "B", 22)
        self.color(ACCENT)
        self.cell(0, 10, site["name"], new_x="LMARGIN", new_y="NEXT")

        self.set_font(f"{FONT}Semi", "", 11.5)
        self.color(INK)
        self.cell(0, 6, site["role"], new_x="LMARGIN", new_y="NEXT")

        self.set_font(FONT, "", 9.5)
        self.color(MUTED)
        self.cell(0, 5, cv["tagline"], new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

        self.set_font(FONT, "", 8.8)
        self.color(INK)
        self.multi_cell(0, 4.5, "  \u00b7  ".join(cv["contactLines"]), align="L",
                        new_x="LMARGIN", new_y="NEXT")
        if cv.get("availabilityLine"):
            self.color(MUTED)
            self.multi_cell(0, 4.5, cv["availabilityLine"], align="L", new_x="LMARGIN", new_y="NEXT")

        self.ln(2.5)
        self.set_font(FONT, "", 9.5)
        self.color(INK)
        self.multi_cell(0, 4.6, cv.get("summaryShort") or data["summary"], align="L",
                        new_x="LMARGIN", new_y="NEXT")

    def section(self, title: str):
        self.ln(2.6)
        self.set_font(FONT, "B", 10)
        self.color(ACCENT)
        self.set_char_spacing(1.2)
        self.cell(0, 5.5, title.upper(), new_x="LMARGIN", new_y="NEXT")
        self.set_char_spacing(0)
        y = self.get_y() + 0.4
        self.set_draw_color(*ACCENT)
        self.set_line_width(0.3)
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(1.8)
        self.color(INK)

    def bullets(self, items: list[str], bold_lead: bool = False):
        self.set_font(FONT, "", 9.5)
        self.color(INK)
        left = self.l_margin
        for item in items:
            y = self.get_y()
            self.set_xy(left + 1, y)
            self.cell(BULLET_INDENT - 1, 4.7, "\u2022")
            self.set_left_margin(left + BULLET_INDENT)
            self.set_xy(left + BULLET_INDENT, y)
            text = item
            if bold_lead and " - " in item:
                lead, rest = item.split(" - ", 1)
                text = f"**{lead}** \u2013 {rest}"
            self.multi_cell(0, 4.6, text, align="L", markdown=bold_lead,
                            new_x="LMARGIN", new_y="NEXT")
            self.set_left_margin(left)
            self.ln(0.4)

    def labeled_lines(self, rows: list[tuple[str, str]], label_width: float = 38):
        left = self.l_margin
        for label, text in rows:
            y = self.get_y()
            self.set_xy(left, y)
            self.set_font(f"{FONT}Semi", "", 9.5)
            self.color(INK)
            self.cell(label_width, 4.7, label)
            self.set_left_margin(left + label_width)
            self.set_xy(left + label_width, y)
            self.set_font(FONT, "", 9.5)
            self.multi_cell(0, 4.7, text, align="L", new_x="LMARGIN", new_y="NEXT")
            self.set_left_margin(left)
            self.ln(0.5)

    def job_header(self, job: dict):
        self.set_font(FONT, "B", 10.5)
        self.color(INK)
        y = self.get_y()
        self.cell(0, 5.5, job["title"])
        self.set_font(FONT, "", 9.5)
        self.color(MUTED)
        self.set_xy(self.l_margin, y)
        self.cell(0, 5.5, job["period"], align="R", new_x="LMARGIN", new_y="NEXT")

        self.set_font(f"{FONT}Semi", "", 9.5)
        self.color(ACCENT)
        company = job["company"]
        self.cell(self.get_string_width(company) + 1, 5, company)
        if job.get("industry"):
            self.set_font(FONT, "I", 9.5)
            self.color(MUTED)
            self.cell(0, 5, f"  \u00b7  {job['industry']}")
        self.ln(6)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--private", action="store_true",
                        help="include the phone number and write to private/ (not published)")
    args = parser.parse_args()

    data = load_content()
    edu = data["education"]
    out = OUT
    if args.private:
        lines = data["cv"]["contactLines"]
        lines.insert(1, load_phone())  # after the email
        out = PRIVATE_OUT

    pdf = CV(format="A4")
    pdf.set_margins(16, 13, 16)
    pdf.set_auto_page_break(auto=True, margin=10)
    pdf.setup_fonts()
    pdf.set_title(f"{data['site']['name']} - CV")
    pdf.set_author(data["site"]["name"])
    pdf.add_page()
    pdf.header_block(data)

    key_strengths = data.get("cv", {}).get("keyStrengths")
    if key_strengths:
        pdf.section("Key strengths")
        pdf.bullets(key_strengths, bold_lead=True)

    pdf.section("Experience")
    for i, job in enumerate(data["experience"]):
        if i:
            pdf.ln(1)
        pdf.job_header(job)
        pdf.bullets(job["bullets"])

    pdf.section("Skills")
    pdf.labeled_lines([(g["label"], ", ".join(g["items"])) for g in data["skillGroups"]])

    # Projects and case studies stay on the website; the PDF covers them
    # in the Experience bullets so the resume fits on one page.

    pdf.section("Education")
    pdf.set_font(f"{FONT}Semi", "", 9.5)
    pdf.cell(pdf.get_string_width(edu["degree"]) + 1, 5, edu["degree"])
    pdf.set_font(FONT, "", 9.5)
    pdf.color(MUTED)
    pdf.cell(0, 5, f"  \u00b7  {edu['school']}, {edu['year']}", new_x="LMARGIN", new_y="NEXT")

    if pdf.page_no() > 1:
        print(f"WARNING: CV runs to {pdf.page_no()} pages")

    out.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
