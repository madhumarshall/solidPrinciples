#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from catalog import CatalogError, SolidCatalog
from latest_updates import check_latest_updates
from snippets.languages import LANGUAGE_EXAMPLES

ROOT = Path(__file__).resolve().parent


def catalog_payload() -> dict[str, Any]:
    catalog = SolidCatalog()
    for language, examples in LANGUAGE_EXAMPLES.items():
        try:
            catalog.validate_keys(set(examples))
        except CatalogError as exc:
            raise CatalogError(f"{language}: {exc}") from exc
    group_name = "SOLID Principles"
    return {
        "title": "SOLID Principles Explorer",
        "groups": [
            {
                "name": group_name,
                "summary": "Five principles for maintainable object-oriented design.",
                "topics": [
                    {
                        "id": item["id"],
                        "name": f'{item["short"]} — {item["name"]}',
                        "summary": item.get("definition", ""),
                        "group": group_name,
                    }
                    for item in catalog.principles
                ],
            }
        ],
        "languages": list(LANGUAGE_EXAMPLES),
    }


def topic_payload(topic_id: str) -> dict[str, Any]:
    catalog = SolidCatalog()
    item = catalog.by_id.get(topic_id)
    if item is None:
        raise KeyError(topic_id)
    return {
        **item,
        "group": "SOLID Principles",
        "examples": [
            {
                "language": language,
                "label": language.capitalize(),
                "variant": variant.upper(),
                "code": code,
            }
            for language, examples in LANGUAGE_EXAMPLES.items()
            for variant, code in examples[topic_id].items()
        ],
    }


PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>SOLID Principles Explorer</title>
  <style>
    :root{color-scheme:dark;font-family:system-ui,sans-serif;background:#0b1220;color:#e5edf8}
    body{margin:0}header{padding:1rem 1.5rem;background:#111d31;border-bottom:1px solid #31415a;display:flex;gap:.8rem;align-items:center;position:sticky;top:0;z-index:2}
    h1{font-size:1.25rem;margin:0;flex:1}.toolbar{display:flex;gap:.6rem;flex-wrap:wrap;margin:1.2rem 0}
    main{max-width:1180px;margin:auto;padding:1rem 1.5rem 3rem}input,select,button{font:inherit;border-radius:.45rem;border:1px solid #47617f;padding:.55rem .7rem;background:#17263b;color:inherit}
    button{cursor:pointer}button:hover{background:#263b58}.search{flex:1;min-width:15rem}.group{margin:1.5rem 0}.group>p{color:#9eb0c7}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:.8rem}.card{display:block;text-align:left;padding:1rem;background:#142137;border:1px solid #2d405c;border-radius:.7rem;color:inherit}
    .card:hover{border-color:#69a8ff;background:#182b47}.muted{color:#aab8ca}.detail-meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:.8rem}
    .panel{padding:1rem;background:#142137;border:1px solid #2d405c;border-radius:.7rem}.code-panel{margin:1rem 0}.code-head{display:flex;justify-content:space-between;align-items:center;gap:1rem}
    pre{overflow:auto;padding:1rem;background:#07101d;border-radius:.5rem;line-height:1.45;white-space:pre;tab-size:4}a{color:#8bc1ff}ul{padding-left:1.2rem}.danger{border-color:#9d4c55}.status{min-height:1.4rem}dialog{max-width:760px;width:calc(100% - 2rem);background:#111d31;color:#e5edf8;border:1px solid #47617f;border-radius:.75rem}.updates-head{display:flex;justify-content:space-between;align-items:center;gap:1rem}.updates-source{margin:1rem 0;padding:1rem;background:#17263b;border-radius:.55rem}.online-label{color:#7ee0ad}.fallback-label{color:#ffd37a}
  </style>
</head>
<body>
<header><button id="home">Home</button><button id="back">Back</button><h1>SOLID Principles Explorer</h1><button id="latest">Latest Updates</button><button id="quit" class="danger">Quit server</button></header>
<main><p class="muted">Examples are displayed only; code is never executed by this server.</p><section id="app"><p>Loading catalog...</p></section><div id="status" class="status"></div></main>
<dialog id="updates"><div id="updates-body">Checking official sources...</div><button id="updates-close">Close</button></dialog>
<script>
const app=document.querySelector('#app'), statusEl=document.querySelector('#status');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let catalog, selectedLanguage='all';
async function json(url,options){const response=await fetch(url,options);if(!response.ok)throw new Error(await response.text());return response.json()}
function list(name){return (name||[]).map(x=>`<li>${esc(x)}</li>`).join('')}
async function home(){
  if(!catalog)catalog=await json('/api/catalog');
  const groups=catalog.groups;
  app.innerHTML=`<h2>All ${groups.reduce((n,g)=>n+g.topics.length,0)} principles</h2>
    <div class="toolbar"><input id="search" class="search" placeholder="Search topics, groups, or descriptions">
    <select id="group"><option value="">All groups</option>${groups.map(g=>`<option>${esc(g.name)}</option>`).join('')}</select>
    <select id="language"><option value="all">All languages</option>${catalog.languages.map(l=>`<option>${esc(l)}</option>`).join('')}</select></div><div id="results"></div>`;
  const render=()=>{
    const q=document.querySelector('#search').value.trim().toLowerCase(),group=document.querySelector('#group').value,language=document.querySelector('#language').value;
    selectedLanguage=language;
    const shown=groups.filter(g=>!group||g.name===group).map(g=>({...g,topics:g.topics.filter(t=>!q||`${g.name} ${t.name} ${t.summary}`.toLowerCase().includes(q))})).filter(g=>g.topics.length);
    document.querySelector('#results').innerHTML=shown.map(g=>`<section class="group"><h2>${esc(g.name)}</h2><p>${esc(g.summary)}</p><div class="grid">${g.topics.map(t=>`<button class="card" data-id="${esc(t.id)}"><strong>${esc(t.name)}</strong><p class="muted">${esc(t.summary)}</p><small>${language==='all'?'Java + Python':esc(language)}</small></button>`).join('')}</div></section>`).join('')||'<p>No topics match.</p>';
    document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>location.hash='/topic/'+encodeURIComponent(b.dataset.id));
  };
  ['search','group','language'].forEach(id=>document.querySelector('#'+id).oninput=render);render();
}
async function detail(id){
  const t=await json('/api/topic/'+encodeURIComponent(id));
  const examples=t.examples.filter(e=>selectedLanguage==='all'||e.language===selectedLanguage);
  app.innerHTML=`<button onclick="location.hash=''">← Home</button><h2>${esc(t.name)}</h2><p class="muted">${esc(t.group)}</p>
  <div class="detail-meta"><div class="panel"><h3>Definition</h3><p>${esc(t.definition)}</p><h3>Problem</h3><p>${esc(t.problem)}</p><h3>Flow</h3><p>${esc(t.flow)}</p><h3>Refactoring</h3><p>${esc(t.refactor)}</p></div>
  <div class="panel"><h3>Violation symptom</h3><p>${esc(t.smell)}</p><h3>Use cases</h3><ul>${list(t.useCases)}</ul><h3>Benefits</h3><ul>${list(t.benefits)}</ul><h3>Tradeoffs</h3><ul>${list(t.tradeoffs)}</ul></div></div>
  <h2>BAD and GOOD examples (not executed by this UI)</h2>${examples.map((e,i)=>`<section class="code-panel panel"><div class="code-head"><h3>${esc(e.label)} — ${esc(e.variant)}</h3><button data-copy="${i}">Copy code</button></div><pre><code>${esc(e.code)}</code></pre></section>`).join('')}`;
  document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{try{await navigator.clipboard.writeText(examples[Number(button.dataset.copy)].code);button.textContent='Copied';}catch{const ta=document.createElement('textarea');ta.value=examples[Number(button.dataset.copy)].code;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();button.textContent='Copied';}});
}
async function route(){try{const m=location.hash.match(/^#\\/topic\\/(.+)$/);m?await detail(decodeURIComponent(m[1])):await home()}catch(e){app.innerHTML=`<p>Unable to load: ${esc(e.message)}</p>`}}
window.onhashchange=route;document.querySelector('#home').onclick=()=>location.hash='';document.querySelector('#back').onclick=()=>history.length>1?history.back():location.hash='';
document.querySelector('#updates-close').onclick=()=>document.querySelector('#updates').close();
document.querySelector('#latest').onclick=async()=>{const dialog=document.querySelector('#updates'),body=document.querySelector('#updates-body');body.innerHTML='<p>Checking official sources...</p>';dialog.showModal();try{const data=await json('/api/latest-updates');body.innerHTML=`<div class="updates-head"><h2>Latest Updates</h2><strong class="${data.online?'online-label':'fallback-label'}">${esc(data.status.toUpperCase())}</strong></div><p class="muted">Checked at ${esc(data.checked_at)}</p>${data.sources.map(s=>`<section class="updates-source"><strong class="${s.status==='online'?'online-label':'fallback-label'}">${esc(s.status.toUpperCase())} · ${esc(s.name)}</strong>${s.latest_release?`<p><b>Latest release:</b> ${esc(s.latest_release)}</p>`:''}<p><b>What changed:</b> ${esc(s.what_changed)}</p><p><b>Why it matters:</b> ${esc(s.why_it_matters)}</p><p><b>Learn next:</b> ${esc(s.learn_next)}</p><a href="${esc(s.url)}" target="_blank" rel="noreferrer">Official source</a>${s.release_url&&s.release_url!==s.url?` · <a href="${esc(s.release_url)}" target="_blank" rel="noreferrer">Release notes</a>`:''}</section>`).join('')}<p class="muted">${esc(data.limitation)}</p>`}catch(e){body.innerHTML=`<p>Updates could not be checked: ${esc(e.message)}</p>`}};
document.querySelector('#quit').onclick=async()=>{if(!confirm('Stop the local UI server?'))return;try{await json('/quit',{method:'POST'});statusEl.textContent='Server stopped. You can close this tab.'}catch(e){statusEl.textContent='Server stopped.'}document.querySelector('#quit').disabled=true};route();
</script></body></html>"""


class UiHandler(BaseHTTPRequestHandler):
    server_version = "LearningCatalog/1.0"

    def send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, payload: Any) -> None:
        self.send_bytes(status, "application/json; charset=utf-8", json.dumps(payload).encode())

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path in ("", "/", "/index.html"):
            self.send_bytes(200, "text/html; charset=utf-8", PAGE.encode())
        elif path == "/api/latest-updates":
            self.send_json(200, check_latest_updates())
        elif path == "/api/catalog":
            self.send_json(200, catalog_payload())
        elif path.startswith("/api/topic/"):
            try:
                self.send_json(200, topic_payload(path.removeprefix("/api/topic/")))
            except KeyError:
                self.send_json(404, {"error": "Topic not found"})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path == "/quit":
            self.send_json(200, {"ok": True, "message": "Server shutting down"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        else:
            self.send_json(404, {"error": "Not found"})

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"{self.address_string()} - {fmt % args}")


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    catalog_payload()
    return ThreadingHTTPServer((host, port), UiHandler)


def main() -> int:
    parser = argparse.ArgumentParser(description="Browse the local SOLID catalog in a browser.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        server = create_server(args.host, args.port)
    except (CatalogError, OSError) as exc:
        parser.error(str(exc))
    host, port = server.server_address
    print(f"Open http://{host}:{port}/ (codes are displayed only, never executed)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
