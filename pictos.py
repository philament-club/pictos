#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["fonttools", "brotli"]
# ///
"""Pictos: our own drawings for emoji, as a small font (bold, black, chunky).

To add one: a line in PICTOS (24 x 24 grid, y down), then ./pictos.py
Outlines turn clockwise, holes the other way. A tuple (x1, y1, x2, y2, width) is a thick line.

./pictos.py           writes dist/ (pictos.woff2, pictostext.woff2, pictos.css, index.html and specimen.svg)
./pictos.py --inline  prints the @font-face rules with the fonts inlined (data: URIs), for embedding in a page
"""
import base64
import io
import math
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

PICTOS = {
    "🖤": ["M12 24L0 12V5l5-5h3l4 4 4-4h3l5 5v7z"],
    "🤖": ["M10.500 0h3v4h7.500v20H3V4h7.500zM7 9v4h3.500V9zM13.500 9v4H17V9zM7 16.500v3h10v-3z", "M0 10h2v7H0zM22 10h2v7h-2z"],
    "🎧": ["M0 24V12a12 12 0 0 1 24 0v12h-7.500V13.500H20V12a8 8 0 0 0-16 0v1.500h3.500V24z"],
    "🔊": ["M0 7h5l7-7v24l-7-7H0zM15 8h3v8h-3zM21 4h3v16h-3z"],
    "🪗": ["M0 3h6v18H0zM0 6v1.500h3.500V6zM0 9.500V11h3.500V9.500zM0 13v1.500h3.500V13zM0 16.500V18h3.500v-1.500z", "M7 6l1.700-4 1.700 4L12 2l1.600 4 1.700-4L17 6v12l-1.700 4-1.700-4-1.600 4-1.600-4-1.700 4L7 18zM8.200 7v10h1V7zM11.500 7v10h1V7zM14.800 7v10h1V7z", "M18 3h6v18h-6zM20 6v2.500h2V6zM20 10.700v2.500h2v-2.500zM20 15.500V18h2v-2.500z"],
    "🤘": ["M2.500 0h4.500v9.500h.8V7h4v5h.9V7h4v2.500h.8V2h4.500v15l-4 4v3H6.500v-3l-4-4zM7 14v2h7v3h2v-5z"],
    "🕺": ["M9.500 0h5v5h-5z", (12, 6, 11, 15, 5.5), (12.5, 8, 21.5, 2, 3.2), (11.5, 8, 3.5, 13, 3.2), (11.5, 14, 17.5, 18, 3.8), (17.2, 16.5, 16.5, 24, 3.6), (10.8, 13.5, 4.5, 23.500, 3.8)],
    "🌃": ["M0 11h7v13H0zM2.500 14v2.500h2V14zM2.500 18.500V21h2v-2.500z", "M8.500 4h7v20h-7zM11 7v2.500h2V7zM11 12v2.500h2V12zM11 17v2.500h2V17z", "M17 13h7v11h-7zM19.500 16v2.500h2V16z", "M20.500 0a4.200 4.200 0 1 0 3.500 7 4.600 4.600 0 0 1-3.500-7z"],
    "🚘": ["M6 1h12l3.500 8H24v11h-2.500v4h-5v-4h-9v4h-5v-4H0V9h2.500zM8 4L6 9h12l-2-5zM3 12.500V16h4.500v-3.500zM16.500 12.500V16H21v-3.500z"],
    "🎙": ["M8 0h8l2 2v10l-2 2H8l-2-2V2zM8.500 3v1.500h7V3zM8.500 6.200v1.500h7V6.200zM8.500 9.400v1.500h7V9.400z", "M2 9h2.800v4.500L8 17h8l3.200-3.500V9H22v5.500L17.500 20h-3.800v1.500H18V24H6v-2.500h4.300V20H6.500L2 14.500z"],
    "🎻": ["M6.500 0h5v2.500h-1.200V8H14l2 2v3l-2 1.500v1l3 2.500v3.500L14.500 24h-11L1 21.500V18l3-2.500v-1L2 13v-3l2-2h3.700V2.500H6.500zM5.500 15.500v4.500H7v-4.500zM11 15.500v4.500h1.500v-4.500z", "M19.700 0H24v24h-4.300zM20.700 2v18h1.400V2z"],
    "🎛": ["M0 2h24v20H0zM9.500 4a8 8 0 0 0 0 16 8 8 0 0 0 0-16zM19.500 4.500V14h2V4.500zM19 16.500v3h3v-3z", "M9.500 5.500a6.500 6.500 0 0 1 0 13 6.500 6.500 0 0 1 0-13zM9.500 10a2 2 0 0 0 0 4 2 2 0 0 0 0-4z", (20.5, 6, 20.5, 12, 1), (20.5, 11, 14.5, 15.5, 1.8)],
    "💿": ["M12 0a12 12 0 0 1 0 24 12 12 0 0 1 0-24zM12 6a6 6 0 0 0 0 12 6 6 0 0 0 0-12z", "M12 7.500a4.500 4.500 0 0 1 0 9 4.500 4.500 0 0 1 0-9zM12 10.500a1.500 1.500 0 0 0 0 3 1.500 1.500 0 0 0 0-3z"],
    "🎸": ["M9 0h6v4h-1.500v7H16l3.500-3.500V14L18 16l2.500 2.500V22l-2 2h-13l-2-2v-3.500L6 16l-1.500-2V9L8 11h2.500V4H9zM8.500 14.500V16h7v-1.500zM8.500 19v1.500h7V19z"],
    "🎹": ["M0 3h24v18H0zM2 5.500v13h4.200V13H4.700V5.500zM8.200 13H7.700v5.500h3.300V13H9.700V5.500H8.200zM13 13v5.500h3.300V13h-.500V5.500h-1.500V13zM17.800 13v5.500H22v-13h-2.700V13z"],
    "🪩": ["M11 0h2v4h-2z", *((x, y, x + 3.4, y, 3.4) for y, row in zip((5.7, 9.8, 13.9, 18, 22.1), ("01110", "11111", "11111", "11111", "01110")) for i, on in enumerate(row) if on == "1" for x in [2.1 + 4.1 * i])],
    "💾": ["M1.500 3h21L24 4.500v15L22.500 21h-21L0 19.500v-15zM3 5v1.800h18V5zM7 8.500a3.300 3.300 0 0 0 0 6.600 3.300 3.300 0 0 0 0-6.600zM17 8.500a3.300 3.300 0 0 0 0 6.600 3.300 3.300 0 0 0 0-6.600zM7 17L5.500 21h2l.9-2.400h7.200l.9 2.400h2L17 17z", "M7 10.500a1.300 1.300 0 0 1 0 2.600 1.300 1.300 0 0 1 0-2.600zM17 10.500a1.300 1.300 0 0 1 0 2.600 1.300 1.300 0 0 1 0-2.600z"],
    "📻": ["M0 7h24v17H0zM8 10a5.500 5.500 0 0 0 0 11 5.500 5.500 0 0 0 0-11zM16 10v2.500h5.500V10zM16 14.300v2h5.500v-2zM16 18.500v2h5.500v-2z", "M8 13a2.500 2.500 0 0 1 0 5 2.500 2.500 0 0 1 0-5z", (3, 7.5, 20, 1, 2)],
    "🎤": ["M14 0h6l4 4v6l-4 4h-6l-4-4V4zM13 3.800v1.600h8V3.800zM13 7.800v1.600h8V7.800z", "M7.600 9.600l6.800 6.800L3 24l-3-3z"],
    "🎺": ["M24 3v14l-6-4H0v-3h18z", "M0 8h2v7H0zM5.500 3h2.600v8H5.500zM9.700 3h2.600v8H9.700zM13.900 3h2.600v8h-2.600z", "M4 12h14v9H4zM6.500 13v5.500h9V13z"],
    "🌍": ["M12 0a12 12 0 0 1 0 24 12 12 0 0 1 0-24zM8 4.500L5.500 8v3l2 2H11v3l1.500 5H14l2.500-4v-3l3-3.500H16.500L14.500 5z"],
    "🎬": ["M0 9h24v15H0zM9.500 12v9l7.500-4.500z", "M0 2h3.500L6 7.500H0zM6 2h4l2.500 5.500h-4zM12.500 2h4L19 7.500h-4zM19 2h5v5.500h-2.500z"],
    "☕": ["M1 8h17v9l-3 3H4l-3-3zM19 9.500h5V17h-5v-2.200h2.700v-3.100H19z", "M0 21.500h19V24H0zM4.500 0h2.200v6H4.500zM8.500 0h2.200v6H8.500zM12.500 0h2.200v6h-2.200z"],
    "🎨": ["M10 5.500h8l3 3.500v15H7V9zM10 13v6.500h8V13z", "M12 0h4v4h-4zM7.500 1h2.200v2.200H7.500zM3.800 0H6v2.200H3.800zM3.800 3.500H6v2.200H3.800zM0 0h2.200v2.200H0zM0 3.500h2.200v2.200H0zM0 7h2.200v2.200H0z"],  # a spray can: no emoji exists for it
    "🎚": ["M0 3h38v18H0zM8.5 5a7 7 0 0 0 0 14 7 7 0 0 0 0-14zM29.5 5a7 7 0 0 0 0 14 7 7 0 0 0 0-14zM17 6v8h1.400V6zM19.600 6v8H21V6zM16.700 16.500v2h4.600v-2z", "M8.5 6.500a5.500 5.500 0 0 1 0 11 5.500 5.500 0 0 1 0-11zM8.5 10.300a1.700 1.700 0 0 0 0 3.400 1.700 1.700 0 0 0 0-3.400zM29.5 6.500a5.500 5.500 0 0 1 0 11 5.500 5.500 0 0 1 0-11zM29.5 10.300a1.700 1.700 0 0 0 0 3.400 1.700 1.700 0 0 0 0-3.400z"],  # two turntables and a mixer
    "⏳": ["M2 0h20v3.500H2zM2 20.500h20V24H2z", "M4.500 5h15v3.500L14.500 12l5 3.500V19h-15v-3.500l5-3.500-5-3.500zM7 6.500v1.200l5 3.300 5-3.300V6.500z"],  # to be heard from start to finish
    "🚧": ["M10.300 1h3.400l1.500 4.300H8.800zM8 7.600h8l1.600 4.700H6.400zM5.700 14.600h12.600l1.500 4.400H23v4.500H1V19h3.200z"],  # VLC's traffic cone
    "🗼": ["M11 0h2l1 6 2 8 5 10h-5.500l-1.500-4h-4L8.500 24H3l5-10 2-8zM11 9l-.8 4h3.600L13 9z", "M6 14.500h12v2H6zM8.500 6h7v1.800h-7z"],
    "💻": ["M3 3h18v14H3zM5.500 5.500v9h13v-9z", "M0 18.500h24V22H0z", (8, 7, 11, 10, 1.6), (11, 9.6, 8, 12.6, 1.6), "M12 11.500h4V13h-4z"],
    "🌴": ["M10.500 9H14l-.5 7 1.500 8H9l1.500-8z", "M12 9L9.500 5 5 2.500 1 4l5 .5-4 3L0 13l5-4 3-.5-2 3.500v5l3.500-5zM12 9l2.500-6L19 0l4 1.500-5 1.500 4.500 2 1.500 5.500-4.500-3.500-3 .5 2.500 3v5L15 11z"],
    "✊": ["M3 5l2-2h2.800v7.500h1V1h3.400v9.500h1V1h3.400v9.500h1V3H20l1 2v10l-4 4v5H7v-5l-4-4zM5.500 12v2h8v3h2v-5z"],
    "💣": ["M10 6a8 8 0 1 1 0 16a8 8 0 1 1 0-16zM7 10.400a1.600 1.600 0 1 0 0 3.200a1.600 1.600 0 1 0 0-3.200z", (14, 8, 20, 3, 3), "M21 1a2.300 2.300 0 1 1 0 4.600a2.300 2.300 0 1 1 0-4.600z"],
    "⏭": ["M0 3h5l8 9-8 9H0l8-9z", "M7 3h5l8 9-8 9H7l8-9z", "M21 3h3v18h-3z"],
    "🖼": ["M0 2h24v20H0zM3 5v14h18V5z", "M3 19l5-6 4 4 3-3 6 5z", "M16 7a2 2 0 1 1 0 4a2 2 0 1 1 0-4z"],
    "📰": ["M4 17a3 3 0 1 1 0 6a3 3 0 1 1 0-6z", "M4 10A10 10 0 0 1 14 20h-3A7 7 0 0 0 4 13z", "M4 1A19 19 0 0 1 23 20h-3A16 16 0 0 0 4 4z"],
    "📱": ["M2.500 4h19L24 6.500v11L21.500 20h-19L0 17.500v-11zM12 16.500L16.500 12V9.500L15 8h-1.500L12 9.500 10.500 8H9L7.500 9.500V12z"],
    "📓": ["M3 0h18v24H3zM8 5v2h9V5zM8 10v2h9v-2zM8 15v2h6v-2z", "M0 4h4v2H0zM0 11h4v2H0zM0 18h4v2H0z"],
    "\ue000": ["M12 0.8a3.2 3.2 0 1 1 0 6.4a3.2 3.2 0 1 1 0-6.4zM20 8.8a3.2 3.2 0 1 1 0 6.4a3.2 3.2 0 1 1 0-6.4zM4 16.8a3.2 3.2 0 1 1 0 6.4a3.2 3.2 0 1 1 0-6.4zM12 16.8a3.2 3.2 0 1 1 0 6.4a3.2 3.2 0 1 1 0-6.4zM20 16.8a3.2 3.2 0 1 1 0 6.4a3.2 3.2 0 1 1 0-6.4z"],  # the glider (hacker emblem), from Game of Life
    "🏠": ["M12 1L24 12h-3v11h-6v-8H9v8H3V12H0z"],
    "📡": ["M3 2L22 21A14 14 0 0 1 3 2z", (12.5, 11.5, 19.5, 4.5, 2.4), "M20 2.200a1.800 1.800 0 1 1 0 3.600a1.800 1.800 0 1 1 0-3.600z"],
    "🛰": [(2.500, 2.500, 7.500, 7.500, 7), (16.500, 16.500, 21.500, 21.500, 7), (7, 7, 17, 17, 2), (9.500, 14.500, 14.500, 9.500, 8), (12, 12, 19.500, 4.500, 2), "M20 2.200a2 2 0 1 1 0 4a2 2 0 1 1 0-4z"],
    "🔑": ["M7 5a7 7 0 1 1 0 14a7 7 0 1 1 0-14zM7 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z", "M13 10h11v4h-1.500v5H19v-5h-1.500v3.500h-3V14H13z"],
    "⚓": ["M12 0a3.800 3.800 0 1 1 0 7.600a3.800 3.800 0 1 1 0-7.600zM12 2.300a1.500 1.500 0 1 0 0 3a1.500 1.500 0 1 0 0-3z", "M10.300 7h3.400v16h-3.400z", "M6 9h12v3H6z", "M0 13.500h6.500L4.500 16c1 3 4 4.300 7.500 4.300s6.500-1.300 7.500-4.300l-2-2.500H24V21l-2-2c-2 3.500-6 5-10 5S4 22.500 2 19l-2 2z"],
    "📦": ["M0 2h24v6H0z", "M1.500 9.500h21V23h-21zM8 12v3h8v-3z"],
    "🎭": ["M1 1h22v11c0 6-4.500 10-11 12C5.500 22 1 18 1 12zM5 7v4h5.500V9.500zM19 7l-5.500 2.500V11H19zM6.500 14c1 3.500 3.200 5 5.500 5s4.500-1.500 5.500-5z"],
    "🧹": [(22.500, 1.500, 13, 11, 3.2), "M10 7.500l6.500 6.500-2 2L8 9.500z", "M7 10.500l6.500 6.500L10 24l-2.200-3.500L5.500 22 5 18.500 2.500 19 3 16 0 14z"],  # a broom, for covered tracks
    "🔍": ["M9.500 0a9.500 9.500 0 1 1 0 19a9.500 9.500 0 1 1 0-19zM9.500 4.500a5 5 0 1 0 0 10a5 5 0 1 0 0-10z", (15, 15, 22, 22, 5)],
    "🍯": ["M4.500 0h15v4.500h-15z", "M4 6h16l3.500 4.500v8.500L19 24H5L.5 19v-8.500zM12 9l-5 3v6l5 3 5-3v-6z", "M12 12l2.500 1.500v3L12 18l-2.500-1.500v-3z"],  # the honeypot, with its cell
    "⛏": [(2, 22, 15.500, 8.500, 3.6), "M6.500 0.500C15 0.500 23.500 9 23.500 17.500L20 19C19.500 12 12 4.500 5 4z"],
    "⌨": ["M0 4h24v16H0z" + "".join(f"M{x} {y}v2.600h2.600v-2.600z" for y in (6.5, 10.5) for x in (2.6, 6.7, 10.8, 14.9, 18.8)) + "M6 14.800v2.600h12v-2.600z"],
    "🪜": ["M4 0h3.600v24H4zM16.400 0H20v24h-3.600z", "M7 3h10v3H7zM7 8h10v3H7zM7 13h10v3H7zM7 18h10v3H7z"],
    "📊": ["M0 12h6.5v12H0zM8.750 6h6.5v18h-6.5zM17.5 0H24v24h-6.5z"],
    "📈": ["M0 0h3.5v20.5H24V24H0z", (6.5, 16.5, 11.5, 10, 3.2), (11.5, 10, 14.5, 13, 3.2), (14.5, 13, 20.5, 6, 3.2), "M15.5 2H24v8.5z"],
    "🔀": [(1.5, 20.5, 19, 4.5, 3.6), (1.5, 3.5, 19, 19.5, 3.6), "M14 0h10v10z", "M24 14v10H14z"],
    "⚡": ["M10 0h9l-4.5 8H22L7 24l3-10H2z"],
    "❓": ["M5.5 0h13L22 3.5v8L18.5 15h-4v2.5H9V10h6.5l1-1V6l-1-1h-7l-1 1v2.5H2v-5z", "M9 19.5h5.5V24H9z"],
    "🧰": ["M7 2h10l2 2v4h5v14H0V8h5V4zM8.5 5.5V8h7V5.5zM10 12v4.5h4V12z"],
    "🎯": ["M12 0a12 12 0 1 1 0 24a12 12 0 1 1 0-24zM12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z", "M12 7.5a4.5 4.5 0 1 1 0 9a4.5 4.5 0 1 1 0-9z"],
    "📂": ["M0 2h9l3 3h9v4H5L0 19z", "M6.5 11H24l-4.5 11H1.5z"],
    "📍": ["M12 0a8.5 8.5 0 0 1 8.5 8.5C20.5 15 12 24 12 24S3.5 15 3.5 8.5A8.5 8.5 0 0 1 12 0zM12 5.5a3 3 0 1 0 0 6a3 3 0 1 0 0-6z"],
    "🌐": ["M12 0a12 12 0 1 1 0 24a12 12 0 1 1 0-24zM12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z", "M12 1a6.5 11 0 1 1 0 22a6.5 11 0 1 1 0-22zM12 3.5a4 8.5 0 1 0 0 17a4 8.5 0 1 0 0-17z", (1.5, 12, 22.5, 12, 2.6)],
    "🎣": ["M2.2 3.200h1L4 .6h4.400l.8 2.600h1.800v1.500H2.200z", "M3.9 5.200h4.800v1.600a2.4 2.4 0 0 1-4.8 0z", "M3 9.600h5.200l1.3 1.5 3.3-.9.7 2-4.6 1.5-.9-.8v2.300h5.300V21h-2.600v-3.300H3z", "M0 18.600h9v5.400H0z", "M10.8 12.900L20.2 1l1 .8-9.4 11.900z", "M20.3 1.400h.9v11.800h-.9z", "M20.75 12.400l2.65 3.6-1.7 2.5 1.7 2.100h-5.300l1.7-2.1-1.7-2.500z", "M11.5 22.400h12.500V24H11.500z"],  # the fisherman, hat on, something on the hook
    "🦀": ["M12 9.500c5 0 8 2.5 8 6s-3.5 5.5-8 5.5-8-2-8-5.5 3-6 8-6z", "M5.5 11.500L3.5 8.500C1 8 0 6 .3 4 .6 2 2 .8 4 .5 3.3 2 3.5 3.3 4.3 4.500L6 2c1.7 1.3 2 3.7.3 5.500l1.7 2.500z", "M18.5 11.500L16 10l1.7-2.500C16 5.7 16.3 3.3 18 2l1.7 2.500C20.5 3.3 20.7 2 20 .5c2 .3 3.4 1.5 3.7 3.5.3 2-.7 4-3.2 4.500z", "M8.5 6h1.800v4H8.500z", "M13.7 6h1.800v4h-1.800z", "M3.5 18L5 19.5 1 22 0 20.5z", "M20.5 18L24 20.5 23 22 19 19.5z", "M7 20.5L9.5 21 7 24H5z", "M17 20.5L19 24H17L14.5 21z"],  # the crab, claws up
    "🚀": ["M12 0c4 2.500 5.700 6.500 5.700 10.500V17H6.300v-6.500C6.300 6.500 8 2.500 12 0zM12 6.800a2.600 2.600 0 1 0 0 5.200a2.600 2.600 0 1 0 0-5.200z", "M5 10.500V19L0 21.500V15.500zM19 10.500L24 15.500v6L19 19z", "M8 18.500h8L12 24z"],
}
WIDTHS = {"🎚": 38}  # 24 for the others
SILENT = [0x200D, 0xFE0F, *range(0x1F3FB, 0x1F400)]  # skin tones and joiners: accepted, not drawn
CAPITALS = 860  # height of Anton's capitals, for an em of 1000
SCALE = CAPITALS / 24
SIDE = 2
FACES = {"Pictos": 0, "PictosText": 95}  # in running text, lowered to the middle of Arial's letters


def path_of(part):
    if isinstance(part, str):
        return part
    x1, y1, x2, y2, w = part
    d = math.hypot(x2 - x1, y2 - y1)
    a, b = (y2 - y1) / d * w / 2, -(x2 - x1) / d * w / 2
    return f"M{x1 + a} {y1 + b}L{x2 + a} {y2 + b}L{x2 - a} {y2 - b}L{x1 - a} {y1 - b}z"


def font(drop):
    glyphs, widths, cmap = {}, {}, {}
    for name, parts, width in [(".notdef", [], 500), ("silent", [], 0), *((f"u{ord(c):X}", p, (WIDTHS.get(c, 24) + 2 * SIDE) * SCALE) for c, p in PICTOS.items())]:
        pen = T2CharStringPen(width, None)
        for part in parts:
            parse_path(path_of(part), TransformPen(pen, (SCALE, 0, 0, -SCALE, SIDE * SCALE, CAPITALS - drop)))
        glyphs[name], widths[name] = pen.getCharString(), (round(width), 0)
    cmap = {ord(c): f"u{ord(c):X}" for c in PICTOS} | {c: "silent" for c in SILENT}
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(list(glyphs))
    # without this table, Chrome sends « emoji + U+FE0F » to the system's colour font
    fb.setupCharacterMap(cmap, uvs=[(ord(c), 0xFE0F, None) for c in PICTOS])
    fb.setupCFF("Pictos", {}, glyphs, {})
    fb.setupHorizontalMetrics(widths)
    fb.setupHorizontalHeader(ascent=900, descent=-100)
    fb.setupNameTable({"familyName": "Pictos", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=900, sTypoDescender=-100, usWinAscent=900, usWinDescent=100)
    fb.setupPost()
    fb.font.flavor = "woff2"
    out = io.BytesIO()
    fb.save(out)
    return out.getvalue()


def codes():
    return ",".join(f"U+{c:X}" for c in [*map(ord, PICTOS), *SILENT[:2]]) + ",U+1F3FB-1F3FF"


def face(name, src):
    # the weight and slant ranges keep the browser from thickening or slanting the drawings
    return f'@font-face{{font-family:{name};src:url({src}) format("woff2");font-weight:1 1000;font-style:oblique 0deg 20deg;unicode-range:{codes()}}}'


def sheet():
    cell, cols, k = 120, 6, 3
    rows = -(-len(PICTOS) // cols)
    items = []
    for i, (c, parts) in enumerate(PICTOS.items()):
        w = WIDTHS.get(c, 24) * k
        x, y = i % cols * cell + (cell - w) / 2, i // cols * cell + 18
        items.append(f'<path transform="translate({x:g} {y:g}) scale({k})" d="{" ".join(map(path_of, parts))}"/>'
                     f'<text x="{i % cols * cell + cell / 2}" y="{i // cols * cell + 106}" text-anchor="middle">U+{ord(c):X}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols * cell} {rows * cell}" width="{cols * cell}" height="{rows * cell}">'
            '<style>path{fill:#1a1a1f}text{font:11px ui-monospace,Menlo,Consolas,monospace;fill:#8a8a94}'
            '@media(prefers-color-scheme:dark){path{fill:#e6e6ea}}</style>' + "".join(items) + "</svg>\n")


def specimen():
    cells = "".join(f'<li><b>{c}</b><i>U+{ord(c):X}</i></li>' for c in PICTOS)
    return f"""<!doctype html>
<meta charset="utf-8"><title>Pictos</title>
<link rel="stylesheet" href="pictos.css">
<style>body{{margin:0;padding:40px;background:#101014;color:#e6e6ea;font:16px ui-monospace,Menlo,Consolas,monospace}}
h1{{font:700 48px Pictos,monospace;text-transform:uppercase;margin:0 0 8px}}ul{{list-style:none;display:grid;grid-template-columns:repeat(auto-fill,110px);gap:12px;padding:0}}
li{{border:1px solid #2a2a32;padding:12px;text-align:center}}b{{display:block;font:700 56px/1.2 Pictos,monospace}}i{{font-size:12px;color:#8a8a94;font-style:normal}}</style>
<h1>Pictos</h1><p>{len(PICTOS)} drawings. Type the normal emoji; the font draws ours.</p><ul>{cells}</ul>
"""


if __name__ == "__main__":
    fonts = {name: font(drop) for name, drop in FACES.items()}
    if "--inline" in sys.argv:
        print(" ".join(face(name, "data:font/woff2;base64," + base64.b64encode(data).decode()) for name, data in fonts.items()))
        sys.exit()
    dist = Path(__file__).parent / "dist"
    dist.mkdir(exist_ok=True)
    for name, data in fonts.items():
        (dist / f"{name.lower()}.woff2").write_bytes(data)
    (dist / "pictos.css").write_text("\n".join(face(name, f"{name.lower()}.woff2") for name in fonts) + "\n")
    (dist / "index.html").write_text(specimen())
    (dist / "specimen.svg").write_text(sheet())
    print(len(PICTOS), "drawings,", sum(map(len, fonts.values())), "bytes")
