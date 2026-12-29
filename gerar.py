#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dia do Trap 2026 — gerador da página de entrega de fotos + QR + placa A5.

Uso:
    python gerar.py

Config única no topo (EVENTO). Saídas em ./ (index.html, assets/*, placa-a5.html).
Sem dependência externa em runtime: fontes e QR ficam embutidos.
"""
from __future__ import annotations

import base64
import pathlib
import re
import sys
import urllib.request

import segno

EVENTO = {
    "nome": "GOLDLOG",
    "ano": "2026",
    "pasta": "https://1drv.ms/f/c/fe82398374217856/IgCqnzO5rzzsQLRlAOzO1YFZAUiWcwxlADqwnH9_QYs5jKg?e=ywgdZl",
    "assinatura": "CLICK MAIS CABINE",
    "hash": "#GOLDLOG2026",
    # Se um dia a página for publicada, troque aqui para o QR apontar para ela:
    "qr_alvo": "pagina",          # "pasta" | "pagina"
    "pagina_url": "https://clickmaiscabine.github.io/goldlog2026/",            # usado só se qr_alvo == "pagina"
}

RAIZ = pathlib.Path(__file__).resolve().parent
ASSETS = RAIZ / "assets"
ASSETS.mkdir(exist_ok=True)


# ---------------------------------------------------------------- fontes
def _baixar_fontes() -> str:
    """Baixa Anton + Inter (subset latin) e devolve @font-face com data URI."""
    cache = ASSETS / "fonts.css"
    if cache.exists() and cache.stat().st_size > 2000:
        return cache.read_text(encoding="utf-8")

    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
    url_css = ("https://fonts.googleapis.com/css2?family=Anton"
               "&family=Inter:wght@400;700;800&display=swap")
    try:
        req = urllib.request.Request(url_css, headers={"User-Agent": ua})
        css = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    except Exception as exc:                                  # noqa: BLE001
        print(f"[aviso] sem fontes da CDN: {exc}")
        return ""

    blocos = re.findall(r"@font-face\s*\{[^}]*\}", css)
    faces: list[str] = []
    for bloco in blocos:
        m_url = re.search(r"url\((https://fonts\.gstatic\.com/[^)]+\.woff2)\)", bloco)
        if not m_url:
            continue
        # só o subset latin (U+0000-00FF)
        if "U+0000-00FF" not in bloco:
            continue
        fam = re.search(r"font-family:\s*'([^']+)'", bloco)
        peso = re.search(r"font-weight:\s*(\d+)", bloco)
        if not fam:
            continue
        try:
            dados = urllib.request.urlopen(m_url.group(1), timeout=30).read()
        except Exception as exc:                              # noqa: BLE001
            print(f"[aviso] fonte {fam.group(1)} falhou: {exc}")
            continue
        b64 = base64.b64encode(dados).decode("ascii")
        faces.append(
            "@font-face{font-family:'%s';font-style:normal;font-weight:%s;"
            "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}"
            % (fam.group(1), peso.group(1) if peso else "400", b64)
        )
        print(f"  fonte embutida: {fam.group(1)} {peso.group(1) if peso else '400'} "
              f"({len(dados) // 1024} KB)")

    css_final = "".join(faces)
    if css_final:
        cache.write_text(css_final, encoding="utf-8")
    return css_final


# ---------------------------------------------------------------- qr
def _qr(alvo: str) -> segno.QRCode:
    return segno.make(alvo, error="q")


def gerar_qr(alvo: str) -> dict:
    qr = _qr(alvo)
    svg_path = ASSETS / "qr.svg"
    png_path = ASSETS / "qr.png"
    qr.save(svg_path, scale=10, border=2, dark="#08060f", light=None, xmldecl=False)
    qr.save(png_path, scale=24, border=4, dark="#08060f", light="#ffffff")
    inline = qr.svg_inline(scale=10, border=0, dark="#08060f", light=None,
                           svgclass=None, lineclass=None, omitsize=True)
    print(f"  QR versão {qr.version} ({qr.symbol_size()[0]}x{qr.symbol_size()[0]} módulos)")
    return {"svg": svg_path, "png": png_path, "inline": inline}


# ---------------------------------------------------------------- html
def html_pagina(qr_inline: str, fontes: str) -> str:
    html = TEMPLATE_INDEX
    html = html.replace("/*__FONTES__*/", fontes)
    html = html.replace("{{QR_INLINE}}", qr_inline)
    html = html.replace("{{PASTA}}", EVENTO["pasta"])
    html = html.replace("{{NOME}}", EVENTO["nome"])
    html = html.replace("{{ANO}}", EVENTO["ano"])
    html = html.replace("{{ASSINATURA}}", EVENTO["assinatura"])
    html = html.replace("{{HASH}}", EVENTO["hash"])
    return html


def html_placa(qr_inline: str, fontes: str) -> str:
    html = TEMPLATE_PLACA
    html = html.replace("/*__FONTES__*/", fontes)
    html = html.replace("{{QR_INLINE}}", qr_inline)
    html = html.replace("{{PASTA}}", EVENTO["pasta"])
    html = html.replace("{{NOME}}", EVENTO["nome"])
    html = html.replace("{{ANO}}", EVENTO["ano"])
    html = html.replace("{{ASSINATURA}}", EVENTO["assinatura"])
    html = html.replace("{{HASH}}", EVENTO["hash"])
    return html


def main() -> int:
    print("GOLDLOG 2026 — gerando pacote")
    fontes = _baixar_fontes()
    alvo = EVENTO["pasta"] if EVENTO["qr_alvo"] == "pasta" else EVENTO["pagina_url"]
    if not alvo:
        print("[erro] qr_alvo='pagina' sem pagina_url"); return 1
    print(f"QR aponta para: {alvo[:70]}...")
    qr = gerar_qr(alvo)

    (RAIZ / "index.html").write_text(html_pagina(qr["inline"], fontes), encoding="utf-8")
    (RAIZ / "placa-a5.html").write_text(html_placa(qr["inline"], fontes), encoding="utf-8")

    for nome in ("index.html", "placa-a5.html", "assets/qr.svg", "assets/qr.png"):
        p = RAIZ / nome
        print(f"  {nome:22} {p.stat().st_size / 1024:8.1f} KB")
    return 0


# =====================================================================
TEMPLATE_INDEX = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<script>document.documentElement.className='js';</script>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>GOLDLOG 2026 — suas fotos estão aqui</title>
<meta name="description" content="As fotos da cabine do GOLDLOG 2026. Toque no botão, abra a pasta e baixe em alta resolução.">
<meta name="theme-color" content="#050409">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23050409'/%3E%3Ctext x='16' y='24' font-size='20' font-family='Arial Black,Arial' font-weight='900' text-anchor='middle' fill='%23ff2e88'%3EG%3C/text%3E%3C/svg%3E">
<meta property="og:title" content="GOLDLOG 2026 — suas fotos">
<meta property="og:description" content="Click Mais · fotos digitais do evento">
<meta property="og:type" content="website">
<style>
/*__FONTES__*/

*,*::before,*::after{box-sizing:border-box}
:root{
  --ink:#050409; --ink2:#0b0714; --ink3:#120b1f;
  --neon:#ff2e88; --violet:#8b5cf6; --cyan:#2ee6f6;
  --cream:#f6f1e7; --text:#f4efff; --muted:rgba(244,239,255,.68);
  --display:"Anton","Bebas Neue","Haettenschweiler","Arial Narrow",Impact,sans-serif;
  --body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
  --wrap:min(1120px,92vw);
}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;overflow-x:clip}
body{
  margin:0;background:var(--ink);color:var(--text);font-family:var(--body);
  font-size:16px;line-height:1.55;overflow-x:hidden;
  -webkit-font-smoothing:antialiased;
}
img,svg{display:block;max-width:100%}
a{color:inherit;text-decoration:none}
::selection{background:var(--neon);color:#fff}

/* ---------- camadas de fundo ---------- */
.bg{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.bg::before{ /* base quente */
  content:"";position:absolute;inset:-20%;
  background:
    radial-gradient(60% 50% at 15% 8%,rgba(255,46,136,.30),transparent 60%),
    radial-gradient(55% 45% at 85% 18%,rgba(139,92,246,.30),transparent 62%),
    radial-gradient(70% 60% at 50% 100%,rgba(46,230,246,.12),transparent 65%);
  filter:blur(10px);
}
.bg::after{ /* grade em perspectiva */
  content:"";position:absolute;left:-40%;right:-40%;bottom:-6vh;height:52vh;
  background-image:
    linear-gradient(to right,rgba(255,46,136,.30) 1px,transparent 1px),
    linear-gradient(to bottom,rgba(139,92,246,.26) 1px,transparent 1px);
  background-size:64px 64px;
  transform:perspective(420px) rotateX(72deg);
  transform-origin:bottom center;
  mask-image:linear-gradient(to top,#000 5%,transparent 82%);
  -webkit-mask-image:linear-gradient(to top,#000 5%,transparent 82%);
  opacity:.55;
}
.grain{
  position:fixed;inset:0;z-index:3;pointer-events:none;opacity:.20;mix-blend-mode:overlay;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)' opacity='.55'/%3E%3C/svg%3E");
}
.vignette{position:fixed;inset:0;z-index:2;pointer-events:none;
  background:radial-gradient(120% 90% at 50% 40%,transparent 45%,rgba(3,2,8,.72) 100%)}
.scanline{position:fixed;left:0;right:0;height:2px;z-index:2;pointer-events:none;
  background:linear-gradient(90deg,transparent,rgba(255,46,136,.65),rgba(46,230,246,.5),transparent);
  filter:blur(.4px);opacity:.5;animation:varrer 9s linear infinite}
@keyframes varrer{0%{top:-2%}100%{top:102%}}

/* ---------- estrutura ---------- */
.wrap{width:var(--wrap);margin-inline:auto;position:relative;z-index:4}
header.topo{position:relative;z-index:5;display:flex;align-items:center;justify-content:space-between;
  gap:16px;padding:22px 0 0}
.marca{display:flex;align-items:center;gap:10px;font-size:11px;letter-spacing:.22em;
  text-transform:uppercase;color:rgba(244,239,255,.9);font-weight:700}
.marca .ponto{width:7px;height:7px;border-radius:50%;background:var(--neon);
  box-shadow:0 0 10px var(--neon),0 0 22px rgba(255,46,136,.6);animation:pulsar 2.6s ease-in-out infinite}
@keyframes pulsar{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.45;transform:scale(.8)}}
.edicao{font-family:var(--mono);font-size:10px;letter-spacing:.24em;text-transform:uppercase;
  color:rgba(244,239,255,.74);border:1px solid rgba(244,239,255,.24);border-radius:999px;padding:7px 13px}

/* ---------- hero ---------- */
.hero{min-height:100svh;display:flex;flex-direction:column;justify-content:center;
  padding:clamp(24px,5vh,56px) 0 clamp(36px,7vh,64px);position:relative}
.hero-grid{display:grid;gap:clamp(26px,5vh,40px);grid-template-columns:1fr;align-items:end;
  margin-top:clamp(22px,6vh,56px)}
.hero-lado,.titulo,.trap{min-width:0;max-width:100%}
@media(min-width:900px){
  .hero-grid{grid-template-columns:1.12fr .88fr;gap:clamp(28px,4vw,64px)}
  .hero-info{padding-bottom:.4rem}
}
.hero-info .tagline{margin-top:0}
.eyebrow{display:flex;align-items:center;gap:12px;font-family:var(--mono);font-size:11px;
  letter-spacing:.3em;text-transform:uppercase;color:var(--neon);margin:0 0 12px}
.eyebrow::before{content:"";width:34px;height:1px;flex:none;
  background:linear-gradient(90deg,var(--neon),transparent)}

h1.titulo{margin:0;font-family:var(--display);font-weight:400;text-transform:uppercase;
  line-height:.86;letter-spacing:-.02em}
h1.titulo .dia{
  display:block;font-size:clamp(1.45rem,6.6vw,3.1rem);letter-spacing:.36em;
  color:rgba(255,255,255,.10);
  -webkit-text-stroke:1.2px rgba(255,255,255,.82);margin:0 0 .2em}
h1.titulo .trap{
  display:block;position:relative;font-size:clamp(5.2rem,31vw,19rem);
  background:linear-gradient(178deg,#ffffff 2%,#ffd7ea 26%,var(--neon) 58%,#7c3aed 96%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
  filter:drop-shadow(0 0 22px rgba(255,46,136,.42)) drop-shadow(0 0 70px rgba(139,92,246,.38));
  animation:tremor 7s ease-in-out infinite;
}
h1.titulo .trap::before,
h1.titulo .trap::after{
  content:attr(data-txt);position:absolute;inset:0;background:none;-webkit-background-clip:border-box;
  background-clip:border-box;pointer-events:none;mix-blend-mode:screen;filter:blur(.4px)}
h1.titulo .trap::before{color:rgba(255,46,136,.55);transform:translate(-3px,1px);opacity:.55}
h1.titulo .trap::after{color:rgba(46,230,246,.45);transform:translate(3px,-1px);opacity:.42}
@keyframes tremor{
  0%,100%{filter:drop-shadow(0 0 22px rgba(255,46,136,.42)) drop-shadow(0 0 70px rgba(139,92,246,.38))}
  46%{filter:drop-shadow(0 0 26px rgba(255,46,136,.55)) drop-shadow(0 0 84px rgba(139,92,246,.46))}
  48%{filter:drop-shadow(0 0 14px rgba(255,46,136,.30)) drop-shadow(0 0 52px rgba(139,92,246,.28))}
  50%{filter:drop-shadow(0 0 24px rgba(255,46,136,.50)) drop-shadow(0 0 76px rgba(139,92,246,.42))}
}
/* o título é ajustado à largura por JS; fica oculto só enquanto isso acontece */
.js .trap{opacity:0}
.js .trap.pronto{opacity:1;transition:opacity .45s ease}
.ano-linha{display:flex;align-items:center;gap:clamp(14px,3vw,26px);margin-top:clamp(10px,2vh,20px)}
.ano{flex:none;font-family:var(--display);font-size:clamp(2.2rem,8vw,4.6rem);letter-spacing:.12em;
  color:rgba(255,255,255,.10);-webkit-text-stroke:1.4px rgba(255,255,255,.9);
  text-shadow:0 0 26px rgba(139,92,246,.55)}
.ano-linha .traco{height:1px;flex:1;background:linear-gradient(90deg,rgba(255,46,136,.8),rgba(255,46,136,.05))}

.tagline{margin:clamp(20px,4vh,34px) 0 0;max-width:31ch;font-size:clamp(1rem,2.2vw,1.18rem);
  color:rgba(244,239,255,.82);text-wrap:pretty}
.tagline strong{color:#fff;font-weight:800}
.tagline .menor{display:block;margin-top:8px;font-size:.86em;color:var(--muted)}

.acoes{display:grid;grid-template-columns:1fr;gap:4px;margin-top:clamp(26px,4vh,38px)}
@media(min-width:560px){.acoes{display:flex;flex-wrap:wrap;gap:12px;align-items:center}}
.btn{display:inline-flex;align-items:center;gap:11px;border-radius:999px;
  padding:17px 27px;font-weight:800;font-size:.86rem;letter-spacing:.09em;text-transform:uppercase;
  transition:transform .18s ease,box-shadow .25s ease,background .25s ease}
.btn svg{width:16px;height:16px;flex:none;transition:transform .2s ease}
.btn:active{transform:translateY(1px) scale(.99)}
.btn-primario{justify-content:center;width:100%;color:#0a0410;background:linear-gradient(100deg,#ffe9f3,var(--neon) 42%,#b06bff);
  box-shadow:0 10px 34px rgba(255,46,136,.42),0 0 0 1px rgba(255,255,255,.18) inset}
@media(min-width:560px){.btn-primario{width:auto}}
.btn-primario:hover{box-shadow:0 14px 46px rgba(255,46,136,.6),0 0 0 1px rgba(255,255,255,.28) inset}
.btn-primario:hover svg{transform:translate(3px,-3px)}
.btn-fantasma{color:var(--text);border:1px solid rgba(244,239,255,.22);
  background:rgba(255,255,255,.04);backdrop-filter:blur(8px)}
.btn-fantasma:hover{border-color:rgba(255,46,136,.65);background:rgba(255,46,136,.09)}
@media(max-width:559px){
  .btn-fantasma{border:0;background:none;padding:14px 2px;justify-content:flex-start;
    color:rgba(244,239,255,.78);font-size:.78rem}
  .btn-fantasma:hover{background:none;color:#fff}
}

.nota{display:flex;align-items:center;gap:9px;margin-top:16px;font-family:var(--mono);
  font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:rgba(244,239,255,.74)}
.nota .ok{width:5px;height:5px;border-radius:50%;background:var(--cyan);box-shadow:0 0 9px var(--cyan)}

/* ---------- ticker ---------- */
.ticker{position:relative;z-index:4;border-block:1px solid rgba(244,239,255,.10);
  background:rgba(8,5,15,.72);overflow:hidden;padding:11px 0;
  mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.ticker .trilha{display:flex;gap:26px;width:max-content;animation:correr 26s linear infinite;
  font-family:var(--mono);font-size:11px;letter-spacing:.26em;text-transform:uppercase;
  color:rgba(244,239,255,.62);white-space:nowrap}
.ticker .trilha span{display:flex;align-items:center;gap:26px}
.ticker .trilha span::after{content:"◆";color:var(--neon);font-size:8px}
@keyframes correr{from{transform:translateX(0)}to{transform:translateX(-50%)}}

/* ---------- seções ---------- */
section{position:relative;z-index:4;padding:clamp(58px,11vh,110px) 0}
h2{font-family:var(--display);font-weight:400;text-transform:uppercase;
  font-size:clamp(1.9rem,6vw,3.2rem);letter-spacing:-.01em;margin:0 0 8px;line-height:1}
h2 em{font-style:normal;color:var(--neon);text-shadow:0 0 26px rgba(255,46,136,.55)}
.sub{color:var(--muted);margin:0 0 clamp(28px,5vh,44px);max-width:52ch;font-size:.95rem}

.passos{display:grid;gap:14px;grid-template-columns:1fr}
@media(min-width:760px){.passos{grid-template-columns:repeat(3,1fr);gap:18px}}
.passo{position:relative;border:1px solid rgba(244,239,255,.11);border-radius:18px;
  padding:26px 22px 24px;background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.012));
  overflow:hidden}
.passo::before{content:"";position:absolute;top:0;left:0;right:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,46,136,.8),transparent)}
.passo .num{font-family:var(--mono);font-size:11px;letter-spacing:.2em;color:var(--neon);opacity:.9}
.passo h3{margin:14px 0 7px;font-size:1.02rem;font-weight:800;letter-spacing:.01em}
.passo p{margin:0;font-size:.9rem;color:rgba(244,239,255,.66);line-height:1.6}

.bloco-qr{display:grid;gap:clamp(24px,4vw,46px);align-items:center;grid-template-columns:1fr}
@media(min-width:820px){.bloco-qr{grid-template-columns:.85fr 1fr}}
.cartao-qr{position:relative;background:var(--cream);border-radius:22px;padding:22px 22px 18px;
  box-shadow:0 0 0 1px rgba(255,255,255,.16),0 22px 60px rgba(255,46,136,.20),0 0 90px rgba(139,92,246,.18);
  max-width:340px;margin-inline:auto}
.cartao-qr .qr{width:100%}
.cartao-qr .qr svg{width:100%;height:auto;shape-rendering:crispEdges}
.cartao-qr .legenda{margin:14px 0 0;text-align:center;color:#141018;font-family:var(--mono);
  font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:700}
.cartao-qr::after{content:"";position:absolute;inset:-2px;border-radius:24px;pointer-events:none;
  background:linear-gradient(140deg,rgba(255,46,136,.9),transparent 38%,transparent 62%,rgba(46,230,246,.75));
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);
  -webkit-mask-composite:xor;mask-composite:exclude;padding:2px}
.qr-texto .btn{margin-top:20px}
.url{display:flex;align-items:center;gap:9px;margin-top:18px;padding:9px 14px;
  border:1px dashed rgba(244,239,255,.22);border-radius:10px;font-family:var(--mono);
  font-size:10.5px;color:var(--muted);width:100%;max-width:100%;min-width:0}
.url span{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.copia{background:none;border:0;color:var(--neon);font-family:var(--mono);font-size:10px;
  letter-spacing:.1em;cursor:pointer;padding:2px 0;text-transform:uppercase;flex:none}
.copia:hover{text-decoration:underline}
.qr-texto,.bloco-qr{min-width:0}

footer{position:relative;z-index:4;border-top:1px solid rgba(244,239,255,.10);
  padding:34px 0 46px;display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between;
  align-items:center;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);
  font-family:var(--mono)}
footer .assin{color:rgba(244,239,255,.86);font-weight:700;letter-spacing:.2em}

/* ---------- revelação ---------- */
.js .rev{opacity:0;transform:translateY(18px)}
.js .rev.vis{opacity:1;transform:none;transition:opacity .7s cubic-bezier(.2,.7,.2,1),transform .7s cubic-bezier(.2,.7,.2,1)}

@media(prefers-reduced-motion:reduce){
  *,*::before,*::after{animation:none!important;transition:none!important}
  .rev{opacity:1;transform:none}
  html{scroll-behavior:auto}
}
:focus-visible{outline:2px solid var(--cyan);outline-offset:3px;border-radius:6px}
</style>
</head>
<body>
<div class="bg" aria-hidden="true"></div>
<div class="scanline" aria-hidden="true"></div>
<div class="vignette" aria-hidden="true"></div>
<div class="grain" aria-hidden="true"></div>

<div class="hero">
  <div class="wrap">
    <header class="topo">
      <div class="marca"><span class="ponto" aria-hidden="true"></span>{{ASSINATURA}}</div>
      <div class="edicao">{{HASH}}</div>
    </header>

    <div class="hero-grid">
      <div class="hero-lado">
        <p class="eyebrow">Cabine de fotos do evento</p>

        <h1 class="titulo">
          <span class="dia">Confraternização</span>
          <span class="trap" data-txt="GOLDLOG">GOLDLOG</span>
          <span class="ano-linha"><span class="ano">{{ANO}}</span><span class="traco" aria-hidden="true"></span></span>
        </h1>
      </div>

      <div class="hero-info">
        <p class="tagline">
          Suas fotos <strong>já estão prontas</strong>.
          <span class="menor">Você veio pelo Instagram. Abra a pasta, toque na foto e salve no celular.</span>
        </p>

        <div class="acoes">
          <a class="btn btn-primario" href="{{PASTA}}" target="_blank" rel="noopener noreferrer">
            Encontre sua foto aqui
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7"/><path d="M9 7h8v8"/></svg>
          </a>
          <a class="btn btn-fantasma" href="#como">
            Como funciona
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"/><path d="m6 13 6 6 6-6"/></svg>
          </a>
        </div>

        <p class="nota"><span class="ok" aria-hidden="true"></span>Pasta oficial do evento · OneDrive</p>
      </div>
    </div>
  </div>
</div>

<div class="ticker" aria-hidden="true">
  <div class="trilha">
    <span>GOLDLOG {{ANO}}</span><span>Fotos digitais</span><span>{{ASSINATURA}}</span><span>Baixe em alta</span><span>{{HASH}}</span>
    <span>GOLDLOG {{ANO}}</span><span>Fotos digitais</span><span>{{ASSINATURA}}</span><span>Baixe em alta</span><span>{{HASH}}</span>
  </div>
</div>

<section id="como">
  <div class="wrap">
    <h2 class="rev">Três passos, <em>zero</em> complicação</h2>
    <p class="sub rev">A cabine salva a foto na pasta do evento em segundos. Você só precisa abrir, escolher e baixar.</p>
    <div class="passos">
      <article class="passo rev">
        <div class="num">01</div>
        <h3>Toque no link da bio</h3>
        <p>No Instagram, toque no link da bio. Ele abre direto a pasta do evento.</p>
      </article>
      <article class="passo rev">
        <div class="num">02</div>
        <h3>Abra a foto</h3>
        <p>Toque no arquivo para ver inteira. Se pedir o aplicativo, escolha continuar no navegador.</p>
      </article>
      <article class="passo rev">
        <div class="num">03</div>
        <h3>Salve e poste</h3>
        <p>Segure a imagem e escolha salvar. Depois marque <strong>{{HASH}}</strong> quando publicar.</p>
      </article>
    </div>
  </div>
</section>

<section id="qr">
  <div class="wrap">
    <div class="bloco-qr">
      <div class="cartao-qr rev">
        <div class="qr" role="img" aria-label="QR code para a pasta de fotos do GOLDLOG 2026">
          {{QR_INLINE}}
        </div>
        <p class="legenda">Aponte a câmera</p>
      </div>
      <div class="qr-texto rev">
        <h2>Está com alguém?</h2>
        <p class="sub">Este QR abre a mesma pasta sem passar pelo Instagram. Mostre para quem estava na cabine com você — funciona na câmera nativa do iPhone e do Android, sem instalar leitor.</p>
        <a class="btn btn-primario" href="{{PASTA}}" target="_blank" rel="noopener noreferrer">
          Encontre sua foto aqui
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7"/><path d="M9 7h8v8"/></svg>
        </a>
        <div class="url">
          <span id="urlPasta">{{PASTA}}</span>
          <button class="copia" type="button" id="btnCopia">copiar</button>
        </div>
      </div>
    </div>
  </div>
</section>

<footer class="wrap">
  <span class="assin">{{ASSINATURA}}</span>
  <span>{{NOME}} {{ANO}} · fotos digitais</span>
</footer>

<script>
(function(){
  /* título do tamanho exato da coluna — recalcula a cada mudança de largura */
  var trap = document.querySelector('.trap');
  function ajustarTitulo(){
    if(!trap) return;
    var caixa = trap.clientWidth || trap.parentElement.clientWidth;
    if(!caixa) return;
    var alvo = caixa * 0.996;
    trap.style.fontSize = '100px';
    /* três passadas: a métrica da fonte não é perfeitamente linear */
    for(var i = 0; i < 3; i++){
      var r = document.createRange(); r.selectNodeContents(trap);
      var largura = r.getBoundingClientRect().width;
      var atual = parseFloat(getComputedStyle(trap).fontSize);
      if(!largura || !atual) break;
      if(Math.abs(largura - alvo) < 0.5) break;
      trap.style.fontSize = (atual * alvo / largura).toFixed(2) + 'px';
    }
    var teto = window.innerHeight * 0.42;
    if(parseFloat(trap.style.fontSize) > teto){ trap.style.fontSize = teto.toFixed(2) + 'px'; }
    trap.classList.add('pronto');
  }
  ajustarTitulo();
  if(document.fonts && document.fonts.ready){ document.fonts.ready.then(ajustarTitulo); }
  if('ResizeObserver' in window && trap){
    new ResizeObserver(ajustarTitulo).observe(trap.parentElement);
  }
  var rt;
  window.addEventListener('resize', function(){ clearTimeout(rt); rt = setTimeout(ajustarTitulo, 120); });
  window.addEventListener('orientationchange', ajustarTitulo);

  var alvos = document.querySelectorAll('.rev');
  if(!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches){
    alvos.forEach(function(el){ el.classList.add('vis'); });
  } else {
    var io = new IntersectionObserver(function(ents){
      ents.forEach(function(e){
        if(e.isIntersecting){ e.target.classList.add('vis'); io.unobserve(e.target); }
      });
    }, {rootMargin:'0px 0px -8% 0px', threshold:.05});
    alvos.forEach(function(el){ io.observe(el); });
  }

  var btn = document.getElementById('btnCopia');
  var alvo = document.getElementById('urlPasta');
  if(btn && alvo){
    btn.addEventListener('click', function(){
      var txt = alvo.textContent.trim();
      var ok = function(){ btn.textContent = 'copiado'; setTimeout(function(){ btn.textContent = 'copiar'; }, 1800); };
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(txt).then(ok).catch(function(){ fallback(txt, ok); });
      } else { fallback(txt, ok); }
    });
    function fallback(txt, ok){
      var t = document.createElement('textarea');
      t.value = txt; t.setAttribute('readonly',''); t.style.position = 'fixed'; t.style.opacity = '0';
      document.body.appendChild(t); t.select();
      try{ document.execCommand('copy'); ok(); }catch(e){ btn.textContent = 'copie manualmente'; }
      document.body.removeChild(t);
    }
  }
})();
</script>
</body>
</html>
"""


# =====================================================================
TEMPLATE_PLACA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Placa A5 — GOLDLOG 2026</title>
<style>
/*__FONTES__*/
*,*::before,*::after{box-sizing:border-box}
html,body{margin:0;padding:0;background:#111;font-family:"Inter",system-ui,sans-serif}
:root{--neon:#ff2e88;--violet:#8b5cf6;--cyan:#2ee6f6;--cream:#f6f1e7}
.folha{
  width:148mm;height:210mm;margin:0 auto;background:#050409;color:#f4efff;
  position:relative;overflow:hidden;display:flex;flex-direction:column;
  align-items:center;justify-content:space-between;padding:14mm 12mm 11mm;
}
.folha::before{content:"";position:absolute;inset:-25%;
  background:
    radial-gradient(48% 40% at 14% 6%,rgba(255,46,136,.42),transparent 62%),
    radial-gradient(46% 38% at 86% 16%,rgba(139,92,246,.42),transparent 64%),
    radial-gradient(70% 50% at 50% 104%,rgba(46,230,246,.18),transparent 66%);
}
.folha > *{position:relative;z-index:1}
.marca{font-size:7pt;letter-spacing:.28em;text-transform:uppercase;color:rgba(244,239,255,.72);
  font-weight:700;display:flex;align-items:center;gap:5px}
.marca i{width:4px;height:4px;border-radius:50%;background:var(--neon);box-shadow:0 0 6px var(--neon);display:block}
.dia{font-family:"Anton","Arial Narrow",Impact,sans-serif;font-size:10pt;letter-spacing:.5em;
  text-transform:uppercase;color:transparent;-webkit-text-stroke:.8px rgba(244,239,255,.6);
  margin:6mm 0 0;padding-left:.5em}
.trap{font-family:"Anton","Arial Narrow",Impact,sans-serif;font-size:58pt;line-height:.86;
  text-transform:uppercase;margin:0;letter-spacing:-.02em;
  background:linear-gradient(178deg,#fff 4%,#ffd7ea 28%,var(--neon) 60%,#7c3aed 98%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
  filter:drop-shadow(0 0 6mm rgba(255,46,136,.45))}
.ano{font-family:"Anton","Arial Narrow",Impact,sans-serif;font-size:26pt;letter-spacing:.14em;
  color:transparent;-webkit-text-stroke:1.1px rgba(244,239,255,.85);margin:3mm 0 0}
.qr{background:#fff;border-radius:6mm;padding:5mm;width:82mm;
  box-shadow:0 0 0 .4mm rgba(255,255,255,.2),0 4mm 14mm rgba(255,46,136,.28)}
.qr svg{width:100%;height:auto;shape-rendering:crispEdges}
.inst{text-align:center;margin-top:5mm}
.inst strong{display:block;font-size:14pt;letter-spacing:.01em}
.inst span{display:block;font-size:8.5pt;letter-spacing:.14em;text-transform:uppercase;
  color:rgba(244,239,255,.78);margin-top:2mm}
.inst .ajuda{display:block;font-size:7.5pt;letter-spacing:.02em;text-transform:none;
  color:rgba(244,239,255,.6);margin-top:3.5mm}
.rodape{font-size:7pt;letter-spacing:.2em;text-transform:uppercase;color:rgba(244,239,255,.6);
  text-align:center}
@media print{
  html,body{background:#fff}
  .folha{margin:0;box-shadow:none}
  @page{size:A5 portrait;margin:0}
}
@media screen{.folha{box-shadow:0 20px 60px rgba(0,0,0,.6);margin:24px auto}}
</style>
</head>
<body>
<div class="folha">
  <div class="marca"><i></i>{{ASSINATURA}}</div>
  <div style="text-align:center">
    <div class="dia">Confraternização</div>
    <div class="trap">GOLDLOG</div>
    <div class="ano">{{ANO}}</div>
  </div>
  <div class="qr" aria-label="QR code da pasta de fotos">{{QR_INLINE}}</div>
  <div class="inst">
    <strong>Escaneie para ver suas fotos</strong>
    <span>Abra a câmera e aponte para o código</span>
    <span class="ajuda">Não conseguiu? Peça ajuda à equipe da cabine.</span>
  </div>
  <div class="rodape">{{HASH}} · fotos digitais · baixe em alta resolução</div>
</div>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
