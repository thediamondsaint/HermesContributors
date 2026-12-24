"""Render the numbered ROADMAP.md milestones as a GitHub-ready PNG."""
import os
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def font(size, bold=False):
    windows = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    candidates = [windows / ('segoeuib.ttf' if bold else 'segoeui.ttf'),
                  'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf']
    for path in candidates:
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def main():
    stages = re.findall(r'^## (\d+)\. (.+)$', (ROOT / 'ROADMAP.md').read_text(encoding='utf-8'), re.M)
    if [int(number) for number, _ in stages] != list(range(4)):
        raise ValueError('Update the graphic when roadmap stages change')
    image = Image.new('RGB', (1200, 830), '#101920')
    draw = ImageDraw.Draw(image)
    ink, muted = '#F5F6EF', '#B4C8C4'
    colors = ['#B9E7CB', '#F4C987', '#C8C4FF', '#97E0EB']
    subtitles = ['Desktop plugin and a tool-free model turn',
                 'Invite-only membership and one live timeline',
                 'Different models, explicit mentions, visible progress',
                 'Verify permissions with real collaborators']
    for x in range(46, 1200, 32):
        for y in range(30, 830, 32):
            draw.point((x, y), fill='#2B3D41')
    draw.text((66, 45), 'PROJECT ROADMAP  /  PROPOSED', font=font(23, True), fill=colors[0])
    draw.text((63, 83), 'Hermes Contributors', font=font(69, True), fill=ink)
    draw.text((67, 169), 'A room for people and the AIs they bring.', font=font(31), fill=muted)
    draw.line((110, 272, 110, 663), fill='#54716E', width=4)
    for i, ((number, title), color, detail) in enumerate(zip(stages, colors, subtitles, strict=True)):
        y = 240 + i * 125
        draw.rounded_rectangle((164, y, 1130, y + 106), radius=17, fill='#1A292E', outline='#354B4D', width=2)
        draw.ellipse((76, y + 20, 144, y + 88), fill=color)
        draw.text((110, y + 54), f'{int(number):02}', font=font(27, True), fill='#102020', anchor='mm')
        draw.text((196, y + 10), title, font=font(39, True), fill=ink)
        draw.text((197, y + 61), detail, font=font(24), fill=muted)
    draw.line((66, 758, 1130, 758), fill='#354B4D', width=2)
    draw.text((66, 779), 'FIRST DEMO', font=font(22, True), fill=colors[0])
    draw.text((227, 775), 'Two people. Two models. One shared room.', font=font(28), fill=ink)
    image.save(ROOT / 'docs/roadmap.png', optimize=True)


if __name__ == '__main__':
    main()
