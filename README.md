# 台灣生存日記 · Sobrevive en Taiwán（Survive in Taiwan）

> 2026-10-16 起的正式名稱（原「台灣生活地圖」）。飲料店、訂位、早餐店、診所、捷運、夜市、包裹、麵包店、街頭等情境對話遊戲

- **網址：** https://wangchiapin.github.io/taiwan-life/
- **Firebase 專案：** tiendadebebidas-d75ac
- **登入方式：** —（玩家輸入名字）
- **狀態：** 使用中
- **備註：** 排行榜集合為 `<場景>game_scores` 或 `<場景>_scores`，不要改名，否則舊排行榜會消失。

---

# 情境對話遊戲系列（Taiwan Week）

## 結構
```
index.html          首頁＝地圖（2026-10-16 起正式用地圖模式，原本的遊戲清單頁已刪除）：走到建築門口 → iframe 載入 games/<scene>/?embed=1 → 收 scene-complete
map/index.html      舊的地圖網址，自動轉到首頁
                    20×42 格（三條橫向馬路），畫面一次看幾列依螢幕高度自動算（手機約 30 列，電腦約 15 列），跟著玩家上下捲動；手機點地圖走路，沒有方向鍵。
                    星星：每個地點記最好的紀錄（最高分、最少錯誤分開記）；0 次錯誤 ★★★、1–5 次 ★★、6 次以上 ★。
                    上方進度條＝星星總數／（地點數×3）＋總分（每個地點最高分加總，負分算 0）。永久累積，不會每週重算。
                    還不能玩的地點放在 COMING（🚧 維修中／建造中），走到門口只顯示「還在準備中，敬請期待」；開放時搬到 SCENES，slot 不變
games/<scene>/      每個遊戲：index.html + images/（檔名小寫 .jpg）
shared/game.js, game.css  全部遊戲共用的程式與樣式（下面「共用程式」有說明）
docs/new-game-guide.md    做新遊戲的規則總檔（先看這份）；其他 docs/ 是範例、圖片提示詞、審查表
shared/firebase.js  Firebase 設定（只放這裡）＋ window._FB（排行榜、成績紀錄、地圖進度）
shared/player.js    玩家代碼（TWPlayer）＋每局成績上傳（TWResults）
admin/index.html    管理員成績頁（Google 登入，只有 a2224907@gmail.com 看得到；不放連結）
tools/tiendadebebidas-d75ac.rules.txt  Firestore 規則（改了要貼到 console 發布）
```

## 場景 ID（資料夾名 = scene = collection 前綴 = GA4 game 參數）
drinks · reserva · breakfast · nightmarket · parcel · bakery · clinic · mrt · street · school · ubike · bus · barber · cinema · parking · icecream · bookstore · market · elevator · noodle · conbini · yansuji · guandi · clothes
（共 24 個，與首頁 `SCENES` 一致。`airport` 還在 `COMING`（維修中），沒有資料夾。地圖還有 7 個空位。）

Firestore collection：`<scene>game_scores` 或 `<scene>_scores`（沿用各遊戲現有名稱，不要改，否則舊排行榜會消失）。
排行榜需要複合索引：score 降冪 + elapsed 升冪。
管理員頁「設定檢查」會檢查 24 個排行榜索引（school、ubike、bus、barber、cinema、parking、icecream、bookstore、market、elevator、noodle、conbini、yansuji、guandi、clothes 新增的要自己建），缺的會給「建立索引」連結。

## 成績紀錄與玩家代碼
- 每局結果頁出現時上傳一筆到 `results`（遊戲裡呼叫 `uploadResult()`）：playerId（玩家代碼）、name、scene、score、mistakes、errors（每個扣分原因 zh/es/en＋關卡 stage/stageEs/stageEn）、elapsed、hintViews、script、lang、embed、difficulty（先固定 'normal'）、createdAt。
- 玩家代碼：例如 `MAR-4821`（名字前三個英文字母＋4 位數；沒有英文字母就隨機）。第一次用某個名字時產生，存在 localStorage `taiwan_player.code` 和 `taiwan_codes`（名字→代碼），並登記到 `progress/<代碼>`。
- 地圖進度存在 `progress/<代碼>` = { code, name, done }；換裝置在地圖的名字畫面輸入代碼就接回來（同一個地方取比較高的分數）。
- 規則：排行榜任何人可看、可新增，不能改；results 任何人可新增，只有管理員能讀、能刪；progress 知道代碼就能讀寫，只有管理員能列出全部、能刪。

## 嵌入模式（給地圖用）
iframe 載入：
```
games/<scene>/index.html?embed=1&name=玩家名&s=simp&l=en
```
- `name`：玩家名字（必填，會跳過登入頁）
- `s`：`simp` 簡體，預設繁體
- `l`：`en` 英文，預設西文
- `code`：玩家代碼（地圖會帶，成績紀錄用）
- 嵌入時不顯示登入頁，直接開始。
- 玩完和單機版一樣：結果頁 →「查看排行榜」（成績寫進那個遊戲的排行榜）→ 排行榜的按鈕變成「回到地圖」。

排行榜出現時先送 `{ type: 'scene-result', scene, score, mistakes }`（地圖先記著；這時按地圖的「✕ Salir」也算完成）。

按「回到地圖」時送出：
```js
parent.postMessage({ type: 'scene-complete', scene: '<scene>', score, mistakes }, '*');
```
地圖收到後關掉 iframe 並記錄成績。

## 單一遊戲的網址（不帶 embed=1）
就是單機版：有登入頁、排行榜。畫面上已經沒有連結，但網址留著（Ben 決定）：上課想直接丟一個遊戲給學生時用，以前發出去的連結也不會壞。
`?again=名字&s=…&l=…` 會跳過名字頁直接開始（「重新開始」用），網址參數會自動清掉。

## 共用程式（shared/game.js、shared/game.css）
全部遊戲共用：設定（繁簡、西英）、翻譯小視窗、背景音樂、朗讀、拼音、單字抽屜、錯誤紀錄、開始畫面、重新開始、地圖嵌入、成績上傳、排行榜，
以及遊戲物件的共用功能（計時、扣分、回饋卡、拼音、圖片、過場）。改這兩個檔案會影響全部遊戲。

每個遊戲的 index.html 裡留下的：
1. 載入順序：`shared/player.js` → Firebase（`initFB`）→ `<link shared/game.css>` → 自己的 `<style>`（顏色變數和自己的樣式）→ 畫面 HTML → `const GAME = {…}` → `shared/game.js` → 自己的程式。
2. `GAME = { scene, track, settingsKey, timerPrefix?, roles }`：場景 ID、GA4 的 game 名稱（沿用舊名）、存設定的 localStorage 名稱、計時器前面的字（預設 ⏱）、朗讀角色的音高。可選 `restartParams(p)`。
3. 自己的程式：`pinyinPro.customPinyin`、資料、`WHO`／`SPEAKER_RE`、`VOCAB`／`VOCAB_OF`、`Hints`、`STAGE`、`NEXT_LABEL`、`const Game = defineGame({ … })`（`setup`、`getConfig`、`render`、`handleChoice`、`setPlace`…；`setImage` 和多數遊戲的 `formatText` 已改用共用版，只有少數遊戲（如 reserva）還有自己的；同名功能會蓋過共用版；開始時要多做的事寫在 `onStart()`）、最後 `GameBoot();` 和 `Music.init({…})`。

## 新增遊戲、關卡設計原則
做新遊戲要照什麼規則（共用檔有什麼、自己要寫什麼、關卡設計原則、畫面、圖片、測試、登記、推之前），
全部整理在 **`docs/new-game-guide.md`**，以那份為準；這裡不再重複寫，避免兩邊改了不一樣。
改共用檔時，可以用 `tools/compare_shots.py <遊戲> <舊檔>` 逐畫面比對改之前／改之後（用法和限制寫在檔案最上面）。

## 新遊戲：麵店 noodle、超商購物 conbini、鹽酥雞 yansuji（2026-10-27）
地圖 slot 20、21、22（原本的工地 site1～3），`gated: true`＝預設維修中，管理員頁「地圖開關」打開才能玩。排行榜 `noodlegame_scores`、`conbinigame_scores`、`yansujigame_scores`。
三個都照 `docs/new-game-guide.md` 的「關卡設計原則」做：對方（老闆／店員）會出錯，錯誤是隨機的，玩家要自己核對。

- **麵店**：幫 Ami 買麵（點照片上的小碗／大碗）→ 辣不辣、蔥 → 點自己的一碗（不核對，價錢算進總價）→ 還有嗎 → 滷味（夾進一個盤子）→ 內用或外帶 → **老闆複誦（可能說錯，抓得到就能更正）**。外帶：問餐具、辣椒油和酸菜 → 付錢、找錢 → 遞麵。內用：付錢、找錢 → 找 Ami → 拿餐具、擦、鋪衛生紙、拿調味料 → 端麵。**麵可能有一項不對、報價和找錢可能算錯**；結尾才和 Ami 的要求對照。
- **超商購物**：兩種泡麵各有優惠（第二件6折、半價、兩件85折、兩件特價……），要算哪個兩份比較便宜 → 便當加熱 → 買酒要滿十八歲、出示證件（沒買啤酒時沒有這關）→ 手機載具條碼 → **店員複誦條碼（可能唸錯一個字）** → 按按鈕抽折扣 → 報價（可能多掃一次，或抽中折扣卻沒打折）→ 付錢 → 找錢。
- **鹽酥雞**：一樣一樣點（雞排一定有，其他的數量可能是兩份）→ 雞排切不切 → 辣不辣 → 蔥、蒜、洋蔥各要不要（三選一組合）→ **老闆複誦（數量、切不切、辣度、蔥蒜洋蔥其中一項可能說錯）** → **打開袋子核對（同樣可能有一項不對）** → 報價（可能多算沒點的東西）→ 付錢 → 找錢。

共用寫法（每個遊戲的 index.html 裡各有一份，改的時候三個要一起看）：
- `catchState()`：一關「①沒錯／謝謝 ②有禮貌指出問題 ③沒禮貌」，由 `wrong()` 決定對方這次有沒有出錯；抓到錯誤之後有道歉／重做的後續。
- `payStates()`：報價（PAY）、重算後真的付錢（PAY_FIX）、找錢（CHANGE）三關。付的鈔票由 `billFor()` 決定（一百、兩百、五百）。
- 正解在 `tools/oracles/noodle.py`、`conbini.py`、`yansuji.py`；`tools/smoke.py` 已加入名單。
- 圖片已放在 `games/<遊戲>/images/`（缺圖時自動顯示 emoji）。
- 台詞和拼音是第一版草稿，需要 Ben 審。

## 新遊戲：關帝廟 guandi（2026-10-29）
地圖 slot 23（原本的工地 site4，已拿掉），`gated: true`＝預設維修中，管理員頁「地圖開關」打開才能玩。排行榜 `guandigame_scores`。
劇情：主角最近不太順利，Ami 帶他去關帝廟求關公保佑。Ami 全程陪伴但不幫忙；因為她就在旁邊，任務提示不列她的話。登記光明燈用玩家輸入的暱稱。

流程：告示牌過場（龍進虎出）→ 龍進虎出（面對廟，右邊龍邊進）→ 點香、熄香（輕輕晃動或手搧，不能用嘴吹；兩種正解每局隨機出一種）→ 先拜天公 → 拜關公（先說姓名住址再說心願）→ 側殿拜其他神明 → 擲筊（結果先排好，全程丟 4～7 次，機率見 `setup()` 註解；一個聖筊才能求籤）→ 抽籤（20 支；只有「輕搖籤筒」一個動作，不扣分，播搖籤聲和晃動動畫，靜音照樣晃）→ 擲筊確認（連續三個聖筊才是那支籤）→ **籤櫃：廟公可能拿錯籤號** → 看籤詩（Ami 說是什麼籤、加一句感想）→ 請廟公解籤 → 聽懂題 → 填登記單 → **登記光明燈：廟公複誦登記單，可能說錯名字或期限** → 報價 500 元（**可能多算**）→ 用一千元付、找 500（**可能找錯**）→ 平安符（放旁邊自己拿，和光明燈分開）→ Ami 問拿到平安符後要做什麼（掛樹上／燒掉／過香爐）→ 過爐（順時針三圈）→ 虎邊出去。

- **籤詩**：從「關聖帝君一百籤」上上、上吉、中吉、中平、下下五種等級各取 4 支，共 20 支（第 1、2、3、5、7、10、14、15、23、28、31、35、40、55、60、65、70、75、85、100 籤），原文在 `index.html` 的 `SLIPS`，白話一句是自己寫的。等級標示依「流年知否」網站；**各廟、各網站的等級標示不一定一樣**。
- **擲筊規則**：一平一圓＝聖筊（同意）；兩個平面＝笑筊（還沒決定／問題不清楚）；兩個圓面＝陰筊（不同意）。連續三個聖筊才求籤。
- 付錢不用 `billFor`：光明燈固定 500 元、身上只有一張一千元，所以 `PAY`／`PAY_FIX`／`CHANGE` 寫在這個遊戲自己的 `getConfig()` 裡（用 `catchState`），找完錢接到平安符。
- 單字：每一關在 `VOCAB`，過場頁另外列在 `TRANS_VOCAB`（key＝上一關>下一關），只列畫面上看得到的詞；加台詞或過場時一起改，`tools/guandi_test.py` 會檢查。過場的詞不會進單字小考。
- 正解在 `tools/oracles/guandi.py`；`tools/smoke.py` 已加入名單。
- 圖片提示詞在 `docs/image-prompts-guandi.md`，缺圖時自動顯示 emoji。
- 告示牌過場有兩關：`SIGN_GATE`（開場後）、`SIGN_THROW`（擲筊前）。`images/sign.png` 是程式畫的空白告示牌（720×960 透明底），字寫在 `SIGN_CARDS`，疊在白紙上、自動縮到放得下。
- 抽籤圖有四個檔：`draw.jpg`（停住）、`draw_bg.jpg`（背景）、`draw_hands.png`（手和籤筒，720×780 透明底）、`draw_done.jpg`（籤掉在地上）。換 `draw_bg.jpg` 或手的圖時，另外三個要一起重做。
- **地圖已往下加一條馬路（2026-10-29）**：`ROWS` 42→56，第四條橫向馬路在第 47、48 列，新增 `BUILD_SLOTS` 24–31（當時是 8 個空位；slot 24 之後已給服飾店，現在剩 slot 25–31 共 7 個空位，新遊戲從 slot 25 開始）。人行道、樹、行人、貓、車、路口、阿嬤斑馬線事件都跟著加了。
- 台詞和拼音是第一版草稿，需要 Ben 審。籤詩的多音字（例如「長」「行」）拼音沒有逐一核對。

## 冰淇淋店 icecream（2026-10-28 更新）
流程（程式裡的 `ORDER`）：START → SCOOPS（幾球）→ CONTAINER（杯子或甜筒）→ FLAVOR（每球口味）→ SCOOP_CHECK（店員做好，核對口味）→ TOPPING（配料）→ EAT（內用外帶）→ ORDER_CHECK（店員複誦，一次只會說錯一項）→ PICKUP → HANDOVER → PAY（報價）→ PAY_FIX（算錯時重算）→ END → RESULT。
價目：一球 60、兩球 110、三球 150 元；配料每種 10 元。

照 `docs/new-game-guide.md` 的「關卡設計原則」，店員會隨機出錯，玩家要自己核對：
- **口味放錯**：店員做好的冰淇淋有約 45% 機率某一球口味放錯，放錯的口味不會和玩家點的一樣；是否算錯，以玩家**實際點的口味**為準。玩家可以指出「第 N 球我要的是…」，也可以收下（Ami 的台詞會加上「我要的是…」）。
- **價錢**：以實際做出來的配料計算（含玩家真的點的配料），不是以任務原本寫的配料。店員報價可能多算一份配料，玩家要算對再重付。
- **結局好壞**：看最後拿到的口味與配料，是不是真的符合 Ami 的訂單，不是看過程中選了什麼。
- 杯裝的冰淇淋球會沉進杯子裡（杯口畫在球的前面）。

## 圖片規格
情境圖：正方形 .jpg，**720×720**、品質約 84（每張約 100–150 KB）。遊戲最大只顯示 360px 寬，720 已足夠高解析螢幕。
Gemini 畫出來的 2048×2048 原圖請先縮小再上傳（原圖保留在自己電腦）。

## 過場（換關卡時）
選完一關後，如果有結果要顯示（對方的回答、綠卡／紅卡），會先出現一頁「過場」，按下面的情境句才進下一關。
情境句寫在每個遊戲的 `NEXT_LABEL`（key 是下一關的名字；沒寫的顯示 `_default` 或「繼續」）。
換關卡時會自動收起清單和右側分頁。

## 背景音樂
程式即時合成（Web Audio），沒有音檔。每個遊戲最後一行 `Music.init({...})` 就是那首曲子：
每個字是一個八分音符，`C5`＝音、`-`＝延長、`.`＝休止、`k s h`＝大鼓、小鼓、鈸。
🎵 按鈕開關，設定存在 localStorage `taiwan_music`（所有遊戲和地圖共用）；朗讀中文時音樂會自動變小聲。
試聽全部：`music.html`。

## 地圖開關
新遊戲在 SCENES 加 `gated: true` ＝ 預設維修中；管理員頁「地圖開關・連結」可改成開啟（存 Firestore `settings/map`），也有每個遊戲的試玩連結。
同一頁的「地圖效果」可設定日夜（跟手機時間／一直夜晚／一直白天）和節慶（跟日期／關閉／直接開啟某個節日），存在同一份 `settings/map`（`night`、`fest`）；網址的 `?night=`、`?fest=` 優先。

## 手機瀏覽器備註：捲動後回不到頂端（2026-10-24）
iPhone 版 Chrome 上，頁面可以捲動時，往下捲之後有時回不到最上面（Safari 正常）。
處理方式（已套用在本遊戲）：
- `<meta name="viewport">` 設 `maximum-scale=1`，不使用 `viewport-fit=cover`。
- `<html>` 加 `html{color-scheme:light}`。

兩項一起改後，手機 Chrome 測試恢復正常；尚未分開測是哪一項有效。新增頁面請照這個寫。

（範圍：首頁、music.html，以及 games/ 底下全部小遊戲；admin、map、tools 沒動。）

## 新遊戲：服飾店 clothes（2026-10-29）
排行榜 `clothesgame_scores`。地圖位置：slot 24（第四條馬路上的第一格），已登記在 `index.html` 的 `SCENES`、`ZHS`、`SUGGEST`，`gated: true`＝預設維修中，管理員頁「地圖開關」打開才能玩。Firestore 規則已更新為 24 個排行榜（含 `clothesgame_scores`）。
劇情（Ben 決定）：玩家自己想買新衣服，**不出現 Ami、沒有 LINE**；一件襯衫＋一條長褲，顏色隨機，優惠隨機（兩件85折／第二件5折，折在比較便宜的襯衫）。我的狀況：平常穿上衣 M 號、褲子三十腰、褲長蓋到鞋面、身上有一千元和兩千元。

流程（程式裡的 `ORDER`）：START → SIZE（挑 M／L 號和三十／三十二腰，先記下來不判對錯）→ **ROOM_TAG（店員數件數，可能數錯）** → **FIT_SHIRT（試穿，這個牌子偏小／剛好／偏大，隨機）** → **SHIRT_SWAP（換尺寸，吊牌可能不對；只有不合身才出現）** → FIT_WAIST（選三十二腰才出現，腰太鬆，換三十腰）→ **FIT_LENGTH（褲腳約六成機率太長）** → **HEM（改褲管，別針可能折太短；一百元、三十分鐘）** → **PAY／PAY_FIX／CHANGE（報價可能沒打折或多收改褲管費，找錢可能不對）** → **PICKUP（拿改好的褲子，可能拿到沒改過的；只有改過褲管才出現）** → END（店員提醒七天內帶發票可換貨、改過褲管的不能換）。
- 真正合身的上衣尺寸 `t.tgt` = M − 偏差（偏小要 L、剛好是 M、偏大要 S），所以 Ami 式的「照說的選」不一定對，要看試穿結果。
- 付錢：總價都超過一千元，所以 `billFor` 在這個遊戲改成固定付兩千元、`shortBill` 一定不夠的是一千元（和超商不同，改的時候兩邊要分開看）。`payStates` 的 `finish` 有改褲管時先到 PICKUP 再結束。
- 正解在 `tools/oracles/clothes.py`；`tools/smoke.py` 已加入名單。
- 12 張圖已放在 `games/clothes/images/`（缺圖時自動顯示 emoji）；圖的提示詞在 `docs/image-prompts-clothes.md`，進度清單在 `docs/image-todo.md`。
- 台詞和拼音是第一版草稿，需要 Ben 審。真實資料：UNIQLO 台灣官網說明改褲長只能改長度、改完不能再放長、改過的商品除瑕疵外不能退換；其他（試衣間號碼牌、七天內換貨、改褲管一百元）是常見做法，Ben 要再確認。

## 草稿遊戲（尚未放進地圖）
每個遊戲一行：編號、名稱、scene、說明文件、狀態。這些遊戲沒有登記到首頁、後台、Firebase 規則，排行榜暫時寫不進去。
- P-004 飯店 `hotel`：[docs/draft-games/hotel.md](docs/draft-games/hotel.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-005 台鐵 `train`：[docs/draft-games/train.md](docs/draft-games/train.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-006 高鐵 `hsr`：[docs/draft-games/hsr.md](docs/draft-games/hsr.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-007 計程車 `taxi`：[docs/draft-games/taxi.md](docs/draft-games/taxi.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-008 藥局 `pharmacy`：[docs/draft-games/pharmacy.md](docs/draft-games/pharmacy.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-009 銀行 `bank`：[docs/draft-games/bank.md](docs/draft-games/bank.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-010 電信行 `telecom`：[docs/draft-games/telecom.md](docs/draft-games/telecom.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-011 自助洗衣店 `laundry`：[docs/draft-games/laundry.md](docs/draft-games/laundry.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-012 租屋看房 `rental`：[docs/draft-games/rental.md](docs/draft-games/rental.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-013 加油站 `gasstation`：[docs/draft-games/gasstation.md](docs/draft-games/gasstation.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-014 租機車 `scooterrent`：[docs/draft-games/scooterrent.md](docs/draft-games/scooterrent.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-015 垃圾車倒垃圾 `trash`：[docs/draft-games/trash.md](docs/draft-games/trash.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）
- P-018 熱炒店 `rechao`：[docs/draft-games/rechao.md](docs/draft-games/rechao.md)，尚未修改（第一版草稿：台詞、拼音、流程待 Ben 審；測試等修改完再寫；讀音沒有對照 game-kit）

## 新關卡提示與後台統計
- 進地圖時，如果有剛開放、這台裝置還沒提示過的地點，會跳「新關卡開放了」視窗，可按「帶我去」。之後開放新遊戲，把 id 加進首頁的 `NEWS`。第一次玩的人不跳。
- 管理員成績頁有場景排行圖（可選期間），「我的裝置」可讓統計不計入自己。
