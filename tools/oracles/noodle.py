# 麵店 noodle：smoke.py 用的正解（照這個玩應該 100 分）
# 新流程：點完 Ami 的 → 自己的一碗 → 內用外帶 → 老闆複誦 →（外帶：餐具、辣椒油酸菜）→ 付錢 →（內用：找 Ami、餐具、擦、鋪衛生紙、調味）→ 端麵／遞麵 → 結局
# 點餐時不當場說對錯：照 Ami 的訂單點；老闆複誦／端麵只要跟 Ami 的訂單不一樣就更正
ORACLE = """() => {
  const t = Game.task, s = Game.state, T = t.truth;
  const sideOk = () => { const n = t.sides.find(x => !Game.tray.includes(x.id)); return n ? sidePick(n) : (t.sides.length ? '夾好了' : '滷味不用，謝謝。'); };
  const m = {
    START: '走進麵店', NOODLE: '我要' + SIZES[t.size].zh + '的' + t.noodle.zh + '。', SPICY: t.spicy.opt, SCAL: t.scal ? '要蔥。' : '不要蔥。',
    SIDE: sideOk, OWN: '我自己要大碗的牛肉麵。', OWN_SIDE: () => Game.tray2.length ? '夾好了' : '滷味不用，謝謝。', EAT: EATS[t.eat].zh + '。',
    TOGO_UT: t.needUt ? '要，謝謝。' : '不用，謝謝。', TOGO_SAUCE: t.needSauce ? '要，麻煩你。' : '不用，謝謝。',
    FIND: '走過去坐下。', UTENSIL: '去架子拿筷子、湯匙和衛生紙。', WIPE: '用衛生紙把筷子和湯匙擦一擦。', TABLE: '鋪一張衛生紙，把餐具放在衛生紙上。', SAUCE: () => t.cond.map(c => c.zh),
    ORDER_CHECK: () => { const d = diffOf(t.ocSaid, T); return d.length ? OC.fixMulti(d, T) : '對，沒錯。'; },
    HANDOVER: () => { const d = diffOf(t.hoGot, T); return d.length ? OC.fixMulti(d, T) : '好，謝謝。'; },
    PAY: () => t.payWrong ? '不好意思，好像算錯了，應該是' + zhNum(t.total) + '元吧？' : '給你' + zhNum(t.bill) + '元。',
    PAY_FIX: '給你' + zhNum(t.bill) + '元。',
    CHANGE: () => t.changeWrong ? '不好意思，好像找錯了，應該找' + zhNum(t.change) + '元吧？' : '好，謝謝。',
    END: '查看結果', RESULT: '查看排行榜'
  };
  const v = m[s]; return typeof v === 'function' ? v() : (v ?? null);
}"""
