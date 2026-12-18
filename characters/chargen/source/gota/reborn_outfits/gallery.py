"""Build the local comparison viewer alongside the shaded and wireframe renders."""
import argparse
import json
import shutil
from pathlib import Path

from register import HERE, HEROES, read


def build(output):
    art = output / "art"
    art.mkdir(parents=True, exist_ok=True)
    heroes = []
    for slug in HEROES:
        source = HERE.parent / slug
        stats = read(source / "verification.json")
        heroes.append(dict(slug=slug, name=stats["name"], triangles=stats["triangles"],
                           slots=len(stats["slots"])))
        shutil.copyfile(source / "turnaround.png", art / (slug + ".png"))
    data = json.dumps(heroes, ensure_ascii=True).replace("<", r"\u003c")
    (output / "index.html").write_text(PAGE.replace("/*HEROES*/", data), encoding="utf-8")


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GotA Reborn · Turnarounds</title>
<style>
:root { color-scheme:dark; --ink:#f3f4f6; --soft:#b0b7c1; --accent:#96ede1; --edge:#373d46 }
* { box-sizing:border-box }
body { background:#171a1f; color:var(--ink); margin:0; font:14px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif }
button,a { display:inline-flex; align-items:center; justify-content:center; gap:7px; font:inherit;
  font-weight:530; color:var(--soft); text-decoration:none; border:none; background:none; cursor:pointer;
  border-radius:6px; white-space:nowrap; padding:0 10px; min-height:34px }
button:hover,a:hover { background:#303640; color:var(--ink) }
button[aria-pressed=true] { color:var(--accent); background:#2a4344 }
button:focus-visible,a:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
svg { width:18px; height:18px; fill:none; stroke:currentColor; stroke-width:1.7; stroke-linecap:round; stroke-linejoin:round }
main { max-width:2400px; margin:auto; padding:0 24px }
header,nav,footer,.group,h1,.brand { display:flex; align-items:center }
header,footer { justify-content:space-between; gap:10px }
header { height:60px; border-bottom:1px solid var(--edge) }
.brand { gap:10px; font-size:16px; font-weight:690; letter-spacing:-.3px }
.brand svg { width:27px; height:30px; stroke:none }
.brand span { color:var(--soft); font-size:14px; font-weight:450; padding-left:12px; border-left:1px solid var(--edge) }
small { font:550 10px ui-monospace,monospace; letter-spacing:.5px; color:var(--soft) }
.group { gap:4px }
nav { display:grid; grid-template-columns:repeat(5,1fr); margin:10px 0; gap:5px }
nav button { gap:11px; padding:6px 8px; min-height:48px }
nav button::before { content:""; flex:0 0 auto; width:36px; height:36px; border-radius:7px;
  background:#e9edf5 var(--face) var(--pos) / 600% auto no-repeat }
#viewport { width:100%; margin:auto; position:relative; overflow:auto; border-radius:8px;
  aspect-ratio:2; max-height:calc(100vh - 211px); max-height:calc(100dvh - 211px); min-height:200px }
#frame { --at:50%; position:relative; width:100%; aspect-ratio:2; margin:auto; background:#e9edf5;
  border-radius:8px; overflow:hidden; touch-action:pan-y; user-select:none; -webkit-user-select:none }
img { display:block; width:100%; height:100%; object-fit:contain; pointer-events:none }
#overlay { position:absolute; inset:0; clip-path:inset(0 0 0 var(--at)) }
[hidden] { display:none !important }
#handle { position:absolute; top:0; left:var(--at); bottom:0; width:2px; background:#202932;
  box-shadow:0 0 0 1px #ffffff88; transform:translateX(-50%); pointer-events:none }
#handle svg { background:#202932; color:white; position:absolute; top:50%; left:50%; transform:translate(-50%,-50%);
  width:34px; height:34px; padding:5px; border-radius:50%; box-shadow:0 1px 6px #1115 }
#slider { appearance:none; -webkit-appearance:none; background:transparent; position:absolute; inset:0;
  margin:0; width:100%; height:100%; opacity:0; cursor:ew-resize; touch-action:pan-y }
#slider::-webkit-slider-thumb { appearance:none; -webkit-appearance:none; width:1px; height:100% }
#slider::-moz-range-thumb { width:1px; border:0 }
#slider:focus-visible + #handle svg { outline:3px solid #007f83; outline-offset:2px }
#frame.zoomed { touch-action:auto; cursor:grab }
#frame.zoomed #slider { left:calc(var(--at) - 21px); width:42px; touch-action:none }
#frame.dragging { cursor:grabbing }
footer { padding:14px 0; min-height:76px }
h1 { margin:0; font-size:17px; letter-spacing:-.4px; gap:10px }
#stats { color:var(--soft); font-size:12px; font-variant-numeric:tabular-nums }
#modes { padding:4px; background:#101216; border:1px solid #292e36; border-radius:10px }
#model { background:var(--accent); color:#132d30; font-weight:650; padding:0 14px; margin-left:5px }
#model:hover { background:#b6fff3 }
#zoom { min-width:60px }
@media(min-width:941px) and (min-height:610px) {
  #viewport { width:min(100%,calc((100vh - 211px) * 2)); width:min(100%,calc((100dvh - 211px) * 2)) }
}
@media(max-width:940px), (max-height:609px) {
  main { padding:0 12px }
  #viewport { max-height:none; min-height:0 }
  footer { flex-wrap:wrap }
  #modes { order:-1; width:100% }
  #modes button { flex:1; padding:0 4px }
  nav button { flex-direction:column; gap:4px; font-size:12px; padding:6px 1px }
  header small,.brand span { display:none }
  header { height:50px }
}
@media(max-width:560px) {
  body { font-size:12px }
  main { padding:0 7px }
  .brand { font-size:14px; gap:5px }
  .brand svg { width:20px }
  header a { padding:0 3px; gap:4px }
  nav { margin:7px 0; gap:2px }
  nav button { font-size:10px; white-space:normal; line-height:1.15; justify-content:flex-start }
  nav button::before { width:39px; height:39px }
  #modes { gap:0 }
  h1 { font-size:15px }
  #stats { font-size:11px }
  #model { margin:0; padding:0 9px }
  #zoom { min-width:44px; padding:0 4px }
}
</style>
<main>
  <header>
    <div class="brand">
      <svg viewBox="0 0 28 30" aria-hidden="true"><path fill="#99eee1" d="m14 0 13 7-13 8L1 7z"/>
        <path fill="#5cc1b2" d="M1 9l12 7v13L1 22z"/><path fill="#34867d" d="M15 16l12-7v6l-12 7z"/>
        <path fill="#99eee1" d="M15 24l12-7v5l-12 7z"/></svg>
      GotA Reborn <span>Turnarounds</span>
    </div>
    <div class="group">
      <a href="GotA-Reborn-Wardrobe.blend" title="Open the editable Blender wardrobe">Wardrobe <small>BLEND</small></a>
      <a href="GotA-Reborn-Chargen.zip" download title="Download the modular clothing library">Clothing pack <small>ZIP</small></a>
    </div>
  </header>
  <nav aria-label="Hero"></nav>
  <div id="viewport">
    <div id="frame">
      <img id="base" alt="">
      <img id="overlay" alt="Wireframe projected over the original artwork" hidden>
      <input type="range" id="slider" aria-label="Shaded model on the left, wireframe over artwork on the right" min="1" max="99" value="50" hidden>
      <div id="handle" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m8 7-5 5 5 5m8-10 5 5-5 5"/></svg></div>
    </div>
  </div>
  <footer>
    <div aria-live="polite"><h1></h1><div id="stats"></div></div>
    <div class="group" id="modes" role="group" aria-label="Display mode">
      <button title="1 · Shaded model">Shaded</button>
      <button title="2 · Mesh edges over the approved turnaround">Wire overlay</button>
      <button title="3 · Approved turnaround">Original</button>
      <button title="4 · Drag to compare shaded model and wire overlay">Compare</button>
    </div>
    <div class="group">
      <button id="zoom" title="Zoom in and drag to pan">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/></svg>
        <span>2×</span>
      </button>
      <a id="model" download><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>Model GLB</a>
    </div>
  </footer>
</main>
<script>
const heroes = /*HEROES*/;
const $ = selector => document.querySelector(selector);
const viewport = $('#viewport'), frame = $('#frame'), slider = $('#slider');
const modes = [...document.querySelectorAll('#modes button')];
let index = Math.max(0, heroes.findIndex(h => h.slug === location.hash.slice(1)));
let mode = 0, zoom = 1, drag = null;
const tabs = heroes.map((hero, i) => {
  const tab = document.createElement('button');
  tab.textContent = hero.name;
  tab.style.setProperty('--face', 'url("art/' + hero.slug + '.png")');
  tab.style.setProperty('--pos', ['12.8% 11%', '12% 14%', '13% 28%', '12.4% 10%', '12% 14%'][i]);
  tab.title = hero.name + ' · Left or right arrow to switch heroes';
  tab.onclick = () => show(i, mode);
  $('nav').append(tab);
  return tab;
});
function show(next, view) {
  index = (next + heroes.length) % heroes.length;
  mode = view;
  const {name, slug, triangles, slots} = heroes[index];
  tabs.forEach((btn,i) => btn.setAttribute('aria-pressed', i === index));
  modes.forEach((btn,i) => btn.setAttribute('aria-pressed', i === mode));
  $('h1').textContent = name;
  $('#stats').textContent = triangles.toLocaleString('en-US') + ' triangles · ' + slots + ' slots';
  $('#model').href = slug + '.glb';
  $('#model').title = 'Download ' + name;
  $('#base').alt = name + ' · ' + modes[view].textContent + ' · front, side and back';
  const src = mode === 2 ? 'art/' + slug + '.png' : slug + (mode === 1 ? '-wire.png' : '-model.png');
  if ($('#base').getAttribute('src') !== src) $('#base').src = src;
  if (mode === 3) $('#overlay').src = slug + '-wire.png';
  $('#overlay').hidden = slider.hidden = $('#handle').hidden = mode !== 3;
}
modes.forEach((btn,i) => btn.onclick = () => show(index,i));
slider.oninput = () => frame.style.setProperty('--at', slider.value + '%');
$('#zoom').onclick = () => {
  zoom = zoom === 1 ? 2 : 1;
  frame.style.width = 100 * zoom + '%';
  frame.classList.toggle('zoomed', zoom > 1);
  $('#zoom span').textContent = zoom > 1 ? 'Fit' : '2×';
  viewport.scrollLeft = (frame.offsetWidth - viewport.clientWidth) / 2;
  viewport.scrollTop = (frame.offsetHeight - viewport.clientHeight) / 2;
};
frame.onpointerdown = e => {
  if (e.button || zoom === 1 || (e.pointerType === 'touch' && e.target !== slider)) return;
  e.preventDefault();
  frame.setPointerCapture(e.pointerId);
  drag = {split:e.target === slider, x:e.clientX + viewport.scrollLeft, y:e.clientY + viewport.scrollTop};
  frame.classList.toggle('dragging', !drag.split);
};
frame.onpointermove = e => {
  if (!drag) return;
  if (drag.split) {
    slider.value = (e.clientX - frame.getBoundingClientRect().left) / frame.offsetWidth * 100;
    slider.oninput();
  } else {
    viewport.scrollLeft = drag.x - e.clientX;
    viewport.scrollTop = drag.y - e.clientY;
  }
};
frame.onlostpointercapture = () => { drag = null; frame.classList.remove('dragging'); };
document.onkeydown = e => {
  if (e.altKey || e.metaKey || e.ctrlKey) return;
  if (e.key === 'Escape' && zoom > 1) $('#zoom').click();
  if (/^[1-4]$/.test(e.key)) show(index, +e.key - 1);
  if (e.target !== slider && ['ArrowLeft','ArrowRight'].includes(e.key)) {
    e.preventDefault();
    show(index + (e.key === 'ArrowLeft' ? -1 : 1), mode);
  }
};
show(index, mode);
</script>
</html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
