"""Build the gemini-search-agent demo video end-to-end."""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
FG = "#0f172a"
FG_MUTED = "#475569"
ACCENT = "#f59e0b"   # amber-500 (Elastic-ish yellow)
ACCENT_2 = "#16a34a"
BG = "#ffffff"
PANEL = "#f8fafc"
CODE_BG = "#0f172a"
CODE_FG = "#e2e8f0"

SF = "/System/Library/Fonts/SFNS.ttf"
SFI = "/System/Library/Fonts/SFNSItalic.ttf"
MONO = "/System/Library/Fonts/SFNSMono.ttf"
if not Path(MONO).exists():
    MONO = "/System/Library/Fonts/Menlo.ttc"


def font(size, mono=False, italic=False):
    path = MONO if mono else (SFI if italic else SF)
    return ImageFont.truetype(path, size)


@dataclass
class Slide:
    name: str
    narration: str
    draw: callable


def base(img, d, title=None, eyebrow=None):
    d.rectangle([(0, H - 56), (W, H)], fill=PANEL)
    d.text((48, H - 44), "gemini-search-agent", font=font(22), fill=FG)
    d.text((W - 640, H - 44), "github.com/MukundaKatta/gemini-search-agent", font=font(22), fill=FG_MUTED)
    if eyebrow:
        d.text((96, 80), eyebrow.upper(), font=font(26), fill=ACCENT)
    if title:
        d.text((96, 130), title, font=font(72), fill=FG)
        d.rectangle([(96, 230), (220, 236)], fill=ACCENT)


def draw_title(img, d):
    d.rectangle([(0, 0), (W, H)], fill=BG)
    d.rectangle([(0, H - 56), (W, H)], fill=PANEL)
    d.text((48, H - 44), "github.com/MukundaKatta/gemini-search-agent", font=font(22), fill=FG_MUTED)
    d.text((W - 270, H - 44), "Apache 2.0", font=font(22), fill=FG_MUTED)
    d.text((96, 300), "gemini-search-agent", font=font(110), fill=FG)
    d.rectangle([(96, 450), (340, 460)], fill=ACCENT)
    d.text((96, 500), "Natural-language Elasticsearch queries", font=font(46), fill=FG_MUTED)
    d.text((96, 560), "via Gemini + the Elastic MCP server.", font=font(46), fill=FG_MUTED)
    d.text((96, 740), "Google Cloud Rapid Agent Hackathon,", font=font(32), fill=FG)
    d.text((96, 785), "Elastic partner track.", font=font(32), fill=FG)


def draw_problem(img, d):
    base(img, d, title="The setup", eyebrow="Why this agent")
    lines = [
        "It's 11pm. Someone pages you:",
        "  'why is checkout slow?'",
        "",
        "You open Kibana, recall the index name,",
        "fight with field names, write a bool / must / range,",
        "discover the wrong field, fix it, run again,",
        "scroll through hits, count errors by hand.",
        "",
        "Twenty minutes gone.",
        "Or: ask the agent in plain English.",
    ]
    y = 290
    for line in lines:
        col = FG if line and not line.startswith("  ") else FG_MUTED
        d.text((96, y), line, font=font(34), fill=col)
        y += 56


def draw_architecture(img, d):
    base(img, d, title="How it works", eyebrow="Architecture")
    box_w = 380
    boxes = [
        ("User question",   "ERROR count?",                ACCENT),
        ("ADK LlmAgent",    "Gemini 2.5 on Vertex AI",     FG),
        ("Elastic MCP",     "list_indices, search, ...",   ACCENT_2),
    ]
    x = (W - 3 * box_w - 100) // 2
    for label, sub, color in boxes:
        d.rounded_rectangle([(x, 360), (x + box_w, 490)], radius=14, outline=color, width=4, fill=BG)
        d.text((x + 24, 380), label, font=font(32), fill=FG)
        d.text((x + 24, 430), sub, font=font(22), fill=FG_MUTED)
        x += box_w + 50
    a1 = ((W - 3 * box_w - 100) // 2) + box_w + 6
    a2 = a1 + box_w + 50
    d.text((a1, 410), "→", font=font(60), fill=FG_MUTED)
    d.text((a2, 410), "→", font=font(60), fill=FG_MUTED)
    d.text((96, 600), "Tool surface matches @elastic/mcp-server-elasticsearch.", font=font(30), fill=FG)
    d.text((96, 650), "Stub for demos, real cluster via Docker + ES_URL + ES_API_KEY.", font=font(30), fill=FG)
    d.text((96, 770), "Four tools: list_indices, get_mappings, search, count_errors.", font=font(28, italic=True), fill=FG_MUTED)


def draw_question(img, d):
    base(img, d, title="The query", eyebrow="Live agent run")
    d.text((96, 320), "User asks:", font=font(36), fill=FG_MUTED)
    d.rounded_rectangle([(96, 380), (W - 96, 500)], radius=16, fill=PANEL)
    d.text((130, 410), '"How many ERROR-level logs are there, and which', font=font(34), fill=FG)
    d.text((130, 450), 'service is the worst offender?"',                    font=font(34), fill=FG)
    d.text((96, 580), "Agent picks the right tool:", font=font(32), fill=FG_MUTED)
    d.rounded_rectangle([(96, 640), (W - 96, 770)], radius=16, fill=CODE_BG)
    d.text((130, 670), "default_api.count_errors()", font=font(36, mono=True), fill=CODE_FG)
    d.text((130, 720), "# fast path, no full search needed", font=font(24, mono=True, italic=True), fill="#94a3b8")


def draw_answer(img, d):
    base(img, d, title="The answer", eyebrow="Real Vertex AI run")
    d.text((96, 320), "Direct counts from count_errors():", font=font(34), fill=FG_MUTED)
    rows = [
        ("search-svc",         "27"),
        ("recommendation-svc", "21"),
        ("payment-svc",        "17"),
        ("checkout-api",       "16"),
        ("Total ERROR logs",   "81"),
    ]
    y = 400
    for k, v in rows:
        emphasis = ACCENT_2 if k.startswith("Total") else FG
        d.text((96, y),  k, font=font(36, mono=True), fill=emphasis)
        d.text((620, y), v, font=font(36, mono=True), fill=emphasis)
        y += 56
    d.text((96, 780), "Numbers cited verbatim from the tool output.",
           font=font(28, italic=True), fill=FG_MUTED)
    d.text((96, 820), "The agent suggested investigating search-svc as the next step.",
           font=font(28, italic=True), fill=FG_MUTED)


def draw_code(img, d):
    base(img, d, title="The implementation", eyebrow="Six lines of ADK")
    code = (
        "from google.adk.agents import LlmAgent\n"
        "from google.adk.tools.mcp_tool import McpToolset\n"
        "from gemini_search_agent.agent import _elastic_toolset\n"
        "\n"
        "agent = LlmAgent(\n"
        "    model='gemini-2.5-flash',\n"
        "    name='gemini_search_agent',\n"
        "    instruction=SYSTEM_PROMPT,\n"
        "    tools=[_elastic_toolset(stub=True)],\n"
        ")"
    )
    d.rounded_rectangle([(96, 320), (W - 96, H - 130)], radius=18, fill=CODE_BG)
    yy = 360
    for line in code.split("\n"):
        d.text((130, yy), line, font=font(30, mono=True), fill=CODE_FG)
        yy += 46


def draw_close(img, d):
    d.rectangle([(0, 0), (W, H)], fill=BG)
    d.text((96, 200), "gemini-search-agent", font=font(86), fill=FG)
    d.rectangle([(96, 310), (340, 320)], fill=ACCENT)
    d.text((96, 360), "github.com/MukundaKatta/gemini-search-agent", font=font(36, mono=True), fill=ACCENT)
    d.text((96, 440), "gemini-search-agent-1029931682737.us-central1.run.app", font=font(34, mono=True), fill=ACCENT_2)
    d.text((96, 570), "Google Cloud Agent Builder (ADK)", font=font(34), fill=FG_MUTED)
    d.text((96, 620), "+ Gemini 2.5 on Vertex AI", font=font(34), fill=FG_MUTED)
    d.text((96, 670), "+ Elastic MCP server (stub for demos, real-cluster ready)", font=font(34), fill=FG_MUTED)
    d.text((96, 820), "Apache 2.0. Mukunda Katta, independent.", font=font(28, italic=True), fill=FG_MUTED)
    d.text((96, 865), "Submission for Google Cloud Rapid Agent Hackathon, Elastic track.", font=font(28, italic=True), fill=FG_MUTED)


SLIDES = [
    Slide("01_title",
          "Gemini search agent. Natural language Elasticsearch queries via Gemini and the Elastic M C P server, built on Google Cloud's Agent Development Kit.",
          draw_title),
    Slide("02_problem",
          "It's eleven P M. Someone pages you, why is checkout slow. You open Kibana, recall the index name, fight with field names, write a bool must range, discover the wrong field, fix it, run again, scroll through hits, count errors by hand. Twenty minutes gone. Or, ask the agent in plain English.",
          draw_problem),
    Slide("03_architecture",
          "Three boxes. A user question goes into an A D K L L M agent powered by Gemini two point five on Vertex A I. The agent uses M C P toolset to call the Elastic M C P server with four tools list indices, get mappings, search, count errors. Stub for demos, real cluster one Docker run away.",
          draw_architecture),
    Slide("04_question",
          "Here's a real query. The user asks, how many ERROR level logs are there and which service is the worst offender. The agent skips full search and picks count errors directly, the fast path.",
          draw_question),
    Slide("05_answer",
          "The answer comes back direct from the tool output. Twenty seven errors on search service. Twenty one on recommendation. Seventeen on payment. Sixteen on checkout. Eighty one total. Numbers verbatim. The agent then suggested investigating search service as the next step.",
          draw_answer),
    Slide("06_code",
          "The agent fits in six lines of Google's A D K. One L L M agent, one M C P toolset bound to the stub or real Elastic server, a Gemini model, and a system prompt that defines the discover then query workflow.",
          draw_code),
    Slide("07_close",
          "Gemini search agent. Apache two point zero. Submission for the Google Cloud Rapid Agent Hackathon, Elastic partner track. Thank you.",
          draw_close),
]


def render_slides(outdir):
    paths = []
    for sl in SLIDES:
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        sl.draw(img, d)
        p = outdir / f"{sl.name}.png"
        img.save(p, "PNG", optimize=True)
        paths.append(p)
        print(f"  rendered {p.name}")
    return paths


def render_audio(outdir):
    paths = []
    for sl in SLIDES:
        wav = outdir / f"{sl.name}.aiff"
        m4a = outdir / f"{sl.name}.m4a"
        subprocess.run(["say", "-v", "Samantha", "-r", "175", "-o", str(wav), sl.narration], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                        "-c:a", "aac", "-b:a", "128k", str(m4a)], check=True)
        wav.unlink(missing_ok=True)
        paths.append(m4a)
        print(f"  spoke   {m4a.name}")
    return paths


def render_segments(outdir, slide_pngs, audio_m4as):
    segs = []
    for sl, png, m4a in zip(SLIDES, slide_pngs, audio_m4as):
        out = outdir / f"seg_{sl.name}.mp4"
        dur = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(m4a)],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        seg_dur = float(dur) + 0.4
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-i", str(png),
            "-i", str(m4a),
            "-af", "apad=pad_dur=0.4",
            "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
            "-r", "30", "-t", f"{seg_dur:.2f}",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", str(out),
        ], check=True)
        segs.append(out)
        print(f"  segment {out.name}  ({seg_dur:.2f}s)")
    return segs


def concat(outdir, segs):
    list_file = outdir / "concat.txt"
    list_file.write_text("\n".join(f"file '{p.resolve()}'" for p in segs) + "\n")
    out = outdir / "demo.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c", "copy", str(out),
    ], check=True)
    return out


def main():
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "gemini-search-agent" / ".video-build"
    outdir.mkdir(parents=True, exist_ok=True)
    for needed in ("ffmpeg", "ffprobe", "say"):
        if shutil.which(needed) is None:
            sys.exit(f"missing tool: {needed}")
    print("[1/4] slides...")
    slides = render_slides(outdir)
    print("[2/4] audio...")
    audios = render_audio(outdir)
    print("[3/4] segments...")
    segs = render_segments(outdir, slides, audios)
    print("[4/4] concat...")
    final = concat(outdir, segs)
    size = final.stat().st_size / (1024 * 1024)
    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(final)],
        capture_output=True, text=True,
    ).stdout.strip()
    print(f"\nDONE: {final}  ({size:.1f} MB, {float(dur):.1f}s)")


if __name__ == "__main__":
    main()
