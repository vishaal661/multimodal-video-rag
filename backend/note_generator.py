import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

def draw_handwritten_diagram(draw, start_y: int, width: int, diagram_nodes: list, ink_blue, heading_ink, font):
    """Video content-kku etha maadhiri hand-drawn boxes & arrows diagram varaiyum."""
    if not diagram_nodes or len(diagram_nodes) < 2:
        return start_y

    draw.text((135, start_y), "3. Concept / Flow Diagram:", fill=heading_ink, font=font)
    y = start_y + 45

    box_w = 210
    box_h = 65
    gap = 45
    nodes = diagram_nodes[:3]  # Clean-aa 3 connected blocks fit aagum
    total_w = len(nodes) * box_w + (len(nodes) - 1) * gap
    start_x = 135 + max(0, (width - 180 - total_w) // 2)

    for idx, label in enumerate(nodes):
        x1 = start_x + idx * (box_w + gap)
        y1 = y
        x2 = x1 + box_w
        y2 = y1 + box_h

        # Hand-drawn double-stroke box
        draw.rectangle([x1, y1, x2, y2], outline=ink_blue, width=3, fill=(245, 248, 255))
        draw.rectangle([x1 + 3, y1 + 3, x2 - 3, y2 - 3], outline=(120, 150, 210), width=1)

        # Wrap text inside box
        wrapped = textwrap.wrap(label.strip(), width=18)[:2]
        text_y = y1 + (18 if len(wrapped) == 1 else 10)
        for wline in wrapped:
            draw.text((x1 + 12, text_y), wline, fill=ink_blue, font=font)
            text_y += 22

        # Arrow to next box
        if idx < len(nodes) - 1:
            ax1 = x2 + 6
            ax2 = x2 + gap - 6
            ay = y1 + box_h // 2
            draw.line([(ax1, ay), (ax2, ay)], fill=(180, 40, 50), width=3)
            draw.polygon([(ax2, ay), (ax2 - 10, ay - 6), (ax2 - 10, ay + 6)], fill=(180, 40, 50))

    return y + box_h + 35

def create_handwritten_note(video_id: str, note_data: dict, language: str = "english", output_dir: str = "data/notes") -> str:
    """Definition, Key Features, Diagram, Explanation-oda ruled notebook page create pannum."""
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{video_id}_{language}_notes.png")

    definition_lines = textwrap.wrap(note_data.get("definition", ""), width=66)
    features = note_data.get("key_features", [])
    diagram_nodes = note_data.get("diagram_nodes", [])
    explanation_lines = textwrap.wrap(note_data.get("explanation", ""), width=66)

    feature_wrapped = []
    for feat in features:
        wrapped = textwrap.wrap(f"- {feat}", width=64)
        feature_wrapped.extend(wrapped)

    # Calculate dynamic page height
    line_h = 38
    diagram_space = 155 if len(diagram_nodes) >= 2 else 0
    total_lines = 4 + len(definition_lines) + len(feature_wrapped) + len(explanation_lines) + 8
    width = 1020
    height = max(1050, 140 + total_lines * line_h + diagram_space)

    # Cream notebook paper
    img = Image.new("RGB", (width, height), color=(253, 251, 244))
    draw = ImageDraw.Draw(img)

    # Horizontal blue ruled lines
    for y in range(130, height - 40, line_h):
        draw.line([(40, y), (width - 40, y)], fill=(208, 224, 240), width=2)

    # Double red margin line
    draw.line([(110, 0), (110, height)], fill=(235, 130, 130), width=2)
    draw.line([(116, 0), (116, height)], fill=(235, 130, 130), width=1)

    # Handwriting fonts
    font_candidates = [
        "C:/Windows/Fonts/segoepr.ttf",
        "C:/Windows/Fonts/inkfree.ttf",
        "C:/Windows/Fonts/comic.ttf",
    ]
    title_font = ImageFont.load_default()
    heading_font = ImageFont.load_default()
    body_font = ImageFont.load_default()
    small_font = ImageFont.load_default()

    for fpath in font_candidates:
        if os.path.exists(fpath):
            title_font = ImageFont.truetype(fpath, 28)
            heading_font = ImageFont.truetype(fpath, 22)
            body_font = ImageFont.truetype(fpath, 20)
            small_font = ImageFont.truetype(fpath, 17)
            break

    ink_blue = (22, 48, 115)
    heading_green = (15, 105, 75)
    title_red = (165, 30, 45)

    # Header
    lang_badge = "ENGLISH" if language == "english" else "TANGLISH"
    title_text = f"{note_data.get('title', video_id)} ({lang_badge} NOTES)"
    draw.text((135, 50), title_text[:52], fill=title_red, font=title_font)
    draw.line([(135, 92), (width - 60, 92)], fill=title_red, width=2)

    y = 135

    # 1. Definition
    draw.text((135, y), "1. Definition:", fill=heading_green, font=heading_font)
    y += line_h
    for line in definition_lines:
        draw.text((145, y), line, fill=ink_blue, font=body_font)
        y += line_h

    y += 12

    # 2. Key Features
    draw.text((135, y), "2. Key Features:", fill=heading_green, font=heading_font)
    y += line_h
    for line in feature_wrapped:
        draw.text((145, y), line, fill=ink_blue, font=body_font)
        y += line_h

    y += 12

    # 3. Diagram (drawn directly from video flow/architecture)
    if len(diagram_nodes) >= 2:
        y = draw_handwritten_diagram(draw, y, width, diagram_nodes, ink_blue, heading_green, small_font)

    # 4. Explanation
    draw.text((135, y), "4. Explanation:", fill=heading_green, font=heading_font)
    y += line_h
    for line in explanation_lines:
        draw.text((145, y), line, fill=ink_blue, font=body_font)
        y += line_h

    img.save(output_path)
    return output_path