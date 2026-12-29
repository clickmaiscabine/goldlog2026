#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validação real da página em Chrome: viewport exato, overflow, toque e QR."""
from __future__ import annotations

import pathlib
import sys

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent
URL = "http://127.0.0.1:8765/index.html"
SAIDA = RAIZ / "assets"
SAIDA.mkdir(exist_ok=True)

VIEWPORTS = [
    ("mobile-360", 360, 800, 2, True),
    ("mobile-390", 390, 844, 2, True),
    ("desktop", 1440, 900, 1, False),
]

FALHAS: list[str] = []


def checar(cond: bool, desc: str, detalhe: str = "") -> None:
    marca = "OK  " if cond else "FALHA"
    print(f"  [{marca}] {desc}{(' — ' + detalhe) if detalhe else ''}")
    if not cond:
        FALHAS.append(f"{desc} ({detalhe})")


def varrer(pag) -> None:
    """Rola a página inteira para disparar as animações de entrada."""
    pag.evaluate(
        """async () => {
            const html = document.documentElement;
            const anterior = html.style.scrollBehavior;
            html.style.scrollBehavior = 'auto';
            const passo = Math.round(window.innerHeight * 0.6);
            for (let y = 0; y < document.body.scrollHeight; y += passo) {
                window.scrollTo({top: y, behavior: 'instant'});
                await new Promise(r => setTimeout(r, 110));
            }
            window.scrollTo({top: document.body.scrollHeight, behavior: 'instant'});
            await new Promise(r => setTimeout(r, 600));
            window.scrollTo({top: 0, behavior: 'instant'});
            await new Promise(r => setTimeout(r, 250));
            html.style.scrollBehavior = anterior;
        }"""
    )


def main() -> int:
    with sync_playwright() as p:
        navegador = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for nome, w, h, escala, movel in VIEWPORTS:
            print(f"\n== {nome} ({w}x{h}) ==")
            ctx = navegador.new_context(
                viewport={"width": w, "height": h},
                device_scale_factor=escala,
                is_mobile=movel,
                has_touch=movel,
            )
            pag = ctx.new_page()
            erros: list[str] = []
            pag.on("pageerror", lambda e: erros.append(str(e)))
            pag.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
            pag.goto(URL, wait_until="load")
            pag.wait_for_timeout(900)

            dados = pag.evaluate(
                """() => {
                    const t = document.querySelector('.trap');
                    const r = document.createRange(); r.selectNodeContents(t);
                    const g = r.getBoundingClientRect();
                    const btn = document.querySelector('.btn-primario').getBoundingClientRect();
                    const qr = document.querySelector('.cartao-qr').getBoundingClientRect();
                    const sec = document.querySelector('#qr').getBoundingClientRect();
                    return {
                        docW: document.documentElement.clientWidth,
                        scrollW: document.documentElement.scrollWidth,
                        glyphW: g.width, colW: t.clientWidth, font: getComputedStyle(t).fontSize,
                        glyphR: g.right, boxR: t.getBoundingClientRect().right,
                        btnW: btn.width, btnH: btn.height,
                        qrW: qr.width, qrLeft: qr.left, qrRight: qr.right,
                        secL: sec.left, secR: sec.right,
                        pronto: t.classList.contains('pronto'),
                        fontOk: document.fonts.check('400 100px Anton'),
                        vazando: [...document.querySelectorAll('body *')].filter(el => {
                            const cs = getComputedStyle(el);
                            if (cs.position === 'fixed' || el.closest('.ticker') || el.closest('.bg')) return false;
                            const r = el.getBoundingClientRect();
                            return r.width > 0 && r.right > document.documentElement.clientWidth + 1;
                        }).map(el => el.tagName + '.' + (el.className || '').toString().split(' ')[0]).slice(0, 5),
                        links: [...document.querySelectorAll('a')].map(a => a.getAttribute('href').slice(0, 40))
                    };
                }"""
            )

            checar(dados["scrollW"] <= dados["docW"] + 1, "sem overflow horizontal",
                   f"scrollW={dados['scrollW']} docW={dados['docW']}")
            checar(abs(dados["glyphW"] - dados["colW"]) <= 3, "TRAP preenche a coluna",
                   f"glyph={dados['glyphW']:.0f} col={dados['colW']:.0f} font={dados['font']}")
            checar(dados["glyphR"] <= dados["boxR"] + 1, "TRAP não vaza para fora da coluna",
                   f"glyphR={dados['glyphR']:.0f} boxR={dados['boxR']:.0f}")
            checar(not dados["vazando"], "nenhum elemento passa da borda direita",
                   ", ".join(dados["vazando"]))
            checar(dados["pronto"], "ajuste do título executou")
            checar(dados["fontOk"], "fonte Anton carregada")
            checar(dados["btnH"] >= 44, "alvo de toque >= 44px", f"{dados['btnH']:.0f}px")
            checar(abs(dados["qrW"] - 340) < 1 or dados["qrW"] < 340, "cartão do QR dentro da tela",
                   f"w={dados['qrW']:.0f} right={dados['qrRight']:.0f} vw={dados['docW']}")
            checar(not erros, "sem erros de console", "; ".join(erros[:2]))

            if nome == "mobile-390":
                pag.screenshot(path=str(SAIDA / "v-hero-mobile.png"))
                pag.locator("#como").scroll_into_view_if_needed()
                pag.wait_for_timeout(500)
                pag.screenshot(path=str(SAIDA / "v-como.png"))
                pag.locator("#qr").scroll_into_view_if_needed()
                pag.wait_for_timeout(500)
                pag.screenshot(path=str(SAIDA / "v-qr.png"))
                varrer(pag)
                pag.screenshot(path=str(SAIDA / "v-full-mobile.png"), full_page=True)
            if nome == "desktop":
                pag.screenshot(path=str(SAIDA / "v-hero-desktop.png"))
                varrer(pag)
                pag.screenshot(path=str(SAIDA / "v-full-desktop.png"), full_page=True)

            if nome == "mobile-360":
                varrer(pag)
            revelados = pag.evaluate(
                "() => ({total: document.querySelectorAll('.rev').length, vis: document.querySelectorAll('.rev.vis').length})"
            )
            checar(revelados["vis"] == revelados["total"], "todas as seções revelaram ao rolar",
                   f"{revelados['vis']}/{revelados['total']}")

            print(f"  links: {dados['links']}")
            ctx.close()
        navegador.close()

    print("\nRESULTADO:", "tudo passou" if not FALHAS else f"{len(FALHAS)} falha(s)")
    for f in FALHAS:
        print(" -", f)
    return 0 if not FALHAS else 1

if __name__ == "__main__":
    sys.exit(main())
