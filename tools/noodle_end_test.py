# 麵店專用測試：點餐不當場說對錯、最後才比對（好壞結局、Ami 的話、扣分）、內用外帶搞錯、大小碗在卡片上選、盤子上限、付錢仍然當場抓
# 用法：NPM=<有 pinyin-pro 和 opencc-js 的 node_modules> python3 tools/noodle_end_test.py（約 3 分鐘）
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smoke
from smoke import PORT, route, sync_playwright

fails = []
def check(name, ok, info=''):
    print(('✓ ' if ok else '✗ ') + name + (('  ' + str(info)) if (info != '' and not ok) else ''))
    if not ok: fails.append(name)

HELP = """() => {
  window.go = c => { Game.handleChoice(c); let n = 0; while (Game.state === '_TRANS' && n++ < 5) Game.handleChoice(0); };
  window.bad = 0;   // 看過幾次紅色回饋卡
  const hf = Game.handleChoice.bind(Game);
  window.go = c => { hf(c); while (Game.state === '_TRANS') hf(0); window.bad += Game.feedback.filter(f => f.type === 'bad').length; };
  window.KEYS_ = KEYS;
  // 照指定內容點餐：m = {noodle:索引, size:'s'|'l', spicy:索引, scal:布林, sides:[id…], eat:'here'|'togo'}
  window.order = m => {
    go('走進麵店');
    go('我要' + SIZES[m.size].zh + '的' + NOODLES[m.noodle].zh + '。');
    go(SPICY[m.spicy].opt);
    go(m.scal ? '要蔥。' : '不要蔥。');
    m.sides.forEach(id => go(sidePick(SIDES.find(s => s.id === id))));
    go(m.sides.length ? '夾好了' : '滷味不用，謝謝。');
    go(m.eat === 'here' ? '內用。' : '外帶。');
  };
  // 照 Ami 的訂單（正解）的內容
  window.truthPick = () => { const T = Game.task.truth; return { noodle: NOODLES.indexOf(T.noodle), size: T.size, spicy: SPICY.indexOf(T.spicy), scal: T.scal, sides: T.sides.map(s => s.id), eat: T.eat }; };
  // 把一項換成「不一樣」的
  window.wrongOf = (p, k) => { const q = { ...p, sides: [...p.sides] };
    if (k === 'noodle') q.noodle = (p.noodle + 1) % 4; else if (k === 'size') q.size = p.size === 's' ? 'l' : 's';
    else if (k === 'spicy') q.spicy = (p.spicy + 1) % 3; else if (k === 'scal') q.scal = !p.scal;
    else if (k === 'sides') q.sides = p.sides.includes('egg') ? ['pigear'] : ['egg']; else q.eat = p.eat === 'here' ? 'togo' : 'here';
    return q; };
  // 老闆複誦／端麵：不出錯（說的就是你點的）或指定這一項說錯
  window.setOC = (k) => { const t = Game.task; t.ocOwner = !!k; t.ocKind = k || 'noodle'; t.ocFlip = k ? flipOf(t.mine, k) : null; t.ocSaid = { ...cloneOrder(t.mine), ...(k ? { [k]: t.ocFlip } : {}) }; Game.render(); };
  window.setHO = (k) => { const t = Game.task; t.hoOwner = !!k; t.hoKind = k || 'noodle'; t.hoFlip = k ? flipOf(t.mine, k) : null; t.hoFlipT = flipOf(t.truth, t.hoKind); t.hoGot = { ...cloneOrder(t.mine), ...(k ? { [k]: t.hoFlip } : {}) }; Game.render(); };
  // 老闆複誦那關要選的字：抓錯的更正字／沒錯的「對，沒錯。」
  window.ocAns = catchIt => { const t = Game.task, d = diffOf(t.ocSaid, t.truth); return catchIt && d.length ? OC.fixMulti(d, t.truth) : '對，沒錯。'; };
  window.hoAns = catchIt => { const t = Game.task, d = diffOf(t.hoGot, t.truth); return catchIt && d.length ? OC.fixMulti(d, t.truth) : '好，謝謝。'; };
  // 付錢、找錢照正解走完（用 smoke 的正解）
  window.payOn = (ORC) => { let n = 0; while (!['END', 'RESULT'].includes(Game.state) && n++ < 30) { const a = (0, eval)('(' + ORC + ')')(); go(a); } };
}"""

def new_game(b, vp=None):
    ctx = b.new_context(viewport=vp or {'width': 1000, 'height': 900}); ctx.route('**/*', route)
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e))); page.on('dialog', lambda d: d.accept())
    page.goto(f'http://127.0.0.1:{PORT}/games/noodle/index.html'); page.wait_for_timeout(400)
    page.fill('#player-name-input', 'María'); page.click('.btn-primary'); page.wait_for_timeout(300)
    page.evaluate(HELP)
    return ctx, page, errs

ORC = smoke.ORACLES['noodle']
def ami_end(page):
    return page.evaluate("(()=>{const c=document.getElementById('npc-dialogue').cloneNode(true);c.querySelectorAll('rt,button').forEach(r=>r.remove());return c.innerText.replace(/\\n+/g,' ')})()")
def summary(page):
    return page.evaluate("({s:Game.state,m:Game.mistakes,score:Game.score,good:Game._endGood,log:Game.log.map(x=>x.zh),bad:window.bad,diff:diffOf(Game.task.bowl||{noodle:NOODLES[0],size:'s',spicy:SPICY[0],scal:false,sides:[],eat:'here'},Game.task.truth)})")

def run_case(b, name, wrong_keys, oc=None, ho=None, catch_oc=False, catch_ho=False):
    """wrong_keys：點錯的項目；oc／ho：老闆複誦／端麵說錯的項目；catch_*：玩家有沒有抓"""
    ctx, page, errs = new_game(b)
    p = page.evaluate('truthPick()')
    for k in wrong_keys: p = page.evaluate('([p,k])=>wrongOf(p,k)', [p, k])
    page.evaluate('m=>order(m)', p)
    st0 = page.evaluate('[Game.state,window.bad,Game.mistakes]')
    check(f'{name}：點餐到最後，不跳紅卡、不扣分、進到複誦', st0 == ['ORDER_CHECK', 0, 0], st0)
    page.evaluate('k=>setOC(k)', oc)
    page.evaluate('c=>go(ocAns(c))', catch_oc)
    page.evaluate('k=>setHO(k)', ho)
    page.evaluate('c=>go(hoAns(c))', catch_ho)
    tot = page.evaluate('[Game.task.total, priceOf(Game.task.mine), Game.task.bowl&&1]')
    check(f'{name}：價錢照實際點的算', tot[0] == tot[1], tot)
    page.evaluate('ORC=>payOn(ORC)', ORC)
    r = summary(page); r['say'] = ami_end(page); r['errs'] = errs[:2]
    ctx.close(); return r

KEYN = {'noodle': '麵種', 'size': '大小碗', 'spicy': '辣度', 'scal': '蔥', 'sides': '滷味', 'eat': '內用外帶'}
with sync_playwright() as p:
    b = p.chromium.launch()

    # 1. 每一項各點錯一次：沒抓到 → 一定壞結局（扣 10 分、錯誤 1 次，就算 ≤2 次也一樣）；在複誦抓到 → 好結局 100 分
    for k in KEYN:
        r = run_case(b, f'點錯{KEYN[k]}、沒抓到', [k])
        check(f'點錯{KEYN[k]}、沒抓到：壞結局、只扣這一項（{r["m"]} 次）', r['good'] is False and r['m'] == 1 and r['score'] == 90 and r['diff'] == [k] and not r['errs'], r)
        check(f'點錯{KEYN[k]}、沒抓到：Ami 有說哪裡不對', ('不對' in r['say'] or '下次要再確認' in r['say'] or '餓' in r['say']), r['say'])
        check(f'點錯{KEYN[k]}、沒抓到：過程中沒出現紅卡', r['bad'] == 0, r['bad'])
        r = run_case(b, f'點錯{KEYN[k]}、複誦抓到', [k], catch_oc=True)
        check(f'點錯{KEYN[k]}、複誦時抓到：好結局 100 分', r['good'] is True and r['score'] == 100 and r['m'] == 0, r)
        r = run_case(b, f'點錯{KEYN[k]}、端麵時抓到', [k], catch_ho=True)
        check(f'點錯{KEYN[k]}、端麵時抓到：好結局 100 分', r['good'] is True and r['score'] == 100 and r['m'] == 0, r)

    # 2. 兩項以上一起點錯：每一項都扣，Ami 的話合成一句
    r = run_case(b, '三項點錯', ['noodle', 'size', 'scal'])
    check('三項點錯：壞結局、扣 3 項', r['good'] is False and r['m'] == 3 and r['score'] == 70 and len(r['diff']) == 3, r)
    check('三項點錯：Ami 只有一句話（不分成一句一句）', r['say'].count('Ami：') == 1, r['say'])
    # 3. 老闆說錯（你點的是對的）
    for k in ['noodle', 'size', 'sides', 'eat']:
        r = run_case(b, f'老闆複誦說錯{KEYN[k]}、抓到', [], oc=k, catch_oc=True)
        check(f'老闆複誦說錯{KEYN[k]}、抓到：好結局 100 分', r['good'] is True and r['score'] == 100, r)
        r = run_case(b, f'老闆複誦說錯{KEYN[k]}、沒抓到', [], oc=k)
        check(f'老闆複誦說錯{KEYN[k]}、沒抓到：壞結局（老闆就照說錯的做）', r['good'] is False and r['m'] >= 1 and k in r['diff'], r)
    for k in ['noodle', 'size', 'spicy', 'scal', 'sides']:
        r = run_case(b, f'端來的麵{KEYN[k]}不對、抓到', [], ho=k, catch_ho=True)
        check(f'端來的麵{KEYN[k]}不對、抓到：好結局 100 分', r['good'] is True and r['score'] == 100, r)
        r = run_case(b, f'端來的麵{KEYN[k]}不對、沒抓到', [], ho=k)
        check(f'端來的麵{KEYN[k]}不對、沒抓到：壞結局', r['good'] is False and r['m'] >= 1 and k in r['diff'], r)

    # 4. 內用外帶搞錯：Ami 傳 LINE 問（兩種說法）
    for here in (True, False):
        for _ in range(40):
            ctx, page, errs = new_game(b)
            if page.evaluate('Game.task.eat') == ('here' if here else 'togo'): break
            ctx.close()
        p = page.evaluate('truthPick()'); p = page.evaluate('([p,k])=>wrongOf(p,k)', [p, 'eat'])
        page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(false))'); page.evaluate('setHO(null)'); page.evaluate('go(hoAns(false))')
        page.evaluate('ORC=>payOn(ORC)', ORC)
        say = ami_end(page); r = summary(page)
        if here:
            check('Ami 在店裡、你點外帶：Ami 傳訊息（LINE 畫面）說她等不到麵', 'Ami：' in say and '你跑去哪裡了' in say and '你把我忘記了嗎' in say and page.evaluate("document.getElementById('place-bar').classList.contains('phone')"), say)
        else:
            check('Ami 在家、你點內用：Ami 傳訊息（LINE 畫面）說她在家等', 'Ami：' in say and '我在家等好久了' in say and '自己吃了' in say and page.evaluate("document.getElementById('place-bar').classList.contains('phone')"), say)
        check(f'內用外帶搞錯（{"店裡" if here else "在家"}）：壞結局、扣 10 分', r['good'] is False and r['score'] == 90 and r['diff'] == ['eat'], r)
        ctx.close()

    # 5. 點對，但付錢過程錯 3 次 → 也是壞結局；錯 2 次 → 好結局
    for n, want in ((2, True), (3, False)):
        ctx, page, errs = new_game(b)
        p = page.evaluate('truthPick()'); page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(true))'); page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
        for _ in range(n): page.evaluate("Game.addMistake(M('測試','t','t'))")
        page.evaluate('ORC=>payOn(ORC)', ORC)
        r = summary(page); check(f'點對、其他錯 {n} 次：{"好" if want else "壞"}結局', r['good'] is want and r['diff'] == [], r)
        ctx.close()

    # 6. 付錢照舊當場抓：選了沒禮貌的說法馬上扣分、停在原地
    ctx, page, errs = new_game(b)
    p = page.evaluate('truthPick()'); page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(true))'); page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
    st = page.evaluate('Game.state'); page.evaluate("go('你是不是想騙我的錢啊？')")
    check('付錢：選沒禮貌的說法，當場扣分、停在報價這關', st == 'PAY' and page.evaluate("[Game.state,Game.mistakes,Game.feedback.some(f=>f.type==='bad')]") == ['PAY', 1, True], page.evaluate('[Game.state,Game.mistakes]'))
    ctx.close()

    # 7. 畫面：大小碗直接在卡片上選、沒有「大碗還是小碗」那一關、盤子最多四樣
    ctx, page, errs = new_game(b, {'width': 390, 'height': 780})
    check('沒有 SIZE 這一關', page.evaluate("!('SIZE' in Game.getConfig())"))
    page.evaluate("go('走進麵店')")
    n = page.evaluate("[document.querySelectorAll('.nz').length, document.querySelectorAll('.nz .sz button').length]")
    check('點麵：四張卡片，每張兩個大小碗按鈕', n == [4, 8], n)
    page.locator('.nz .sz button').nth(3).click(); page.wait_for_timeout(100)
    page.evaluate("while(Game.state==='_TRANS')Game.handleChoice(0)")
    m = page.evaluate("[Game.state, Game.task.mine.noodle.zh, Game.task.mine.size]")
    check('點第二張卡的大碗＝選了第二種麵大碗，直接進辣度', m == ['SPICY', page.evaluate('NOODLES[1].zh'), 'l'], m)
    page.evaluate("go(SPICY[0].opt); go('不要蔥。')")
    for i in range(6): page.evaluate("go(sidePick(SIDES[0]))")
    t = page.evaluate("[Game.tray.length, Game.lastAct && Game.lastAct.zh]")
    check('盤子最多放四樣，第五次出現「裝滿了」', t == [4, '盤子裝滿了，放不下了。'], t)
    page.evaluate("go('夾好了'); go('內用。')")
    sd = page.evaluate("[sideNamesC(Game.task.mine.sides,'zh'), sideNamesC(Game.task.mine.sides,'es')]")
    check('同一種夾四次：念「四顆滷蛋」', sd[0] == '四顆滷蛋' and sd[1] == '4 × huevo estofado', sd)
    ok = page.evaluate("(()=>{Game.settle(Game.task.mine);return Game.task.extra.price>0&&Game.task.total===priceOf(Game.task.mine)})()")
    check('盤子裝滿四顆滷蛋：多算的項目找得到、價錢照實際算', ok)
    check('整個過程沒有程式錯誤', not errs, errs[:2])
    ctx.close()
    b.close()

print('\n失敗：', len(fails)); [print(' -', f) for f in fails]
sys.exit(1 if fails else 0)
