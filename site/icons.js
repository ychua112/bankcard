// 圖示：全部自行繪製的彩色圖示。{red} 這類記號代表漸層填色，{hi} 是亮面。
(function () {
  var COLORS = {
    red: ["#ff9a8b", "#f0384f"], orange: ["#ffc46b", "#ff7a1f"], yellow: ["#ffe98a", "#ffb400"], green: ["#8ff0b0", "#14a86b"],
    teal: ["#7ff0e2", "#0fa3a8"], sky: ["#c4f0ff", "#4db8ff"], blue: ["#7cc0ff", "#2563eb"], purple: ["#c9a8ff", "#7a3ff2"],
    pink: ["#ffb3d6", "#f0408f"], wood: ["#e0a878", "#a4602f"], dark: ["#6b74a8", "#2c3163"], white: ["#ffffff", "#dbe6ff"], gold: ["#fff0a8", "#e6a31a"]
  };
  var defs = Object.keys(COLORS).map(function (k) {
    return '<linearGradient id="g-' + k + '" x1=".15" y1="0" x2=".85" y2="1"><stop stop-color="' + COLORS[k][0] + '"/><stop offset="1" stop-color="' + COLORS[k][1] + '"/></linearGradient>';
  }).join("");
  // 果凍圖示：整個圖形共用一道漸層，由左上到右下三段色
  var JELLY = {
    sunset: ["#ffdc52", "#ff8a4a", "#ff4a9c"], teal: ["#52ffc4", "#1fc6d0", "#2f7bff"], violet: ["#42d4ff", "#7079ff", "#c43cff"],
    azure: ["#36eeff", "#2f8fff", "#5a38ff"], lime: ["#c9fb4e", "#4fd26b", "#0f9f9b"], rose: ["#ffb3dc", "#ff5cae", "#a946ff"]
  };
  defs += Object.keys(JELLY).map(function (k) {
    var c = JELLY[k];
    return '<linearGradient id="j-' + k + '" gradientUnits="userSpaceOnUse" x1="14" y1="4" x2="32" y2="44"><stop stop-color="' + c[0] + '"/><stop offset=".5" stop-color="' + c[1] + '"/><stop offset="1" stop-color="' + c[2] + '"/></linearGradient>';
  }).join("") +
    // 邊緣內側的柔光，做出半透明的厚度
    '<filter id="j-rim" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"><feComponentTransfer in="SourceAlpha"><feFuncA type="table" tableValues="1 0"/></feComponentTransfer><feGaussianBlur stdDeviation="1.7"/><feOffset dx="-1" dy="-1.4" result="e"/><feFlood flood-color="#fff" flood-opacity=".8"/><feComposite in2="e" operator="in"/><feComposite in2="SourceAlpha" operator="in" result="r"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="r"/></feMerge></filter>';
  // 不可用 display:none，否則部分瀏覽器會讀不到漸層
  document.body.insertAdjacentHTML("afterbegin", '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>' + defs + "</defs></svg>");

  var RAW = {
    // 通路（48×48）
    food: '<path d="M27 15 39 3M32 17 44 7" stroke="#b56a35" stroke-width="2.8"/><path {white} d="M10 26a14 13 0 0 1 28 0z"/><circle {green} cx="17" cy="20" r="4"/><circle {orange} cx="26" cy="18" r="5"/><circle cx="26" cy="18" r="2" fill="#fff3c9"/><path {red} d="M4 24h40c0 9-5 14-12 16.500V42a2 2 0 0 1-2 2H18a2 2 0 0 1-2-2v-1.500C9 38 4 33 4 24z"/><path {hi} d="M9 28c1 4 3 7 7 8.500-2-2.500-3-5-3-8.500z"/><path d="M20 32h13" stroke="#ffe08a" stroke-width="2.600"/>',
    delivery: '<rect {orange} x="3" y="9" width="19" height="17" rx="4"/><path d="M8 15h9" stroke="#fff" stroke-width="2.600"/><path {teal} d="M4 27h21l5-8v-7h8a2 2 0 0 1 0 4h-3l5 14a8 8 0 0 0-9 6H19a7 7 0 0 0-14 0H3v-5a4 4 0 0 1 1-4z"/><path {hi} d="M6 29h17l-1 2H6z"/><circle {dark} cx="12" cy="38" r="6"/><circle cx="12" cy="38" r="2.400" fill="#ffd45c"/><circle {dark} cx="39" cy="38" r="6"/><circle cx="39" cy="38" r="2.400" fill="#ffd45c"/><circle {yellow} cx="37" cy="21" r="2.500"/>',
    stay: '<path {yellow} d="M36 3a7 7 0 1 0 8 9 6 6 0 0 1-8-9z"/><path {wood} d="M3 13a3 3 0 0 1 6 0v17h36v12a2 2 0 0 1-5 0v-3H8v3a2 2 0 0 1-5 0z"/><rect {white} x="10" y="20" width="13" height="10" rx="4"/><path {purple} d="M20 32v-6a6 6 0 0 1 6-6h11a8 8 0 0 1 8 8v4z"/><path {hi} d="M25 23h12a5 5 0 0 1 4 2H24z"/><path d="M9 33.500h36" stroke="#ffd9ec" stroke-width="3"/>',
    travel: '<circle {yellow} cx="13" cy="14" r="9"/><path {blue} d="M43 5c-2-2-5-1-7 1l-7 7L11 9l-4 4 15 8-7 7-6-1-3 3 8 4 4 8 3-3-1-6 7-7 8 15 4-4-5-18 7-7c2-2 4-4 2-6z"/><path {hi} d="M41 7c-2-.500-3 1-5 3L18 28l1 1 19-18c2-2 3-3 3-4z"/><path {white} d="M27 45a5 5 0 0 1 1-9 7 7 0 0 1 12-1 5 5 0 0 1 3 10z"/>',
    overseas: '<circle {blue} cx="22" cy="27" r="18"/><path {green} d="M9 15c5-3 10-2 12 1s-3 5-3 8-4 5-7 4-6-2-6.500-4S6 17 9 15zM26 26c4-2 9 0 13 3-1 6-5 11-10 13-3-2-1-6-3-9s-3-5 0-7z"/><path {hi} d="M9 20c2-5 6-8 11-9-3 2-7 5-9 10z"/><path {red} d="M36 2a10 10 0 0 1 10 10c0 7-10 16-10 16S26 19 26 12A10 10 0 0 1 36 2z"/><circle cx="36" cy="12" r="4" fill="#fff"/>',
    shopping: '<path d="M16 18v-5a8 8 0 0 1 16 0v5" stroke="#8b4df5" stroke-width="3"/><path {pink} d="M8 15h32l3 25a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4z"/><path {hi} d="M10.500 18h4L13 40H8z"/><circle cx="16" cy="20" r="1.800" fill="#fff"/><circle cx="32" cy="20" r="1.800" fill="#fff"/><circle {yellow} cx="37" cy="35" r="9"/><path d="m33.500 38.500 7-7" stroke="#b84a00" stroke-width="2.400"/><circle cx="34" cy="32" r="1.700" fill="#b84a00"/><circle cx="40" cy="38" r="1.700" fill="#b84a00"/>',
    online: '<rect {purple} x="5" y="6" width="38" height="28" rx="5"/><rect {sky} x="9" y="10" width="30" height="20" rx="2"/><path d="M9 12a2 2 0 0 1 2-2h15L13 30h-2a2 2 0 0 1-2-2z" fill="#fff" opacity=".35"/><path {dark} d="M2 36h44v1a6 6 0 0 1-6 6H8a6 6 0 0 1-6-6z"/><path d="M19 38.500h10" stroke="#ffd45c" stroke-width="2.400"/><path {orange} d="m21 13 17 7-7 3-3 7.500z" stroke="#fff" stroke-width="1.600"/>',
    grocery: '<path {sky} d="M27 9l3-5h7l3 5v14H27z"/><path d="M27 13h13v5H27z" fill="#2f80ed"/><path {red} d="M16 11c3-3 10-1 9 6l-2 7H12l-2-7c-1-7 4-8 6-6z"/><path d="M17 11c0-3 1-5 3-6" stroke="#8a5a2b" stroke-width="2.400"/><path {green} d="M20 8c1-3 4-4 7-3-1 3-4 4-7 3z"/><path {yellow} d="M3 21h42v5h-2l-3 14a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4L5 26H3z"/><path {hi} d="M3 21h42v2H3z"/><path d="M16 30v8M24 30v8M32 30v8" stroke="#c25e00" stroke-width="2.800"/>',
    transport: '<path d="M29 25h3a3 3 0 0 1 3 3v6a3.500 3.500 0 0 0 7 0V17l-7-7" stroke="#3f4780" stroke-width="3"/><path {red} d="M6 9a5 5 0 0 1 5-5h14a5 5 0 0 1 5 5v31H6z"/><path {hi} d="M8 10a4 4 0 0 1 3-3v31H8z"/><rect {dark} x="3" y="39" width="30" height="5" rx="2"/><rect {sky} x="12" y="9" width="13" height="10" rx="2"/><path {yellow} d="M18.500 22c3.500 4.500 5.500 7 5.500 9.500a5.500 5.500 0 0 1-11 0c0-2.500 2-5 5.500-9.500z"/><circle {green} cx="42" cy="17" r="3"/>',
    fun: '<path {purple} d="M9 7 38 3a3 3 0 0 1 3 3l1 9-36 4-1-8a4 4 0 0 1 4-4z"/><path d="m13 7 5 9M23 5.500l5 9M33 4l5 9" stroke="#fff" stroke-width="3" opacity=".75"/><path {orange} d="M4 18h40v7a4 4 0 0 0 0 8v7a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4v-7a4 4 0 0 0 0-8z"/><path {hi} d="M4 18h40v3H4z"/><path d="m24 22 2.700 5.700 6.300.800-4.600 4.300 1.200 6.200-5.600-3-5.600 3 1.200-6.200L15 28.500l6.300-.800z" fill="#fff6d6"/>',
    beauty: '<path {red} d="M9 20V11l10-7v16z"/><rect {gold} x="7" y="19" width="14" height="8" rx="1"/><path {dark} d="M5 27h18v14a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z"/><path {hi} d="M8 29h3v13H8z"/><path d="M31 13h8v6h-8z" fill="#bff5ee"/><rect {pink} x="29" y="5" width="12" height="9" rx="3"/><rect {teal} x="26" y="18" width="18" height="26" rx="6"/><path {hi} d="M29 23h3v16h-3z"/><path d="M36 26v10M31 31h10" stroke="#fff" stroke-width="3.200"/>',
    pay: '<rect {dark} x="5" y="2" width="27" height="44" rx="6"/><rect {sky} x="8.500" y="7" width="20" height="33" rx="2.500"/><path d="M8.500 9.500A2.500 2.500 0 0 1 11 7h12L8.500 30z" fill="#fff" opacity=".35"/><circle {green} cx="18.500" cy="22" r="7.500"/><path d="m15 22 2.700 2.800L22.300 19.500" stroke="#fff" stroke-width="2.600"/><path d="M16 43h5" stroke="#c9d0f5" stroke-width="1.800"/><path d="M35 19a8 8 0 0 1 0 10" stroke="#ffb400" stroke-width="3"/><path d="M39 15a14 14 0 0 1 0 18" stroke="#ff7a1f" stroke-width="3"/><path d="M43 11a20 20 0 0 1 0 26" stroke="#f0408f" stroke-width="3"/>',
    bills: '<path {sky} d="M7 6a3 3 0 0 1 3-3h25a3 3 0 0 1 3 3v39l-5-4-5.200 4-5.300-4-5.200 4-5.300-4-5 4z"/><path {orange} d="M7 6a3 3 0 0 1 3-3h25a3 3 0 0 1 3 3v6H7z"/><path d="M13 7.500h11" stroke="#fff" stroke-width="2.400"/><path d="M13 19h19M13 26h12M13 33h8" stroke="#2563eb" stroke-width="2.600"/><circle {green} cx="36" cy="32" r="10"/><path d="m31.500 32 3.300 3.500 5.700-6.500" stroke="#fff" stroke-width="3"/>',
    other: '<rect {purple} x="6" y="22" width="36" height="23" rx="4"/><path {hi} d="M9 25h4v17H9z"/><rect {pink} x="3" y="14" width="42" height="11" rx="3.500"/><path {yellow} d="M20.500 14h7v31h-7z"/><path d="M24 14c-3-9-13-11-13-5 0 4 7 5 13 5 6 0 13-1 13-5 0-6-10-4-13 5z" stroke="#ff9d1f" stroke-width="3.200"/><circle {yellow} cx="24" cy="14" r="3"/>',
    // 介面（24×24）
    "i-pin": '<ellipse cx="12" cy="21" rx="6" ry="2" fill="#8fd3ff"/><path {red} d="M12 21.500S4.500 14.500 4.500 8.800a7.500 7.500 0 0 1 15 0c0 5.700-7.500 12.700-7.500 12.700z"/><circle cx="12" cy="9" r="3" fill="#fff"/>',
    "i-card": '<rect {teal} x="2" y="4.500" width="20" height="15" rx="3.500"/><path d="M2 8.500h20v3.500H2z" fill="#0b4f6c"/><rect {yellow} x="5" y="14" width="5.500" height="3.500" rx="1"/><circle cx="17" cy="15.700" r="1.900" fill="#fff"/>',
    "i-heart": '<path {red} d="M12 21C5 15.800 2.500 12.400 2.500 8.700 2.500 5.700 4.800 3.500 7.500 3.500c1.900 0 3.500 1 4.500 2.700 1-1.700 2.600-2.700 4.500-2.700 2.700 0 5 2.200 5 5.200 0 3.700-2.500 7.100-9.500 12.300z"/>',
    "i-like": '<path d="M12 20.500C5.500 15.600 3 12.300 3 8.800 3 6 5.100 4 7.600 4 9.500 4 11.100 5.100 12 6.800 12.900 5.100 14.500 4 16.400 4 18.900 4 21 6 21 8.800c0 3.500-2.500 6.800-9 11.700z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
    "i-wallet": '<path {green} d="M6 7l10-5 3 5z"/><path {orange} d="M3 8.500A2.500 2.500 0 0 1 5.500 6H19a2 2 0 0 1 2 2v11a2.500 2.500 0 0 1-2.500 2.500h-13A2.500 2.500 0 0 1 3 19z"/><path d="M15 11.500h7.500v5H15a2.500 2.500 0 0 1 0-5z" fill="#fff1cf"/><circle cx="16" cy="14" r="1.300" fill="#c2410c"/>',
    "i-calc": '<rect {pink} x="4" y="2" width="16" height="20" rx="4"/><rect x="7" y="5" width="10" height="4.500" rx="1.200" fill="#fff"/><g fill="#fff"><circle cx="8.300" cy="13" r="1.300"/><circle cx="12" cy="13" r="1.300"/><circle cx="8.300" cy="17.500" r="1.300"/><circle cx="12" cy="17.500" r="1.300"/></g><rect x="14.500" y="11.700" width="2.800" height="7.100" rx="1.400" fill="#ffe27a"/>',
    "i-search": '<path d="m16 16 5 5" stroke="#ff7a1f" stroke-width="4"/><circle {sky} cx="10.500" cy="10.500" r="7" stroke="#2563eb" stroke-width="2.400"/><path d="M7 10a4 4 0 0 1 3-3.300" stroke="#fff" stroke-width="1.800"/>',
    "i-pen": '<path d="M12.500 21h8" stroke="#2f80ed" stroke-width="2.200"/><path {orange} d="M5 15 15 5l4 4L9 19z"/><path {pink} d="m15 5 1.500-1.500a1.800 1.800 0 0 1 2.500 0l1.500 1.500a1.800 1.800 0 0 1 0 2.500L19 9z"/><path d="m5 15-2 6 6-2z" fill="#6b3f1d"/>',
    "i-bank": '<path {red} d="M2 9.500 12 3l10 6.500z"/><path {gold} d="M5 11h3.500v6.500H5zM10.300 11h3.500v6.500h-3.500zM15.500 11H19v6.500h-3.500z"/><rect {blue} x="3" y="18" width="18" height="3.500" rx="1"/><circle cx="12" cy="7" r="1.200" fill="#fff"/>',
    // 方向與感應符號，跟著按鈕的文字顏色
    "i-next": '<path d="m9 6 6 6-6 6" stroke="currentColor"/>',
    "i-prev": '<path d="m15 6-6 6 6 6" stroke="currentColor"/>',
    "i-wave": '<path d="M7 9a5 5 0 0 1 0 6" stroke="#ffc42e"/><path d="M11 6.500a10 10 0 0 1 0 11" stroke="#ff8a3d"/><path d="M15 4a16 16 0 0 1 0 16" stroke="#ff5c93"/>',
    chip: '<rect {gold} x="1" y="1" width="38" height="28" rx="6"/><path d="M1 11h12v8H1M39 11H27v8h12M13 1v28M27 1v28" stroke="#a86a08" stroke-width="1.500"/>'
  };
  // 通路方塊專用：[色系, 主體形狀, 白色細節, 亮面位置]
  var TILE = {
    food: ["sunset", '<path d="M7 24h34c0 8-4 13-10 15H17C11 37 7 32 7 24z"/><path d="M16 16c-3-3 3-5 0-9M24 16c-3-3 3-5 0-9M32 16c-3-3 3-5 0-9" fill="none" stroke-width="4"/>', "", "M12 28c.6 2.600 1.800 4.500 3.500 6"],
    delivery: ["teal", '<rect x="5" y="9" width="16" height="13" rx="4"/><path d="M6 27h18l5-8v-8h6v5l5 14H6z"/><circle cx="13" cy="36" r="6"/><circle cx="37" cy="36" r="6"/>', '<circle cx="13" cy="36" r="2.200"/><circle cx="37" cy="36" r="2.200"/>', "M8.500 15a3 3 0 0 1 3-3"],
    stay: ["violet", '<path d="M7 11v27M41 38v-6" fill="none" stroke-width="6"/><path d="M7 28h34v5H7z"/><path d="M21 28v-6a4 4 0 0 1 4-4h9a7 7 0 0 1 7 7v3z"/><circle cx="14" cy="21" r="4.500"/>', "", "M25 22.500a2 2 0 0 1 2-1.500h4"],
    travel: ["azure", '<path d="M41 7c-2-2-5-1-7 1l-7 7-15-4-3 3 13 8-7 7-6-1-2 2 8 4 4 8 2-2-1-6 7-7 8 13 3-3-4-15 7-7c2-2 3-5 1-7z"/>', "", "M37 9.500c-1.500.500-3 2-5 4"],
    overseas: ["lime", '<circle cx="24" cy="24" r="18"/>', '<path d="M6 24h36M24 6c8 7 8 29 0 36M24 6c-8 7-8 29 0 36" fill="none" stroke="#fff" stroke-width="2.400"/>', "M11 20c1.200-4 4-7 8-8.500"],
    shopping: ["rose", '<path d="M10 17h28l3 21a4 4 0 0 1-4 4H11a4 4 0 0 1-4-4z"/><path d="M16 17v-3a8 8 0 0 1 16 0v3" fill="none" stroke-width="4.500"/>', '<path d="M17 25a7 7 0 0 0 14 0" fill="none" stroke="#fff" stroke-width="3"/>', "M13.500 21.500 12 31"],
    online: ["violet", '<rect x="8" y="8" width="32" height="23" rx="5"/><rect x="4" y="36" width="40" height="5" rx="2.500"/>', '<path d="m21 13 12 6-5.500 2-2.500 5.500z" stroke="#fff" stroke-width="1.500"/>', "M11.500 16v-1a3.500 3.500 0 0 1 3.500-3.500"],
    grocery: ["lime", '<path d="M5 9h5l5 20h21" fill="none" stroke-width="5"/><path d="M13 15h28l-4 14H16z"/><circle cx="19" cy="38" r="4"/><circle cx="34" cy="38" r="4"/>', '<path d="M23 19.500v5M30 19.500v5" fill="none" stroke="#fff" stroke-width="3"/>', "M16 18.500h2.500"],
    transport: ["sunset", '<path d="M10 10a5 5 0 0 1 5-5h9a5 5 0 0 1 5 5v31H10z"/><path d="M6 42h27" fill="none" stroke-width="5"/><path d="M30 25h2a3 3 0 0 1 3 3v5a3.500 3.500 0 0 0 7 0V18l-6-6" fill="none" stroke-width="4"/>', '<path d="M19.500 19c3 4 5 6.500 5 9a5 5 0 0 1-10 0c0-2.500 2-5 5-9z"/>', "M13 14v-2.500A3.500 3.500 0 0 1 16.500 8"],
    fun: ["rose", '<path d="M7 13h34a2 2 0 0 1 2 2v5a4.500 4.500 0 0 0 0 9v5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-5a4.500 4.500 0 0 0 0-9v-5a2 2 0 0 1 2-2z" transform="rotate(-10 24 24)"/>', '<path d="m24 16.500 2.400 4.900 5.400.800-3.900 3.800.900 5.400-4.800-2.600-4.800 2.600.900-5.400-3.900-3.800 5.400-.800z" stroke="#fff" stroke-width="1.500" transform="rotate(-10 24 24)"/>', "M8.500 20.500 14 19.300"],
    beauty: ["sunset", '<path d="M24 41S6 30 6 18a9.500 9.500 0 0 1 18-4 9.500 9.500 0 0 1 18 4c0 12-18 23-18 23z"/>', '<path d="M24 19v11M18.500 24.500h11" fill="none" stroke="#fff" stroke-width="4"/>', "M10.500 18a6 6 0 0 1 4.500-5.500"],
    pay: ["azure", '<rect x="11" y="5" width="26" height="38" rx="7"/>', '<path d="M19 21a7 7 0 0 1 0 8M24 18a13 13 0 0 1 0 14M29 15a19 19 0 0 1 0 20" fill="none" stroke="#fff" stroke-width="2.800"/>', "M14.500 14v-2A3.500 3.500 0 0 1 18 8.500"],
    bills: ["teal", '<path d="M9 9a4 4 0 0 1 4-4h22a4 4 0 0 1 4 4v33l-5-3.500-5 3.500-5-3.500-5 3.500-5-3.500L9 42z"/>', '<path d="M17 17h14M17 24h14M17 31h8" fill="none" stroke="#fff" stroke-width="3"/>', "M12 13v-2a3 3 0 0 1 3-3"],
    other: ["violet", '<rect x="8" y="23" width="32" height="19" rx="4"/><rect x="5" y="15" width="38" height="8" rx="3"/><path d="M24 15c-3-8-12-10-12-4.500 0 4 7 4.500 12 4.500 5 0 12-.500 12-4.500C36 5 27 7 24 15z" fill="none" stroke-width="4"/>', '<path d="M24 17v24" fill="none" stroke="#fff" stroke-width="4.500"/>', "M12 28v4"]
  };
  window.ICONS = {}; window.TILE_TONE = {};
  Object.keys(TILE).forEach(function (k) {
    var t = TILE[k], c = "url(#j-" + t[0] + ")";
    window.TILE_TONE[k] = t[0];
    window.ICONS["j-" + k] = '<g filter="url(#j-rim)" fill="' + c + '" stroke="' + c + '" stroke-width="2.500">' + t[1] + '</g><g fill="#fff" opacity=".88">' + t[2] +
      '</g><path d="' + t[3] + '" stroke="#fff" stroke-width="2.600" opacity=".85"/>';
  });
  Object.keys(RAW).forEach(function (k) {
    window.ICONS[k] = RAW[k].replace(/\{(\w+)\}/g, function (_, c) { return c === "hi" ? 'fill="#fff" opacity=".38"' : 'fill="url(#g-' + c + ')"'; });
  });
})();
