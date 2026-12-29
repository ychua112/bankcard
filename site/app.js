(function () {
  "use strict";
  var D = window.OFFER_DATA, main = document.getElementById("main");
  if (!D) { main.textContent = "優惠資料載入失敗，請重新整理頁面。"; return; }

  // ---------- 工具 ----------
  function h(tag, attrs) {
    var e = document.createElement(tag), kids = [].slice.call(arguments, 2);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v == null || v === false) return;
      if (k.slice(0, 2) === "on") e.addEventListener(k.slice(2), v);
      else if (k === "value") e.value = v;
      else e.setAttribute(k, v === true ? "" : v);
    });
    (function add(list) {
      list.forEach(function (c) {
        if (Array.isArray(c)) add(c);
        else if (c != null && c !== false) e.append(c);
      });
    })(kids);
    return e;
  }
  function names(list) { var m = {}; list.forEach(function (x) { m[x.id] = x.name; }); return m; }
  // 發卡銀行分組，組內依此順序排列；沒列到的新機構歸在最後一組
  var BANK_GROUPS = [
    ["公股銀行", "bot land tcb first hncb chb mega tbb"],
    ["民營銀行", "ctbc cathay esun taishin fubon sinopac yuanta kgi skbank ubot feib scsb sunny tcbb bok entie cota hwatai"],
    ["外商與其他發卡機構", "hsbc dbs sc amex rakuten"]
  ].map(function (g) { return { name: g[0], ids: g[1].split(" "), banks: [] }; });
  D.banks.forEach(function (b) {
    (BANK_GROUPS.filter(function (g) { return g.ids.indexOf(b.id) >= 0; })[0] || BANK_GROUPS[BANK_GROUPS.length - 1]).banks.push(b);
  });
  BANK_GROUPS.forEach(function (g) {
    function at(b) { var i = g.ids.indexOf(b.id); return i < 0 ? 99 : i; }
    g.banks.sort(function (a, b) { return at(a) - at(b); });
  });
  D.banks = [].concat.apply([], BANK_GROUPS.map(function (g) { return g.banks; }));
  var N = { cat: names(D.categories), bank: names(D.banks), level: names(D.levels), net: names(D.networks), pay: names(D.pays), reward: names(D.rewards) };
  // 以台灣日期為準
  var today = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Taipei", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  function days(iso) { return Math.round((Date.parse(iso) - Date.parse(today)) / 864e5); }
  function md(iso) { return iso.replace(/-/g, "/"); }
  function num(n) { return Math.round(n).toLocaleString("zh-TW"); }
  var OFFERS = D.offers.filter(function (o) { return !o.end || o.end >= today; });
  function active(o) { return !o.start || o.start <= today; }

  // ---------- 卡包（只存在這台裝置） ----------
  var KEY = "cardWallet.v1", wallet = [];
  try { wallet = JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { /* 無法使用時只在本次瀏覽有效 */ }
  if (!Array.isArray(wallet)) wallet = [];
  wallet = wallet.filter(function (w) { return w && N.bank[w.bank] && (w.kind === "card" ? cardName(w.bank, w.id) : N.level[w.id]); });
  function cardName(bank, id) { var c = (D.cards[bank] || []).filter(function (x) { return x.id === id; })[0]; return c && c.name; }
  function wName(w) { return N.bank[w.bank] + " " + (w.kind === "card" ? cardName(w.bank, w.id) : N.level[w.id]); }
  function has(b, k, id) { return wallet.some(function (w) { return w.bank === b && w.kind === k && w.id === id; }); }
  function toggle(b, k, id) {
    if (has(b, k, id)) wallet = wallet.filter(function (w) { return !(w.bank === b && w.kind === k && w.id === id); });
    else wallet.push({ bank: b, kind: k, id: id });
    try { localStorage.setItem(KEY, JSON.stringify(wallet)); } catch (e) { /* 同上 */ }
    badge();
  }
  function badge() { var e = document.getElementById("walletCount"); e.textContent = wallet.length; e.hidden = !wallet.length; }

  // ---------- 收藏（只存在這台裝置） ----------
  // 一併記下名稱與期限，優惠下架後仍能告訴使用者少了哪一筆
  var SAVE_KEY = "savedOffers.v1", saved = [];
  try { saved = JSON.parse(localStorage.getItem(SAVE_KEY)) || []; } catch (e) { /* 同上 */ }
  if (!Array.isArray(saved)) saved = [];
  saved = saved.filter(function (x) { return x && typeof x.id === "string" && typeof x.title === "string"; });
  function isSaved(id) { return saved.some(function (x) { return x.id === id; }); }
  function keep(list) {
    saved = list;
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(saved)); } catch (e) { /* 同上 */ }
    tally();
  }
  function tally() { var e = document.getElementById("savedCount"); e.textContent = saved.length; e.hidden = !saved.length; }
  function heart(o, cls) {
    var e = h("button", { type: "button", class: "heart" + (cls ? " " + cls : ""), "data-save": o.id, "aria-label": "收藏：" + o.title, onclick: function () {
      keep(isSaved(o.id) ? saved.filter(function (x) { return x.id !== o.id; }) : [{ id: o.id, title: o.title, bank: o.bank, end: o.end }].concat(saved));
      // 同一筆優惠可能同時出現在好幾個地方
      document.querySelectorAll("[data-save]").forEach(function (b) { if (b.dataset.save === o.id) b.setAttribute("aria-pressed", String(isSaved(o.id))); });
    } }, icon("i-like"));
    e.setAttribute("aria-pressed", String(isSaved(o.id))); return e;
  }

  // 回傳 "yes"（官網有提到）、"maybe"（官網未寫明，需確認）或 null（不適用）
  function fit(o, w) {
    if (o.bank !== w.bank || o.debit === "only") return null;
    var lv = o.levels.filter(function (x) { return x !== "all"; });
    if (w.kind === "card") {
      if (o.cards.indexOf(w.id) >= 0) return "yes";
      if (o.cards.length) return null;
    } else {
      if (lv.indexOf(w.id) >= 0) return "yes";
      if (lv.length) return null;
    }
    return o.levels.indexOf("all") >= 0 ? "yes" : "maybe";
  }
  function walletFit(o) {
    var best = null;
    wallet.forEach(function (w) { var f = fit(o, w); if (f === "yes" || (f && !best)) best = f; });
    return best;
  }

  // ---------- 版面元件 ----------
  var NS = "http://www.w3.org/2000/svg";
  function icon(name, cls) {
    var e = document.createElementNS(NS, "svg"), ui = name.slice(0, 2) === "i-";
    e.setAttribute("viewBox", name === "chip" ? "0 0 40 30" : ui ? "0 0 24 24" : "0 0 48 48");
    e.setAttribute("class", (ui ? "ui" : name === "chip" ? "chipicon" : name.slice(0, 2) === "j-" ? "jelly" : "duo c-" + name) + (cls ? " " + cls : "")); e.setAttribute("aria-hidden", "true");
    e.innerHTML = window.ICONS[name]; return e;
  }
  // 銀行標誌；缺檔時退回通用銀行圖示
  function bankLogo(id) {
    var e = h("img", { class: "blogo", src: "logos/" + id + ".webp", alt: "", width: 24, height: 24, loading: "lazy", onerror: function () { e.replaceWith(icon("i-bank")); } });
    return e;
  }
  function pill(text, href, light) { return h("a", { class: "pill" + (light ? " light" : ""), href: href }, text, icon("i-next", "arrow")); }
  function hero(title, sub, opt) {
    opt = opt || {};
    return h("div", { class: "hero" + (opt.big ? " big" : "") + (opt.side ? " split" : "") }, h("div", { class: "flow", "aria-hidden": "true" }, Array.from({ length: Math.ceil(Math.max(screen.width, innerWidth) / 46) }, function (_, i) { return h("i", { style: "--i:" + i }); })), h("div", { class: "wrap" },
      h("div", {}, h("h1", {}, title), h("p", { class: "lead" }, sub), opt.extra), opt.side || h("div", { class: "deco", "aria-hidden": "true" }, icon(opt.icon))));
  }
  // ---------- 首頁促銷 banner ----------
  // 各通路挑一檔標示優惠幅度最大的進行中活動，有卡面圖的優先，銀行不重複；剩不到 3 天、額滿或限特定品項的不放
  function picks() {
    var used = {}, out = [];
    ["food", "stay", "overseas", "shopping", "transport", "online", "grocery", "fun"].forEach(function (c) {
      var o = OFFERS.filter(function (x) {
        return !x.by && x.rate && x.rateText && x.end && days(x.end) >= 3 && active(x) && x.debit !== "only" && x.cats.indexOf(c) >= 0 &&
          !used[x.bank] && x.title.length <= 34 && !/額滿|訂閱|套餐|第二|第2|試用|指定國家/.test(x.title + x.summary);
      }).sort(function (a, b) { return !!artOf(b) - !!artOf(a) || b.rate - a.rate || a.end.localeCompare(b.end); })[0];
      if (o && out.length < 6) { used[o.bank] = 1; out.push({ o: o, cat: c }); }
    });
    return out;
  }
  // 官網公開的卡面圖（檔名、卡名、國際組織），只作示意。活動有指定卡片、層級，或國際組織不符時不使用，以免誤會適用卡別
  var CARD_ART = { esun: [["esun", "玉山 Unicard", "visa"]], yuanta: [["yuanta", "元大鑽金智富卡", "visa"]], mega: [["mega", "兆豐世界卡", "mastercard"]],
    taishin: [["taishin", "台新卓富無限卡", "visa"]], ubot: [["ubot", "聯邦賴點卡", "visa"], ["ubot-jcb", "聯邦吉鶴卡", "jcb"]], cathay: [["cathay", "國泰 CUBE 卡", "visa"]],
    tcb: [["tcb", "合庫御璽商旅卡", "visa"]], kgi: [["kgi", "凱基現金回饋卡", "mastercard"]], tbb: [["tbb", "臺灣企銀永續生活悠遊鈦金卡", "mastercard"]],
    land: [["land", "土銀 JCB 極緻卡", "jcb"]], hsbc: [["hsbc", "滙豐現金回饋御璽卡", "visa"]], chb: [["chb", "彰銀 My購卡", "mastercard"]],
    amex: [["amex", "美國運通簽帳白金卡", "amex"]], sinopac: [["sinopac", "永豐 DAWHO 卡", "visa"]] };
  function artOf(o) {
    if (o.cards.length || o.levels.some(function (l) { return l !== "all"; })) return null;
    return (CARD_ART[o.bank] || []).filter(function (a) { return !o.networks.length || o.networks.indexOf(a[2]) >= 0; })[0] || null;
  }
  // 沒有合適卡面圖時，用一張玻璃卡代替
  function glass(o) { return h("div", { class: "glasscard", "aria-hidden": "true" }, icon("chip"), icon("i-wave", "wave"), h("span", {}, N.bank[o.bank])); }
  function promo() {
    var list = picks(), at = 0, timer;
    if (!list.length) return null;
    var slides = list.map(function (x, i) {
      var o = x.o, a = artOf(o), note = a && h("small", { class: "ad-note" }, "卡面示意：" + a[1] + "，來源：" + N.bank[o.bank] + "官網。適用卡別見官網");
      var pic = a ? h("img", { class: a[0] === "taishin" ? "tall" : null, src: "cards/" + a[0] + ".webp", alt: a[1] + "卡面", onerror: function () { pic.replaceWith(glass(o)); note.remove(); } }) : glass(o);
      return h("a", { class: "slide-ad tone" + i % 3, href: o.url, rel: "noopener noreferrer", "aria-haspopup": "dialog", onclick: popup(o) },
        h("b", { class: "ad-bank" }, N.bank[o.bank]),
        h("span", { class: "ad-end" }, "至 " + md(o.end) + (o.register ? "，需登錄" : "")),
        h("div", { class: "ad-card" }, pic),
        h("div", { class: "ad-info" }, h("div", { class: "ad-rate" }, h("strong", {}, o.rateText), h("small", {}, "官網標示最高優惠")),
          h("p", {}, o.title), o.summary && h("small", { class: "ad-sum" }, o.summary)),
        h("div", { class: "ad-base" }, h("span", { class: "ad-cat" }, icon(x.cat), N.cat[x.cat]), note, h("span", { class: "ad-more" }, "前往了解")));
    });
    var dots = list.map(function (x, i) { return h("button", { type: "button", class: "dot", "aria-label": "第 " + (i + 1) + " 檔：" + N.cat[x.cat], onclick: function () { start(); go(i); } }); });
    var box = h("section", { class: "promo", "aria-label": "精選促銷" }, h("div", { class: "stage" }, slides), slides.length > 1 && [step("上一檔", -1, "i-prev"), step("下一檔", 1, "i-next")], h("div", { class: "ctrl" }, dots));
    function step(label, d, pic) {
      return h("button", { type: "button", class: "step " + (d < 0 ? "back" : "ahead"), "aria-label": label, onclick: function () { start(); go((at + d + slides.length) % slides.length); } }, icon(pic));
    }
    function go(i) {
      at = i;
      slides.forEach(function (e, j) { e.classList.toggle("on", j === i); });
      dots.forEach(function (e, j) { if (j === i) e.setAttribute("aria-current", "true"); else e.removeAttribute("aria-current"); });
    }
    // 一直自動輪播；手動換頁後重新計時。滑鼠停在卡片上、用鍵盤操作或開著活動視窗時先不換
    var still = slides.length < 2 || matchMedia("(prefers-reduced-motion:reduce)").matches, mouse = matchMedia("(hover:hover)").matches;
    function start() {
      clearInterval(timer);
      if (still) return;
      timer = setInterval(function () {
        if (!box.isConnected) return clearInterval(timer);
        if (!(mouse && box.matches(":hover")) && !box.querySelector(":focus-visible") && !document.querySelector("dialog[open]")) go((at + 1) % slides.length);
      }, 5000);
    }
    // 手機左右滑動換下一檔
    var x0 = null;
    box.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (e) {
      var dx = e.changedTouches[0].clientX - x0;
      if (x0 != null && Math.abs(dx) > 40) { start(); go((at + (dx < 0 ? 1 : slides.length - 1)) % slides.length); }
      x0 = null;
    });
    go(0); start();
    return box;
  }
  function show(top) {
    var items = [].slice.call(arguments, 1).filter(Boolean), sheet = items.filter(function (x) { return x.classList.contains("sheet"); });
    main.replaceChildren.apply(main, [top, h("div", { class: "wrap page" }, items.filter(function (x) { return sheet.indexOf(x) < 0; }))].concat(sheet));
  }

  // ---------- 適用卡別 ----------
  function cardText(o) {
    var who = [];
    o.cards.forEach(function (c) { who.push(cardName(o.bank, c)); });
    o.levels.forEach(function (l) { who.push(N.level[l]); });
    var card = who.length ? who.join("、") : "層級未註明，請見官網";
    if (o.networks.length) card += "（" + o.networks.map(function (n) { return N.net[n]; }).join("、") + "）";
    if (o.debit === "only") card = "簽帳金融卡";
    else if (o.debit === "ok") card += "，含簽帳金融卡";
    return card;
  }
  // ---------- 活動視窗 ----------
  // 「前往了解」在本站彈出整理好的內容；用 Ctrl／Cmd 點或新分頁開啟時，連結仍通往官網
  function popup(o) {
    return function (e) {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
      e.preventDefault(); openOffer(o);
    };
  }
  function openOffer(o) {
    var left = o.end ? days(o.end) : null, art = !o.img && artOf(o);
    var pic = o.img ? h("img", { src: o.img.src, width: o.img.w, height: o.img.h, alt: "" }) : art ? h("img", { class: "card", src: "cards/" + art[0] + ".webp", alt: art[1] + "卡面示意" }) : null;
    var frame = pic && h("div", { class: "pop-pic" }, pic);
    if (pic) pic.addEventListener("error", function () { frame.remove(); });
    function line(name, value) { return value && [h("dt", {}, name), h("dd", {}, value)]; }
    dialog(frame, function (close) { return [
          h("p", { class: "pop-bank" }, N.bank[o.bank], left != null && left <= 7 && h("span", { class: "due " + (left ? "soon" : "now") }, left ? "剩 " + left + " 天" : "今天截止")),
          h("h2", { id: "popTitle", tabindex: "-1" }, o.title),
          o.rateText && h("p", { class: "pop-rate" }, h("strong", {}, o.rateText), "標示最高優惠"),
          o.summary && h("p", {}, o.summary),
          h("dl", {},
            line("活動期間", o.end ? (o.start ? md(o.start) + " 至 " : "至 ") + md(o.end) : "請見官網"),
            line("適用卡別", cardText(o)),
            line("是否登錄", o.register ? "需要登錄" : "未註明，請見活動說明"),
            line("標示上限", o.cap && num(o.cap)),
            line("回饋方式", o.rewards.map(function (x) { return N.reward[x]; }).join("、")),
            line("支付方式", o.pays.map(function (x) { return N.pay[x]; }).join("、")),
            line("通路", o.cats.map(function (c) { return N.cat[c]; }).join("、"))),
          h("p", { class: "pop-note" }, (o.img && o.img.stock ? "情境照片（Unsplash），非活動圖片。" : pic ? (art ? "卡面示意：" + art[1] + "，來源：" : "圖片來源：") + N.bank[o.bank] + "官網。" : "") + (o.by ? "出處：" + o.by + "。非官網資料。" : "") + "內容為本站整理，完整條件與名額以銀行公告為準。"),
          h("div", { class: "pop-act" },
            h("button", { type: "button", class: "btn", onclick: close }, "關閉"),
            h("a", { href: o.url, target: "_blank", rel: "noopener noreferrer" }, (o.by ? "看原始出處" : "看官網完整條款") + "（另開分頁）"), heart(o))]; });
  }
  function dialog(frame, body) {
    var down = null;
    function close() { box.close(); }
    var box = h("dialog", { class: "pop", "aria-labelledby": "popTitle",
      onmousedown: function (e) { down = e.target; },
      onclick: function (e) { if (e.target === box && down === box) close(); },
      onclose: function () { box.remove(); document.documentElement.classList.remove("locked"); } },
      h("div", { class: "pop-in" },
        h("button", { type: "button", class: "pop-x", "aria-label": "關閉", onclick: close }, "✕"),
        frame, h("div", { class: "pop-body" }, body(close))));
    document.body.append(box); document.documentElement.classList.add("locked"); box.showModal();
    box.querySelector("h2").focus({ preventScroll: true });
  }

  // ---------- 新發卡資訊 ----------
  function freshFace(c) { return ((D.faces[c.bank] || {})[c.id] || {}).of ? "cards/pick/" + c.bank + "-" + c.id + ".webp" : null; }
  function openFresh(c) {
    var src = freshFace(c), nets = ((D.faces[c.bank] || {})[c.id] || {}).nets || [];
    dialog(src && h("div", { class: "pop-pic" }, h("img", { class: "card", src: src, alt: c.card + "卡面示意", width: 168, height: 106 })), function (close) {
      var add = h("button", { type: "button", class: "add", onclick: function () { toggle(c.bank, "card", c.id); paint(); } });
      function paint() { var on = has(c.bank, "card", c.id); add.textContent = on ? "已加入" : "加入卡包"; add.setAttribute("aria-pressed", String(on)); }
      paint();
      return [
        h("p", { class: "pop-bank" }, N.bank[c.bank]),
        h("h2", { id: "popTitle", tabindex: "-1" }, c.card),
        h("p", {}, c.short + "。"),
        h("dl", {}, [[c.kind === "新發行" ? "上市時間" : "改版時間", month(c)], ["發卡組織", nets.map(function (n) { return N.net[n]; }).join("、") || "見官網"]].concat(c.facts).map(function (f) { return [h("dt", {}, f[0]), h("dd", {}, f[1])]; })),
        h("p", { class: "pop-note" }, "上市時間出處：", h("a", { href: c.source, target: "_blank", rel: "noopener noreferrer" }, c.from), "。內容為本站整理，申辦條件與回饋以銀行官網為準。"),
        h("div", { class: "pop-act" }, h("button", { type: "button", class: "btn", onclick: close }, "關閉"), add,
          h("a", { href: c.url, target: "_blank", rel: "noopener noreferrer" }, "看官網卡片介紹（另開分頁）"))];
    });
  }
  function month(c) { return c.month.slice(0, 4) + " 年 " + Number(c.month.slice(5)) + " 月"; }
  function freshPanel() {
    var list = D.fresh || [];
    return list.length ? h("section", { class: "fresh", "aria-labelledby": "freshTitle" }, h("h2", { id: "freshTitle" }, "新發卡資訊"),
      h("ul", {}, list.map(function (c) {
        var src = freshFace(c);
        return h("li", {}, h("button", { type: "button", "aria-haspopup": "dialog", onclick: function () { openFresh(c); } },
          src ? h("img", { src: src, alt: "", width: 84, height: 53 }) : h("i", { class: "mini" }),
          h("span", {}, h("small", {}, N.bank[c.bank] + "・" + c.month.replace("-", "/") + (c.kind === "新發行" ? "" : " " + c.kind)), h("b", {}, c.card), h("small", {}, c.short))));
      }))) : null;
  }

  // ---------- 優惠列 ----------
  function row(o, extra) {
    var left = o.end ? days(o.end) : null, card = cardText(o);
    var big = extra ? extra.big : o.rateText, due = !active(o) ? [md(o.start) + " 開始", "off"] : !o.end ? ["期限見官網", "off"] : left ? ["剩 " + left + " 天", left <= 7 ? "soon" : ""] : ["今天截止", "now"];
    // 最左邊先看到活動照片與回饋；沒有照片的放通路圖示
    var wide = o.img && (o.img.plain || o.img.w / o.img.h > 2.1);
    var rate = big && h("div", { class: "rate" + (big.length > 6 ? " long" : "") }, h("strong", {}, big), h("small", {}, extra ? extra.small : "標示最高"));
    var pic = o.img && h("img", { src: o.img.src, width: o.img.w, height: o.img.h, alt: "", title: o.img.stock ? "情境照片" : null, loading: "lazy", decoding: "async", onerror: function () { pic.replaceWith(rate ? "" : icon(o.cats[0] || "other")); gain.className = "gain" + (rate ? "" : " none"); } });
    var gain = h("div", { class: "gain" + (o.img ? " photo" + (o.img.plain ? " plain" : wide ? " wide" : "") : rate ? "" : " none"), style: wide && !o.img.plain ? "--pic:url(" + o.img.src + ")" : null }, pic || (!rate && icon(o.cats[0] || "other")), rate);
    return h("li", { class: "offer" + (left === 0 && active(o) ? " today" : "") },
      gain,
      h("div", { class: "body" },
        h("p", { class: "who" }, h("b", {}, bankLogo(o.bank), N.bank[o.bank]), h("span", {}, card)),
        h("h3", {}, h("a", { href: o.url, target: "_blank", rel: "noopener noreferrer" }, o.title)),
        o.summary && h("p", { class: "sum" }, o.summary),
        h("div", { class: "meta" },
          o.cats.map(function (c) { return h("span", { class: "tag" }, N.cat[c]); }),
          o.register && h("span", { class: "reg" }, icon("i-pen"), "需登錄"),
          extra && extra.note && h("span", {}, extra.note),
          o.by && h("span", { class: "by" }, "出處：" + o.by + "。非官網資料，請以銀行公告為準"))),
      h("div", { class: "side" },
        h("div", { class: "end" }, h("strong", { class: "due " + due[1] }, due[0]), o.end && h("span", {}, "至 " + md(o.end)), heart(o))));
  }
  function list(items, empty) {
    var box = h("div"), shown = 0, ul = h("ul", { class: "list" });
    if (!items.length) return h("div", { class: "empty" }, empty || "沒有符合的優惠。");
    var btn = h("button", { class: "chip more", type: "button", onclick: more });
    function more() {
      items.slice(shown, shown + 30).forEach(function (x) { ul.append(x.offer ? row(x.offer, x) : row(x)); });
      shown += 30; btn.hidden = shown >= items.length;
      btn.textContent = "再看 " + Math.min(30, items.length - shown) + " 筆";
    }
    more(); box.append(ul, btn); return box;
  }

  // ---------- 篩選 ----------
  // 活動沒寫明是哪張卡、哪個層級
  function unnamed(o) { return !o.cards.length && !o.levels.some(function (l) { return l !== "all"; }); }
  var GROUPS = [
    ["bank", "發卡銀行", D.banks, function (o) { return [o.bank]; }],
    ["level", "卡片層級", D.levels.concat([{ id: "none", name: "未註明" }]), function (o) { return o.levels.length ? o.levels : ["none"]; }],
    ["card", "卡片", null, function (o) { return o.cards.length ? o.cards.map(function (c) { return o.bank + "." + c; }) : unnamed(o) ? ["none"] : []; }],
    ["net", "國際組織", D.networks, function (o) { return o.networks; }],
    ["reg", "是否需登錄", [{ id: "yes", name: "需登錄" }, { id: "no", name: "免登錄／未註明" }], function (o) { return [o.register ? "yes" : "no"]; }],
    ["when", "有效期限", [{ id: "d7", name: "7 天內截止" }, { id: "d30", name: "30 天內截止" }, { id: "now", name: "進行中" }, { id: "next", name: "即將開始" }],
      function (o) {
        if (!active(o)) return ["next"];
        var r = ["now"], n = o.end ? days(o.end) : 999;
        if (n <= 7) r.push("d7"); if (n <= 30) r.push("d30"); return r;
      }],
    ["reward", "回饋類型", D.rewards, function (o) { return o.rewards; }],
    ["pay", "支付方式", D.pays, function (o) { return o.pays; }],
    ["debit", "卡片種類", [{ id: "yes", name: "簽帳金融卡可用" }], function (o) { return o.debit ? ["yes"] : []; }],
    ["cat", "通路", D.categories, function (o) { return o.cats; }]
  ];
  // 日期欄輸入到一半會出現 0002 年這類值，視為未填
  function isDay(v) { return /^20\d\d-\d\d-\d\d$/.test(v || "") && !isNaN(Date.parse(v)) ? v : ""; }
  function parse() {
    var raw = location.hash.slice(1), i = raw.indexOf("?"), s = { tab: i < 0 ? raw : raw.slice(0, i), q: "", sort: "" };
    var p = new URLSearchParams(i < 0 ? "" : raw.slice(i + 1));
    GROUPS.forEach(function (g) { s[g[0]] = (p.get(g[0]) || "").split(",").filter(Boolean); });
    s.q = p.get("q") || ""; s.sort = p.get("sort") || "end";
    s.from = isDay(p.get("from")); s.to = isDay(p.get("to"));
    if (["where", "cards", "wallet", "saved", "calc"].indexOf(s.tab) < 0) s.tab = "where";
    return s;
  }
  function save(s) {
    var p = new URLSearchParams();
    GROUPS.forEach(function (g) { if (s[g[0]].length) p.set(g[0], s[g[0]].join(",")); });
    if (s.q) p.set("q", s.q); if (s.sort !== "end") p.set("sort", s.sort);
    if (s.from) p.set("from", s.from); if (s.to) p.set("to", s.to);
    var q = p.toString(); history.replaceState(null, "", "#" + s.tab + (q ? "?" + q : ""));
  }
  function matches(s, skip) {
    var words = s.q.toLowerCase().split(/\s+/).filter(Boolean);
    return OFFERS.filter(function (o) {
      // 活動期間和所選日期有重疊就列出；期限未註明的也保留
      if ((s.from && o.end && o.end < s.from) || (s.to && o.start && o.start > s.to)) return false;
      var text = (o.title + " " + o.summary + " " + N.bank[o.bank]).toLowerCase();
      return words.every(function (w) { return text.indexOf(w) >= 0; }) && GROUPS.every(function (g) {
        var want = s[g[0]]; if (!want.length || g[0] === skip) return true;
        return g[3](o).some(function (v) { return want.indexOf(v) >= 0; });
      });
    });
  }
  function sorter(kind) {
    return function (a, b) {
      if (kind === "rate") return (b.rate || 0) - (a.rate || 0);
      if (kind === "new") return a.added < b.added ? 1 : a.added > b.added ? -1 : (b.start || "").localeCompare(a.start || "");
      return (a.end || "9999").localeCompare(b.end || "9999");
    };
  }
  function flip(arr, v) { var i = arr.indexOf(v); if (i < 0) arr.push(v); else arr.splice(i, 1); }

  // 一週內截止、有標示優惠幅度的活動，最多 12 檔，每家銀行最多 3 檔，有官網 banner 的優先
  function soonest() {
    // 橫幅比例接近版面的最優先，太扁或方形的其次，白底商標再其次，沒有圖的最後
    function shape(o) { var r = o.img ? o.img.w / o.img.h : 0; return !r || o.img.stock ? 0 : o.img.plain ? 1 : r >= 1.4 && r <= 2.6 ? 3 : 2; }
    var used = {}, items = OFFERS.filter(function (o) {
      return !o.by && o.rateText && o.end && active(o) && days(o.end) <= 7 && o.debit !== "only" && !/額滿|訂閱|試用/.test(o.title + o.summary);
    }).sort(function (a, b) { return shape(b) - shape(a) || a.end.localeCompare(b.end) || b.rate - a.rate; }).filter(function (o) { return (used[o.bank] = (used[o.bank] || 0) + 1) <= 3; });
    // 前幾檔的銀行與通路不重複，其餘依序接在後面
    var seen = {}, head = items.filter(function (o) { return !seen[o.bank] && !seen[o.cats[0]] && (seen[o.bank] = seen[o.cats[0]] = 1); });
    items = head.concat(items.filter(function (o) { return head.indexOf(o) < 0; })).sort(function (a, b) { return shape(b) - shape(a); }).slice(0, 12);
    if (!items.length) return h("div");
    var track = h("div", { class: "feats", onscroll: function () { if (aim !== null) settle(200); ends(); } }, items.map(function (o, i) {
      var left = days(o.end), pic = o.img && h("img", { src: o.img.src, width: o.img.w, height: o.img.h, alt: "", onerror: function () { pic.closest(".scene").classList.remove("shot"); pic.replaceWith(icon(o.cats[0])); credit.remove(); } });
      var credit = pic && h("small", { class: "credit" }, o.img.stock ? "情境照片：Unsplash" : "圖片來源：" + N.bank[o.bank] + "官網");
      return h("div", { class: "slot" }, h("a", { class: "feat scene" + i % 3, href: o.url, rel: "noopener noreferrer", "aria-haspopup": "dialog", onclick: popup(o) },
        h("div", { class: "scene" + (pic ? " shot" : ""), style: pic ? "--pic:url(" + o.img.src + ")" : null }, pic || icon(o.cats[0]), h("span", { class: "left due " + (left ? "soon" : "now") }, left ? "剩 " + left + " 天" : "今天截止")),
        h("div", { class: "feat-body" }, h("h3", {}, o.title), h("p", { class: "sum" }, o.summary), credit,
          h("div", { class: "feat-foot" }, h("strong", {}, o.rateText), h("span", {}, N.bank[o.bank], h("small", {}, "至 " + md(o.end))), h("em", { class: "learn" }, "前往了解")))), heart(o, "float"));
    }));
    function step(label, d, pic) {
      return h("button", { type: "button", class: "step " + (d < 0 ? "back" : "ahead"), "aria-label": label, onclick: function () {
        toPage((aim === null ? now : aim) + d);
      } }, icon(pic));
    }
    // aim 是正要滑去的頁，滑動停下後清掉；連按時從它往下算，不會少翻頁
    var now = 0, pages = 1, aim = null, rest;
    function settle(ms) { clearTimeout(rest); rest = setTimeout(function () { aim = null; ends(); }, ms); }
    function toPage(i) {
      aim = Math.max(0, Math.min(pages - 1, i));
      track.scrollTo({ left: aim * pageWidth(), behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
      settle(1500); ends();
    }
    // 一頁幾檔依螢幕寬度而定：電腦 3、平板 2、手機 1
    function pitch() { return items.length > 1 ? track.children[1].offsetLeft - track.children[0].offsetLeft : track.clientWidth || 1; }
    function perPage() { return Math.max(1, Math.floor(track.clientWidth / pitch())); }
    function pageWidth() { return pitch() * perPage(); }
    var dots = h("div", { class: "ctrl" });
    var back = step("往前看快截止的優惠", -1, "i-prev"), ahead = step("看更多快截止的優惠", 1, "i-next");
    back.disabled = true;
    function ends() {
      back.disabled = track.scrollLeft <= 4;
      ahead.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4;
      if (!track.clientWidth) return;
      pages = Math.ceil(items.length / perPage());
      now = ahead.disabled ? pages - 1 : Math.min(pages - 1, Math.round(track.scrollLeft / pageWidth()));
      if (dots.children.length !== pages) dots.replaceChildren.apply(dots, Array.from({ length: pages }, function (_, i) {
        return h("button", { type: "button", class: "dot", "aria-label": "第 " + (i + 1) + " 頁，共 " + pages + " 頁", onclick: function () { toPage(i); } });
      }));
      dots.hidden = pages < 2;
      Array.from(dots.children).forEach(function (b, i) { if (i === (aim === null ? now : aim)) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); });
    }
    new ResizeObserver(ends).observe(track);
    return h("section", { class: "week" }, h("div", { class: "title" }, h("h2", {}, "一週內截止，把握時間")), track, back, ahead, dots);
  }

  // ---------- 去哪裡刷 ----------
  function where(s) {
    var tiles = h("div", { class: "tiles", role: "group", "aria-label": "通路" }), panel = h("div"), results = h("div", { class: "results" });
    var fold = h("details", { class: "filters" }, h("summary", {}, "篩選條件"), panel);
    var wide = matchMedia("(min-width:821px)"); fold.open = wide.matches;
    wide.onchange = function () { fold.open = wide.matches; };
    var hadFocus;
    function press(cls, label, on, act, count, key) {
      var pic = cls === "tile" && h("i", { class: "t-" + (window.TILE_TONE[key.slice(3)] || "violet") }, icon(window.ICONS["j-" + key.slice(3)] ? "j-" + key.slice(3) : key.slice(3)));
      return h("button", { type: "button", class: cls, "aria-pressed": String(on), "data-key": key, onclick: function () { hadFocus = key; act(); draw(); } }, pic, pic ? h("b", {}, label) : label, count == null ? null : h("span", {}, count + " 筆"));
    }
    function draw() {
      save(s); sync();
      var noCat = matches(s, "cat");
      tiles.replaceChildren.apply(tiles, D.categories.map(function (c) {
        var n = noCat.filter(function (o) { return o.cats.indexOf(c.id) >= 0; }).length;
        return press("tile", c.name, s.cat.indexOf(c.id) >= 0, function () { flip(s.cat, c.id); }, n, "cat" + c.id);
      }));
      panel.replaceChildren.apply(panel, GROUPS.filter(function (g) { return g[0] !== "cat"; }).map(function (g) {
        var opts = g[2] || s.card.map(function (v) { var x = v.split("."); return { id: v, name: v === "none" ? "未註明卡別" : cardName(x[0], x[1]) || v }; });
        opts = opts.filter(function (x) { return s[g[0]].indexOf(x.id) >= 0 || OFFERS.some(function (o) { return g[3](o).indexOf(x.id) >= 0; }); });
        function chips(xs, label) {
          return h("div", { class: "chips", role: label ? "group" : null, "aria-label": label || null }, xs.map(function (x) {
            return press("chip", x.name, s[g[0]].indexOf(x.id) >= 0, function () { flip(s[g[0]], x.id); }, null, g[0] + x.id);
          }));
        }
        if (!opts.length) return "";
        return h("fieldset", {}, h("legend", {}, g[1]), g[0] !== "bank" ? chips(opts) : BANK_GROUPS.map(function (k) {
          var xs = opts.filter(function (x) { return k.banks.indexOf(x) >= 0; });
          return xs.length ? [h("p", { class: "kind", "aria-hidden": "true" }, k.name), chips(xs, k.name)] : null;
        }));
      }));
      paint();
      if (hadFocus) { var f = main.querySelector('[data-key="' + hadFocus + '"]'); if (f) f.focus({ preventScroll: true }); hadFocus = null; }
    }
    function clear() { GROUPS.forEach(function (g) { s[g[0]] = []; }); s.q = s.from = s.to = ""; search.value = ""; draw(); }
    function paint() {
      var items = matches(s).sort(sorter(s.sort)), any = s.q || s.from || s.to || GROUPS.some(function (g) { return s[g[0]].length; });
      total.textContent = num(items.length); week.hidden = !!any;
      results.replaceChildren(
        h("div", { class: "count" }, h("span", { "aria-live": "polite" }, "共 " + num(items.length) + " 筆優惠"), topPager, any && h("button", { type: "button", class: "link", onclick: clear }, "清除全部條件")),
        items.length ? listBox : list(items, "沒有符合全部條件的優惠，試著取消一兩個條件。"));
      found = items; topPager.replaceChildren(); split(); turn(0);
    }
    // 電腦版的清單和左側篩選欄（到「卡片種類」為止）一樣高，其餘翻頁；手機每頁 10 筆
    var found = [], starts = [0], page = 0, listBox = h("div", { class: "pages" }), topPager = h("div", { class: "toppager", role: "navigation", "aria-label": "優惠清單頁數" }), sized = "";
    // 先依文字長度估每筆的高度，再決定每頁放到第幾筆，不必把上千筆都畫出來量
    function split() {
      var w = results.offsetWidth - 378, room = panel.offsetHeight - 96, used = 0, count = 0;
      function lines(text, size) { return Math.ceil((text || "").split("").reduce(function (n, c) { return n + (c.charCodeAt(0) < 256 ? .56 : 1); }, 0) * size / w); }
      sized = [wide.matches, results.offsetWidth, panel.offsetHeight].join();
      starts = [0];
      found.forEach(function (o, i) {
        var who = N.bank[o.bank] + cardText(o) + "＿＿＿", meta = o.cats.map(function (c) { return N.cat[c] + "＿＿"; }).join("") + (o.register ? "需登錄＿＿" : "");
        var tall = 52 + Math.max(117, lines(who, 14) * 24 + 4 + lines(o.title, 17) * 25 + Math.min(2, lines(o.summary, 15)) * 24 + 8 + (lines(meta, 13) + (o.by ? lines(o.by + "出處：。非官網資料，請以銀行公告為準", 14) : 0)) * 27);
        if (count && (wide.matches ? used + tall > room : count === 10)) { starts.push(i); used = count = 0; }
        used += tall; count++;
      });
    }
    function turn(p) {
      if (!found.length) return;
      var pages = starts.length; page = Math.max(0, Math.min(pages - 1, p));
      var ul = h("ul", { class: "list" + (page < pages - 1 ? " full" : "") }, found.slice(starts[page], starts[page + 1]).map(function (o) { return row(o); }));
      listBox.replaceChildren(ul, pages > 1 ? pager(pages) : "");
      topPager.replaceChildren.apply(topPager, pages > 1 ? [step(-1, "上一頁", "i-prev"), h("span", {}, h("b", {}, page + 1), " / " + pages + " 頁"), step(1, "下一頁", "i-next")] : []);
      function over() { return wide.matches && results.offsetHeight > panel.offsetHeight + 1; }
      if (over()) ul.classList.add("tight");
      // 估高偏低時實際量過，放不下的最後一筆移到下一頁
      if (over() && ul.children.length > 1) {
        if (page < pages - 1) starts[page + 1]--; else starts.push(found.length - 1);
        turn(page);
      }
    }
    function step(d, label, ic) {
      return h("button", { type: "button", class: "pg turn", "aria-label": label, disabled: page + d < 0 || page + d >= starts.length, onclick: function () {
        turn(page + d);
        var b = topPager.querySelectorAll("button"), now = b[d > 0 ? 1 : 0];
        (now.disabled ? b[d > 0 ? 0 : 1] : now).focus({ preventScroll: true });
      } }, icon(ic));
    }
    function pager(pages) {
      function go(label, p, body, cls) {
        return h("button", { type: "button", class: "pg" + (cls || ""), "aria-label": label, "aria-current": p === page && !cls ? "page" : null, disabled: p < 0 || p >= pages, onclick: function () {
          turn(p);
          var now = listBox.querySelector("[aria-current]"); if (now) now.focus({ preventScroll: true });
          results.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
        } }, body);
      }
      // 頁碼：頭、尾、目前頁與左右各一頁，中間省略
      var near = [0, page - 1, page, page + 1, pages - 1];
      if (page < 3) near.push(1, 2, 3); if (page > pages - 4) near.push(pages - 2, pages - 3, pages - 4);
      near = near.filter(function (n, i) { return n >= 0 && n < pages && near.indexOf(n) === i; }).sort(function (a, b) { return a - b; });
      return h("div", { class: "pager", role: "navigation", "aria-label": "優惠清單頁碼" }, go("上一頁", page - 1, icon("i-prev"), " turn"),
        near.map(function (n, i) { return [i > 0 && n - near[i - 1] > 1 && h("span", { "aria-hidden": "true" }, "…"), go("第 " + (n + 1) + " 頁，共 " + pages + " 頁", n, n + 1)]; }),
        go("下一頁", page + 1, icon("i-next"), " turn"));
    }
    // 篩選欄高度或視窗寬度改變時重新分頁，保留正在看的那一筆
    new ResizeObserver(function () {
      if (sized === [wide.matches, results.offsetWidth, panel.offsetHeight].join()) return;
      var first = starts[page]; split();
      turn(starts.filter(function (x) { return x <= first; }).length - 1);
    }).observe(panel);
    // 面板的下拉選單只處理單選，複選請用下方篩選條件
    function menu(key, label, all, opts) {
      var first = h("option", { value: "" }, all), e = h("select", { "aria-label": label, onchange: function () { s[key] = e.value ? [e.value] : []; draw(); } },
        first, key === "bank" ? BANK_GROUPS.map(function (k) { return h("optgroup", { label: k.name }, k.banks.map(option)); }) : opts.map(option));
      function option(x) { return h("option", { value: x.id }, x.name); }
      e.sync = function () { var n = s[key].length; first.textContent = n > 1 ? "已選 " + n + " 項" : all; e.value = n === 1 ? s[key][0] : ""; };
      return e;
    }
    function sync() { bank.sync(); level.sync(); range.sync(); }
    function jump() { sheet.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }); }
    var search = h("input", { type: "search", placeholder: "店家或活動，例如：王品", "aria-label": "搜尋優惠", value: s.q, oninput: function () { s.q = search.value.trim(); draw(); } });
    var bank = menu("bank", "發卡銀行", "全部銀行", D.banks), level = menu("level", "卡片層級", "全部層級", D.levels);
    var total = h("strong", {}), week = soonest();
    // 日期區間：結束早於開始時，把另一端調成同一天
    function dayBox(key, label) {
      return h("input", { type: "date", "aria-label": label, min: today, onchange: function (e) {
        s[key] = isDay(e.target.value);
        if (s.from && s.to && s.from > s.to) s[key === "from" ? "to" : "from"] = s[key];
        draw();
      } });
    }
    var from = dayBox("from", "使用日期，開始"), to = dayBox("to", "使用日期，結束");
    var wipe = h("button", { type: "button", class: "link", onclick: function () { s.from = s.to = ""; draw(); from.focus(); } }, "清除日期");
    var range = h("div", { class: "range", role: "group", "aria-label": "使用日期區間" }, h("span", {}, "使用日期"), from, h("span", {}, "至"), to, wipe);
    range.sync = function () {
      if (from.value !== s.from) from.value = s.from;
      if (to.value !== s.to) to.value = s.to;
      to.min = s.from > today ? s.from : today; wipe.hidden = !s.from && !s.to;
    };
    var sort = h("select", { "aria-label": "排序", onchange: function () { s.sort = sort.value; save(s); paint(); } },
      h("option", { value: "end" }, "即將截止優先"), h("option", { value: "new" }, "最新收錄優先"), h("option", { value: "rate" }, "標示優惠幅度大優先"));
    sort.value = s.sort;
    var finder = h("form", { class: "panel finder", role: "search", onsubmit: function (e) { e.preventDefault(); jump(); } },
      h("label", { class: "field wide" }, icon("i-search"), search), h("label", { class: "field" }, icon("i-bank"), bank), h("label", { class: "field" }, icon("i-card"), level),
      h("p", { class: "total" }, total, "筆符合"), h("button", { class: "btn", type: "submit" }, "看優惠", icon("i-next", "arrow")));
    var sheet = h("div", { class: "sheet" }, h("div", { class: "wrap" }, h("div", { class: "title" }, h("h2", {}, "全部優惠"), h("div", { class: "tools" }, range, sort)), h("div", { class: "cols" }, fold, results)));
    var latest = D.banks.map(function (b) { return b.updated || ""; }).sort().pop();
    show(hero(["今天要去", h("br"), "哪裡刷？"], "彙整 " + D.banks.length + " 家發卡機構的 " + num(OFFERS.length) + " 筆優惠，" + md(latest) + " 更新。",
      { big: true, side: promo(), extra: h("div", { class: "cta" }, h("a", { class: "btn", href: "#cards" }, "選我的卡", icon("i-next", "arrow")), h("a", { class: "ghost", href: "#calc" }, icon("i-calc"), "試算這筆刷哪張")) }),
      finder, h("div", { class: "title" }, h("h2", {}, "選一個消費通路")), tiles, week, sheet);
    draw();
  }

  // ---------- 我有哪張卡 ----------
  function cardsView(s) {
    var pick = s.bank.filter(function (id) { return N.bank[id]; })[0] || "", net = s.net.filter(function (id) { return N.net[id]; })[0] || "";
    function entry(b, kind, id, name, stopped) {
      var n = OFFERS.filter(function (o) { return o.bank === b && (kind === "card" ? o.cards : o.levels).indexOf(id) >= 0; }).length;
      var slot = (kind === "level" ? "lv-" : "") + id, face = (D.faces[b] || {})[slot] || {}, nets = face.nets || [];
      // 現行卡片沒有專屬活動也列出；層級只列活動中有寫到的
      if (!n && !has(b, kind, id) && (kind === "level" || (id.indexOf("c-") && !nets.length))) return null;
      if (net && nets.indexOf(net) < 0) return null;
      var add = h("button", { type: "button", class: "add", onclick: function () { toggle(b, kind, id); paint(); } });
      function paint() { var on = has(b, kind, id); add.textContent = on ? "已加入" : "加入卡包"; add.setAttribute("aria-pressed", String(on)); add.setAttribute("aria-label", name + (on ? "，從卡包移除" : "，加入卡包")); }
      paint();
      return h("div", { class: "card" }, h("button", { type: "button", class: "go", title: n ? null : "沒有專屬活動，看這家銀行的全部優惠", onclick: function () {
        location.hash = "where?bank=" + b + (!n ? "" : kind === "card" ? "&card=" + b + "." + id : "&level=" + id);
      } }, face.of ? h("img", { class: "face", src: "cards/pick/" + b + "-" + slot + ".webp", alt: "", width: 56, height: 35, loading: "lazy", title: kind === "level" || /公司卡$/.test(face.of) && face.of !== name ? "示意圖：" + face.of : null }) : h("i", { class: "mini " + (kind === "card" ? "named" : "lv-" + id) }), h("b", {}, name, h("span", { class: "nets" }, nets.map(function (x) { return h("img", { class: "net net-" + x, src: "logos/net-" + x + ".svg", alt: N.net[x], title: N.net[x] }); }), (nets.length ? "" : "發卡組織見官網・") + (n ? n + " 筆" : "無專屬活動") + (stopped ? "・停止新申辦" : "")))), add);
    }
    var tabs = [{ id: "", name: "全部銀行" }].concat(D.banks).map(function (b) {
      return h("button", { type: "button", class: "chip", "data-bank": b.id, onclick: function () {
        pick = b.id; s.bank = pick ? [pick] : []; save(s); draw(); center(true);
        // 清單變短後，讓選到的銀行接在選擇列下方
        var gap = box.getBoundingClientRect().top - bar.getBoundingClientRect().bottom;
        if (gap < 0) scrollBy(0, gap);
      } }, b.name);
    });
    var strip = h("div", { class: "strip", role: "group", "aria-label": "選擇銀行", onscroll: ends }, tabs[0], BANK_GROUPS.map(function (g) {
      return g.banks.length ? [h("span", { class: "kind" }, g.name), tabs.filter(function (t) { return g.banks.some(function (b) { return b.id === t.dataset.bank; }); })] : null;
    })), box = h("div", { class: "bankbox" });
    function arrow(label, dir, d) {
      return h("button", { type: "button", class: "slide", "aria-label": label, onclick: function () { slide(dir * strip.clientWidth * .7, true); } }, icon(d, "arrow"));
    }
    var prev = arrow("往前捲動銀行", -1, "i-prev"), next = arrow("往後捲動銀行", 1, "i-next");
    var bar = h("div", { class: "banks" }, prev, strip, next);
    var brand = [{ id: "", name: "全部" }].concat(["visa", "mastercard", "jcb", "amex"].map(function (x) { return { id: x, name: N.net[x] }; })).map(function (x) {
      return h("button", { type: "button", class: "chip", "data-net": x.id, "aria-label": x.id ? x.name : "全部發卡組織", onclick: function () { net = x.id; s.net = net ? [net] : []; save(s); draw(); } },
        x.id ? h("img", { class: "net net-" + x.id, src: "logos/net-" + x.id + ".svg", alt: "" }) : null, x.id === "visa" ? null : x.id ? h("span", {}, x.name) : x.name);
    });
    var brands = h("div", { class: "brands", role: "group", "aria-label": "發卡組織" }, h("span", { class: "kind" }, "發卡組織"), brand);
    show(hero("你手邊有哪張卡？", "點卡片名稱看專屬活動，或加入卡包，之後只看用得到的優惠。標示「無專屬活動」的卡，仍可用銀行的一般優惠。", { icon: "pay", side: freshPanel() }),
      bar, brands, box);
    // 每頁最多六張，左右切換
    function sixes(title, items, bank) {
      var at = 0, pages = Math.ceil(items.length / 6), grid = h("div", { class: "pick" }), count = h("span", { "aria-live": "polite" });
      function flip(d, label, ic) { return h("button", { type: "button", class: "pg turn", "aria-label": bank + title + label, onclick: function () { grid.style.minHeight = grid.offsetHeight + "px"; at += d; draw6(); } }, icon(ic)); }
      var back = flip(-1, "上一頁", "i-prev"), on = flip(1, "下一頁", "i-next");
      function draw6() {
        grid.replaceChildren.apply(grid, items.slice(at * 6, at * 6 + 6));
        count.replaceChildren(h("b", {}, at + 1), " / " + pages + " 頁"); back.disabled = !at; on.disabled = at === pages - 1;
      }
      draw6();
      return h("div", { class: "sixes" }, h("div", { class: "group" }, title + "（" + items.length + "）", pages > 1 && h("div", { class: "toppager" }, back, count, on)), grid);
    }
    function section(b) {
        var cs = (D.cards[b.id] || []).map(function (c) { return entry(b.id, "card", c.id, c.name, c.stopped); }).filter(Boolean);
        var ls = D.levels.filter(function (l) { return l.id !== "all"; }).map(function (l) { return entry(b.id, "level", l.id, l.name); }).filter(Boolean);
        var mine = OFFERS.filter(function (o) { return o.bank === b.id; }), rest = mine.filter(unnamed).length;
        if (net && !cs.length && !ls.length) return null;
        return h("div", { class: "bank" },
          h("header", {}, h("h2", {}, h("img", { class: "logo", src: "logos/" + b.id + ".webp", alt: "", width: 44, height: 44, loading: "lazy", onerror: function (e) { e.target.replaceWith(h("i", { class: "mono", "aria-hidden": "true" }, b.name.replace("台北", "").charAt(0))); } }), b.name), h("a", { href: "#where?bank=" + b.id }, "看全部 " + mine.length + " 筆")),
          cs.length ? sixes("卡片", cs, b.name) : null,
          ls.length ? sixes("卡片層級", ls, b.name) : null,
          !net && h("p", { class: "tallyup" }, "全部 " + mine.length + " 筆 ＝ 寫明卡片或層級 " + (mine.length - rest) + " 筆 ＋ ",
            rest ? h("a", { href: "#where?bank=" + b.id + "&card=none" }, "未註明 " + rest + " 筆") : "未註明 0 筆", "。同一筆可能適用多張卡，各卡筆數相加會重複計算。"));
    }
    function draw() {
      box.replaceChildren.apply(box, D.banks.filter(function (b) { return !pick || b.id === pick; }).map(section).filter(Boolean));
      if (!box.children.length) box.append(h("div", { class: "empty" }, h("p", {}, "這家銀行沒有查到這個發卡組織的卡片。")));
      brand.forEach(function (t) { t.setAttribute("aria-pressed", String(t.dataset.net === net)); });
      tabs.forEach(function (t) { t.setAttribute("aria-pressed", String(t.dataset.bank === pick)); });
    }
    // 只左右捲動選擇列，把選到的銀行帶到中間
    function center(smooth) {
      var t = tabs.filter(function (x) { return x.dataset.bank === pick; })[0];
      slide(t.offsetLeft - (strip.clientWidth - t.offsetWidth) / 2 - strip.scrollLeft, smooth);
    }
    function slide(dx, smooth) {
      strip.scrollBy({ left: dx, behavior: smooth && !matchMedia("(prefers-reduced-motion:reduce)").matches ? "smooth" : "auto" });
    }
    function ends() {
      prev.disabled = strip.scrollLeft <= 1;
      next.disabled = strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 1;
    }
    draw(); center(); ends();
  }

  // ---------- 卡包與提醒 ----------
  function walletView() {
    if (!wallet.length) {
      show(hero("我的卡包", "先選手邊的卡，再看適用優惠與截止提醒。", { icon: "shopping" }), h("div", { class: "empty" }, h("p", {}, "加入手邊的卡片後，這裡會列出適用的優惠和快截止的活動。"), h("a", { class: "btn", href: "#cards" }, "選擇我的卡片")));
      return;
    }
    var yes = [], maybe = [];
    OFFERS.forEach(function (o) { var f = walletFit(o); if (f === "yes") yes.push(o); else if (f) maybe.push(o); });
    var all = yes.concat(maybe), by = sorter("end");
    var soon = all.filter(function (o) { return active(o) && o.end && days(o.end) <= 7; }).sort(by);
    var next = all.filter(function (o) { return !active(o); }).sort(function (a, b) { return a.start.localeCompare(b.start); });
    function sec(t, items, note) { return h("section", {}, h("h2", {}, t + "（" + items.length + "）"), note && h("p", { class: "group" }, note), list(items, "目前沒有。")); }
    show(hero("我的卡包", "卡包只存在這台裝置的瀏覽器裡，不會上傳。清除瀏覽資料後會消失。", { icon: "shopping" }),
      h("div", { class: "mine" }, wallet.map(function (w) {
        return h("button", { type: "button", class: "chip", "aria-label": "移除 " + wName(w), onclick: function () { toggle(w.bank, w.kind, w.id); walletView(); } }, wName(w) + "　移除");
      }), h("a", { class: "btn", href: "#cards" }, "新增卡片")),
      sec("7 天內截止", soon, "標示「需登錄」的活動，記得在截止前到銀行網站登錄。"),
      sec("即將開始", next),
      sec("活動有提到你的卡", yes.slice().sort(by), "多張卡並列的活動，各卡優惠可能不同，請以官網說明為準。"),
      sec("同銀行，需確認卡別", maybe.slice().sort(by), "活動沒有寫清楚適用卡片，使用前請點進活動確認。"));
  }

  // ---------- 收藏 ----------
  function savedView() {
    var top = hero("我的收藏", "收藏只存在這台裝置的瀏覽器裡，不會上傳，換裝置不會同步。", { icon: "i-heart" });
    if (!saved.length) {
      show(top, h("div", { class: "empty" }, h("p", {}, "還沒有收藏。在優惠上點愛心，就會出現在這裡。"), h("a", { class: "btn", href: "#where" }, "去看優惠")));
      return;
    }
    var found = {}; OFFERS.forEach(function (o) { found[o.id] = o; });
    var live = saved.map(function (x) { return found[x.id]; }).filter(Boolean).sort(sorter("end"));
    var gone = saved.filter(function (x) { return !found[x.id]; });
    show(top,
      live.length > 0 && h("section", {}, h("h2", {}, "收藏的優惠（" + live.length + "）"), h("p", { class: "group" }, "快截止的排在前面。再點一次愛心就取消收藏，離開這頁後會從清單移除。"), list(live)),
      gone.length > 0 && h("section", {}, h("h2", {}, "已過期或下架（" + gone.length + "）"),
        h("ul", { class: "gone" }, gone.map(function (x) { return h("li", {}, (N.bank[x.bank] ? N.bank[x.bank] + "　" : "") + x.title + (x.end ? "（至 " + md(x.end) + "）" : "")); })),
        h("button", { type: "button", class: "chip", onclick: function () { keep(saved.filter(function (x) { return found[x.id]; })); savedView(); } }, "清掉這些")));
  }

  // ---------- 試算 ----------
  var calcState = { amount: 3000, cat: "food", mine: wallet.length > 0 };
  function calc() {
    var out = h("div", { "aria-live": "polite" });
    var amt = h("input", { type: "number", min: 1, max: 9999999, step: 1, inputmode: "numeric", value: calcState.amount, oninput: paint });
    var cat = h("select", { onchange: paint }, D.categories.map(function (c) { return h("option", { value: c.id }, c.name); })); cat.value = calcState.cat;
    var mine = h("input", { type: "checkbox", onchange: paint }); mine.checked = calcState.mine && wallet.length > 0; mine.disabled = !wallet.length;
    function paint() {
      var a = Number(amt.value); calcState = { amount: amt.value, cat: cat.value, mine: mine.checked };
      if (!(a > 0)) { out.replaceChildren(h("div", { class: "empty" }, "請輸入大於 0 的消費金額。")); return; }
      var pool = OFFERS.filter(function (o) { return active(o) && o.cats.indexOf(cat.value) >= 0 && (!mine.checked || walletFit(o)); });
      var rows = pool.filter(function (o) { return o.rate && !/訂閱|套餐|第二|第2|試用/.test(o.title + o.summary); }).map(function (o) {
        var raw = a * o.rate / 100, val = o.cap ? Math.min(raw, o.cap) : raw, note = "未寫明上限";
        if (o.cap) note = raw >= o.cap ? "已達標示上限 " + num(o.cap) : "再刷約 " + num(o.cap / (o.rate / 100) - a) + " 元達標示上限 " + num(o.cap);
        if (mine.checked && walletFit(o) !== "yes") note += "，卡別需確認";
        return { offer: o, val: val, big: "$" + num(val), small: "最高，以 " + o.rateText + " 計", note: note };
      }).sort(function (x, y) { return y.val - x.val; });
      out.replaceChildren(h("div", { class: "count" }, h("span", {}, "可試算 " + rows.length + " 筆，另有 " + (pool.length - rows.length) + " 筆沒寫回饋率，或只限特定品項")), list(rows, "這個條件下沒有寫明回饋率的優惠。"));
    }
    show(hero("這筆消費刷哪張？", "用活動標示的最高回饋率或折數估算。實際常需登錄、達門檻或指定卡別，多半低於這個金額。", { icon: "bills" }),
      h("div", { class: "panel form" }, h("label", {}, "消費金額（元）", amt), h("label", {}, "通路", cat),
        h("label", { class: "check" }, mine, wallet.length ? "只看卡包裡的卡" : "只看卡包裡的卡（尚未加入卡片）")), out);
    paint();
  }

  // ---------- 啟動 ----------
  function route(e) {
    var s = parse();
    document.querySelectorAll("[data-tab]").forEach(function (a) { if (a.dataset.tab === s.tab) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    ({ where: where, cards: cardsView, wallet: walletView, saved: savedView, calc: calc })[s.tab](s);
    if (e) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
  }
  document.getElementById("sources").append.apply(document.getElementById("sources"), D.banks.map(function (b) {
    // 有非官網來源的優惠，或最近一次抓取失敗，用米色字標註
    var other = OFFERS.filter(function (o) { return o.bank === b.id && o.by; }).length, lost = !b.ok || (b.market && !D.rakuten.ok);
    return h("li", { class: other || lost ? "beige" : null }, h("a", { href: b.home, target: "_blank", rel: "noopener noreferrer" }, b.name),
      "：" + [(b.manual || !b.market) && (b.updated ? md(b.updated) + (b.manual ? " 人工整理" : " 更新") + (b.ok ? "" : "（最近一次抓取失敗）") : "尚無資料"),
        b.market && "樂天市場活動" + (D.rakuten.updated ? " " + md(D.rakuten.updated) + " 自動更新" : "") + (D.rakuten.ok ? "" : "（最近一次抓取失敗）")].filter(Boolean).join("，"), b.id === "fubon" ? "，僅收各分類最新活動" : "", other ? "，" + (other === b.count ? "全部" : "其中 " + other + " 筆") + "非銀行官網發布" : "");
  }));
  document.getElementById("unlisted").append.apply(document.getElementById("unlisted"), D.unlisted.map(function (b) {
    return h("li", {}, h("a", { href: b.home, target: "_blank", rel: "noopener noreferrer" }, b.name), "：" + b.why);
  }));
  // 收合時也看得到的摘要
  document.getElementById("sourceNote").textContent = D.banks.length + " 家，最近更新 " + md(D.banks.map(function (b) { return b.updated || ""; }).sort().pop());
  document.getElementById("unlisted").closest("details").hidden = !D.unlisted.length;
  document.getElementById("unlistedNote").textContent = D.unlisted.length + " 家";
  document.querySelectorAll(".foot summary").forEach(function (s) { s.append(icon("i-next", "turn")); });
  document.querySelectorAll("[data-icon]").forEach(function (a) { a.prepend(icon(a.dataset.icon)); });
  badge(); tally(); addEventListener("hashchange", route); route();
})();
