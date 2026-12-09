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
/* Оформление по образцу 1С (Бухгалтерия, «Такси»), цвета измерены по скриншоту заказчика 2026-12-09:
   боковая панель #FCEE9E, основная кнопка #FFE534, выделенная строка #FFF2C9, акцент рамки #F8C830, линия активной вкладки #238259,
   фон полос и шапки таблицы #F2F2F4, рамки #CECCCF, шрифт Arial. Расположение элементов не менялось, только оформление. */
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;padding-top:42px;background:#FFFFFF;color:#333333;font-family:Arial,"Helvetica Neue",Helvetica,sans-serif;font-size:13px}
body.fm{overflow:hidden}
#bar{position:fixed;top:0;left:0;right:0;height:42px;display:flex;align-items:flex-end;gap:0;padding:0 6px;
 background:#F2F2F4;border-bottom:1px solid #CECCCF;z-index:10;overflow-x:auto;white-space:nowrap}
.tab{display:flex;align-items:center;height:36px;background:transparent;color:#333333;border-right:1px solid #DDDDE0;flex:0 0 auto}
.tab:hover{background:#E9E9EC}
.tab.on{background:#FFFFFF;color:#000000;box-shadow:inset 0 -3px 0 #238259;border-right-color:#CECCCF}
.tl{display:block;padding:0 14px;line-height:36px;color:inherit;text-decoration:none;max-width:240px;overflow:hidden;text-overflow:ellipsis}
.tb{border:0;background:none;color:#8A8A8A;font-family:inherit;font-size:15px;cursor:pointer;padding:0 7px;height:36px;line-height:36px}
.tb:hover{color:#000000;background:#E0E0E4}
.tb[data-a=x]:hover{color:#B3263E}
#msg{position:fixed;top:48px;left:50%;transform:translateX(-50%);background:#FFF2C9;color:#333333;border:1px solid #F8C830;padding:8px 16px;
 border-radius:3px;box-shadow:0 2px 8px rgba(0,0,0,.18);z-index:20}
#msg[hidden]{display:none}
.wrap{max-width:1500px;margin:0 auto;padding:14px 18px 28px}
body.fm #tilesView{display:none}
.banner{display:flex;align-items:center;justify-content:center;height:56px;border:1px solid #E6D77C;border-radius:3px;
 background:#FCEE9E;color:#000000;font-size:22px;font-weight:400}
.hint{background:#FFFFFF;border:1px solid #CECCCF;border-radius:3px;padding:10px 16px;color:#404040;text-align:center;margin:12px 0 14px}
.group{background:#FFFFFF;border:1px solid #CECCCF;border-left:4px solid #F8C830;border-radius:3px;padding:12px 16px 14px;margin-bottom:12px}
.group h2{margin:0 0 4px;font-size:16px;font-weight:700;color:#000000}
.group p{margin:0 0 10px;color:#666666;font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:8px}
.tile{display:flex;flex-direction:column;align-items:center;text-align:center;padding:10px 6px 8px;border-radius:3px;
 text-decoration:none;color:#000000;border:1px solid transparent}
.tile:hover{background:#FFF2C9;border-color:#F8C830}
.ico{display:flex;align-items:center;justify-content:center;width:60px;height:60px;border-radius:4px;font-size:32px;
 background:#FCEE9E;border:1px solid #E6D77C}
.lbl{margin-top:8px;font-size:13px;font-weight:400;line-height:1.25}
.soon{opacity:.5;cursor:default;filter:grayscale(1)}
.soon:hover{background:none;border-color:transparent}
.soon small{margin-top:3px;font-size:11px;color:#666666}
#frames{position:fixed;top:42px;left:0;right:0;bottom:0;pointer-events:none}
.fr{position:absolute;top:0;left:0;width:100%;height:100%;border:0;background:#FFFFFF;visibility:hidden}
.fr.cur{visibility:visible;pointer-events:auto}
noscript{display:block;background:#FFF2C9;border:1px solid #F8C830;padding:10px 16px;border-radius:3px;margin-bottom:12px}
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
