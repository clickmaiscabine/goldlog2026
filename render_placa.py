#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Renderiza a placa A5: screenshot para conferência + PDF para impressão."""
from __future__ import annotations

import pathlib

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent
URL = "http://127.0.0.1:8765/placa-a5.html"
SAIDA = RAIZ / "assets"


def main() -> None:
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        ctx = nav.new_context(viewport={"width": 620, "height": 900}, device_scale_factor=2)
        pag = ctx.new_page()
        pag.goto(URL, wait_until="load")
        pag.wait_for_timeout(700)
        pag.screenshot(path=str(SAIDA / "placa-preview.png"))

        pdf = nav.new_context()
        p2 = pdf.new_page()
        p2.goto(URL, wait_until="load")
        p2.wait_for_timeout(500)
        p2.pdf(path=str(RAIZ / "placa-a5.pdf"), format="A5", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        print("placa-a5.pdf", (RAIZ / "placa-a5.pdf").stat().st_size // 1024, "KB")
        ctx.close()
        pdf.close()
        nav.close()


if __name__ == "__main__":
    main()
