#!/usr/bin/env python3
"""Regenerate every skill market icon (<slug>/assets/avatar.png).

Each icon is drawn from a shared lineArt kit (see kit section): warm-grey
background, ink outline, flat fill in the colour of the skill's market
category. Needs: pip install cairosvg
Usage: python3 scripts/gen_icons.py [--svg-dir DIR]   (default: write the PNGs)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# ---- shared drawing kit (same in both repos) -------------------------------
# Style derived from nano-workos dashboard/public/avatars/*.png (lineArt set):
# 512x512, warm-grey #f9f9f9 flat background, near-black ink outline with round
# caps/joins, flat colour fills, soft blush cheeks, one prop per picture.
INK = "#141414"
BG = "#f9f9f9"
BLUSH = "#f2b9ae"
SKIN = "#fffdfa"
SW = 8


def _mix(hex_a, hex_b, t):
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % round(x + (y - x) * t) for x, y in zip(a, b))


def tint(color, t=0.62):
    return _mix(color, "#ffffff", t)


def shade(color, t=0.22):
    return _mix(color, "#000000", t)


def P(d, fill="none", sw=SW, stroke=INK, extra=""):
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" %s/>' % (d, fill, stroke, sw, extra)


def R(x, y, w, h, r=14, fill="#fff", sw=SW, stroke=INK, extra=""):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" %s/>' % (x, y, w, h, r, fill, stroke, sw, extra)


def C(cx, cy, r, fill="#fff", sw=SW, stroke=INK, extra=""):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (cx, cy, r, fill, stroke, sw, extra)


def E(cx, cy, rx, ry, fill="#fff", sw=SW, stroke=INK, extra=""):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" stroke="%s" stroke-width="%s" %s/>' % (cx, cy, rx, ry, fill, stroke, sw, extra)


def L(x1, y1, x2, y2, sw=SW, stroke=INK):
    return P("M%s %sL%s %s" % (x1, y1, x2, y2), "none", sw, stroke)


def G(body, transform=""):
    return '<g transform="%s">%s</g>' % (transform, body) if transform else "<g>%s</g>" % body


def sparkle(cx, cy, r, fill="#fff", sw=SW - 1):
    d = "M%s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sZ" % (
        cx, cy - r, cx, cy, cx + r, cy, cx, cy, cx, cy + r, cx, cy, cx - r, cy, cx, cy, cx, cy - r)
    return P(d, fill, sw)


def svg_doc(body):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><rect width="512" height="512" fill="%s"/>%s</svg>' % (BG, body)


def render_png(svg, path, size=512):
    import cairosvg  # pip install cairosvg
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(path), output_width=size, output_height=size)


def term(x, y, w, h, fill):
    return (R(x, y, w, h, 18, fill) + L(x, y + 36, x + w, y + 36, SW - 2)
            + C(x + 24, y + 18, 5, INK, 0) + C(x + 42, y + 18, 5, INK, 0)
            + P("M%d %dl24 17l-24 17" % (x + 28, y + 62), "none", SW) + L(x + 66, y + 96, x + 112, y + 96))


def g_agent_relay(a):
    return (term(66, 190, 214, 150, a) + term(232, 250, 214, 150, "#e8cfa6")
            + P("M140 150Q256 50 368 170", "none", SW) + P("M334 160L370 174L376 134", "none", SW))


def g_ai_native_repo(a):
    back = P("M84 150H196L226 188H416a16 16 0 0 1 16 16V386a16 16 0 0 1-16 16H96a16 16 0 0 1-16-16V164a16 16 0 0 1 4-14Z", "#e8cfa6")
    front = P("M80 230a16 16 0 0 1 16-16H416a16 16 0 0 1 16 16V386a16 16 0 0 1-16 16H96a16 16 0 0 1-16-16Z", a)
    return back + front + sparkle(240, 312, 56) + sparkle(350, 262, 24, "#fff") + sparkle(340, 358, 16, "#fff")


def g_bms_create_ims(a):
    def unit(y):
        return (R(96, y, 320, 92, 18, "#fff") + C(140, y + 46, 11, a, SW - 2)
                + L(190, y + 46, 330, y + 46, SW - 2) + C(372, y + 46, 11, "#e8cfa6", SW - 2))
    return unit(80) + unit(188) + L(256, 280, 256, 312) + C(256, 390, 70, "#e8cfa6") + C(256, 390, 22, "#fff") + P("M200 345A70 70 0 0 1 256 320", "none", 6, "#fff") + P("M96 320h0", "none", 0)


def g_explainers(a):
    win = R(76, 96, 360, 320, 22, "#fff") + P("M76 150V118a22 22 0 0 1 22-22H414a22 22 0 0 1 22 22V150Z", a)
    dots = C(106, 123, 6, "#fff", 0) + C(128, 123, 6, "#fff", 0) + C(150, 123, 6, "#fff", 0)
    lines = P("M256 266V292M256 292H166V300M256 292H346V300", "none", SW - 1)
    return (win + dots + R(206, 176, 100, 62, 14, tint(a, 0.55)) + lines + R(116, 300, 100, 62, 14, "#e8cfa6")
            + R(296, 300, 100, 62, 14, "#fff") + L(236, 207, 276, 207, SW - 2))


def g_dl_course(a):
    xs = [130, 256, 382]
    ys = [[250, 320, 390], [215, 285, 355, 425], [250, 320, 390]]
    ys = [[262, 332, 402][:], [227, 297, 367, 437][:], [262, 332, 402]]
    edges = ""
    for i in range(2):
        for y1 in ys[i]:
            for y2 in ys[i + 1]:
                edges += L(xs[i], y1 - 40, xs[i + 1], y2 - 40, 3)
    nodes = ""
    for i, col in enumerate(ys):
        for y in col:
            nodes += C(xs[i], y - 40, 22, [a, "#fff", "#e8cfa6"][i])
    cap = P("M256 70L376 118L256 166L136 118Z", a) + P("M196 142V184Q256 214 316 184V142", "#fff") + L(376, 118, 376, 176) + C(376, 184, 8, "#e8cfa6", SW - 2)
    return edges + nodes + cap


def g_deepseek(a):
    body = P("M72 286C72 214 140 168 232 172C306 176 346 206 372 246C380 210 400 184 438 168C446 214 430 258 404 290C366 346 290 388 196 372C118 360 72 334 72 286Z", a)
    belly = P("M92 318C130 360 220 384 300 352C340 336 372 312 392 290C340 326 230 340 92 318Z", tint(a, 0.7), SW - 2)
    spout = P("M206 170C206 134 190 116 168 104M226 170C226 130 246 112 270 104", "none", SW - 1)
    return spout + body + belly + C(142, 262, 9, INK, 0) + P("M92 296C112 306 134 308 152 304", "none", SW - 2) + E(180, 296, 20, 12, BLUSH, 0, "none", 'opacity=".9"')


def g_dify(a):
    def node(x, y, fill):
        return R(x, y, 124, 66, 18, fill) + L(x + 30, y + 33, x + 94, y + 33, SW - 2)
    lines = (P("M256 156V190M256 190H156V224M256 190H356V224", "none", SW - 1)
             + P("M156 290V328H256V358M356 290V328H256", "none", SW - 1))
    return lines + node(194, 90, a) + node(94, 224, "#fff") + node(294, 224, "#e8cfa6") + node(194, 358, tint(a, 0.5))


def g_dl_lesson(a):
    scr = R(72, 100, 368, 240, 24, "#fff") + R(96, 124, 320, 192, 12, a)
    play = P("M232 178L232 262L300 220Z", "#fff")
    stand = P("M226 340L214 396H298L286 340", "#e8cfa6") + L(176, 396, 336, 396)
    cap = P("M396 62L468 90L396 118L324 90Z", "#141414", SW - 2) + P("M358 108V134Q396 154 434 134V108", "#fff", SW - 2) + L(468, 90, 468, 132, SW - 2)
    return scr + play + stand + cap


def g_exam(a):
    paper = P("M130 82H312L384 154V414a14 14 0 0 1-14 14H130a14 14 0 0 1-14-14V96a14 14 0 0 1 14-14Z", "#fff") + P("M312 82V154H384", "#e8cfa6")
    rows = ""
    for i, y in enumerate([190, 252, 314]):
        rows += R(156, y, 30, 30, 8, "#fff", SW - 2) + L(212, y + 15, 330, y + 15, SW - 2)
        rows += P("M162 %dl8 9l14-17" % (y + 16), "none", SW - 1, a) if i != 2 else ""
    badge = C(372, 372, 62, a) + P("M372 340V396M350 376L372 398L394 376", "none", SW + 1, "#fff")
    return paper + rows + badge


def g_gerber(a):
    board = R(72, 110, 368, 262, 26, a)
    tr = "#eaf6ec"
    traces = (P("M110 160H210V230M110 330H190L230 290M402 150H330L300 190M402 330H320V270", "none", 5, tr)
              + C(110, 160, 9, tr, 0) + C(110, 330, 9, tr, 0) + C(402, 150, 9, tr, 0) + C(402, 330, 9, tr, 0))
    chip = R(210, 190, 110, 100, 12, INK) + "".join(L(x, 178, x, 190, 5, tr) + L(x, 290, x, 302, 5, tr) for x in (232, 265, 298))
    lens = C(350, 340, 62, "#fff") + C(350, 340, 40, tint(a, 0.7), 4) + L(396, 388, 440, 436, SW + 4)
    return board + traces + chip + lens


def g_esm_api(a):
    cloud = P("M148 380C94 380 70 334 92 296C106 268 136 260 162 266C170 210 216 170 270 180C324 172 366 214 364 258C404 252 438 288 426 330C418 362 392 380 364 380Z", tint(a, 0.55))
    br = (P("M236 236Q208 236 208 264V282Q208 296 190 302Q208 308 208 322V340Q208 368 236 368", "none", SW + 1)
          + P("M290 236Q318 236 318 264V282Q318 296 336 302Q318 308 318 322V340Q318 368 290 368", "none", SW + 1))
    return cloud + br + C(263, 302, 8, a, SW - 3)


def g_motion(a):
    base = R(88, 236, 336, 190, 20, a) + P("M232 296V366L292 331Z", "#fff")
    arm = (R(88, 168, 336, 56, 12, "#fff"))
    stripes = "".join(P("M%d 168L%d 224" % (x, x - 24), "none", 14) for x in (150, 220, 290, 360))
    arm_g = G(arm + stripes, "rotate(-9 88 224)")
    return base + arm_g + sparkle(420, 120, 28, "#e8cfa6") + sparkle(110, 118, 16, "#fff")


def g_context(a):
    bars = "".join(R(150, y, 212, 36, 14, f) for y, f in ((218, "#fff"), (262, "#e8cfa6"), (306, "#fff")))
    top = P("M256 76V170M216 138L256 178L296 138", "none", SW + 2) + R(120, 176, 272, 30, 12, a)
    bot = P("M256 436V342M216 374L256 334L296 374", "none", SW + 2) + R(120, 322, 272, 30, 12, a)
    return bars + top + bot


def g_marketing(a):
    bars = R(110, 290, 76, 120, 12, "#e8cfa6") + R(218, 220, 76, 190, 12, "#fff") + R(326, 150, 76, 260, 12, a)
    arrow = P("M96 240L190 160L250 190L392 86", "none", SW + 1) + P("M340 80L398 82L396 140", "none", SW + 1)
    return bars + arrow


def g_ponytail(a):
    stairs = P("M86 408V344H170V280H254V216H338V152H426V408Z", tint(a, 0.55))
    steps = P("M86 344H170V280H254V216H338V152H426", "none", SW) + P("M170 344V408M254 280V408M338 216V408", "none", SW - 2)
    flag = L(382, 152, 382, 78) + P("M382 78L446 98L382 120Z", a)
    code = P("M120 386L100 368L120 350M152 350L172 368L152 386", "none", SW - 1, INK)
    return stairs + steps + flag + code + sparkle(150, 190, 26, "#fff")


def g_ruflo(a):
    import math
    r = 56
    dx, dy = math.sqrt(3) * r, 1.5 * r
    cells = [(0, 0, a), (dx, 0, "#e8cfa6"), (dx / 2, dy, "#fff"), (-dx / 2, dy, tint(a, 0.55)), (dx * 1.5, dy, tint(a, 0.55)), (-dx, 0, "#fff")]
    cx0, cy0 = 256, 222
    out = ""
    for ox, oy, f in cells:
        pts = " ".join("%.1f,%.1f" % (cx0 + ox + (r - 2) * math.cos(math.radians(60 * k - 30)), cy0 + oy + (r - 2) * math.sin(math.radians(60 * k - 30))) for k in range(6))
        out += '<polygon points="%s" fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round"/>' % (pts, f, INK, SW)
    bee = E(256, 222, 20, 15, "#f7d154", SW - 2) + L(250, 209, 250, 235, 4) + L(262, 209, 262, 235, 4) + E(244, 202, 8, 5, "#fff", 3) + E(268, 202, 8, 5, "#fff", 3)
    return out + bee


def g_teamai(a):
    def person(cx, cy, f):
        return P("M%d %dQ%d %d %d %d" % (cx - 40, cy + 80, cx, cy + 20, cx + 40, cy + 80), f) + C(cx, cy, 26, "#fff")
    db = (P("M140 290V390C140 424 192 442 256 442S372 424 372 390V290", a) + E(256, 290, 116, 38, tint(a, 0.55))
          + P("M140 340C140 372 192 390 256 390S372 372 372 340", "none", SW - 2))
    return db + person(150, 100, "#e8cfa6") + person(256, 74, "#fff") + person(362, 100, "#e8cfa6") + P("M256 200V244M236 226L256 248L276 226", "none", SW)


def g_ocr(a):
    page = R(92, 76, 262, 330, 20, "#fff")
    code = (P("M140 140L116 168L140 196", "none", SW) + P("M300 140L324 168L300 196", "none", SW) + L(226, 134, 212, 202, SW - 1)
            + L(124, 246, 240, 246, SW - 2, a) + L(124, 284, 300, 284, SW - 2) + L(124, 322, 200, 322, SW - 2, a))
    lens = C(350, 340, 70, "#fff") + C(350, 340, 48, tint(a, 0.6), 4) + P("M326 340L344 358L376 322", "none", SW + 1) + L(402, 392, 440, 432, SW + 4)
    return page + code + lens


def g_pstack(a):
    import math
    def layer(cy, top, side):
        w, h, t = 150, 76, 36
        d_top = "M256 %d L%d %d L256 %d L%d %d Z" % (cy - h, 256 + w, cy, cy + h, 256 - w, cy)
        d_left = "M%d %d L256 %d V%d L%d %d Z" % (256 - w, cy, cy + h, cy + h + t, 256 - w, cy + t)
        d_right = "M%d %d L256 %d V%d L%d %d Z" % (256 + w, cy, cy + h, cy + h + t, 256 + w, cy + t)
        return P(d_left, side) + P(d_right, shade(side, 0.12)) + P(d_top, top)
    return layer(344, "#f2e2c4", "#e8cfa6") + layer(262, tint(a, 0.5), tint(a, 0.15)) + layer(180, a, shade(a, 0.1)) + P("M222 176l24 24l44-48", "none", SW + 2, "#fff")


def g_qwen(a):
    pins = ""
    for p in (176, 256, 336):
        pins += L(p, 100, p, 132) + L(p, 380, p, 412) + L(100, p, 132, p) + L(380, p, 412, p)
    chip = R(132, 132, 248, 248, 30, a)
    q = C(246, 246, 66, "#fff") + C(246, 246, 34, a, SW) + G(R(268, 268, 34, 52, 14, "#fff"), "rotate(-45 285 285)")
    return pins + chip + q


def g_sg(a):
    shield = P("M256 76L408 128V250C408 332 346 392 256 438C166 392 104 332 104 250V128Z", a)
    inner = P("M256 112L374 152V250C374 312 328 358 256 396C184 358 138 312 138 250V152Z", tint(a, 0.4), SW - 3)
    lock = R(206, 240, 100, 84, 16, "#fff") + P("M222 240V214a34 34 0 0 1 68 0V240", "none", SW) + C(256, 282, 10, INK, 0) + L(256, 286, 256, 304, 6)
    return shield + inner + lock


def g_streamline(a):
    hull = P("M96 322H416L366 386H146Z", "#e8cfa6")
    mast = L(250, 104, 250, 322)
    s1 = P("M240 122V306H130Z", "#fff")
    s2 = P("M262 150V306H372Z", a)
    wave = P("M80 422q27-28 54 0t54 0t54 0t54 0t54 0t54 0", "none", SW, a) + P("M96 452q27-22 54 0t54 0t54 0t54 0t54 0", "none", SW - 2)
    return hull + mast + s1 + s2 + L(250, 104, 250, 90) + P("M250 90L292 80L250 70Z", "#f7d154", SW - 2) + wave


def g_video(a):
    reels = C(150, 136, 56) + C(150, 136, 14, a, SW - 2) + C(274, 136, 56) + C(274, 136, 14, a, SW - 2)
    body = R(84, 196, 250, 190, 26, a) + C(130, 252, 14, "#fff", SW - 2) + R(130, 318, 160, 22, 8, tint(a, 0.5), SW - 2)
    lens = P("M334 262L440 204V380L334 322Z", "#e8cfa6")
    return reels + body + lens


# slug -> (glyph function, accent colour). Accent = category colour.
CAT = {
    "developer-tools": "#4a78c2", "cloud-infra": "#3d9a94", "visualization": "#8a6cc4",
    "education": "#e0a63c", "ai-infra": "#4d5bb0", "data-collection": "#6aa84f",
    "hardware": "#3f8f5a", "video": "#e0705a", "marketing": "#e58a4a",
}
GLYPHS = {
    "agent-relay": g_agent_relay, "ai-native-repo": g_ai_native_repo, "bms-create-ims": g_bms_create_ims,
    "creating-architecture-web-explainers": g_explainers, "deeplearning-ai-course-pipeline": g_dl_course,
    "deepseek-v4-ascend": g_deepseek, "dify": g_dify, "dl-ai-lesson": g_dl_lesson,
    "exam4ksb-extract": g_exam, "gerber-pcb-inspect": g_gerber, "get-esm-api": g_esm_api,
    "motion-showreel": g_motion, "oh-context-mode": g_context, "oh-marketing-growth": g_marketing,
    "oh-ponytail": g_ponytail, "oh-ruflo": g_ruflo, "oh-teamai": g_teamai, "open-code-review": g_ocr,
    "pstack": g_pstack, "qwen35-ascend-mindie": g_qwen, "sg-policy-deploy": g_sg,
    "streamline": g_streamline, "video": g_video,
}


def icon_svg(slug, category):
    return svg_doc(GLYPHS[slug](CAT[category]))


def main():
    svg_dir = Path(sys.argv[sys.argv.index("--svg-dir") + 1]) if "--svg-dir" in sys.argv else None
    done = 0
    for market in sorted(ROOT.glob("*/market.json")):
        slug = market.parent.name
        data = json.loads(market.read_text(encoding="utf-8"))
        if slug not in GLYPHS:
            print("no glyph for", slug, file=sys.stderr)
            return 1
        svg = icon_svg(slug, data["category"])
        if svg_dir:
            svg_dir.mkdir(parents=True, exist_ok=True)
            (svg_dir / (slug + ".svg")).write_text(svg, encoding="utf-8")
        rel = data.get("avatar") or "assets/avatar.png"
        out = market.parent / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        render_png(svg, out)
        done += 1
    print("wrote %d icons" % done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
