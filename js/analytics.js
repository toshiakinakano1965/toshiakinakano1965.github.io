/* 閲覧数の計測（Google アナリティクス）
   測定ID は下の1か所だけ書き換えればすべてのページに反映されます。
   管理画面（/stats/）で「この端末を数えない」にした端末では計測しません。 */
(function () {
  var ID = 'G-XXXXXXXXXX';
  if (ID.indexOf('XXXX') >= 0) return;               // 測定ID未設定のあいだは何もしない
  try { if (localStorage.getItem('stats-ignore') === '1') return; } catch (e) {}
  if (window.__statsLoaded) return; window.__statsLoaded = true;
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  gtag('config', ID);
})();
