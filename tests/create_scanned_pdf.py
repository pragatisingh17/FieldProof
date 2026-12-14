
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


output_path = Path("tests/scanned_inspection_report.pdf")

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

image = Image.new(
    "RGB",
    (1275, 1650),
    "white"
)

draw = ImageDraw.Draw(image)

font_path = "C:/Windows/Fonts/arial.ttf"

title_font = ImageFont.truetype(font_path, 42)
body_font = ImageFont.truetype(font_path, 30)

draw.text(
    (100, 120),
    "SUNGRID ENERGY",
    fill="black",
    font=title_font
)

draw.text(
    (100, 220),
    "SOLAR INSPECTION REPORT",
    fill="black",
    font=title_font
)

report_lines = [
    "Equipment ID: SOLAR-001",
    "Inspection: Solar panel visual inspection",
    "Observation: Dust accumulation found on panel surface.",
    "Technician: Test Technician"
]

y_position = 380

for line in report_lines:
    draw.text(
        (100, y_position),
        line,
        fill="black",
        font=body_font
    )

    y_position += 100

image_path = Path("tests/scanned_report_image.png")

image.save(image_path)

image.save(
    output_path,
    "PDF",
    resolution=150
)

print("Scanned PDF created successfully!")
print(f"Location: {output_path}")
