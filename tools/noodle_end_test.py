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
    Game.sel = { spicy: SPICY[m.spicy], scal: m.scal }; go('確定');   // 辣、蔥：一關兩組按鈕
    Game.sel = { noodle: NOODLES[3], size: 'l', spicy: SPICY[0], scal: false }; go('確定');   // 自己的一碗：不核對對錯，只加進總價
    go('這樣就好了，謝謝。');
    (m.extra || []).forEach(id => go(sidePick(SIDES.find(s => s.id === id))));   // 自己想吃的滷味（多夾，不算錯）
    m.sides.forEach(id => go(sidePick(SIDES.find(s => s.id === id))));
    go((m.sides.length || (m.extra || []).length) ? '夾好了' : '滷味不用，謝謝。');
    go(m.eat === 'here' ? '內用。' : '外帶。');
  };
  // 照 Ami 的訂單（正解）的內容
  window.truthPick = () => { const T = Game.task.truth; return { noodle: NOODLES.indexOf(T.noodle), size: T.size, spicy: SPICY.indexOf(T.spicy), scal: T.scal, sides: T.sides.map(s => s.id), eat: T.eat }; };
  // 把一項換成「不一樣」的
  window.wrongOf = (p, k) => { const q = { ...p, sides: [...p.sides] };
    if (k === 'noodle') q.noodle = (p.noodle + 1) % 4; else if (k === 'size') q.size = p.size === 's' ? 'l' : 's';
    else if (k === 'spicy') q.spicy = (p.spicy + 1) % 3; else if (k === 'scal') q.scal = !p.scal;
    else if (k === 'sides') q.sides = [SIDES.find(s => !p.sides.includes(s.id)).id]; else q.eat = p.eat === 'here' ? 'togo' : 'here';
    return q; };
  // 老闆複誦／端麵：不出錯（說的就是你點的）或指定這一項說錯
  window.setOC = (k) => { const t = Game.task; t.ocOwner = !!k; t.ocKind = k || 'noodle'; t.ocFlip = k ? flipOf(t.mine, k) : null; t.ocFlipT = flipOf(k === 'sides' ? t.mine : t.truth, t.ocKind); t.ocSaid = { ...cloneOrder(t.mine), ...(k ? { [k]: t.ocFlip } : {}) }; Game.render(); };
  window.setHO = (k) => { const t = Game.task; t.hoOwner = !!k; t.hoKind = k || 'noodle'; t.hoFlip = k ? flipOf(t.mine, k) : null; t.hoFlipT = flipOf(t.truth, t.hoKind); t.hoGot = { ...cloneOrder(t.mine), ...(k ? { [k]: t.hoFlip } : {}) }; Game.render(); };
  // 老闆複誦那關要選的字：抓錯的更正字／沒錯的「對，沒錯。」
  window.ocAns = catchIt => { const t = Game.task, d = diffOf(t.ocSaid, t.truth); return catchIt && d.length ? fixLine(t, 'oc') : '對，沒錯。'; };
  window.hoAns = catchIt => { const t = Game.task, d = diffOf(t.hoGot, t.truth); return catchIt && d.length ? fixLine(t, 'ho') : '好，謝謝。'; };
  // 付錢、找錢照正解走完（用 smoke 的正解）
  // 照正解走到指定關卡就停（付錢、外帶的餐具問題、內用的餐具調味都由 oracle 走）
  window.payTo = (ORC, stop) => { let n = 0; while (Game.state !== stop && !['END', 'RESULT'].includes(Game.state) && n++ < 40) { const a = (0, eval)('(' + ORC + ')')(); go(a); } };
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
    need = 'sides' in wrong_keys or oc == 'sides' or ho == 'sides'   # 滷味只要有 Ami 要的就算對：要測「滷味錯」，Ami 一定要有點滷味
    for _ in range(80):
        ctx, page, errs = new_game(b)
        if not need or page.evaluate('Game.task.truth.sides.length'): break
        ctx.close()
    p = page.evaluate('truthPick()')
    for k in wrong_keys: p = page.evaluate('([p,k])=>wrongOf(p,k)', [p, k])
    page.evaluate('m=>order(m)', p)
    st0 = page.evaluate('[Game.state,window.bad,Game.mistakes]')
    check(f'{name}：點餐到最後，不跳紅卡、不扣分、進到複誦', st0 == ['ORDER_CHECK', 0, 0], st0)
    page.evaluate('k=>setOC(k)', oc)
    page.evaluate('c=>go(ocAns(c))', catch_oc)
    page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC)
    tot = page.evaluate('[Game.task.total, priceOf(Game.task.mine), Game.state]')
    check(f'{name}：價錢照實際點的算（含自己那碗），付完錢才端麵', tot[0] == tot[1] and tot[2] == 'HANDOVER', tot)
    page.evaluate('k=>setHO(k)', ho)
    page.evaluate('c=>go(hoAns(c))', catch_ho)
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
        page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(false))'); page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC); page.evaluate('setHO(null)'); page.evaluate('go(hoAns(false))')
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
        p = page.evaluate('truthPick()'); page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(true))'); page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC)
        for _ in range(n): page.evaluate("Game.addMistake(M('測試','t','t'))")
        page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
        page.evaluate('ORC=>payOn(ORC)', ORC)
        r = summary(page); check(f'點對、其他錯 {n} 次：{"好" if want else "壞"}結局', r['good'] is want and r['diff'] == [], r)
        ctx.close()

    # 6. 付錢照舊當場抓：選了沒禮貌的說法馬上扣分、停在原地
    ctx, page, errs = new_game(b)
    p = page.evaluate('truthPick()'); page.evaluate('m=>order(m)', p); page.evaluate('setOC(null)'); page.evaluate('go(ocAns(true))'); page.evaluate('ORC=>payTo(ORC,"PAY")', ORC)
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
    check('點第二張卡的大碗＝選了第二種麵大碗，直接進辣蔥那一關', m == ['SPSC', page.evaluate('NOODLES[1].zh'), 'l'], m)
    page.evaluate("Game.sel = { spicy: SPICY[0], scal: false }; go('確定'); Game.sel = { noodle: NOODLES[0], size: 's', spicy: SPICY[0], scal: false }; go('確定'); go('這樣就好了，謝謝。')")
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

    # 8. 新流程（2026-12-02）：自己點的一碗、外帶餐具／辣椒油酸菜、內用餐具與調味、結局旁白、點好的東西用照片
    def fresh(eat_t):
        for _ in range(80):
            c, pg, er = new_game(b)
            if pg.evaluate('Game.task.eat') == eat_t: return c, pg, er
            c.close()
        raise SystemExit('抽不到 ' + eat_t)
    def to_check(pg, eat=None, cat=True):
        p = pg.evaluate('truthPick()')
        if eat: p['eat'] = eat
        pg.evaluate('m=>order(m)', p); pg.evaluate('setOC(null)'); pg.evaluate('c=>go(ocAns(c))', cat)
    def end_of(pg):
        pg.evaluate('ORC=>payOn(ORC)', ORC); r = summary(pg); r['say'] = ami_end(pg); return r
    COND_ALL = "CONDS.map(c=>c.zh)"

    # 8a 內用（Ami 內用、你也選內用）：核對 → 付錢 → 找 Ami → 拿餐具 → 擦 → 鋪衛生紙 → 拿調味 → 端麵
    ctx, page, errs = fresh('here'); to_check(page)
    check('內用：老闆核對完先付錢', page.evaluate('Game.state') == 'PAY', page.evaluate('Game.state'))
    own = page.evaluate('[!!Game.task.own, Game.task.own && Game.task.own.noodle.zh]')
    check('自己點的那一碗有記下來', own == [True, '牛肉麵'], own)
    tp = page.evaluate('[Game.task.total, priceOf(Game.task.truth) - ownPrice() + ownPrice()]')
    page.evaluate('ORC=>payTo(ORC,"FIND")', ORC)
    check('內用：付完錢才進去找 Ami', page.evaluate('Game.state') == 'FIND', page.evaluate('Game.state'))
    tot = page.evaluate('[Game.task.total, Game.task.mine.noodle[Game.task.mine.size] + sum(Game.task.mine.sides.map(s=>s.p)) + Game.task.own.noodle[Game.task.own.size]]')
    check('總價包含自己那碗', tot[0] == tot[1], tot)
    page.evaluate("go('走過去坐下。')")
    page.evaluate("go('什麼都不拿，直接坐著等。')")
    r = page.evaluate('[Game.state, Game.mistakes, !!Game.thought]')
    check('不拿餐具：留在原地、有提示、不扣分', r == ['UTENSIL', 0, True], r)
    page.evaluate("go('去架子拿筷子、湯匙和衛生紙。')")
    page.evaluate("go('直接拿來用。')")
    r = page.evaluate('[Game.state, Game.mistakes, !!Game.thought]')
    check('不擦餐具：留在原地、有提示、不扣分', r == ['WIPE', 0, True], r)
    page.evaluate("go('用衛生紙把筷子和湯匙擦一擦。')")
    page.evaluate("go('把餐具直接放在桌上。')")
    r = page.evaluate('[Game.state, Game.mistakes, !!Game.thought]')
    check('不鋪衛生紙：留在原地、有提示、不扣分', r == ['TABLE', 0, True], r)
    page.evaluate("go('鋪一張衛生紙，把餐具放在衛生紙上。')")
    check('接著是拿調味料（多選）', page.evaluate("[Game.state, document.querySelectorAll('#options-area .opt.multi').length]") == ['SAUCE', 4])
    page.evaluate("Game.handleChoice(Game.task.cond.map(c=>c.zh)); while(Game.state==='_TRANS')Game.handleChoice(0)")
    check('調味拿完才端麵', page.evaluate('Game.state') == 'HANDOVER')
    n = page.evaluate("document.querySelectorAll('#npc-dialogue .bowl figure.bf').length")
    check('端上來的東西用小照片（Ami 的麵、你自己的麵、滷味）', n >= 2 and page.evaluate("document.querySelectorAll('#npc-dialogue .bowl .be').length") == 0, n)
    page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
    r = summary(page); say = ami_end(page)
    check('內用、調味拿對：好結局 100 分', r['good'] is True and r['score'] == 100, r)
    check('結局：先一句場景旁白再換 Ami（老闆道別已在前一頁）', '請慢用' not in say and '麵端到桌上，Ami低頭看了看碗裡' in say and say.index('麵端到桌上') < say.index('Ami：'), say)
    check('內用整局沒有程式錯誤', not errs, errs[:2]); ctx.close()

    # 8b 內用調味拿錯（多拿、少拿）：壞結局、扣 10 分、Ami 說調味不對
    for name, js in (('少拿', "Game.task.cond.length ? [] : ['胡椒粉']"), ('多拿', "[...new Set([...Game.task.cond.map(c=>c.zh), ...(Game.task.cond.length < 4 ? [CONDS.find(c=>!Game.task.cond.includes(c)).zh] : [])])]")):
        ctx, page, errs = fresh('here'); to_check(page)
        page.evaluate('ORC=>payTo(ORC,"SAUCE")', ORC)
        page.evaluate(f"Game.handleChoice({js}); while(Game.state==='_TRANS')Game.handleChoice(0)")
        page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
        r = summary(page); say = ami_end(page)
        check(f'內用調味{name}：壞結局、扣 10 分', r['good'] is False and r['m'] == 1 and r['score'] == 90, r)
        check(f'內用調味{name}：Ami 說調味不對', '拿錯調味料' in say, say); ctx.close()

    # 8c 外帶（Ami 在家、你也外帶）：核對 → 問餐具 → 問辣椒油酸菜 → 付錢 → 等麵（沒有找 Ami、餐具那幾關）→ 回家
    for ut_ok, sau_ok in ((True, True), (False, True), (True, False)):
        ctx, page, errs = fresh('togo'); to_check(page)
        st = page.evaluate('Game.state'); check('外帶：核對完先問餐具', st == 'TOGO_UT', st)
        t = page.evaluate('[Game.task.needUt, Game.task.needSauce]')
        ut = t[0] if ut_ok else not t[0]; sau = t[1] if sau_ok else not t[1]
        page.evaluate("u=>go(u ? '要，謝謝。' : '不用，謝謝。')", ut)
        check('外帶：接著問辣椒油酸菜', page.evaluate('Game.state') == 'TOGO_SAUCE')
        page.evaluate("u=>go(u ? '要，麻煩你。' : '不用，謝謝。')", sau)
        check('外帶：再來付錢', page.evaluate('Game.state') == 'PAY')
        page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC)
        check('外帶：付完錢直接等麵（沒有找 Ami、拿餐具那些關）', page.evaluate('Game.state') == 'HANDOVER')
        page.evaluate('setHO(null)'); page.evaluate('go(hoAns(true))')
        r = summary(page); say = ami_end(page); good = ut_ok and sau_ok
        check(f'外帶（餐具{"對" if ut_ok else "錯"}、辣椒油酸菜{"對" if sau_ok else "錯"}）：{"好" if good else "壞"}結局', r['good'] is good and r['m'] == (0 if good else 1) and r['score'] == (100 if good else 90), r)
        if not ut_ok: check('外帶餐具錯：Ami 提到餐具', '餐具' in say or '筷子' in say, say)
        if not sau_ok: check('外帶辣椒油酸菜錯：Ami 提到辣椒油', '辣椒油' in say, say)
        if good: check('外帶結局旁白：提著麵回到家', '你提著麵回到家' in say, say)
        check('外帶整局沒有程式錯誤', not errs, errs[:2]); ctx.close()

    # 8d 搞錯內用外帶：Ami 在店裡你卻選外帶（還是會問餐具，但不算對錯）；Ami 在家你卻選內用（沒有餐具調味那幾關，直接端麵）
    ctx, page, errs = fresh('here'); to_check(page, eat='togo', cat=False)
    check('Ami 在店裡、你選外帶：照樣問餐具', page.evaluate('Game.state') == 'TOGO_UT')
    page.evaluate("go('要，謝謝。'); go('不用，謝謝。')"); page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC)
    page.evaluate('setHO(null)'); page.evaluate('go(hoAns(false))'); r = summary(page)
    check('Ami 在店裡、你選外帶：只扣內用外帶這一項（餐具問題不算）', r['m'] == 1 and r['diff'] == ['eat'], r); ctx.close()
    ctx, page, errs = fresh('togo'); to_check(page, eat='here', cat=False)
    page.evaluate('ORC=>payTo(ORC,"HANDOVER")', ORC)
    check('Ami 在家、你選內用：付完錢直接端麵，沒有餐具調味關卡', page.evaluate('Game.state') == 'HANDOVER' and page.evaluate("Game.att.UTENSIL||0") == 0)
    page.evaluate('setHO(null)'); page.evaluate('go(hoAns(false))'); r = summary(page)
    check('Ami 在家、你選內用：只扣內用外帶這一項', r['m'] == 1 and r['diff'] == ['eat'], r); ctx.close()

    # 8e Ami 的 LINE 有第二則（自己點、內用調味／外帶餐具）
    ctx, page, errs = new_game(b)
    t = page.evaluate("Game.amiLines().length"); check('Ami 傳兩則訊息', t == 2, t)
    lines = page.evaluate("Game.amiLines().map(l=>l.zh)")
    check('第二則有「你看你想吃什麼自己點」', '你看你想吃什麼自己點' in lines[1], lines)
    h = page.evaluate("Game.listHTML(true).map(x=>x.zh).join('|')")
    check('我的狀況列出自己也可以點', '你想吃什麼，自己也可以點' in h, h); ctx.close()

    # 8f 登入畫面說明
    ctx, page, errs = new_game(b)
    ctx.close(); ctx = b.new_context(); ctx.route('**/*', route); pg = ctx.new_page(); pg.goto(f'http://127.0.0.1:{PORT}/games/noodle/index.html'); pg.wait_for_timeout(400)
    tx = pg.inner_text('#login-screen .flavor-text'); check('登入說明：你去麵店幫Ami買麵…要不要滷味', '你去麵店幫Ami買麵' in tx and '要不要滷味' in tx and '仔細看清楚' in tx, tx[:80]); ctx.close()
    # 9. 核對的句子（2026-12-04）：兩碗一起念、更正句說清楚是哪一碗、滷味整盤重講
    ctx, page, errs = new_game(b)
    r = page.evaluate("""() => {
      const [dry, soup, wonton] = NOODLES, [no, little] = SPICY;
      const o = (n, size, scal, spicy = no) => ({ noodle: n, size, spicy, scal, sides: [], eat: 'togo' });
      const f = (keys, A, w, S = A) => fixSay(keys, A, S, w);
      return [
        f(['scal'], o(soup, 's', true), o(wonton, 'l', false)),
        f(['size'], o(soup, 's', true), o(wonton, 'l', false)),
        f(['size', 'scal'], o(soup, 's', false), o(wonton, 'l', false)),
        f(['noodle'], o(soup, 's', false), o(wonton, 'l', false)),
        f(['scal'], o(soup, 's', true), o(soup, 'l', false)),
        f(['scal'], o(soup, 's', true), o(soup, 's', false)),
        f(['scal'], o(soup, 's', false), o(soup, 's', false)),
        f(['size'], o(soup, 's', false), o(soup, 'l', false), o(soup, 'l', false)),
        f(['size'], o(soup, 'l', false), o(soup, 'l', false), o(soup, 's', false)),
        f(['noodle'], o(soup, 's', false), o(soup, 's', false)),
        f(['sides'], { ...o(soup, 's', false), sides: [SIDES[5], SIDES[0]] }, o(wonton, 'l', false)),
        f(['eat'], o(soup, 's', false), o(wonton, 'l', false))
      ];
    }""")
    want = ['不好意思，湯麵要加蔥。', '不好意思，湯麵要小碗。', '不好意思，湯麵要小碗、不要蔥。', '不好意思，我點的是小碗湯麵跟大碗餛飩麵。', '不好意思，小碗的要加蔥。', '不好意思，一碗要加蔥，一碗不要蔥。',
            '不好意思，兩碗都不要蔥。', '不好意思，湯麵是一碗大的、一碗小的。', '不好意思，兩碗湯麵都要大碗。', '不好意思，我點的是兩碗小碗湯麵，都不要辣、不要蔥。', '不好意思，滷味是豬耳朵跟滷蛋。', '不好意思，我要外帶。']
    for got, w in zip(r, want): check('更正句：' + w, got == w, got)
    page.evaluate("(()=>{const T=Game.task.truth;order({noodle:NOODLES.indexOf(T.noodle),size:T.size,spicy:SPICY.indexOf(T.spicy),scal:T.scal,sides:T.sides.map(s=>s.id),extra:['seaweed'],eat:T.eat});setOC('size')})()")
    say = ami_end(page)
    check('老闆複誦：兩碗一起念，不說「你自己的」', '跟你確認一下' in say and '你自己的是' not in say and '牛肉麵' in say, say)
    n = page.evaluate("(()=>{const a=[...document.querySelectorAll('.duo .bowl')].map(e=>e.getBoundingClientRect());return a.length===2&&Math.abs(a[0].top-a[1].top)<2&&a[0].right<=a[1].left})()")
    check('Ami 的、自己的兩碗左右並排', n)
    page.evaluate("go(ocAns(true))")
    m = page.evaluate("[Game.task.mine.size===Game.task.truth.size, Game.task.mine.sides.some(s=>s.id==='seaweed'), Game.mistakes]")
    check('更正後：改回正確的，自己多夾的滷味還在', m == [True, True, 0], m)
    ctx.close()
    ctx, page, errs = new_game(b)
    page.evaluate("(()=>{go('走進麵店');go('我要小碗的湯麵。');Game.sel={spicy:SPICY[0],scal:false};go('確定');Game.sel={noodle:NOODLES[3],size:'l',spicy:SPICY[0],scal:false};go('確定');go('這樣就好了，謝謝。');go(sidePick(SIDES[0]))})()")
    page.evaluate("Game.handleChoice('夾好了')")
    say = ami_end(page); st = page.evaluate('Game.state')
    check('夾完滷味直接問「內用還是外帶」（沒有裝好旁白、沒有過場）', st == 'EAT' and '裝好了' not in say and '內用還是外帶' in say, [st, say])
    lab = page.evaluate("['togo','here','here'].map((e,i)=>NEXT_LABEL.HANDOVER(i===2?'SAUCE':'PAY',{mine:{eat:e}}))")
    check('過場按鈕：外帶／內用坐著等／拿完調味', lab == ['等老闆把麵煮好', '等麵上桌', '看看麵對不對'], lab)
    check('核對句子測試沒有程式錯誤', not errs, errs[:2]); ctx.close()
    ctx, page, errs = new_game(b)
    r = page.evaluate("[['scal'],['sides'],['eat'],['size','sides'],['sides','eat']].map(d=>Game.redoSay(d,'togo').map(x=>x.zh).join('|'))")
    want = ['老闆：啊，不好意思！我馬上重做，請稍等。|（過了一會兒，新的麵做好了。）', '老闆：啊，不好意思！我馬上幫您換。|（過了一會兒，滷味換好了。）',
            '老闆：啊，不好意思！我馬上幫您改成外帶。|（老闆幫你重新打包好了。）', '老闆：啊，不好意思！我馬上重做，滷味也幫您換，請稍等。|（過了一會兒，新的麵做好了。）',
            '老闆：啊，不好意思！我馬上幫您換，也幫您改成外帶。|（老闆幫你重新打包好了。）']
    for got, w in zip(r, want): check('抓到後重做：' + w, got == w, got)
    lab = page.evaluate("['togo','here'].map(e=>NEXT_LABEL.END('HANDOVER',{bowl:{eat:e}}))")
    check('進結局的按鈕：外帶回家／內用回座位', lab == ['回家', '回座位'], lab)
    py = page.evaluate("[...Game.redoSay(['size','sides'],'togo'),...Game.redoSay(['eat'],'here')].map(x=>x.zh).concat(['回家','回座位','等老闆把麵煮好','（你在櫃台旁邊等老闆把麵煮好。）','麵有一點糊了','你拿錯調味料了啦','你忘記跟老闆拿了喔','這樣有點浪費欸','你都買對了欸']).map(z=>z+' => '+pinyinPro.pinyin(z))")
    print('\n'.join(py))
    check('重做句子測試沒有程式錯誤', not errs, errs[:2]); ctx.close()
    ctx, page, errs = new_game(b, {'width': 390, 'height': 844})
    r = page.evaluate("""(()=>{const t=Game.task;t.mine={noodle:NOODLES[1],size:'s',spicy:SPICY[0],scal:false,sides:[SIDES[0],SIDES[0],SIDES[5]],eat:'togo'};t.own={noodle:NOODLES[1],size:'s',spicy:SPICY[0],scal:false};
      Game.settle(t.mine);t.payWrong=true;t.said=t.total+t.extra.price;t.bill=billFor(t.said);t.change=t.bill-t.total;t.changeWrong=true;t.given=t.change-10;Game.state='PAY';Game.render();
      return [...document.querySelectorAll('.menu .hit')].map(e=>e.innerText.replace(/[^\u4e00-\u9fff0-9×]/g,''))})()""")
    check('價目表標出點的項目（兩碗同款、兩顆滷蛋都標 × 2）', len(r) == 3 and sum('×2' in x for x in r) == 2, r)
    page.screenshot(path='/tmp/n_pay.png', full_page=True)
    r = page.evaluate("""(()=>{const t=Game.task,P=payStates(Game,{who:'老闆',place:'shop',extraWhy:()=>0});
      const say=()=>Game.log.map(m=>m.zh).join('|');
      go('給你'+zhNum(t.bill)+'元。'); return [say(), t.total, t.said, t.extra.price]})()""")
    check('付錢算錯：說清楚多算多少、不提沒點的滷味', f'應該是{r[1]}元，他說{r[2]}元，多算了{r[3]}元' in r[0] and '沒有點' not in r[0], r)
    page.evaluate("go('不好意思，好像算錯了，應該是'+zhNum(Game.task.total)+'元吧？')")
    if page.evaluate('Game.state') == '_TRANS': page.evaluate('Game.handleChoice(Game.transLabel())')
    src = "[...document.querySelectorAll('#game-window img')].map(e=>e.getAttribute('src')).join(' ')"
    check('老闆重算那頁是尷尬臉', 'pay_sorry' in page.evaluate(src), page.evaluate(src))
    page.screenshot(path='/tmp/n_fix.png', full_page=True)
    page.evaluate("go('給你'+zhNum(Game.task.bill)+'元。')")
    if page.evaluate('Game.state') == '_TRANS': page.evaluate('Game.handleChoice(Game.transLabel())')
    page.evaluate("go('好，謝謝。')")
    why = page.evaluate("Game.log[Game.log.length-1].zh")
    check('找錯錢：說清楚少找多少', '少找了10元' in why, why)
    opts = page.evaluate("Game.getConfig().CHANGE.options()")
    check('找錢的沒禮貌選項改成中性說法', '你到底會不會找錢啊？' in opts, opts)
    page.evaluate("Game.task.hoGot=cloneOrder(Game.task.mine);Game.task.bowl=null;Game.handleChoice(Game.getConfig().CHANGE.options().find(o=>o.includes('應該找')))")
    check('找錯被抓到的過場頁是尷尬臉', page.evaluate('Game.state') == '_TRANS' and 'pay_sorry' in page.evaluate(src), page.evaluate(src))
    page.evaluate("Game.handleChoice(Game.transLabel())")
    page.evaluate("Game.handleChoice('好，謝謝。')")
    say = page.evaluate("[Game.state, (Game.thought||[]).map(x=>x.zh).join('|')]")
    check('端麵後在店裡道別（過場頁）', say[0] == '_TRANS' and '下次再來' in say[1], say)
    page.screenshot(path='/tmp/n_bye.png', full_page=True)
    page.evaluate('Game.handleChoice(Game.transLabel())')
    end = page.evaluate("Game.getConfig().END.dialogue().map(x=>x.zh).join('|')")
    check('結局頁不再出現老闆道別', '老闆' not in end, end)
    check('付錢和道別測試沒有程式錯誤', not errs, errs[:2]); ctx.close()
    for caught in (True, False):
        ctx, page, errs = new_game(b)
        page.evaluate("(()=>{const t=Game.task;t.mine=cloneOrder(t.truth);t.mine.eat='here';t.own={noodle:NOODLES[1],size:'s',spicy:SPICY[0],scal:false};Game.prepHO();t.hoGot=cloneOrder(t.mine);t.hoGot.scal=!t.mine.scal;t.bowl=null;Game.state='HANDOVER';Game.render()})()")
        page.evaluate("Game.handleChoice(" + ("fixLine(Game.task,'ho')" if caught else "'好，謝謝。'") + ")")
        got = page.evaluate("[Game.state, [...document.querySelectorAll('#game-window img')].map(e=>e.getAttribute('src')).join(' ')]")
        check('第二次核對' + ('抓到：過場頁是尷尬臉' if caught else '沒抓到：不出現尷尬臉'), got[0] == '_TRANS' and ('bowl_sorry' in got[1]) == caught, got)
        if caught:
            card = page.evaluate("document.querySelector('#game-window').innerText")
            page.screenshot(path='/tmp/n_ho.png', full_page=True)
        ctx.close()
        ctx, page, errs = new_game(b)
        print('PY', page.evaluate("['讚喔！回答老闆的時候很有禮貌喔！','很細心喔！有確認老闆說的是不是你點的。','你的數學很好喔！抓到老闆算錯錢了！','很好！付錢前，自己也要算一下。','很棒喔！你給了足夠的錢。','抓到老闆找錯錢了！','唉唷！你的數學真的不錯唷！','很細心欸！點的餐不對，要馬上說。','很讚喔！有核對一下你點的餐對不對。'].map(z=>pinyinPro.pinyin(z)).join(' / ')"))
        page.evaluate("(()=>{const t=Game.task;t.mine=cloneOrder(t.truth);t.own={noodle:NOODLES[1],size:'s',spicy:SPICY[0],scal:false};Game.prepOC();t.ocSaid=cloneOrder(t.mine);t.ocSaid.scal=!t.mine.scal;Game.state='ORDER_CHECK';Game.render()})()")
        page.evaluate("Game.handleChoice(" + ("fixLine(Game.task,'oc')" if caught else "'對，沒錯。'") + ")")
        got = page.evaluate("[Game.state, [...document.querySelectorAll('#game-window img')].map(e=>e.getAttribute('src')).join(' ')]")
        check('第一次核對' + ('抓到：過場頁是尷尬臉' if caught else '沒抓到：不出現尷尬臉'), ('shop_sorry' in got[1]) == caught and (not caught or got[0] == '_TRANS'), got)
        check('核對尷尬臉測試沒有程式錯誤', not errs, errs[:2]); ctx.close()

    for eat in ('togo', 'here'):
        ctx, page, errs = new_game(b)
        src = "[...document.querySelectorAll('#game-window img')].map(e=>e.getAttribute('src')).join(' ')"
        page.evaluate("(()=>{const t=Game.task;t.mine=cloneOrder(t.truth);t.mine.eat='%s';t.own={noodle:NOODLES[1],size:'s',spicy:SPICY[0],scal:false};Game.prepHO();t.hoGot=cloneOrder(t.mine);t.bowl=null;Game.state='HANDOVER';Game.render()})()" % eat)
        got = page.evaluate(src)
        check('端麵圖片 ' + eat + '：外帶是塑膠袋、內用是端碗', ('bowl_togo' in got) == (eat == 'togo') and 'bowl' in got, got)
        page.evaluate("Game.task.hoGot.scal=!Game.task.mine.scal;Game.render();Game.handleChoice(fixLine(Game.task,'ho'))")
        got = page.evaluate(src)
        check('端麵抓到的過場頁 ' + eat + ' 換尷尬臉', ('bowl_togo_sorry' if eat == 'togo' else 'bowl_sorry') in got, got)
        page.screenshot(path='/tmp/n_togo_sorry_%s.png' % eat, full_page=True)
        page.evaluate("(()=>{const t=Game.task;t.bill=500;t.change=300;t.changeWrong=false;t.given=300;Game.state='CHANGE';Game.render()})()")
        check('找錢頁不顯示價目表', page.evaluate("!document.querySelector('#game-window .menu')"))
        check('圖片和找錢頁測試沒有程式錯誤', not errs, errs[:2]); ctx.close()

    b.close()

print('\n失敗：', len(fails)); [print(' -', f) for f in fails]
sys.exit(1 if fails else 0)
