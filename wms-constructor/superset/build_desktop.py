#!/usr/bin/env python3
"""Страница отчётов с вкладками: ВСЁ на одной странице и одном порту (8091).

Зачем: главная Superset (slug «home») ограничена Markdown и CSS Superset. Эта оболочка живёт
вне Superset. Сверху в левом углу полоса вкладок: «Ярлыки» (сетка значков), «Подробно»
(прежняя главная Superset) и по одной вкладке на каждый открытый отчёт. Отчёт открывается во
вкладке, а при переключении на другую вкладку НЕ сбрасывается: у каждой вкладки свой фрейм,
он скрывается, но остаётся в памяти, пока пользователь не закроет вкладку («×»). Кнопка «↻»
перезагружает отчёт (данные берутся из WMS при загрузке, открытая вкладка сама не обновляется).
Предел: 8 открытых отчётов. Вкладка загружается при первом показе.

Кнопки внутри отчётов не меняются: «← Главная» и ссылки на другие отчёты перехватывает
скрипт оболочки (фрейм и страница с одного адреса, поэтому доступ к его документу разрешён):
«← Главная» возвращает на вкладку, откуда отчёт открыт; ссылка на отчёт открывает его новой
вкладкой. При прямом открытии отчёта через 8090 кнопки работают как раньше.
Не перехватываются: ссылки, начинающиеся с «#» (кнопки страниц таблиц Superset вида #page-N), и ссылка отчёта на самого себя
(исправлено 2026-12-08: раньше такой перехват отменял клик и страницы таблиц во вкладках не переключались).

Состояние в адресе: #tiles, #detail, #r/<slug> («Назад» и обновление страницы работают);
список открытых отчётов хранит sessionStorage браузера (на время сессии).

Как устроено на сервере: Caddy на 8091 отдаёт эту страницу только на «/», остальное
проксирует на superset-viewer:8090 (единый список закрытых адресов остаётся там). X-Frame-Options:
SAMEORIGIN от Superset разрешает показ с того же адреса.

Вкладка «Ярлыки» (с 2026-12-08): ОДНА панель «Таблицы», один ярлык = одна таблица (список PANELS ниже).
Ярлык-ссылка только у существующего опубликованного дашборда, остальные серые «скоро».
CARDS из build_home.py (читается как текст, build_home не запускается) используется только для
названий вкладок ВСЕХ прежних отчётов: через «Подробно» и ссылки внутри отчётов они по-прежнему
открываются во вкладках, хотя ярлыков на «Ярлыках» у них больше нет.

Запуск (на wmssql, в каталоге superset):
    SUPERSET_URL=http://<адрес>:8088 python3 build_desktop.py
Результат: desktop/index.html (монтируется в контейнер superset-desktop, см. docker-compose.yml).
"""
import ast, html, json, os, sys

from sscli import SS, clean

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "desktop", "index.html")
MAX_TABS = 8

ICONS = {  # slug дашборда -> значок (эмодзи: ничего подключать не нужно)
    "wms-attention": "⚠️", "wms-pulse": "💓",
    "wms-stock-parallel": "📦", "wms-stock-issues": "🚧", "wms-places": "🗄️", "wms-inventory": "📋",
    "wms-receipts": "🚚", "wms-reconcile-receipts": "⚖️",
    "wms-orders": "🧾",
    "tasks-pilot": "✅", "wms-staff-workload": "👷",
    "wms-movement": "🔄", "wms-product-movement": "🔎",
    "wms-exchange": "🔁", "wms-reconcile-orders": "⚖️", "wms-km": "🏷️",
    "wms-manual-ops": "✍️", "wms-system-ops": "⚙️", "wms-cell-slice": "🗃️",
}


def load_cards():
    src = open(os.path.join(HERE, "build_home.py"), encoding="utf-8").read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "CARDS" for t in node.targets):
            return ast.literal_eval(node.value)
    sys.exit("CARDS не найден в build_home.py")


CARDS = load_cards()
s = SS()
st, r = s.call("GET", "/api/v1/dashboard/?q=" + json.dumps({"page_size": 100}))
if st >= 300:
    sys.exit("список дашбордов: " + clean(r)[:300])
dash = {d["slug"]: d for d in r.get("result", []) if d.get("slug")}
ready = lambda slug: bool(slug and dash.get(slug) and dash[slug].get("published"))

# Панели вкладки «Ярлыки»: (название, пояснение, (тёмный, светлый, фон), [(название ярлыка, slug дашборда)]).
# slug рабочие: дашборд с таким slug, когда будет построен и опубликован, сам станет ссылкой после build_desktop.py.
PANELS = [
    ("Таблицы", "Одна таблица — один ярлык. Серый ярлык («скоро») — таблица ещё не построена.",
     ("#1F3A5F", "#3C78B8", "#EAF1F9"),
     [("Не системные операции", "wms-manual-ops"),
      ("Системные операции", "wms-system-ops"),
      ("Срез по ячейкам", "wms-cell-slice")]),
]

CSS = """
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;padding-top:42px;background:#F4F5F7;color:#1F2A3A;font-family:'Segoe UI',Inter,Arial,sans-serif}
body.fm{overflow:hidden}
#bar{position:fixed;top:0;left:0;right:0;height:42px;display:flex;align-items:flex-end;gap:4px;padding:0 10px;
 background:#DCE2EB;z-index:10;overflow-x:auto;white-space:nowrap}
.tab{display:flex;align-items:center;height:34px;border-radius:10px 10px 0 0;background:#EEF1F6;color:#44546A;
 font-weight:600;flex:0 0 auto}
.tab:hover{background:#F7F8FB}
.tab.on{background:#fff;color:#1F3A5F;box-shadow:0 3px 0 #3C78B8 inset}
.tl{display:block;padding:0 14px;line-height:34px;color:inherit;text-decoration:none;max-width:240px;
 overflow:hidden;text-overflow:ellipsis}
.tb{border:0;background:none;color:#6B778A;font-size:16px;cursor:pointer;padding:0 7px;height:34px;line-height:34px}
.tb:hover{color:#B3263E;background:rgba(0,0,0,.06)}
.tb[data-a=r]:hover{color:#1F3A5F}
#msg{position:fixed;top:48px;left:50%;transform:translateX(-50%);background:#FFF3CD;color:#5C4A00;padding:8px 16px;
 border-radius:10px;box-shadow:0 3px 10px rgba(0,0,0,.2);z-index:20}
#msg[hidden]{display:none}
.wrap{max-width:1500px;margin:0 auto;padding:14px 18px 28px}
body.fm #tilesView{display:none}
.banner{display:flex;align-items:center;justify-content:center;height:64px;border-radius:14px;
 background:linear-gradient(90deg,#1F3A5F,#3C78B8);color:#fff;font-size:30px;font-weight:700;
 box-shadow:0 3px 10px rgba(31,58,95,.25)}
.hint{background:#fff;border-radius:12px;padding:12px 18px;color:#5A6678;text-align:center;margin:14px 0 16px}
.group{background:#fff;border-radius:14px;padding:14px 16px 16px;margin-bottom:14px;border-left:8px solid var(--c1)}
.group h2{margin:0 0 4px;font-size:19px;color:var(--c1)}
.group p{margin:0 0 12px;color:#6B778A;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:12px}
.tile{display:flex;flex-direction:column;align-items:center;text-align:center;padding:12px 6px 10px;border-radius:12px;
 text-decoration:none;color:#1F2A3A;border:1px solid transparent;transition:background .15s,border-color .15s,transform .15s}
.tile:hover{background:var(--bg);border-color:var(--c2);transform:translateY(-2px)}
.ico{display:flex;align-items:center;justify-content:center;width:68px;height:68px;border-radius:18px;font-size:36px;
 background:linear-gradient(145deg,var(--c1),var(--c2));box-shadow:0 3px 8px rgba(0,0,0,.18)}
.lbl{margin-top:9px;font-size:14px;font-weight:600;line-height:1.25}
.soon{opacity:.45;cursor:default;filter:grayscale(1)}
.soon:hover{background:none;border-color:transparent;transform:none}
.soon small{margin-top:3px;font-size:11px;color:#6B778A}
#frames{position:fixed;top:42px;left:0;right:0;bottom:0;pointer-events:none}
.fr{position:absolute;top:0;left:0;width:100%;height:100%;border:0;background:#fff;visibility:hidden}
.fr.cur{visibility:visible;pointer-events:auto}
noscript{display:block;background:#FFF3CD;padding:10px 16px;border-radius:10px;margin-bottom:12px}
"""

TITLES = {slug: title for _t, _d, items in CARDS for title, slug in items if ready(slug)}
TITLES.update({slug: title for _n, _d, _c, items in PANELS for title, slug in items if ready(slug)})

JS = """
(function(){
  var TITLES = %s;
  var HOME = '/superset/dashboard/home/?standalone=2';
  var MAX = %d;
  var body = document.body, bar = document.getElementById('bar'), frames = document.getElementById('frames'),
      msg = document.getElementById('msg');
  var tabs = {}, order = [], active = 'tiles', tilesY = 0, msgTimer = null;
  function has(k){ return Object.prototype.hasOwnProperty.call(TITLES, k); }
  function srcOf(key){ return key === 'detail' ? HOME : '/superset/dashboard/' + key + '/?standalone=2'; }
  function hashOf(key){ return key === 'tiles' ? '#tiles' : (key === 'detail' ? '#detail' : '#r/' + key); }
  function keyOfHash(){
    var h = (location.hash || '#tiles').slice(1);
    if (h === 'detail') return 'detail';
    if (h.indexOf('r/') === 0 && has(h.slice(2))) return h.slice(2);
    return 'tiles';
  }
  function say(t){
    msg.textContent = t; msg.hidden = false; clearTimeout(msgTimer);
    msgTimer = setTimeout(function(){ msg.hidden = true; }, 5000);
  }
  function save(){ try { sessionStorage.setItem('wmsOpen', JSON.stringify(order)); } catch (e) {} }
  function go(key){ var h = hashOf(key); if (location.hash === h) route(); else location.hash = h; }
  function limitMsg(){ say('Открыто ' + MAX + ' отчётов. Закройте ненужные вкладки, чтобы открыть ещё.'); }

  function hook(t){
    try {
      var d = t.frame.contentDocument;
      if (!d || d.__wmsHooked) return;
      d.__wmsHooked = true;
      d.addEventListener('click', function(e){
        if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
        if (!a) return;
        var raw = a.getAttribute('href') || '';
        if (raw.charAt(0) === '#' || raw.toLowerCase().indexOf('javascript:') === 0) return;   // кнопки страниц таблиц (#page-N) и т.п. обрабатывает сам Superset
        var u;
        try { u = new URL(a.href, location.href); } catch (x) { return; }
        if (u.origin !== location.origin) return;
        var p = u.pathname.split('/');
        if (p[1] !== 'superset' || p[2] !== 'dashboard' || !p[3]) return;
        if (p[3] === t.key) return;   // ссылка отчёта на самого себя: как обычно
        if (p[3] === 'home') {
          if (t.key === 'detail') return;
          e.preventDefault(); e.stopPropagation();
          go((t.origin === 'tiles' || tabs[t.origin]) ? t.origin : 'tiles');
          return;
        }
        if (has(p[3])) {
          e.preventDefault(); e.stopPropagation();
          openReport(p[3], t.key);
        }
      }, true);
    } catch (x) {}
  }

  function mk(key, origin){
    if (tabs[key]) return tabs[key];
    var fr = document.createElement('iframe');
    fr.className = 'fr'; fr.title = key === 'detail' ? 'Подробно' : TITLES[key];
    frames.appendChild(fr);
    var t = tabs[key] = { key: key, frame: fr, origin: origin || 'tiles', loaded: false, el: null };
    fr.addEventListener('load', function(){ if (t.loaded) hook(t); });
    if (key === 'detail') {
      t.el = document.getElementById('t-detail');
    } else {
      var el = document.createElement('div');
      el.className = 'tab'; el.setAttribute('data-key', key);
      el.innerHTML = '<a class="tl" href="' + hashOf(key) + '"></a>' +
        '<button class="tb" data-a="r" title="Обновить отчёт">↻</button>' +
        '<button class="tb" data-a="x" title="Закрыть вкладку">×</button>';
      el.firstChild.textContent = TITLES[key];
      bar.appendChild(el); t.el = el; order.push(key); save();
    }
    return t;
  }

  function show(key){
    if (active === 'tiles' && key !== 'tiles') tilesY = window.pageYOffset || 0;
    var t = key === 'tiles' ? null : tabs[key];
    if (t && !t.loaded) { t.loaded = true; t.frame.src = srcOf(key); }
    Object.keys(tabs).forEach(function(k){
      tabs[k].frame.classList.toggle('cur', k === key);
      tabs[k].el.classList.toggle('on', k === key);
    });
    document.getElementById('t-tiles').classList.toggle('on', key === 'tiles');
    body.classList.toggle('fm', key !== 'tiles');
    if (key === 'tiles') window.scrollTo(0, tilesY);
    active = key;
  }

  function route(){
    var key = keyOfHash();
    if (key !== 'tiles' && !tabs[key]) {
      if (key !== 'detail' && order.length >= MAX) { limitMsg(); go(active); return; }
      mk(key, active);
    }
    show(key);
  }

  function openReport(slug, fromKey){
    if (!tabs[slug]) {
      if (order.length >= MAX) { limitMsg(); return; }
      mk(slug, fromKey);
    }
    go(slug);
  }

  function closeTab(key){
    var t = tabs[key];
    if (!t) return;
    var o = t.origin;
    t.frame.parentNode.removeChild(t.frame);
    if (key !== 'detail') t.el.parentNode.removeChild(t.el);
    delete tabs[key];
    order = order.filter(function(k){ return k !== key; });
    save();
    if (active === key) go((o === 'tiles' || !tabs[o]) ? 'tiles' : o);
  }

  function reloadTab(key){
    var t = tabs[key];
    if (!t || !t.loaded) { go(key); return; }
    try { t.frame.contentWindow.location.reload(); } catch (e) { t.frame.src = srcOf(key); }
  }

  bar.addEventListener('click', function(e){
    var b = e.target && e.target.closest ? e.target.closest('.tb') : null;
    if (!b) return;
    e.preventDefault();
    var key = b.parentNode.getAttribute('data-key');
    if (b.getAttribute('data-a') === 'x') closeTab(key); else reloadTab(key);
  });

  try {
    (JSON.parse(sessionStorage.getItem('wmsOpen') || '[]') || []).forEach(function(k){
      if (has(k) && order.length < MAX) mk(k, 'tiles');
    });
  } catch (e) {}
  window.addEventListener('hashchange', route);
  route();
})();
""" % (json.dumps(TITLES, ensure_ascii=False), MAX_TABS)

parts = []
report = []
for theme, desc, (dark, light, bg), items in PANELS:
    tiles = []
    for title, slug in items:
        ico = ICONS.get(slug, "📄")
        body = '<span class="ico">%s</span><span class="lbl">%s</span>' % (ico, html.escape(title))
        if ready(slug):
            tiles.append('<a class="tile" href="#r/%s">%s</a>' % (html.escape(slug), body))
            report.append((title, "ярлык"))
        else:
            tiles.append('<span class="tile soon">%s<small>скоро</small></span>' % body)
            report.append((title, "скоро"))
    parts.append('<section class="group" style="--c1:%s;--c2:%s;--bg:%s"><h2>%s</h2><p>%s</p><div class="grid">%s</div></section>'
                 % (dark, light, bg, html.escape(theme), html.escape(desc), "".join(tiles)))

PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Склад «Меридиан»: отчёты</title>
<style>%s</style></head><body>
<div id="bar">
<div class="tab on" id="t-tiles"><a class="tl" href="#tiles">Ярлыки</a></div>
<div class="tab" id="t-detail" data-key="detail"><a class="tl" href="#detail">Подробно</a><button class="tb" data-a="r" title="Обновить">↻</button></div>
</div>
<div id="msg" hidden></div>
<div class="wrap" id="tilesView">
<div class="banner">Склад АО «Меридиан»: отчёты</div>
<div class="hint">Нажмите на значок, чтобы открыть таблицу во вкладке. Открытый отчёт остаётся во вкладке, пока вы её не закроете (×). Кнопка ↻ в названии вкладки заново берёт данные из системы WMS.</div>
<noscript>Для работы страницы включите JavaScript в браузере.</noscript>
%s
</div>
<div id="frames"></div>
<script>%s</script></body></html>
""" % (CSS, "\n".join(parts), JS)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(PAGE)
print("записано:", OUT, "(%d байт)" % len(PAGE.encode("utf-8")))
for t, st_ in report:
    print("  %-32s %s" % (t, st_))
