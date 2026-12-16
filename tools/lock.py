#!/usr/bin/env python3
"""トップページ以外のHTMLを、ユーザー名とパスワードで暗号化／復号する。

使い方:
  SITE_USER=... SITE_PASS=... python3 tools/lock.py lock     # 平文のページを暗号化（暗号化済みはスキップ）
  SITE_USER=... SITE_PASS=... python3 tools/lock.py unlock   # 暗号化済みのページを平文に戻す（編集用）
編集の流れ: unlock → 編集 → lock → commit（平文のままコミットしないこと）
"""
import base64, glob, html, json, os, re, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 200000
MARK = '<!-- locked-page v1 -->'
EXCLUDE = {'index.html', 'career.html'}  # トップページと「仕事と講演」は公開
EXCLUDE_DIRS = ('blog/', 'morning-dashboard/', 'stats/')  # ブログ、アプリ紹介・プライバシーポリシー、閲覧数の管理画面は公開のまま

def key(user, pw, salt):
    return PBKDF2HMAC(hashes.SHA256(), 32, salt, ITER).derive(f'{user}:{pw}'.encode())

TEMPLATE = '''<!DOCTYPE html>
''' + MARK + '''
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>ログイン ― 中野年章</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f6f2ea;color:#23262d;font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",Meiryo,sans-serif}
form{background:#fff;border:1px solid #ddd5c6;border-radius:14px;padding:30px 26px;width:min(320px,86vw)}
h1{font-family:"Hiragino Mincho ProN","Yu Mincho","Noto Serif JP",serif;font-weight:600;font-size:20px;margin:0 0 6px;letter-spacing:.05em}
p{font-size:12px;color:#6b6a66;margin:0 0 18px;line-height:1.8}
label{display:block;font-size:12px;color:#6b6a66;margin:12px 0 4px;letter-spacing:.1em}
input{width:100%;box-sizing:border-box;font-size:16px;padding:10px 12px;border:1px solid #ddd5c6;border-radius:8px;background:#fbf9f5}
button{margin-top:20px;width:100%;font-size:15px;font-weight:600;padding:11px;border:0;border-radius:999px;background:#16263b;color:#f1ece2;cursor:pointer}
.err{color:#a33;font-size:12px;min-height:1em;margin:10px 0 0}
a{color:#2f5d7c;font-size:12px}
</style></head><body>
<form id="f"><h1>中野年章</h1><p>このページは、ユーザー名とパスワードを知っている方だけが見られます。</p>
<label for="u">ユーザー名</label><input id="u" autocomplete="username" autocapitalize="off" required>
<label for="p">パスワード</label><input id="p" type="password" autocomplete="current-password" required>
<button>ひらく</button><div class="err" id="e"></div>
<p style="margin:16px 0 0"><a href="/">← トップページへ</a></p></form>
<script>
const D=__DATA__;
const b=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
async function open_(u,p){
  const k0=await crypto.subtle.importKey('raw',new TextEncoder().encode(u+':'+p),'PBKDF2',false,['deriveKey']);
  const k=await crypto.subtle.deriveKey({name:'PBKDF2',salt:b(D.s),iterations:D.i,hash:'SHA-256'},k0,{name:'AES-GCM',length:256},false,['decrypt']);
  const t=new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:b(D.n)},k,b(D.c)));
  try{localStorage.setItem('site-cred',JSON.stringify([u,p]))}catch(e){}
  document.open();document.write(t.replace(/<\\/head>/i,'<script src="/js/analytics.js"><\\/script></head>'));document.close();
}
(async()=>{let c=null;try{c=JSON.parse(localStorage.getItem('site-cred'))}catch(e){}
  if(c){try{await open_(c[0],c[1]);return}catch(e){try{localStorage.removeItem('site-cred')}catch(_){}}}})();
document.getElementById('f').addEventListener('submit',async ev=>{ev.preventDefault();
  try{await open_(document.getElementById('u').value.trim(),document.getElementById('p').value)}
  catch(e){document.getElementById('e').textContent='ユーザー名かパスワードが違います。'}});
</script></body></html>
'''

def targets():
    for f in sorted(glob.glob('**/*.html', recursive=True)):
        if f in EXCLUDE or f.startswith(EXCLUDE_DIRS) or f.startswith('tools/'): continue
        yield f

def main():
    mode = sys.argv[1]
    user, pw = os.environ['SITE_USER'], os.environ['SITE_PASS']
    n = 0
    for f in targets():
        s = open(f, encoding='utf-8').read()
        locked = MARK in s
        if mode == 'lock' and not locked:
            salt, nonce = os.urandom(16), os.urandom(12)
            ct = AESGCM(key(user, pw, salt)).encrypt(nonce, s.encode(), None)
            d = {k: base64.b64encode(v).decode() for k, v in (('s', salt), ('n', nonce), ('c', ct))}
            d['i'] = ITER
            open(f, 'w', encoding='utf-8').write(TEMPLATE.replace('__DATA__', json.dumps(d)))
            n += 1
        elif mode == 'unlock' and locked:
            d = json.loads(re.search(r'const D=(\{.*?\});', s).group(1))
            pt = AESGCM(key(user, pw, base64.b64decode(d['s']))).decrypt(base64.b64decode(d['n']), base64.b64decode(d['c']), None)
            open(f, 'w', encoding='utf-8').write(pt.decode())
            n += 1
    print(mode, n, 'files')

if __name__ == '__main__':
    main()
