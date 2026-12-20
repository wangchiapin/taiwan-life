r"""地圖「新關卡開放了」提示視窗測試：python3 tools/news_test.py
檢查：①已開放又沒提示過的新關卡會跳視窗，只列已開放的 ②繁／簡、西／英、拼音都跟玩家設定走 ③「帶我去」把小人和畫面移到那間房子門口
④「知道了」／✕／點外面都能關，關掉後不會再跳（每個裝置每間只一次）⑤第一次玩的人先看背景說明、不跳新關卡 ⑥手機大小沒有橫向捲動、沒有網頁錯誤。"""
import sys, os, importlib.util, json
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('smoke', os.path.join(HERE, 'smoke.py'))
smoke = importlib.util.module_from_spec(spec); sys.modules['smoke'] = smoke; spec.loader.exec_module(smoke)
from playwright.sync_api import sync_playwright
FAILS = []; N = [0]
def check(name, ok, info=''):
    N[0] += 1
    if not ok: FAILS.append(f'✗ {name} {info}'); print('✗', name, info)
def route(r):
    return r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort()
def page_for(b, script='trad', lang='es', phon='pinyin', vp=None, story_seen=True, seen=None):
    ctx = b.new_context(viewport=vp or {'width': 430, 'height': 900}); ctx.route('**/*', route)
    init = "localStorage.setItem('taiwan_player', JSON.stringify({name:'Ana', script:'%s', lang:'%s'}));localStorage.setItem('hanziGames.settings', JSON.stringify({v:1, script:'%s', lang:'%s', phon:'%s', rate:'normal'}));" % (script, lang, script, lang, phon)
    if story_seen: init += "localStorage.setItem('taiwan_story_seen','1');"
    if seen is not None: init += "localStorage.setItem('taiwan_news_seen', %s);" % json.dumps(json.dumps(seen))
    ctx.add_init_script(init)
    p = ctx.new_page(); p.errs = []; p.on('pageerror', lambda e: p.errs.append(str(e)))
    p.goto(f'http://127.0.0.1:{smoke.PORT}/index.html'); p.wait_for_timeout(1200); return p
def open_games(p, ids):
    p.evaluate("ids => { ids.forEach(i => OPEN[i] = true); News.shown = false; News.maybe(); }", ids); p.wait_for_timeout(300)
shown = "document.getElementById('story-ov').classList.contains('show')"
text = "document.getElementById('story-ov').innerText"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    # ① 兩間都開放 → 跳視窗、列兩間
    p = page_for(b); check('一開始（還沒開放）不跳', not p.evaluate(shown))
    open_games(p, ['guandi', 'yansuji'])
    check('開放後跳出視窗', p.evaluate(shown))
    check('列出兩間新關卡', p.locator('.news-row').count() == 2, p.locator('.news-row').count())
    t = p.evaluate(text)
    check('繁體標題', '新關卡開放了' in t and '關帝廟' in t and '鹽酥雞' in t, t[:80])
    check('西文：有西文標題和房子名', 'Nuevos niveles' in t and 'Templo de Guan Di' in t and 'Ir allí' in t and 'Entendido' in t, t[:200])
    check('拼音跟設定走（有拼音）', 'Guān dì miào' in t and 'xīn guān kǎ kāi fàng le' in t, t[:200])
    check('視窗內沒有橫向溢出', p.evaluate("(() => { const c = document.querySelector('.story-card').getBoundingClientRect(); return c.left >= 0 && c.right <= innerWidth + 1; })()"))
    # ③ 帶我去 → 小人在關帝廟門口，鏡頭過去
    exp = p.evaluate("(() => { const b = buildings.find(b => b.sc.id === 'guandi'); return [b.out.x, b.out.y]; })()")
    p.locator('.news-row').nth(0).locator('.news-go').click(); p.wait_for_timeout(900)
    pos = p.evaluate("[P.x, P.y]"); cam = p.evaluate("camY")
    check('帶我去：小人到房子門口', pos == exp, f'{pos} vs {exp}')
    check('帶我去：視窗關了', not p.evaluate(shown) and not p.evaluate('Story.on'))
    check('帶我去：畫面捲到下面', cam > 600, cam)
    check('帶我去：之後可以走動', p.evaluate("(() => { P.locked = false; goTo(P.x, P.y - 1); return true; })()"))
    # ④ 關掉後不再跳
    p.evaluate("News.shown = false; News.maybe();"); p.wait_for_timeout(200)
    check('提示過就不再跳', not p.evaluate(shown))
    check('已記錄兩間', set(json.loads(p.evaluate("localStorage.getItem('taiwan_news_seen')"))) == {'guandi', 'yansuji'})
    check('沒有網頁錯誤', not p.errs, p.errs); p.context.close()
    # 只開一間、知道了／✕／點外面
    for how in ['ok', 'x', 'outside']:
        p = page_for(b); open_games(p, ['yansuji'])
        check(f'只開鹽酥雞：只列一間（{how}）', p.locator('.news-row').count() == 1 and '關帝廟' not in p.evaluate(text))
        if how == 'ok': p.locator('.story-go').click()
        elif how == 'x': p.locator('.story-x').click()
        else: p.mouse.click(5, 5)
        p.wait_for_timeout(700)
        check(f'關閉（{how}）', not p.evaluate(shown) and not p.evaluate('Story.on'))
        check(f'關閉（{how}）後位置沒變', p.evaluate("[P.x, P.y]") == [8, 4])
        open_games(p, ['yansuji', 'guandi'])
        check(f'關閉（{how}）後只補提示沒看過的一間', p.locator('.news-row').count() == 1 and '關帝廟' in p.evaluate(text))
        p.context.close()
    # 已經提示過的不再跳
    p = page_for(b, seen=['guandi', 'yansuji']); open_games(p, ['guandi', 'yansuji'])
    check('先前已提示過：不跳', not p.evaluate(shown)); p.context.close()
    # ② 簡體／英文／不要拼音／手機
    p = page_for(b, script='simp', lang='en', phon='off'); open_games(p, ['guandi', 'yansuji']); t = p.evaluate(text)
    check('簡體：标题和房子名', '新关卡开放了' in t and '关帝庙' in t and '盐酥鸡' in t and '带我去' in t, t[:120])
    check('英文', 'New levels are open' in t and 'Take me there' in t and 'Got it' in t and 'Guan Di temple' in t, t[:200])
    check('拼音關閉：沒有拼音', 'Guān dì miào' not in t and 'xīn guān' not in t, t[:200]); p.context.close()
    p = page_for(b, lang='zh', phon='off'); open_games(p, ['guandi']); t = p.evaluate(text)
    check('只有中文：沒有西英文', 'Nuevos' not in t and 'Ir allí' not in t and 'New levels' not in t and '帶我去' in t, t[:120]); p.context.close()
    p = page_for(b, phon='zhuyin'); open_games(p, ['guandi']); t = p.evaluate(text)
    check('注音', 'ㄍㄨㄢ' in t, t[:200]); p.context.close()
    p = page_for(b, vp={'width': 360, 'height': 640}); open_games(p, ['guandi', 'yansuji'])
    check('手機：沒有橫向捲動', p.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
    check('手機：按鈕按得到', p.locator('.news-go').first.is_visible() and p.locator('.story-go').is_visible())
    check('手機：沒有網頁錯誤', not p.errs, p.errs); p.context.close()
    # ⑤ 第一次玩（沒看過背景說明）：先背景說明，不跳新關卡
    p = page_for(b, story_seen=False); check('第一次玩：先跳背景說明', p.evaluate(shown))
    open_games(p, ['guandi', 'yansuji']); check('第一次玩：不跳新關卡', p.locator('.news-row').count() == 0)
    p.locator('.story-go').click(); p.wait_for_timeout(700); p.evaluate('News.shown = false; News.maybe();'); p.wait_for_timeout(200)
    check('第一次玩：按完背景說明後也不補跳新關卡', p.locator('.news-row').count() == 0 and not p.evaluate(shown))
    check('第一次玩：沒有網頁錯誤', not p.errs, p.errs); p.context.close()
    b.close()
print(f'通過 {N[0] - len(FAILS)} 項，失敗 {len(FAILS)} 項')
for f in FAILS: print(f)
sys.exit(1 if FAILS else 0)
