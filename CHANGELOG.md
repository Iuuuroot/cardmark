# Changelog

## [3.10.704] - 2027-01-02

- plain words / 白話：選單開著時提示看得到、關掉後焦點回到更多；網站下載改指這一版。
- v3.10.704 — Toasts stay visible above sheets, focus returns after close, cache and version bumped (plain words): with a sheet open, error and update toasts were hidden under the sheet, and closing More left keyboard focus on the page instead of the More button. Toasts now sit above every sheet, focus returns only after the page behind is visible again, the offline cache name moves to this version, and the website download links point at v3.10.704. The sheet still covers the page underneath. Gemini-only photo cards, four modes, scrolling, drag and back unchanged. 提示浮在選單上、關閉後焦點回來、快取與版號更新（白話）：選單開著時，錯誤和更新提示被選單蓋住；關掉更多後，鍵盤焦點沒回到更多按鈕。現在提示顯示在每個選單上面，背景重新出現後焦點才回去，離線快取名稱改成這一版，網站下載連結改指 v3.10.704。選單仍蓋住底下的頁面。Gemini 做卡、四模式、滑動、拖曳、返回不變。 Local headless checks only; real-device unverified。

## [3.10.703] - 2027-01-02

- plain words / 白話：更多頁打開後，狀態列和選單之間不再露出底層按鈕。
- Sheet covers the status-bar gap (plain words): opening More on a phone still left a strip under the Android status bar where the black one-tap start button and the red Delete card row showed through, sliced in half. Every sheet now covers the whole screen, the page behind stays hidden while a sheet is open, and the top strip is sealed on every bottom sheet. Gemini-only photo cards, four modes, scrolling, drag and back unchanged. 更多頁蓋住狀態列空隙（白話）：手機打開更多後，Android 狀態列和選單之間還會露出黑色一鍵開始和紅色刪除卡，而且被切成一半。現在每個選單都蓋住整個畫面，選單開著時後面的頁面藏起來，上方那條縫每個底部選單都封住。Gemini 做卡、四模式、滑動、拖曳、返回不變。 Local headless checks only; real-device unverified。
- plain words / 白話：主題頁上方破圖根治，選單蓋過頁首；網站下載同步上一版。
- v3.10.703 — Theme sheet top broken strip fixed (plain words): the page header was still painting above every sheet, slicing a broken strip across the theme page top. Sheets now sit above the header, the header hides while a sheet is open, and the card top hairline is gone; website downloads point at v702. Gemini-only photo cards, four modes, scrolling, drag and back unchanged. 主題頁上方破圖根治（白話）：頁首一直畫在所有選單上面，在主題頁最上方切出一條破圖。現在選單蓋過頁首、開選單時頁首藏起來、卡片上緣線拿掉；網站下載同步 v702。Gemini 做卡、四模式、滑動、拖曳、返回不變。 Local headless checks only; real-device unverified。

## [3.10.702] - 2027-01-02

- plain words / 白話：更多頁上方徹底不透底、不再破圖；網站下載同步上一版。
- v3.10.702 — Sheet top fully opaque, no more broken strip (plain words): the More sheet top still showed the black one-tap start button sliced across it, because only the title bar was solid while the strip above the card and the rounded corners still let the page show through. Every sheet now sits on a solid background with an opaque top mask, so nothing underneath shows through at the top; website downloads point at v701. Gemini-only photo cards, four modes, scrolling, drag and back unchanged. 更多頁上方徹底不透底、不再破圖（白話）：更多頁最上方還是看得到底層黑色一鍵開始按鈕被切成一條，因為之前只有標題列不透明，卡片上方那條和圓角缺口還是透的。現在每個選單背後都是實色、加上方不透明遮罩，上方完全看不到底層；網站下載同步 v701。Gemini 做卡、四模式、滑動、拖曳、返回不變。 Local headless checks only; real-device unverified。

## [3.10.701] - 2027-01-02

- plain words / 白話：本機做卡刪掉只留 Gemini，更多頁標題不透底；網站下載同步上一版。
- v3.10.701 — On-device card-making removed, Gemini only; More title no longer see-through, menu icons follow the theme in low saturation, Apple type (plain words): the Make on this device button, its preview and fallback sheets, the bundled offline reading engine and the desktop on-device flow are gone, so photo auto-cards are Gemini only (key tutorial kept, failures say the plain reason and keep the photo); website downloads point at v700. The More sheet title bar is now always solid, so the one-tap start button underneath no longer shows through; menu icon chips are one muted theme family instead of rainbow colours, and type is the Apple system stack (SF Pro / PingFang TC). Four modes, scrolling and back unchanged. 本機做卡刪掉、只留 Gemini；更多頁標題不透底、選單圖示跟主題低飽和、蘋果字體（白話）：「本機做卡」按鈕、預覽與失敗頁、內建離線讀字引擎、桌面本機流程全部移除，拍照自動做卡只剩 Gemini（Key 教學保留，失敗白話講原因、照片還在）；網站下載同步 v700。更多頁標題列改成永遠不透明，底層的一鍵開始不再透出來；選單圖示改成跟主題走的低飽和同一色系，不再彩虹色，字體用蘋果系統字（SF Pro／PingFang TC）。四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.700] - 2027-01-02

- plain words / 白話：本機做卡第七瓶頸，亮度直接比大小；網站下載同步上一版。
- v3.10.700 — Local card-making seventh bottleneck (plain words): reading a big table now compares each pixel's brightness sum directly instead of dividing it down first, so the phone does less heavy lifting while it reads and the black-or-white result is exactly the same; website downloads point at v699. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第七瓶頸（白話）：讀大表格時每個像素的亮度直接比大小，不再先除小一次，讀的時候手機少做重工，黑白結果完全一樣。網站下載同步 v699。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.699] - 2027-01-02

- plain words / 白話：本機做卡第六瓶頸，每列選一次方向；網站下載同步上一版。
- v3.10.699 — Local card-making sixth bottleneck (plain words): reading a big table now picks the reading direction once per row instead of asking for every single pixel, so the phone does less heavy lifting while it reads; website downloads point at v698. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第六瓶頸（白話）：讀大表格時每一列只選一次讀取方向，不再每個像素都問一次，讀的時候手機少做重工。網站下載同步 v698。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.698] - 2027-01-02

- plain words / 白話：本機做卡第五瓶頸，行數夠才重查；網站下載同步上一版。
- v3.10.698 — Local card-making fifth bottleneck (plain words): reading a big table no longer re-checks every word read so far after each slice until enough lines could fill 20 cards, so the phone does less heavy lifting while it reads; website downloads point at v697. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第五瓶頸（白話）：讀大表格時不再每一片都把已讀到的字全部重查一次，等行數夠做滿 20 張才查，讀的時候手機少做重工。網站下載同步 v697。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.697] - 2027-01-02

- plain words / 白話：本機做卡第四瓶頸，模式只判斷一次；網站下載同步上一版。
- v3.10.697 — Local card-making fourth bottleneck (plain words): reading a big table no longer checks the reading mode for every single pixel, so the phone does less heavy lifting while it reads; website downloads point at v696. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第四瓶頸（白話）：讀大表格時不再每個像素都檢查一次讀取模式，讀的時候手機少做重工。網站下載同步 v696。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.696] - 2027-01-02

- plain words / 白話：本機做卡第三瓶頸，共用畫布不重建；網站下載同步上一版。
- v3.10.696 — Local card-making third bottleneck (plain words): reading a big table now reuses the same drawing surface for every slice instead of rebuilding it each time, so the phone does less heavy lifting while it reads; website downloads point at v695. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第三瓶頸（白話）：讀大表格時每一片共用同一塊畫布，不再一片重建一次，讀的時候手機少做重工。網站下載同步 v695。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.695] - 2027-01-02

- plain words / 白話：本機做卡第二瓶頸，整數運算＋進度去重；網站下載同步上一版。
- v3.10.695 — Local card-making second bottleneck (plain words): reading a big table now uses fast whole-number maths for every pixel and the progress label only redraws when the percent actually changes, so the phone stays responsive while it reads; website downloads point at v694. Gemini API card-making, four modes, scrolling and back unchanged. 本機做卡第二瓶頸（白話）：讀大表格時每個像素改用快速整數運算，進度百分比真的變了才重畫，讀的時候手機更跟手。網站下載同步 v694。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.694] - 2027-01-02

- plain words / 白話：大表格照片本機做卡不再卡住；網站下載同步上一版。
- v3.10.694 — Big table photos no longer freeze local card-making (plain words): a tall dense table screenshot is now read in small overlapping slices instead of one giant image, progress moves across slices, tapping again cancels, a stuck slice stops cleanly and keeps what was already read, and reading stops once 20 cards are ready; website downloads point at v693. Gemini API card-making, four modes, scrolling and back unchanged. 大表格照片本機做卡不再卡住（白話）：又高又密的大表格截圖改成一小片一小片重疊讀，不再整張巨圖一次讀；進度會動、再點一次可取消、某一片卡住會乾淨停下並保留已讀到的、讀滿 20 張就停。網站下載同步 v693。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.693] - 2027-01-02

- plain words / 白話：分隔選項自己更新；網站下載同步上一版。
- v3.10.693 — Separator chips update on their own (plain words): each separator chip now updates by itself, so tapping one no longer makes the phone redo the row around it; website downloads point at v692. Gemini API card-making, four modes, scrolling and back unchanged. 分隔選項自己更新（白話）：每一個分隔選項自己更新，點一個時手機不用重算周圍那一列，更輕。網站下載同步 v692。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.692] - 2027-01-02

- plain words / 白話：打字答案標籤自己更新；網站下載同步上一版。
- v3.10.692 — Typed-answer label updates on its own (plain words): the typed-answer label now updates by itself, so changing it no longer makes the phone redo the area around it; website downloads point at v691. Gemini API card-making, four modes, scrolling and back unchanged. 打字答案標籤自己更新（白話）：打字答案標籤自己更新，變動時手機不用重算周圍的區域，更輕。網站下載同步 v691。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.691] - 2027-01-02

- plain words / 白話：小按鈕自己更新；網站下載同步上一版。
- v3.10.691 — Pill buttons update on their own (plain words): each pill button now updates by itself, so tapping one no longer makes the phone redo the row around it; website downloads point at v690. Gemini API card-making, four modes, scrolling and back unchanged. 小按鈕自己更新（白話）：每一個小按鈕自己更新，點一個時手機不用重算周圍那一列，更輕。網站下載同步 v690。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.690] - 2027-01-02

- plain words / 白話：學習標籤自己更新；網站下載同步上一版。
- v3.10.690 — Learn label updates on its own (plain words): the learn label now updates by itself, so changing it no longer makes the phone redo the area around it; website downloads point at v689. Gemini API card-making, four modes, scrolling and back unchanged. 學習標籤自己更新（白話）：學習標籤自己更新，變動時手機不用重算周圍的區域，更輕。網站下載同步 v689。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.689] - 2027-01-02

- plain words / 白話：牌組資訊小段自己更新；網站下載同步上一版。
- v3.10.689 — Deck info bits update on their own (plain words): each small deck info bit now updates by itself, so changing one no longer makes the phone redo the info line around it; website downloads point at v688. Gemini API card-making, four modes, scrolling and back unchanged. 牌組資訊小段自己更新（白話）：每一個牌組資訊小段自己更新，變動一個時手機不用重算周圍的資訊列，更輕。網站下載同步 v688。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.688] - 2027-01-02

- plain words / 白話：學習進度點自己更新；網站下載同步上一版。
- v3.10.688 — Learn progress dots update on their own (plain words): each learn progress dot now updates by itself, so lighting one no longer makes the phone redo the dot row around it; website downloads point at v687. Gemini API card-making, four modes, scrolling and back unchanged. 學習進度點自己更新（白話）：每一個學習進度點自己更新，亮起一個時手機不用重算周圍的進度點列，更輕。網站下載同步 v687。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.687] - 2027-01-02

- plain words / 白話：每週統計欄自己更新；網站下載同步上一版。
- v3.10.687 — Week columns update on their own (plain words): each stats week column now updates by itself, so recolouring one day no longer makes the phone redo the week chart around it; website downloads point at v686. Gemini API card-making, four modes, scrolling and back unchanged. 每週統計欄自己更新（白話）：每一個統計週欄自己更新，某一天變色時手機不用重算周圍的週圖表，更輕。網站下載同步 v686。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.686] - 2027-01-02

- plain words / 白話：考試選項標籤自己更新；網站下載同步上一版。
- v3.10.686 — Exam option chips update on their own (plain words): each exam option chip now updates by itself, so tapping one no longer makes the phone redo the chip row around it; website downloads point at v685. Gemini API card-making, four modes, scrolling and back unchanged. 考試選項標籤自己更新（白話）：每一個考試選項標籤自己更新，點一個時手機不用重算周圍的標籤列，更輕。網站下載同步 v685。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.685] - 2027-01-02

- plain words / 白話：分頁標籤自己更新；網站下載同步上一版。
- v3.10.685 — Tabs update on their own (plain words): each library/exam tab now updates by itself, so tapping one no longer makes the phone redo the tab row around it; website downloads point at v684. Gemini API card-making, four modes, scrolling and back unchanged. 分頁標籤自己更新（白話）：每一個圖書室／考試分頁標籤自己更新，點一個時手機不用重算周圍的分頁列，更輕。網站下載同步 v684。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.684] - 2027-01-02

- plain words / 白話：畫筆顏色點自己更新；網站下載同步上一版。
- v3.10.684 — Drawing colour dots update on their own (plain words): each drawing colour dot now updates by itself, so tapping one no longer makes the phone redo the colour row around it; website downloads point at v683. Gemini API card-making, four modes, scrolling and back unchanged. 畫筆顏色點自己更新（白話）：每一個畫筆顏色點自己更新，點一個時手機不用重算周圍的顏色列，更輕。網站下載同步 v683。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.683] - 2027-01-02

- plain words / 白話：封面色票自己更新；網站下載同步上一版。
- v3.10.683 — Cover swatches update on their own (plain words): each deck-cover colour swatch now updates by itself, so tapping one no longer makes the phone redo the cover grid around it; website downloads point at v682. Gemini API card-making, four modes, scrolling and back unchanged. 封面色票自己更新（白話）：每一塊牌組封面色票自己更新，點一塊時手機不用重算周圍的封面格，更輕。網站下載同步 v682。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.682] - 2027-01-02

- plain words / 白話：熱力圖格自己更新；網站下載同步上一版。
- v3.10.682 — Heatmap cells update on their own (plain words): each study heatmap cell now updates by itself, so colouring one day no longer makes the phone redo the heatmap around it; website downloads point at v681. Gemini API card-making, four modes, scrolling and back unchanged. 熱力圖格自己更新（白話）：每一格學習熱力圖自己更新，某一天變色時手機不用重算周圍的熱力圖，更輕。網站下載同步 v681。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.681] - 2027-01-02

- plain words / 白話：徽章格自己更新；網站下載同步上一版。
- v3.10.681 — Badge cells update on their own (plain words): each achievement badge cell now updates by itself, so unlocking or recolouring one no longer makes the phone redo the badge grid around it; website downloads point at v680. Gemini API card-making, four modes, scrolling and back unchanged. 徽章格自己更新（白話）：每一格成就徽章自己更新，解鎖或變色時手機不用重算周圍的徽章格，更輕。網站下載同步 v680。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.680] - 2027-01-02

- plain words / 白話：統計磚自己更新、測試守門修好；網站下載同步上一版。
- v3.10.680 — Stats tiles update on their own, test guard fixed (plain words): each stats number tile now updates by itself; also fixed the v674 test tail index that bulk version bumps kept shifting (that broke the Windows build in v676) and added a guard so it cannot recur; website downloads point at v679. Gemini API card-making, four modes, scrolling and back unchanged. 統計磚自己更新、測試守門修好（白話）：統計頁每一塊數字磚自己更新；同時修好 v674 測試索引被版號批次取代誤改的問題（v676 Windows 建置就是卡這個），並加守門防再發。網站下載同步 v679。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.679] - 2027-01-02

- plain words / 白話：選擇題選項自己更新；網站下載同步上一版。
- v3.10.679 — Choice options update on their own (plain words): each multiple-choice option now updates by itself, so tapping one no longer makes the phone redo the options around it; website downloads point at v678. Gemini API card-making, four modes, scrolling and back unchanged. 選擇題選項自己更新（白話）：每一個選擇題選項自己更新，點一個時手機不用重算周圍的選項，更輕。網站下載同步 v678。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.678] - 2027-01-02

- plain words / 白話：主題色票自己更新；網站下載同步上一版。
- v3.10.678 — Theme swatches update on their own (plain words): each of the 24 theme swatches now updates by itself, so tapping a theme no longer makes the phone redo the whole theme grid; website downloads point at v677. Gemini API card-making, four modes, scrolling and back unchanged. 主題色票自己更新（白話）：24 個主題色票每一塊自己更新，點主題時手機不用重算整個主題格，更輕。網站下載同步 v677。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.677] - 2027-01-02

- plain words / 白話：配對和模式磚自己更新；網站下載同步上一版。
- v3.10.677 — Match and mode tiles update on their own (plain words): each match tile and mode tile now updates by itself, so tapping one no longer makes the phone redo the tiles around it; website downloads point at v676. Gemini API card-making, four modes, scrolling and back unchanged. 配對和模式磚自己更新（白話）：每一塊配對磚和模式磚自己更新，點一塊時手機不用重算周圍的磚，更輕。網站下載同步 v676。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.676] - 2027-01-02

- plain words / 白話：主卡片自己更新；網站下載同步上一版。
- v3.10.676 — The study card updates on its own (plain words): the main card now updates by itself, so flipping or swiping it no longer makes the phone redo the page around it; website downloads point at v675. Gemini API card-making, four modes, scrolling and back unchanged. 主卡片自己更新（白話）：主卡片自己更新，翻面或滑動時手機不用重算周圍頁面，更輕。網站下載同步 v675。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.675] - 2027-01-02

- plain words / 白話：列表每列自己更新；網站下載同步上一版。
- v3.10.675 — List rows update on their own (plain words): each list row now updates by itself, so one row changing no longer makes the phone redo the whole list; website downloads point at v674. Gemini API card-making, four modes, scrolling and back unchanged. 列表每列自己更新（白話）：每一列自己更新，一列變動時手機不用重算整個列表，滑動更輕。網站下載同步 v674。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.674] - 2027-01-02

- plain words / 白話：卡片照片靠近才繪製；網站下載同步上一版。
- v3.10.674 — Card photos paint only when near (plain words): card photos off-screen no longer decode and paint until you scroll near them, so lists and theme taps stay lighter; website downloads point at v673. Gemini API card-making, four modes, scrolling and back unchanged. 卡片照片靠近才繪製（白話）：畫面外的卡片照片先不解碼繪製，滑近才畫，列表和換主題更輕。網站下載同步 v673。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.673] - 2027-01-02

- plain words / 白話：列表滑動更輕、不跳動；網站下載同步上一版。
- v3.10.673 — Lists scroll lighter, no scroll jumps (plain words): long lists use faster text rendering and the page no longer jumps while you scroll; website downloads point at v672. Gemini API card-making, four modes, scrolling and back unchanged. 列表滑動更輕、不跳動（白話）：長列表改用更快的文字渲染，滑動時頁面不再被拉跳。網站下載同步 v672。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.672] - 2027-01-02

- plain words / 白話：照片不搶滑動；網站下載同步上一版。
- v3.10.672 — Photos stop fighting scroll (plain words): card photos cannot be dragged or long-press selected while scrolling, so swipes stay smooth; website downloads point at v671. Gemini API card-making, four modes, scrolling and back unchanged. 照片不搶滑動（白話）：卡片照片滑動時不會被拖走或長按選取，滑起來更順。網站下載同步 v671。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.671] - 2027-01-02

- plain words / 白話：換主題不再卡一下、面板不閃；網站下載同步上一版。
- v3.10.671 — Theme taps stop forcing layout, sheets stop flickering (plain words): tapping a theme no longer makes the phone redo the whole page layout before colours swap, and sheets, header and card no longer flicker or leave ghosts while they move; website downloads point at v670. Gemini API card-making, four modes, scrolling and back unchanged. 換主題不再卡一下、面板不閃（白話）：點主題時手機不再先把整頁排版重算一次才換顏色，面板、頂欄和卡片移動時不再閃爍或留殘影。網站下載同步 v670。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.670] - 2027-01-02

- plain words / 白話：面板滑到底不拖動後面、列表快速滑動不跳；網站下載同步上一版。
- v3.10.670 — Sheets stop at their edge, rows keep their height (plain words): scrolling inside a sheet no longer drags the page behind it, and long lists reserve row height so fast scrolling does not jump; website downloads point at v669. Gemini API card-making, four modes, scrolling and back unchanged. 面板滑到底不拖動後面、列表不跳（白話）：面板內滑動不再拉動後面的頁面，長列表先留好每列高度，快速滑動不跳動。網站下載同步 v669。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.669] - 2027-01-02

- plain words / 白話：拿掉毛玻璃模糊，面板實色、滑動換主題更輕；網站下載同步上一版。
- v3.10.669 — No more frosted blur, sheets stay solid (plain words): removed the full-screen backdrop blur that made Android repaint everything under every sheet and page; surfaces were already solid, so nothing shows through and scrolling/theme taps get lighter. Website downloads point at v668. Gemini API card-making, four modes, scrolling and back unchanged. 拿掉毛玻璃模糊、面板維持實色（白話）：移除讓 Android 每個面板底下都要重繪的 backdrop blur；表面本來就是實色，不會透出後面，滑動與換主題更輕。網站下載同步 v668。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.668] - 2027-01-02

- plain words / 白話：快速換主題只畫最後一個、面板不永久占用記憶體。
- v3.10.668 — Faster theme taps, lighter sheets (plain words): tapping themes quickly now paints only the last one in each frame instead of repainting every tap, and sheets only reserve GPU memory while they are open/animating, not forever. Website downloads point at v667. Gemini API card-making, four modes, scrolling and back unchanged. 換主題更快、面板更輕（白話）：快速點主題時每幀只畫最後一個，不再每個都重繪；面板只在打開／動畫時占用顯示記憶體，不再永久占用。網站下載同步 v667。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.667] - 2027-01-02

- plain words / 白話：本機讀照片時按取消真的會停、按鈕馬上恢復，不再卡住。
- v3.10.667 — Cancelling on-device card-making really cancels (plain words): tapping Cancel (or Esc/back) while the photo is being read on this device now stops the reading and frees the button at once; before, only the photo page's back button stopped it, so the old reading kept running and the button stayed stuck. A cancelled run can no longer relabel a newer run's button. Website downloads point at v666. Gemini API card-making, four modes, scrolling and back unchanged. 取消本機做卡真的會停（白話）：本機讀照片時按「取消」（或 Esc／返回）現在會真的停下辨識、按鈕馬上恢復；以前只有照片頁的返回鍵會停，舊辨識會繼續跑、按鈕卡住不能按。被取消的那一輪也不會再蓋掉新一輪的按鈕文字。網站下載同步 v666。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.666] - 2027-01-02

- plain words / 白話：換主題瞬間切換不卡、面板不重疊、本機做卡每輪讓出畫面可取消；網站下載同步上一版。
- v3.10.666 — Smoother theme and OCR (plain words): theme swaps instantly with no repaint storm, sheets are paint-contained, on-device OCR yields between passes and honours cancel; website downloads point at v665. Gemini API card-making, four modes, scrolling and back unchanged. 換主題更順、本機做卡不卡死（白話）：主題瞬間切換不重繪、面板不互相干擾、本機辨識每輪讓出畫面且可取消；網站下載同步 v665。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.665] - 2027-01-02

- plain words / 白話：本機做卡可以取消、不會卡死；頂欄不透明、關閉的面板不擋觸控；換主題更順。
- Smoother theme, opaque header, cancellable on-device OCR.


## [3.10.664] - 2027-01-02

v3.10.664 — Smoother on real phones, no grey tap box (plain words): removed full-screen blur and heavy shadows that made theme switching, sheets and the More page stutter; theme changes only swap colours with no repaint animation, sheets move with transform/opacity only, long lists skip off-screen rendering, and tapping no longer flashes a grey box (keyboard focus ring stays). Website downloads point at the verified previous release. Gemini API card-making, four modes, scrolling and back layering unchanged. 真機更順、點按不再閃灰框（白話）：拿掉讓主題切換、彈窗和更多頁卡頓的全螢幕模糊與大陰影；換主題只換顏色不重繪動畫，彈窗只用位移與淡入淡出，長列表不畫畫面外的列，點按不再出現灰色框框（鍵盤焦點框保留）。網站下載指向已驗證的上一版。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.663] - 2027-01-01

v3.10.663 — Website downloads point at v662, on-device cards read cleaner (plain words): the public website download area now points at the verified previous release (APK 13.9 MB, Windows Setup 96.5 MB, portable EXE 96 MB); on-device card-making drops invisible junk characters and turns full-width letters and digits OCR leaves into normal ones, still no upload. Gemini API card-making, four modes, scrolling and back layering unchanged. 網站下載同步 v662、本機做卡讀得更乾淨（白話）：公開網站下載區指向已驗證的上一版（APK 13.9 MB、Windows Setup 96.5 MB、免安裝 EXE 96 MB）；本機做卡會拿掉看不見的雜字元，全形英文字母和數字變回正常寫法，一樣不上傳。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.662] - 2027-01-01

v3.10.662 — Website downloads point at v661, on-device cards read cleaner (plain words): the public website download area now points at the verified previous release (APK 13.9 MB, Windows Setup 96.5 MB, portable EXE 96 MB); on-device card-making also removes stray spaces OCR leaves around Chinese punctuation, still no upload. Gemini API card-making, four modes, scrolling and back layering unchanged. 網站下載同步 v661、本機做卡讀得更乾淨（白話）：公開網站下載區指向已驗證的上一版（APK 13.9 MB、Windows Setup 96.5 MB、免安裝 EXE 96 MB）；本機做卡也會拿掉 OCR 在中文標點旁留下的多餘空格，一樣不上傳。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.661] - 2027-01-01

v3.10.661 — Website downloads point at v660, on-device cards read cleaner (plain words): the public website download area now points at the verified previous release (APK 13.9 MB, Windows Setup 96.5 MB, portable EXE 96 MB); on-device card-making joins Chinese characters OCR split with spaces and drops duplicate cards before the preview, still no upload. Gemini API card-making, four modes, scrolling and back layering unchanged. 網站下載同步 v660、本機做卡讀得更乾淨（白話）：公開網站下載區指向已驗證的上一版（APK 13.9 MB、Windows Setup 96.5 MB、免安裝 EXE 96 MB）；本機做卡會把 OCR 用空格拆開的中文接回去，預覽前拿掉重複卡，一樣不上傳。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.660] - 2027-01-01

v3.10.660 — Version checks no longer break on every release (plain words): tests now read the current version instead of hard-coding it, so bumping the version stops failing old tests. Four modes, card-making, scrolling and back layering unchanged. 版號檢查不再每版爆掉（白話）：測試改讀目前版號、不再寫死，升版不會再讓舊測試失敗。四模式、做卡、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.659] - 2027-01-01

v3.10.659 — Notes become a study guide on this device (plain words): paste notes or PDF text and definition sentences split into cards by themselves, # headings become tags for the cards under them; still parsed locally, no upload, Gemini stays optional for photos. Four modes, scrolling and back layering unchanged. 筆記在本機變學習指南（白話）：貼上筆記或 PDF 文字，定義句自己切成卡，# 標題變成下方卡片的標籤；一樣在本機切、不上傳，Gemini 照片做卡維持可選。四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.658] - 2027-01-01

v3.10.658 — Diagram labels (plain words): in the photo editor tap Label, write the name in the answer box, tap its spot on the image; quiz shows ? there and the name on reveal. Covers, Gemini API card-making, local card-making, four modes, scrolling and back layering unchanged. 圖表標籤（白話）：照片編輯按「標籤」，先在答案框寫名稱，再點圖片上的位置；測驗先看到 ?，翻面才看到名稱。遮擋、Gemini API 做卡、本機做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.657] - 2027-01-01

v3.10.657 — Local card-making in three short steps (plain words): the on-device entry now says it in a short list — tap, check the question and answer sides, confirm to create and quiz; still no upload, no network or key. More page helper text no longer touches the edge (24px sides). Version spots now checked against one source so a bump cannot miss a file. Gemini API card-making, four modes, scrolling and back layering unchanged. 本機做卡三步講清（白話）：入口說明改短條列——按本機做卡、檢查題目面和答案面、確認建立並測驗；一樣不上傳、不用網路和 Key。更多頁說明文字不貼邊（左右至少24）。版號各處改對照單一來源檢查，bump 不漏檔。Gemini API 做卡、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。

## [3.10.656] - 2027-01-01

v3.10.656 — Roomier type, bottom bar never covers (plain words): letter spacing and line height opened up everywhere, More rows are taller with more breathing room, helper text is smaller and quieter, and the bottom Home / Create / Library bar is removed, back to the previous More / Add card navigation, so nothing covers the storage line. Card-making (Gemini API and on-device), four modes, scrolling and back layering unchanged. 字體更鬆、底部列不壓字（白話）：全域字距行高拉開，更多頁每一列更高、留白更多，說明字變小變淡，底部首頁／建立／圖書室列拿掉，改回之前的更多／新增卡，不再壓住儲存文字。做卡（Gemini API 與本機）、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。


## [3.10.655] - 2027-01-01

v3.10.655 — Smooth on phone and desktop (plain words): card changes now ease in with a native refresh motion (transform and opacity only, off under reduced-motion), wide screens get a calm wider column and larger card text, small phones keep text inside the card, keyboard focus is clearly visible, and the shortcut sheet spells out Space, 1–4, ? and Esc in one short line. Theme painting stays flicker-free from the first frame. Card-making (Gemini API and on-device), four modes, scrolling and back layering unchanged. 手機桌機都順（白話）：換卡用原生刷新動畫輕輕進來（只動位移和透明度，減少動態時關閉），寬螢幕欄寬和字級放大一點、小手機文字不溢出，鍵盤焦點看得清楚，快捷鍵說明一列講清空白鍵、1–4、?、Esc。主題第一幀就不閃。做卡（Gemini API 與本機）、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.654] - 2027-01-01

v3.10.654 — Slim bottom bar (plain words): the Home / Create / Library bar is now one slim horizontal row with icon and short label side by side, text never stacks vertically, and page content gets bottom room so More and Add card are never covered. Card-making (Gemini API and on-device), four modes, scrolling and back layering unchanged. 底部列變瘦（白話）：首頁／建立／圖書室改成一條瘦的橫排，圖示和短字並排、文字不再直排，內容底部留白，更多和新增卡不會被壓住。做卡（Gemini API 與本機）、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.653] - 2027-01-01

v3.10.653 — Exam your way, match weak cards first, backup explained (plain words): the timed exam sheet now asks scope (current / all / mistakes / starred), question type (multiple choice / true-false / mixed), count and minutes, and finishing still offers retry wrong-and-unanswered only. Match now deals your weakest cards first and shows the best time while you play. Import/export says plainly: backup JSON holds all decks and progress for switching phones, CSV/Anki/.md holds only the current deck, and importing a backup asks merge or overwrite. Card-making (Gemini API and on-device), four modes, scrolling and back layering unchanged. 考試自己選、配對弱卡優先、備份講清楚（白話）：計時考試現在可以選範圍（目前範圍／全部／錯題／收藏）、題型（選擇題／是非題／混合）、題數和分鐘，考完照樣可以只重考答錯和沒答的。配對現在先出最弱的卡，玩的時候就看得到最佳時間。匯入匯出白話說明：備份 JSON 含全部牌組和進度、換手機用這個，CSV／Anki／.md 只有目前牌組，匯入備份會問合併或覆蓋、不會直接蓋掉。做卡（Gemini API 與本機）、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.652] - 2027-01-01

v3.10.652 — Offline read-aloud you can tune, library with three clear tabs (plain words): tapping the speaker again now stops the last reading first so voices never overlap, speed can be set from 0.6x to 1.5x and is remembered on this device, and the language is still detected automatically (English, Traditional Chinese, Japanese and more) with a plain note when the device has no voice for it. The Library sheet now opens with three clear tabs — decks, folders, mistakes — so the mistake book is one tap away. Card-making (Gemini API and on-device), four modes, scrolling and back layering unchanged. 離線朗讀可調速、圖書室三個分頁講清楚（白話）：再按一次喇叭會先停掉上一段，聲音不會疊在一起；語速可選 0.6x 到 1.5x，會記在這台裝置；語言照樣自動分（英文、繁體中文、日文等），裝置沒那個語言的語音會白話說明。圖書室一打開就是字卡集、資料夾、錯題本三個分頁，錯題本一按就到。做卡（Gemini API 與本機）、四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.651] - 2027-01-01

v3.10.651 — Three bottom doors, answer only by button, undo toast (plain words): Home (today review), Create (+) and Library now sit in a fixed bottom bar in thumb reach; the answer still opens only with the Show answer button (never tapping the card), grading shows a light Undo toast, and meaning colours are unified — soft green ✓ learned, amber ⚠ shaky, warm gold ★ favourite, brick red only for clear errors — with fluid sheet spring, checked theme contrast and background motion stopped under reduced-motion. Gemini API and on-device photo card-making stay, four modes, scrolling and back layering unchanged. 底部三個入口、只按按鈕看答案、復原提示（白話）：首頁（今日複習）、建立（+）、圖書室固定在底部拇指區；答案照樣只能按「顯示答案」打開（點卡片不會翻），評分後有輕量復原提示；語意色統一——柔和綠✓熟練、琥珀⚠待加強、暖金★收藏、磚紅只用在明確錯誤——sheet 流體回彈、主題對比驗過、減少動態時停背景動效。Gemini API 與本機拍照做卡保留，四模式、滑動、返回不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.650] - 2027-01-01

v3.10.650 — Guided Learn path, one next step (plain words): the practice sheet now opens with Just follow the path — meet new cards first, then practise the shaky ones, then prove it in the timed exam — with a mastery bar (new / learning / learned and percent) and one button that starts the right round, so nobody has to pick a mode first. It reuses the existing Learn round (weakest first, reversed last step, review schedule on mastery), stays free with no account and progress on this device, and changes nothing about scrolling, back layering, themes or the four modes. 照著學就好，一個下一步（白話）：練習選單一打開先看到路徑——先學沒學過的，再練還不熟的，全部學會就去計時考試驗收——有掌握度進度條（還沒學／學習中／已學會和百分比），按一顆按鈕就開始對的那一輪，不用先選模式。用的是既有學習輪（最不熟的先、最後反過來問、學會後照複習排程回來），免費、不用帳號、進度只存在這台裝置；滑動、返回層級、主題與四個模式不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.649] - 2027-01-01

v3.10.649 — On-device card-making says the sides plainly (plain words): the preview now labels the question side (seen first) and answer side (seen on flip) in visible text, a misread card can be removed before saving, emptying every card says so instead of blaming the photo, and when on-device reading fails there is now a real try-again button (still no upload) beside paste-text, box-the-answer and Gemini (uploads). Scrolling, back layering, themes and the four modes are unchanged. 本機做卡把兩面講清楚（白話）：預覽現在用看得見的文字標題目面（先看到）和答案面（翻面看到），讀錯的卡儲存前可以刪掉，全部清空會老實說、不再怪照片；本機讀字失敗時多了真的「再試一次」按鈕（一樣不上傳），旁邊還有貼文字、框答案、Gemini（會上傳）三條路。滑動、返回層級、主題與四個模式不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.648] - 2027-01-01

v3.10.648 — Back behaves in layers, APK build fixed, themes share one soft layer logic (plain words): on a real phone, Back from photo card-making jumped to the More menu with the keyboard up, and Back again left the app. Now Back first puts the keyboard away, then closes only the top sheet back to the main screen (never reopening More, never popping the keyboard), and leaves the app only from the main screen with nothing open. The Android build also failed bundling the offline reading engine because its licence file is named LICENSE.md; the build now accepts the real name and still fails if the licence or reading assets are missing, so the APK can ship. All 24 soft themes now derive card, hairline and track colours from their one accent (background, card and panel read as three calm layers; text contrast checked for every theme), with no change to scrolling or the four modes. 返回鍵分層、APK 建置修好、24 套主題共用一套柔和層次（白話）：真機上照片做卡按返回會跳到更多選單還彈鍵盤，再按返回就跳出 App。現在返回先收鍵盤，再只關最上層 sheet 回主畫面（不跳更多、不彈鍵盤），只有主畫面沒開任何東西時才離開 App。Android 建置之前卡在離線讀字引擎的授權檔名（實際叫 LICENSE.md），現在認得正確檔名，授權或讀字資產缺了照樣建置失敗，APK 能正常出。24 套柔和主題的卡片、邊線、軌道色都從各自單一點綴色衍生（背景、卡片、面板三層分明，每套文字對比都驗過），滑動與四個模式不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.647] - 2027-01-01

v3.10.647 — Make on this device really reads on phones now, Gemini key taught step by step (plain words): real-device proof showed the phone button was dead where the browser has no built-in word reading (Android WebView, iPhone/iPad) — clear text still read nothing. The app now bundles a real offline reading engine (Tesseract, Traditional Chinese + English, Apache-2.0) inside the APK, lazy-loaded only when you tap Make on this device so opening and scrolling stay instant; the browser reader still runs first where it exists, and missing or empty falls to the bundled engine with photo-cleanup retries, partial text opening the editable preview. The photo is never uploaded by this button. Gemini stays paste-a-key, honestly labelled (Google offers no direct sign-in for apps): first use now walks step by step — open Google AI Studio and sign in, create and copy a free key, come back and paste to link (stored encrypted on this device), then photo auto-make (uploads, labelled) — with a How to get a key entry kept in settings and plain-word retry on failure. Gemini photo cards stay available; 24 soft themes unchanged. 手機本機做卡真的能讀字了、Gemini Key 一步步教（白話）：真機證明，瀏覽器沒有內建讀字的地方（Android WebView、iPhone／iPad）本機做卡是死按鈕，文字再清楚也讀不到。現在 App 把真的離線讀字引擎（Tesseract，繁體中文＋英文，Apache-2.0）綑進 APK，只在你按「本機做卡」時才載入，開啟和滑動照樣即時；瀏覽器有讀字功能時先用它，沒有或讀不到就自動改用內建引擎，照片會清理重試幾種方式，讀到一部分也會先開可編輯預覽。這個按鈕永遠不上傳照片。Gemini 照樣是貼 Key，老實標明（Google 沒有開放 App 直接登入）：第一次使用會一步步帶你——開 Google AI Studio 登入、建立並複製免費 Key、回來貼上連結（加密存在這台裝置）、再拍照自動做卡（會上傳，有標明）——設定裡留「怎麼取得 Key」入口，失敗時白話講原因可以重試。24 套柔和主題不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.646] - 2027-01-01

v3.10.646 — Phones that cannot read words get real next steps, desktop attaches icon crops (plain words): on iPhone/iPad browsers there is no built-in word reading, so Make on this device used to end at one message; now it says plainly the device cannot read the photo, nothing was uploaded and no fake card was made, and offers three working paths — paste text and split it into cards, box the answer on the photo yourself, or Gemini auto-make (labelled as uploading). A clearer-photo retry stays available when reading runs but finds no words. Tesseract WASM was evaluated for the web app and not bundled: tens of MB plus iOS memory risk would hurt instant open and scrolling; the decision is recorded in DESIGN.md. On desktop, icon-like pictures in the photo are now really detected on this computer, cropped, shown in the editable preview, and attached to the question side only after you confirm; text-only photos attach nothing. Make on this device still never uploads; Gemini photo cards stay available; 24 soft themes unchanged. 手機讀不了字時給真的下一步、桌面附上圖示裁切（白話）：iPhone／iPad 瀏覽器沒有內建讀字功能，以前按本機做卡只剩一句話就結束；現在會白話講清這台裝置讀不了這張照片、照片沒有上傳、也沒有做成假卡，並給三條真的能走的路——貼上文字自動切成字卡、自己在照片上框住答案、或改用 Gemini 自動做卡（會標明會上傳）。讀得到功能但照片裡沒字時，照樣可以換一張清楚一點的再試。網頁版評估過 Tesseract WASM，決定不打包：幾十 MB 加上 iOS 記憶體風險會拖慢秒開和滑動，決定寫在 DESIGN.md。桌面版現在會真的在本機找出照片裡的圖示、裁切下來、先在可編輯預覽裡標明，確認後才附到題目面；只有文字的照片不會亂附。本機做卡永遠不上傳不變；Gemini 拍照做卡保留；24 套柔和主題不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.645] - 2027-01-01

v3.10.645 — Linking Gemini is three plain steps and finishes by itself, website downloads point at v644 (plain words): nobody should have to type an API key. The link hint now says it in three steps — tap Link to open Google's page, create and copy a key there, come back — and coming back to CardMark now checks the clipboard once and links a copied key automatically, no paste tap and no typing; if the clipboard read is refused, Paste and link still works. Google does not offer direct sign-in authorisation for apps like this, so copying once is honestly the closest to one tap, and the wording says so instead of pretending. Make on this device still never uploads; Gemini photo cards stay available. The public website download area now points at the verified v644 release (APK 5.53 MB, Windows Setup 96.5 MB, portable EXE 96 MB, bigger because the on-device reading engine is built in). 24 soft themes unchanged. 連結 Gemini 改成白話三步、回來自動完成，網站下載指向 v644（白話）：沒有人應該自己打 API Key。連結說明現在寫清三步——按「一鍵連結」打開 Google 頁面、在那頁建立鑰匙並複製、回到 CardMark——而且回來時會自動檢查剪貼簿、把複製好的鑰匙自動連結，不用再按貼上、不用打字；剪貼簿讀不到時，「貼上並連結」照樣能用。Google 沒有開放讓這種 App 直接登入授權，所以複製一次老實說就是最接近一鍵的做法，文案也這樣寫，不假裝。本機做卡永遠不上傳不變；Gemini 拍照做卡保留。公開網站下載區同步到已驗證的 v644（APK 5.53 MB、Windows Setup 96.5 MB、免安裝 EXE 96 MB，變大是因為內建本機讀字引擎）。24 套柔和主題不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.644] - 2027-01-01

v3.10.644 — Scrolling repair first (real device v642 still could not swipe): v640 had quietly overridden the old Android WebView repair by making body a scroll container again, which stops touch scrolling the main screen; body is visible-overflow again, page touch-action no longer intersects every gesture, inner scrollers (More, themes, four modes, stats) keep explicit vertical panning, a stuck height-morph class can no longer pin a sheet, and a lost closing-sheet timer can no longer leave an invisible layer catching every touch. Not real-device verified yet. 滑動真修優先（真機 v642 還是滑不了）：v640 不小心把舊的 Android WebView 修法蓋掉、讓 body 又變成捲動容器，主畫面觸控捲動就停了；現在 body 恢復 visible、頁面 touch-action 不再攔截每個手勢，更多選單／主題／四模式等內層捲動保留明確上下滑，卡住的高度動畫標記不能再釘住選單，關閉動畫計時遺失也不能再留一層看不見的東西擋住所有觸控。真機尚未驗證。 Design tokens learned and applied natively, less template feel (plain words): studied public Apple/Linear-style design references and anti-template audits without installing anything, then fixed the real gaps they exposed — eyebrow labels no longer use stretched .28em tracking, the big button no longer stretches Chinese characters, cards and dashboard use one whisper-soft shadow instead of border plus heavy shadow, press/state/theme motion now share one rhythm (160/220/340ms, next question keeps its 420ms spring), headings balance instead of orphaning a word, and numbers keep tabular width so counts do not jitter. A DESIGN.md now records the tokens and the clipping/scrolling lessons so they do not regress. No feature, data or layout-width change; Gemini photo cards stay available; 24 soft themes unchanged. 學設計原則原生套用、少一點模板味（白話）：研究公開的 Apple／Linear 式設計參考與去模板審查，沒有安裝任何東西，修了審查找到的真缺口——小標籤不再用拉得很開的字距、大按鈕不再把中文字拉散、卡片和儀表板改用一層很淡的陰影而不是邊框加重陰影、按壓／狀態／主題動畫共用一套節奏（160／220／340ms，下一題保留 420ms 彈簧）、標題自動平衡不孤字、數字固定寬度不跳動。新增 DESIGN.md 記錄設計 token 與裁切／捲動教訓，避免退步。功能、資料、版面寬度都沒改；24 套柔和主題不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.643] - 2027-01-01

v3.10.643 — On-device reading engine built into the Windows app, no freezing while it reads (plain words): the desktop Make on this device now uses a real on-device OCR module with word positions and confidence scores, and the Windows EXE and Setup now bundle the Tesseract engine with Traditional Chinese and English data (Apache-2.0, licence files included), so most people no longer install anything or need an API key. Reading runs in the background with progress and a cancel button instead of freezing the window; results still open the editable preview first, and cards that may be misread are marked with their confidence. The photo is never uploaded by this button. If no engine is found it says so plainly and points at the official Tesseract page. On phones the Gemini-failure wording now says plainly that reading switches to this device with no upload and a preview check first; no heavy OCR engine is forced into the web app. Gemini photo cards stay available; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面本機讀字引擎內建、讀字時不凍住（白話）：桌面「本機做卡」現在用真的本機 OCR 模組，有文字位置和信心分數；Windows 免安裝版和 Setup 會隨附 Tesseract 引擎與繁體中文、英文資料（Apache-2.0，附授權檔），多數人不用再自己裝東西、也不用 API Key。讀字改在背景跑，有進度和取消按鈕，視窗不會凍住；結果照樣先開可編輯預覽，可能讀錯的卡會標信心分數。這個按鈕永遠不上傳照片。找不到引擎時會白話講清並指向官方 Tesseract 頁面。手機上 Gemini 沒做成時的文案也改老實：改用本機讀字、不上傳、先預覽確認；網頁版不硬塞重型 OCR 引擎。Gemini 拍照做卡保留；24 套柔和主題不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.642] - 2027-01-01

v3.10.642 — Make on this device never uploads, and recognised text is checked first (plain words): the Make on this device button used to hand the photo to Gemini when Gemini was linked, which contradicted its own name. Now it always reads the words in the photo only on this device — no upload, no network, no key — and only the Gemini auto-make button uploads the photo. Gemini photo cards stay available for people who link it. The recognised questions and answers now open in an editable preview first, with a plain warning when some text may have been misread; nothing is saved until you confirm, then the cards are created and the quiz starts. The public website download area now points at the verified previous release (APK 5.53 MB, Windows Setup 25.4 MB, portable EXE 23.8 MB). 24 soft themes unchanged (photo cards Gemini; suspend removed). 本機做卡永遠不上傳、辨識結果先確認（白話）：以前已連結 Gemini 時，按「本機做卡」其實會把照片丟給 Gemini，跟按鈕名字矛盾。現在它永遠只在這台裝置讀照片裡的文字——不上傳、不用網路、不用 Key——只有「Gemini 自動做卡」那個按鈕會上傳照片；Gemini 拍照做卡保留給有連結的人。辨識出的題目和答案會先開可編輯的預覽，有些文字可能讀錯時會白話提醒；確認後才建立字卡並開始測驗，取消什麼都不存。公開網站下載區也同步到已驗證的上一版（APK 5.53 MB、Windows Setup 25.4 MB、免安裝 EXE 23.8 MB）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.641] - 2027-01-01

v3.10.641 — Multiple choice and Match re-checked, a greater-than sign at the end of an answer shows as itself (plain words): the plain-text cleanup behind the option buttons and Match tiles already kept a typed arrow or comparison in the middle of an answer, but a ">" standing after the last word was still stripped as Markdown quote markup — an answer written a > showed as "a", 5 > as "5" and <x> as "<x", so the option on screen was a different answer than the card holds and a > even collided with plain a, while a < and a >= kept theirs. A trailing ">" after a word or number now survives on phone and desktop, spaced or not, while a leading "> quote" still strips as markup. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題和配對再檢查、答案最後的大於符號會照原樣顯示（白話）：選項按鈕和配對磚背後的純文字清理，早就留得住答案中間用普通鍵盤打的箭頭或比較符號，但站在最後一個字後面的「>」還是被當 Markdown 引用符號吃掉——答案寫 a > 顯示成「a」、5 > 顯示成「5」、<x> 顯示成「<x」，畫面上的選項跟卡片裡的答案根本不是同一個，a > 還會跟普通的 a 撞在一起，明明 a < 和 a >= 都留得住。現在文字或數字後面、站在最後的「>」在手機和桌面都會留下來，有沒有空格都一樣，開頭的「> 引用」照樣當標記剝掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.640] - 2027-01-01

v3.10.640 — Scrolling re-checked, nothing stays locked so swiping moves again (plain words): on a real device even swiping would not move. The More-menu clipping repair had put overflow-x:clip on the scrolling card itself, and the sticky header zone owned touch-action:none, so a finger landing on the card or its always-visible header could not scroll the menu; a stale body scroll lock or a stuck height-morph class could pin the main screen and a sheet the same way. Every sheet card is a plain vertical scroller again (horizontal overflow hidden, never clip) with explicit vertical panning and momentum, the sticky header scrolls with the content while only the grabber keeps the drag-dismiss gesture, an aria-hidden sheet no longer holds the body lock alone, and a stuck morph class clears on the next touch. The menu still shrinks to the safe width from the clipping repair; only the lock is gone. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 捲動再檢查、不會再鎖住，滑動會動了（白話）：真機上連滑都滑不了。更多選單裁切修復把 overflow-x:clip 放在會捲動的卡片本身，置頂標題區又佔著 touch-action:none，手指落在卡片或一直看得到的標題上就捲不動選單；殘留的頁面捲動鎖或卡住的高度變化標記，也會用同樣方式把主畫面和選單釘住。現在每個選單卡都是普通的上下捲動（左右溢出藏起來、不用 clip），明確允許上下滑並帶慣性，置頂標題跟著內容捲、只有把手保留下拉關閉手勢，看不見的選單不再單獨佔著頁面鎖，卡住的標記也會在下一次觸碰時清掉。選單照樣縮到安全寬度、不會被切；拿掉的只有鎖。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.639] - 2026-12-31

v3.10.639 — Local making kept, and handed to Gemini first when linked, so the result is exactly the Gemini result (plain words): local making was not deleted. When Gemini is linked and the device is online, the Make on this device button now hands the photo to the very same Gemini photo cards pipeline as the Gemini auto-make button — same shrunk photo, same prompt, same parsing and de-duplication — so the cards it makes are exactly the Gemini cards, not a weaker on-device guess. With no link, no network, or if Gemini does not make cards this time, it falls back once to reading the words on the device into normal text cards, and the wording now says plainly that the photo is uploaded when linked instead of claiming it stays on the device. 24 soft themes unchanged (photo cards Gemini; suspend removed). 本機做卡保留、已連結時先丟給 Gemini 做，成果跟 Gemini 一模一樣（白話）：本機做卡沒有刪掉。已連結 Gemini 又有網路時，按「本機做卡」會把照片丟給跟「Gemini 自動做卡」完全同一條管線——同一張縮好的照片、同一個提示、同一套解析和查重——所以做出來的卡就是 Gemini 的卡，不再是比較弱的本機猜測。沒連結、沒網路，或 Gemini 這次沒做成，才回頭在本機讀字做成一般文字卡；文案也老實改掉，已連結時會上傳照片，不再宣稱照片只留在裝置裡。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.638] - 2026-12-31

v3.10.638 — More menu re-checked, it fits the screen instead of being cut off on both sides (plain words): the More sheet was centred but its smallest allowed width was its longest unbreakable line, so on a narrow phone the menu grew wider than the screen and both edges — row text and chevrons included — were sliced off; the landscape two-column groups could blow out the same way, and on desktop the Gemini key label wrapped at a fixed width wider than a narrow sheet. Every level of the menu may now shrink to the safe width inside the screen edges, long labels wrap instead of pushing the chevron out, and the desktop label wraps inside the real sheet width. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 更多選單再檢查、選單會完整放進畫面，不會左右都被切掉（白話）：更多選單雖然置中，但它允許的最小寬度是最長那行不能斷的文字，所以在窄手機上選單會比畫面還寬，左右兩邊——連每一列的文字和箭頭——都被切掉；橫向兩欄的分組也會用同樣的方式撐爆，桌面版 Gemini 鑰匙說明則用固定寬度換行、比窄視窗還寬。現在選單每一層都能縮到畫面安全邊距以內，長標籤會換行、不會把箭頭推出去，桌面說明也照視窗實際寬度換行。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.637] - 2026-12-31

v3.10.637 — Multiple choice and Match re-checked, a single tilde meaning about or a range shows as itself (plain words): the plain-text cleanup behind the option buttons and Match tiles stripped every "~" as Markdown strikethrough markup — an answer written ~5 showed as "5", 3~5 as "3 5", a~b as "a b" and a lone "~" vanished, so the option on screen was a different answer than the card holds, and ~5 even collided with a plain 5 option. A single "~" in an about or range position now survives on phone and desktop, spaced or not, while ~~struck~~ and ~x~ still strip as markup. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題和配對再檢查、表示大約或範圍的單個波浪號會照原樣顯示（白話）：選項按鈕和配對磚背後的純文字清理把每個「~」都當 Markdown 刪除線標記吃掉——答案寫 ~5 顯示成「5」、3~5 顯示成「3 5」、a~b 顯示成「a b」，單獨一個「~」還整個消失，畫面上的選項跟卡片裡的答案根本不是同一個，~5 還會跟普通的 5 選項撞在一起。現在表示大約或範圍的單個「~」在手機和桌面都會留下來，有沒有空格都一樣，~~刪除線~~ 和 ~x~ 照樣當標記剝掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.636] - 2026-12-31

v3.10.636 — Multiple choice and Match re-checked, a star, hash, underscore or bar inside an answer shows as itself (plain words): the plain-text cleanup behind the option buttons and Match tiles stripped every "*", "#", "_" and "|" as Markdown markup — an answer written 2*3 showed as "2 3", C# as "C", a_b as "a b" and |x| as "x", so the option on screen was a different answer than the card holds, and C# even collided with a plain C option. Those marks now survive on phone and desktop when they sit inside or beside word characters or stand alone, while bold, italic, "# heading" and table pipes still strip as markup. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題和配對再檢查、答案裡的星號、井號、底線或直線會照原樣顯示（白話）：選項按鈕和配對磚背後的純文字清理把每個「*」、「#」、「_」、「|」都當 Markdown 標記吃掉——答案寫 2*3 顯示成「2 3」、C# 顯示成「C」、a_b 顯示成「a b」、|x| 顯示成「x」，畫面上的選項跟卡片裡的答案根本不是同一個，C# 還會跟普通的 C 選項撞在一起。現在這些符號只要在文字裡面、旁邊或單獨出現，在手機和桌面都會留下來，粗體、斜體、「# 標題」和表格直線照樣當標記剝掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.635] - 2026-12-31

v3.10.635 — Multiple choice and Match re-checked, a typed approx shows as itself, not an equals sign (plain words): duplicate detection, search, grading, options and hints already read ~= like the approx symbol, but the plain-text cleanup behind the option buttons and Match tiles stripped every "~" as Markdown strikethrough markup — an answer written ~= showed as "=", a ~= b as "a = b" and ~=3 as "=3", so the option on screen was a different answer than the card holds. A "~" that is part of a typed approx now survives on phone and desktop, while ~~struck~~ still strips as markup. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題和配對再檢查、用普通鍵盤打的約等於會照原樣顯示，不會變成等號（白話）：查重、搜尋、判分、選項和提示早就把 ~= 讀成跟約等於符號一樣，但選項按鈕和配對磚背後的純文字清理把每個「~」都當 Markdown 刪除線標記吃掉——答案寫 ~= 顯示成「=」、a ~= b 顯示成「a = b」、~=3 顯示成「=3」，畫面上的選項跟卡片裡的答案根本不是同一個。現在打的約等於裡的「~」在手機和桌面都會留下來，~~刪除線~~ 照樣當標記剝掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.634] - 2026-12-31

v3.10.634 — Typed answers re-checked, a negated comparison typed the plain way is graded right (plain words): duplicate detection, search, multiple choice, Match and hints already read !<, !>, !<= and !>= like the not-less, not-greater, not-less-equal and not-greater-equal symbols, but typed-answer grading did not — answering !< for the not-less symbol was read as plain <, the symbol answer itself folded to nothing and counted as empty, and a !<= b was read as a less-equal b, so the right answer was marked wrong and the plain comparison could pass for its negation. A negated comparison typed the plain way and its symbol now share one canonical form on phone and desktop, spaced or not, and the plain comparison stays a different answer. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 打字作答再檢查、用普通鍵盤打的否定比較也算答對（白話）：查重、搜尋、選擇題、配對和提示早就把 !<、!>、!<=、!>= 讀成跟不小於、不大於、不小於等於、不大於等於符號一樣，打字作答判分卻沒有——答案是不小於符號時打 !< 被讀成普通的小於，符號答案本身還被摺成空白、算沒作答，a !<= b 被讀成 a 小於等於 b，答對被判錯，普通的比較還可能冒充它的否定。現在打的否定比較跟符號本身在手機和桌面共用同一個標準寫法，有沒有空格都一樣，普通的比較照樣是不同的答案。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.633] - 2026-12-31

v3.10.633 — Multiple choice and Match re-checked, a typed arrow or comparison shows as itself, not a dash or an equals sign (plain words): duplicate detection, search, grading, options and hints already read ->, => and >= like the arrow and greater-equal symbols, but the plain-text cleanup behind the option buttons and Match tiles stripped every ">" as Markdown quote markup — an answer written -> showed as "-", => as "=", a >= b as "a = b", and a lone ">" vanished, so the option on screen was a different answer than the card holds. A ">" that is part of a typed arrow or comparison now survives on phone and desktop, while a leading "> quote" still strips as markup. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題和配對再檢查、用普通鍵盤打的箭頭或比較符號會照原樣顯示，不會變成橫線或等號（白話）：查重、搜尋、判分、選項和提示早就把 ->、=>、>= 讀成跟箭頭、大於等於符號一樣，但選項按鈕和配對磚背後的純文字清理把每個「>」都當 Markdown 引用符號吃掉——答案寫 -> 顯示成「-」、=> 顯示成「=」、a >= b 顯示成「a = b」，單獨一個「>」還整個消失，畫面上的選項跟卡片裡的答案根本不是同一個。現在打的箭頭或比較符號裡的「>」在手機和桌面都會留下來，開頭的「> 引用」照樣當標記剝掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.632] - 2026-12-31

v3.10.632 — Hints re-checked, a hint spelling a symbol answer the typed way no longer gives it away (plain words): duplicate detection, search, grading, multiple choice and Match already read !=, pi, inf and -> like the not-equal, pi, infinity and arrow symbols, but the hint check only compared letters and digits — a symbol answer folded to nothing, so a deck hint saying "It is !=", "pi" or "->" printed word for word before the answer was shown, and a #pi tag sat under the pi card. A hint or tag that spells the answer in either spelling now stays hidden on phone and desktop, and the plain auto hint shows instead; pine and info hints are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 提示再檢查、提示用普通打法寫出符號答案不會再洩答案（白話）：查重、搜尋、判分、選擇題和配對早就把 !=、pi、inf、-> 讀成跟不等於、圓周率、無限大、箭頭符號一樣，提示檢查卻只比字母和數字——符號答案被摺成空白，所以牌組提示寫「It is !=」、「pi」或「->」會在顯示答案前原樣印出來，圓周率卡下面還掛著 #pi 標籤。現在提示或標籤不管用哪種寫法寫出答案，在手機和桌面都會藏起來，改顯示普通的自動提示；pine、info 這種提示不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.631] - 2026-12-31

v3.10.631 — Match re-checked, a symbol tile plays and its typed spelling cannot share the board (plain words): multiple choice already learned that != and the not-equal sign are the same option, but Match still keyed only tiles starting with a digit — a not-equal or infinity answer normalised to nothing and sat out of every board, a root answer keyed as its radicand (root-nine filed as plain 9), and pi beside pi-typed, or an arrow beside its typed form, shared one board as two tiles that both looked right. Every tile now keys the same way multiple choice does on phone and desktop, so a symbol tile plays, its typed twin stays off the same board, arrow direction still counts, and plain words are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 配對再檢查、符號磚能上板，打的寫法不會跟它同板（白話）：選擇題早就學會了 != 和不等於符號是同一個選項，配對卻還是只認數字開頭的磚——答案是不等於或無限大的卡被摺成空白、永遠上不了板，根號答案被當成裡面的數字（根號九當成普通的 9），圓周率符號和打的 pi、箭頭和打的箭頭還會同板變成兩塊看起來都對的磚。現在每塊磚在手機和桌面都照選擇題的算法算鍵，符號磚能上板、打的雙胞胎不會跟它同板，箭頭方向照樣算數，普通單字不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.630] - 2026-12-31

v3.10.630 — Multiple choice re-checked, a symbol typed the plain way is not a second correct option (plain words): duplicate detection, search and typed-answer grading already read !=, <=, ->, pi, inf and sqrt(9) like the not-equal, less-equal, arrow, pi, infinity and root symbols, but multiple choice only keyed plain numbers that way — a card whose answer was the not-equal sign could offer != beside it, so two options were correct, and the same went for the other symbols. A typed symbol and the symbol itself now share one option key on phone and desktop, so neither distracts for the other; arrow direction still counts (right is not left), a negated comparison stays its own option, and pine, info and a bare sqrt are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 選擇題再檢查、用普通鍵盤打的符號不會變成第二個正確選項（白話）：查重、搜尋和打字作答判分早就把 !=、<=、->、pi、inf、sqrt(9) 讀成跟不等於、小於等於、箭頭、圓周率、無限大、根號符號一樣，選擇題卻只有普通數字這樣算——答案是不等於符號的卡，旁邊還可能出現 != 當選項，兩個選項都對，其他符號也一樣。現在打的符號和符號本身在手機和桌面共用同一個選項鍵，不會互相當干擾選項；箭頭方向照樣算數（向右不是向左），被否定的比較照樣是自己的選項，pine、info 和單獨一個 sqrt 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.629] - 2026-12-31

v3.10.629 — A new white app icon, and the website downloads point at release 3.10.618 (plain words): the app icon was a black square with a white card and a white cat; it is redrawn as a white icon — white background, a light-grey card behind, a white front card with a thin grey edge and soft shadow, a black M and the same black cat sitting on the front card's top edge. Every size is replaced together: phone, iOS home screen, Android adaptive icon, Windows EXE and Setup, store and website, so no screen keeps the old black icon. The website download cards also move from release 3.10.616 to the verified 3.10.618 release (APK 5.68 MB, Setup 12.7 MB, portable EXE 18.1 MB). Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 白色新版圖示，網站下載改指 3.10.618 版（白話）：以前的 App 圖示是黑底、白卡、白貓，現在整個重新做成白色圖示——白底、淺灰後卡、白前卡細灰邊框加柔和陰影、黑 M、同一隻黑貓坐在前卡上緣。所有尺寸一起換：手機、iOS 主畫面、Android 自適應圖示、Windows EXE 和 Setup、商店和網站，不會有哪個畫面還留著舊的黑圖示。網站下載卡也從 3.10.616 版改到已驗證的 3.10.618 版（APK 5.68 MB、Setup 12.7 MB、免安裝 EXE 18.1 MB）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.628] - 2026-12-31

v3.10.628 — Search re-checked, a comparison typed the plain way finds only its own card (plain words): duplicate detection and typed-answer grading already read !=, <=, >=, +- and ~= like ≠, ≤, ≥, ± and ≈, but search trimmed a comparison standing alone to edge punctuation — !=, <=, >= and ~= all became "=" and +- became "+", so searching ≠ also found the ≤ and ≈ cards, a spaced a != b found a≤b, and !< / !> (≮ / ≯) trimmed to nothing and found no card at all. A comparison, plus-minus or approx alone is now a keyword, like an arrow already was, on phone and desktop; a plain "=" still searches as before. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、用普通鍵盤打的比較符號只找得到自己的卡（白話）：查重和打字作答判分早就把 !=、<=、>=、+-、~= 讀成跟 ≠、≤、≥、±、≈ 一樣，搜尋卻把單獨一個比較符號當邊緣標點修剪掉——!=、<=、>=、~= 全變成「=」，+- 變成「+」，所以搜 ≠ 連 ≤ 和 ≈ 的卡也找到，有空格的 a != b 還找到 a≤b，!<／!>（≮／≯）更被修剪到什麼都不剩、一張卡都找不到。現在單獨一個比較符號、正負號或約等於也是關鍵字，跟箭頭一樣，手機和桌面都一樣；普通的「=」照樣搜。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.627] - 2026-12-31

v3.10.627 — Duplicates re-checked, a typed comparison, root, pi or infinity and its symbol are the same card (plain words): typed-answer grading and search already read !=, <=, >=, +-, ~=, sqrt9, pi and inf like ≠, ≤, ≥, ±, ≈, √9, π and ∞, but duplicate detection folded only arrows — a != b and a ≠ b counted as different questions, so the same card could be added twice. Those spellings now share one question key on phone and desktop, spaced or not, and a negated comparison (!<, ≮) stays a different card from the plain one; pine, info and a bare sqrt are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 查重再檢查、用普通鍵盤打的比較符號、根號、圓周率和無限大跟符號本身是同一張卡（白話）：打字作答判分和搜尋早就把 !=、<=、>=、+-、~=、sqrt9、pi、inf 讀成跟 ≠、≤、≥、±、≈、√9、π、∞ 一樣，查重卻只摺箭頭——a != b 和 a ≠ b 算不同題目，同一張卡可以加兩次。現在這些寫法在手機和桌面共用同一個題目鍵，有沒有空格都一樣；被否定的比較（!<、≮）照樣和普通比較是不同的卡；pine、info 和單獨一個 sqrt 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.626] - 2026-12-31

v3.10.626 — Search re-checked, inf and sqrt(9) typed the plain way find the symbol card (plain words): typed-answer grading already read inf for the infinity symbol and sqrt(9) / sqrt 9 for the root, but search did not — searching inf found nothing on the infinity card (it folded to infinity, inf stayed inf) and sqrt(9) found nothing on the root card, although sqrt9 and infinity searched fine. Those plain spellings now read as the symbol's typed form (inf is infinity, sqrt(9) / sqrt 9 is sqrt9) on phone and desktop, so the plain keyboard finds the symbol card and the other way round; info and a bare sqrt are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、用普通鍵盤打的 inf 和 sqrt(9) 也找得到符號卡（白話）：打字作答判分早就把 inf 讀成無限大符號、sqrt(9)／sqrt 9 讀成根號，搜尋卻沒有——搜 inf 找不到無限大卡（符號摺成 infinity，inf 還是 inf），搜 sqrt(9) 也找不到根號卡，明明 sqrt9 和 infinity 都搜得到。現在這些普通打法讀成符號的打法（inf 是 infinity、sqrt(9)／sqrt 9 是 sqrt9），手機和桌面都一樣，普通鍵盤找得到符號卡、反過來也一樣；info 和單獨一個 sqrt 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.625] - 2026-12-31

v3.10.625 — Typed answers re-checked, approx, root, pi and infinity typed the plain way are graded right (plain words): search already read sqrt9 and pi for the root and pi symbols, but typed-answer grading did not — ~=3 for the approx symbol, sqrt9 and sqrt(9) for the root, pi for pi and inf for infinity were marked wrong although that is how a plain keyboard writes them. Those spellings now share one canonical form (~= is the approx symbol, sqrt9 / sqrt(9) / sqrt 9 is the root, pi is the pi symbol, inf / infinity is the infinity symbol) on phone and desktop, spaced or not; pine, info and a bare sqrt are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 打字作答再檢查、約等於、根號、圓周率和無限大用普通鍵盤打也算答對（白話）：搜尋早就把 sqrt9、pi 讀成根號和圓周率符號，打字作答判分卻沒有——答案是約等於符號時打 ~=3、答案是根號時打 sqrt9 或 sqrt(9)、答案是圓周率符號時打 pi、答案是無限大符號時打 inf，以前都被判錯，明明普通鍵盤就是這樣打。現在這些打法共用同一個標準寫法（~= 是約等於符號、sqrt9／sqrt(9)／sqrt 9 是根號、pi 是圓周率符號、inf／infinity 是無限大符號），手機和桌面都一樣，有沒有空格都一樣；pine、info 和單獨一個 sqrt 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.624] - 2026-12-31

v3.10.624 — Typed answers re-checked, a symbol typed the plain way is graded right (plain words): paste split, search and duplicate check already read -> like →, but typed-answer grading did not — answering -> for → counted as empty, a->b for a→b only near, and !=, <=, >= and +-5 for ≠, ≤, ≥ and ±5 were marked wrong although that is how a plain keyboard writes them. A typed arrow, comparison or plus-minus and its symbol now share one canonical form (-> is →, => is ⇒, <- is ←, <-> is ↔, <=> is ⇔, != is ≠, <= is ≤, >= is ≥, +- is ±) on phone and desktop, spaced or not, and a negated arrow (!->, ↛) stays different from the plain arrow; well-known and 3-5 are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 打字作答再檢查、用普通鍵盤打的符號也算答對（白話）：貼上切卡、搜尋和查重早就把 -> 讀成跟 → 一樣，打字作答判分卻沒有——答案是 → 時打 -> 算沒作答，答案是 a→b 時打 a->b 只算接近，答案是 ≠、≤、≥、±5 時打 !=、<=、>=、+-5 還被判錯，明明普通鍵盤就是這樣打。現在打的箭頭、比較符號和正負號跟符號本身共用同一個標準寫法（-> 是 →、=> 是 ⇒、<- 是 ←、<-> 是 ↔、<=> 是 ⇔、!= 是 ≠、<= 是 ≤、>= 是 ≥、+- 是 ±），手機和桌面都一樣，有沒有空格都一樣；被否定的箭頭（!->、↛）照樣和普通箭頭不同；well-known 和 3-5 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.623] - 2026-12-31

v3.10.623 — Duplicates re-checked, a typed arrow and the arrow symbol are the same card (plain words): paste split and search already read apple -> 蘋果 like apple → 蘋果, but duplicate detection did not — the two spellings counted as different questions, so the same card could be added twice. A typed arrow and the symbol now share one question key (-> is →, => is ⇒, <- is ←, <-> is ↔, <=> is ⇔) on phone and desktop, spaced or not, and a negated arrow (!->, ↛) stays a different card from the plain arrow; well-known is unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 查重再檢查、用普通鍵盤打的箭頭和箭頭符號是同一張卡（白話）：貼上切卡和搜尋早就把 apple -> 蘋果讀成跟 apple → 蘋果一樣，查重卻沒有——兩種寫法算不同題目，同一張卡可以加兩次。現在打的箭頭和符號共用同一個題目鍵（-> 是 →、=> 是 ⇒、<- 是 ←、<-> 是 ↔、<=> 是 ⇔），手機和桌面都一樣，有沒有空格都一樣；被否定的箭頭（!->、↛）照樣和普通箭頭是不同的卡；well-known 不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.622] - 2026-12-31

v3.10.622 — Search re-checked, an arrow typed the plain way finds the arrow card (plain words): paste split already read apple -> 蘋果 and apple => 蘋果 as the same separator as → and ⇒, but search did not — a->b folded to a>b (the joining-hyphen drop ate the arrow), apple->蘋果 and a => b found nothing, and an arrow typed alone was trimmed away as punctuation, although the symbol itself searched fine. A typed arrow now reads as the arrow symbol and the symbol reads as typed (-> is →, => is ⇒, <- is ←, <-> is ↔, <=> is ⇔) on phone and desktop, spaced or not, and an arrow alone is a keyword; well-known still joins and a negated arrow keeps its negation (!->). Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、用普通鍵盤打的箭頭也找得到箭頭卡（白話）：貼上切卡早就把 apple -> 蘋果、apple => 蘋果讀成跟 →、⇒ 一樣的分隔符，搜尋卻沒有——a->b 摺成 a>b（連字號合併把箭頭吃掉），apple->蘋果、a => b 都找不到，單獨打一個箭頭還被當標點修剪掉，明明符號本身搜得到。現在打的箭頭讀成箭頭符號、符號讀成打法（-> 是 →、=> 是 ⇒、<- 是 ←、<-> 是 ↔、<=> 是 ⇔），手機和桌面都一樣，有沒有空格都一樣，單獨一個箭頭也是關鍵字；well-known 照樣合併，被否定的箭頭照樣保留否定（!->）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.621] - 2026-12-31

v3.10.621 — Paste re-checked, plain ASCII arrows and a pipe split the card too (plain words): pasted notes that write the arrow the plain way — apple -> 蘋果, apple => 蘋果 — or put a pipe between term and meaning — apple | 蘋果 — were skipped whole, although the same lines with →, ⇒ or a dash already split into cards. Those spellings now split at the same place on phone and desktop, spaced or not; a Markdown table row still reads as a table row, and a line with no separator is still skipped and counted. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 貼上再檢查、用普通鍵盤打的箭頭和直線也切得出卡（白話）：貼上的筆記用普通打法寫箭頭——apple -> 蘋果、apple => 蘋果——或在單字和意思中間放直線——apple | 蘋果——以前整行被跳過，明明同一行用 →、⇒ 或破折號早就切得出卡。現在這些寫法在手機和桌面都在同一個地方切開，有沒有空格都一樣；Markdown 表格列照樣讀成表格列，沒有分隔符的行照樣跳過並計數。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.620] - 2026-12-31

v3.10.620 — Backup re-checked, the restore summary says what cleaning will leave out (plain words): the summary's dropped warning read only the recorded tally, so a hand-made backup carrying a junk card, a junk progress entry or a cover for a deck that is not there, with no dropped field, summarised clean — then parsing reported entries left out. The summary now counts the loss in this very backup the same way parse does (junk decks, cards, progress, daily, folders and covers), taking the larger of that and the recorded tally so a parsed backup is never counted twice, on phone and desktop; a clean backup still reads clean. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 備份再檢查、還原摘要會說清理時會留下什麼（白話）：以前摘要的未包含提醒只看記錄的數字，手寫的備份裡有寫壞的卡、寫壞的進度、或指向不存在牌組的封面、又沒寫 dropped 欄位時，摘要看起來乾乾淨淨，解析時卻說有項目未包含。現在摘要照解析的算法數這個備份本身的損失（寫壞的牌組、卡、進度、每日紀錄、資料夾和封面），再和記錄的數字取較大者，解析過的備份不會重複算，手機和桌面都一樣；乾淨的備份照樣乾淨。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.619] - 2026-12-31

v3.10.619 — Share re-checked, the share message says what the importer will drop or shorten (plain words): the message already counted only the cards the importer keeps, but its truncated note read only the maker's recorded dropped/shortened counts — a hand-made pack carrying a blank card or an over-long card and no truncated flag printed a clean message, then the import preview reported a card left out and a card shortened. The message now counts the loss in this very pack the same way parse does (blank, junk and over-cap entries left out; over-long fields or tag lists shortened) and adds the maker's recorded loss, on phone and desktop, so the message and the preview agree; a pack this app made reads exactly as before. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 分享再檢查、分享訊息會說匯入時會丟掉或截短什麼（白話）：以前訊息的卡數只算匯入時留得下的卡，但截斷提醒只看製作時記錄的丟卡／截短數——手寫的分享包裡有空白卡或太長的卡、又沒寫截斷標記時，訊息印出來乾乾淨淨，匯入預覽卻說有一張卡未包含、一張被截短。現在訊息照匯入的算法數這個包本身的損失（空白、寫壞、超過上限的未包含；欄位或標籤太長的被截短），再加上製作時記錄的損失，手機和桌面都一樣，訊息和預覽說的一致；這個 App 自己做的分享包跟以前一模一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.618] - 2026-12-31

v3.10.618 — Gemini photo cards, fuller (plain words): Gemini used to return only a question, an answer, a short hint and tags, and the same card could come back twice if it was already in your deck. It now reads the whole photo first (OCR), splits it into question/answer cards, and also returns a cloze sentence, an example sentence, pronunciation, three easily-confused wrong options and topic tags for each card. They fold into the normal card fields — the cloze becomes the question with the usual covered word, pronunciation, example and wrong options join the hint without spelling the answer out — so every card is still a plain editable card, and cards already in the deck or repeated in the same batch are dropped. Linking stays one-tap with no typing and the key encrypted on this device; if Gemini cannot make cards, on-device OCR normal cards still take over. Gemini photo cards upgraded; 24 soft themes unchanged (photo cards Gemini; suspend removed). Gemini 做卡更全面（白話）：以前 Gemini 只回題目、答案、短提示和標籤，牌組裡已經有的卡還可能再做一張重複的。現在它先完整讀出照片裡的文字（OCR），拆成題目／答案卡，每張還多給挖空句、例句、發音、3 個容易混淆的錯誤選項和主題標籤。這些都折進一般卡片的欄位——挖空句變成題目、要考的詞照常蓋住，發音、例句和錯誤選項進提示、而且不會把答案寫出來——所以每張都還是一般的、可編輯的字卡；牌組裡已經有的、或同一批重複的卡會直接去掉。連結照樣一鍵、不用打字，鑰匙加密存在這台裝置；Gemini 做不成卡時，照樣改用本機 OCR 做一般文字卡。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.617] - 2026-12-31

v3.10.617 — Making cards on this device, simplified (plain words): linking your own Gemini used to mean finding and typing an API key by hand, and the key sat in plain text on the phone. Now one tap opens Google AI Studio's key page and a second tap pastes and links — the key is pulled out of whatever was copied, no typing — and it is stored encrypted on this device (WebCrypto on the phone, Windows DPAPI on the desktop; an old plain-text key is migrated and erased), never in plain text and never in backups or shares. If Gemini cannot make cards (quota, busy, offline, bad key, empty reply), the photo now falls back to on-device OCR normal text cards instead of leaving you with nothing. Gemini photo cards upgraded; 24 soft themes unchanged (photo cards Gemini; suspend removed). 本機製作字卡簡單化（白話）：以前連結自己的 Gemini 要自己找 API Key 還要打字，鑰匙在手機上還是明文保存。現在一鍵打開 Google AI Studio 的鑰匙頁面，再一鍵貼上並連結——鑰匙會自己從複製的內容裡抓出來，不用打字——而且鑰匙加密存在這台裝置（手機用 WebCrypto、Windows 用 DPAPI；舊的明文鑰匙會自動搬過去並刪掉），不會明文保存，也不會進備份或分享。Gemini 做不成卡時（額度、忙碌、離線、鑰匙不能用、回覆空白），照片會自動改用本機 OCR 做成一般文字卡，不會什麼都沒有。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.616] - 2026-12-31

v3.10.616 — Windows Setup installer (plain words): CardMark on Windows was a bare cardmark.exe with no install folder to pick, no desktop or Start-menu shortcut, and no uninstaller. Every release now also carries cardmark-setup-v3.10.616.exe beside the portable cardmark.exe and the APK: Setup lets you pick the install folder (per-user by default, no admin prompt), adds Start-menu shortcuts and an optional desktop shortcut, and registers a real uninstaller. The installer identity never changes, so a newer Setup upgrades in place in the same folder, and your progress, settings and decks in %APPDATA%\cardmark are outside the install folder, so upgrades and uninstall both keep them. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). Windows Setup 安裝程式（白話）：以前 CardMark 在 Windows 上只有一個 cardmark.exe，沒有安裝路徑可以選、沒有桌面或開始捷徑、也沒有解除安裝。現在每個版本除了免安裝的 cardmark.exe 和 APK，還多一個 cardmark-setup-v3.10.616.exe：安裝時可以選安裝資料夾（預設裝在自己的使用者資料夾、不用管理員權限），會加開始捷徑和可選的桌面捷徑，也會註冊真正的解除安裝。安裝程式的身分永遠不變，之後的新版 Setup 會在同一個資料夾直接升級；你的進度、設定和牌組放在 %APPDATA%\cardmark、不在安裝資料夾裡，升級和解除安裝都不會動到它們。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.615] - 2026-12-31

v3.10.615 — Print re-checked, a titled or angle-bracket link prints its address on the phone too (plain words): a link written with an angle-bracket destination, a quoted title, or spaces inside the parentheses printed on the phone sheet as raw syntax -- the label, the brackets and the title all showed and the address was lost -- although the desktop sheet and phone photos already read that spelling. Phone links now read the same destination spelling as photos and desktop: the sheet prints the label with the address in plain parentheses, a titled dangerous scheme still shows only the label, and a malformed link stays literal as before. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 列印再檢查、帶標題或角括號的連結在手機也印出地址（白話）：連結用角括號寫目的地、加引號標題、或括號裡有空白時，手機列印出來是原始語法——標籤、括號、標題全都印出來，地址反而看不到——明明桌面列印和手機照片早就讀得懂這種寫法。現在手機連結跟照片和桌面讀同一種目的地寫法：列印印標籤加括號裡的地址，帶標題的危險連結照樣只印標籤，寫壞的連結照樣原樣保留。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.614] - 2026-12-31

v3.10.614 — Export re-checked, the first Anki card comes back on re-import (plain words): an Anki export opens with #separator / #html directives, so it has no header row, but re-import still ran header detection on the first note -- a q / a card tagged a/b (or source, hint, tags) read as question/answer/answer or question/answer/metadata, was eaten as a header, and the next card lost its tags too, on phone and desktop. A file that opened with Anki directives now keeps its first row as a card; a plain sheet's header row and an Excel sep= sheet still map by name. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯出再檢查、Anki 第一張卡匯回來不再消失（白話）：Anki 匯出檔開頭有 #separator／#html 指示行，本來就沒有表頭列，但匯入時還是拿第一張卡去猜表頭——題目 q、答案 a、標籤 a/b（或 source、hint、tags）的卡被讀成題目／答案／答案或題目／答案／附加資訊，當表頭吃掉，下一張卡的標籤也跟著不見，手機和桌面都一樣。現在開頭有 Anki 指示行的檔案，第一列照樣是卡；普通試算表的表頭列和 Excel sep= 試算表照樣照欄名對應。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.613] - 2026-12-31

v3.10.613 — Import re-checked, a sheet that names its source column keeps its header out of the cards (plain words): a question,answer,source (or id/guid/deck) sheet was not read as having a header at all, because named metadata columns did not count as header evidence, so the header row imported as a fake card and every source value became a tag, on phone and desktop. A named metadata column beside question/answer now counts, the metadata is skipped as before, and the other columns a vocabulary sheet plainly labels -- pronunciation, part of speech, chapter, page, unit, lesson, level -- are kept as the hint instead of turning the header into a card. A plain two-column question,answer first row is still a card, and an unknown third column still does not make a header. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯入再檢查、有標明來源欄的試算表表頭不再變成卡（白話）：question,answer,source（或 id/guid/deck）這種表以前根本不被當成有表頭，因為有名字的附加資訊欄不算表頭證據，結果表頭列匯成一張假卡、每個來源值都變成標籤，手機和桌面都一樣。現在題目／答案旁邊有標明的附加資訊欄也算，附加資訊照樣略過；單字表常見的音標、詞性、章節、頁碼、單元等欄則保留成提示，不再把表頭變成卡。只有兩欄的 question,answer 第一列照樣是卡，不認識的第三欄照樣不算表頭。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.612] - 2026-12-31

v3.10.612 — Search re-checked, a negated symbol keeps its negation (plain words): the slash in ≠ / ≮ / ∉ is a combining mark once the symbol is decomposed, so the accent strip ate it — a ≠ b folded to "a = b", searching a=b found the not-equal card and a!=b found nothing, the exact opposite of the typed form search already promised; ≮, ≯, ≰, ≉, ∉ and every other slashed symbol likewise folded to the plain symbol they negate, on phone and desktop. Each negated symbol now reads as ! plus its plain symbol (≠ is !=, ≮ is !<, ≰ is !<=, ∉ is !∈), a decomposed base-plus-slash spelling reads the same, and ø still folds to o because its slash is part of the letter. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、被否定的符號保留它的否定（白話）：≠／≮／∉ 裡的斜線拆開後是組合標記，以前被去重音那一步吃掉——a ≠ b 摺成「a = b」，搜 a=b 找到不等於的卡、搜 a!=b 反而找不到，正好跟搜尋早就答應的打法相反；≮、≯、≰、≉、∉ 和其他帶斜線的符號也一樣摺成它們否定的普通符號，手機和桌面都一樣。現在每個被否定的符號都讀成 ! 加普通符號（≠ 是 !=、≮ 是 !<、≰ 是 !<=、∉ 是 !∈），拆開寫的底符號加斜線也一樣讀，ø 照樣摺成 o，因為它的斜線是字母的一部分。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.611] - 2026-12-31

v3.10.611 — Windows build re-checked, the EXE unit tests find the offline shell on a Windows path (plain words): the v606 Windows EXE run failed 3 of 3605 unit tests, all the same precache check reporting index.html missing although the file was there — the mobile test built its on-disk path from the file URL pathname, which on Windows keeps a leading slash before the drive letter (/C:/...), so joining it dropped the drive and pointed at a folder that does not exist. Every on-disk lookup in the mobile test now goes through fileURLToPath, which strips that slash and also decodes percent-escaped characters, so the Windows build checks the same files as everywhere else. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). Windows 建置再檢查、EXE 單元測試在 Windows 路徑也找得到離線檔案（白話）：v606 的 Windows EXE 建置 3605 個單元測試失敗 3 個，全都是同一個離線清單檢查說 index.html 不見了，明明檔案就在那裡——手機測試用檔案網址的 pathname 組硬碟路徑，在 Windows 上磁碟代號前面會多一條斜線（/C:/...），接起來就把磁碟代號弄丟、指到不存在的資料夾。現在手機測試所有找硬碟檔案的地方都改用 fileURLToPath，會拿掉那條斜線、也會解開百分比編碼的字元，Windows 建置檢查的跟其他地方一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.610] - 2026-12-31

v3.10.610 — Shortcuts/gestures re-checked, a Ctrl/Alt/Meta click belongs to the system and never activates a control (plain words): drag gestures already refused those chords, but a chorded click still ran the button under it on phone and desktop — grading a card, deleting, toggling a switch, picking a segment, menu row, theme or search result, opening a dropdown or the file picker, or closing a sheet from its backdrop, all behind the OS/browser menu the chord was for; pressing the modifier before release also still activated a desktop button or switch. Chorded clicks now activate nothing on either end (a modifier landing mid-press cancels like a second button), while Shift+click stays a plain click and links, checkboxes and text fields keep their native chord behaviour (new tab, multi-select, caret). Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 快捷鍵／手勢再檢查、Ctrl/Alt/Meta 點擊歸系統、永遠不啟動控制項（白話）：以前拖曳手勢早就拒絕這些組合鍵，但組合點擊照樣會執行底下的按鈕，手機和桌面都一樣——評分、刪除、切換開關、選分段／選單列／主題／搜尋結果、開下拉選單或檔案選擇器、點背景關彈窗，全都躲在那個組合鍵本來要叫出的系統／瀏覽器選單後面；桌面按住按鈕或開關再按下修飾鍵放開也照樣作用。現在兩邊組合點擊都不啟動任何東西（按到一半按下修飾鍵跟第二顆按鈕一樣取消），Shift+點擊照樣是普通點擊，連結／勾選格／文字欄位保留原本的組合行為（新分頁、多選、游標）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.609] - 2026-12-31

v3.10.609 — Desktop parity re-checked, the reduce-motion switch works on the phone too (plain words): the desktop 減少動畫 switch travelled in a backup, but the phone ignored it — restoring a desktop backup left every animation playing (the choice-question dwell, card slide, sheet morph and CSS motion followed only the phone operating system), a phone backup dropped the switch beside shuffle and haptics that plainly rode along, and a recognisable spelling (開啟 / enabled / full-width / 0) stayed a raw string restore never applied. The switch now heals in stored state under any spelling, rides in phone backups, restores like desktop (junk keeps the local switch), merges across tabs, and stills JS and CSS motion beside the OS setting — turning it off never re-enables motion the OS asked to remove, like desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面對齊再檢查、減少動畫開關在手機也算數（白話）：以前桌面「減少動畫」開關會跟著備份走，但手機根本不理它——還原桌面備份後所有動畫照樣播（選擇題停留、卡片滑動、彈窗變形和 CSS 動畫只看手機作業系統設定），手機備份也把這個開關丟掉，明明洗牌和震動都有跟著走；寫成「開啟／enabled／全形／0」這種看得懂的寫法還會留成原始字串、還原時從不套用。現在這個開關在手機存檔裡不管怎麼寫都會治癒、會跟著手機備份走、還原跟桌面一樣（寫壞的保留本地開關）、跨分頁會合併，JS 和 CSS 動畫都跟著作業系統設定一起靜下來——關掉它也不會把作業系統要求拿掉的動畫打開，跟桌面一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.608] - 2026-12-31

v3.10.608 — Copy re-checked, one card reads as one card all the way through the sentence (plain words): the count itself was singularised, but the rest of the sentence still spoke in plural beside it — one dropped share card "was over the limit ... and are not in this pack", deleting one selected card on the phone asked about "the 1 selected cards" and getting "them all back", one card left in today's plan said "no need to finish them all", one more missed exam card said "retry covers them all", the desktop delete confirm ended "want the cards back" for one card, and the phone streak read "1 days" beside the desktop's plain "1 day". Every one of those sentences now agrees with the count it shows, on phone and desktop, and two or more reads exactly as before. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 文案再檢查、一張卡整句都照一張卡讀（白話）：以前數字本身會變單數，但句子後半還用複數說話——分享包少一張卡寫著「was over the limit ... and are not in this pack」，手機刪一張選取的卡問的是「the 1 selected cards」、還說全部救回（them all back），今日計畫剩一張說不用一次做完它們（finish them all），考試多一張答錯說重練會全部練到它們（covers them all），桌面刪除確認結尾對一張卡也說想要那些卡回來，手機連續天數寫「1 days」、明明桌面就是白話的「1 day」。現在這些句子都跟它顯示的數字一致，手機和桌面都一樣，兩張以上跟以前一模一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.607] - 2026-12-31

v3.10.607 — Performance re-checked, the mistake book and today picks stop re-reading plain field names on every card (plain words): counters and days already skipped the stored field names, but the recent-results window, the last-wrong stamp, a missing due date and the suspended flag still stripped and folded right/reps/last_reviewed on every card of every mistake-book, today-picks and dashboard sweep — 10,000 cards locally, the desktop mistake sweep took about 68ms on legacy records and 56ms on clean windows, the phone about 13ms and 15ms. Stored fields cannot spell another field, so those scans now skip them outright and only a look-alike spelling (recentResults, LastWrong, Due, Suspended) takes the full read, exactly as before; the sweeps now take about 36ms / 41ms on desktop and 7ms / 11ms on the phone. The desktop clean-window shortcut also ignored a longer recentResults window the phone plainly read — a just-missed card scored out of the book beside its misses — and crashed on a junk nested entry instead of reading past it; both read the window now. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 效能再檢查、錯題本和今日推薦不再對每張卡重讀普通欄位名（白話）：計數和日期早就跳過存好的欄位名，但最近結果視窗、上次答錯日期、缺到期日和暫停旗標，每次掃錯題本、今日推薦和儀表板時，還是對每張卡把 right/reps/last_reviewed 逐字拆開重讀——本地 10,000 張卡，桌面錯題掃描舊紀錄約 68ms、乾淨視窗約 56ms，手機約 13ms 和 15ms。存好的欄位不可能拼成另一個欄位，現在這些掃描直接跳過它們，只有長得像的寫法（recentResults、LastWrong、Due、Suspended）才完整讀、跟以前一模一樣；掃描現在桌面約 36ms／41ms、手機約 7ms／11ms。桌面乾淨視窗的捷徑以前還會忽略手機明明讀得到的較長 recentResults 視窗——剛答錯的卡明明有答錯紀錄卻被算成不在錯題本——遇到寫壞的巢狀項目還會直接出錯、而不是讀過去；現在兩個都照讀視窗。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.606] - 2026-12-31

v3.10.606 — Windows build re-checked, the EXE unit tests pass on a Windows checkout (plain words): the v601 Windows EXE run failed one of 3581 unit tests because a Windows checkout rewrites text files to CRLF line endings, and the mobile test's multi-line source checks (first run whole inside the EXE suite at v601) spell those lines with LF, so the sheet-card padding check failed although the code was unchanged. The mobile test now normalises line endings when it reads source files, and .gitattributes keeps text files LF on every checkout, so the Windows build reads the same code as everywhere else. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). Windows 建置再檢查、EXE 單元測試在 Windows checkout 也過（白話）：v601 的 Windows EXE 建置 3581 個單元測試失敗 1 個，因為 Windows checkout 會把文字檔改成 CRLF 換行，而手機測試裡跨行的原始碼檢查（v601 第一次在 EXE 測試裡整份跑）是用 LF 寫的，sheet-card padding 那項檢查就失敗了，明明程式沒變。現在手機測試讀原始碼時會統一換行，.gitattributes 也讓文字檔在每個 checkout 都保持 LF，Windows 建置讀到的跟其他地方一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.605] - 2026-12-31

v3.10.605 — Accessibility re-checked, a finished session hands focus to Again and names say what you see (plain words): finishing multiple choice, the exam, Learn or typed practice hid or disabled the option or box your keyboard focus was in, so focus fell to the page beside the Again button, although normal grading already handed it over; the theme button's spoken name never said the theme name written on it, and the language button was pronounced with the wrong language's voice; a landed Blocks word never said how many lives were left (hearts in a silent status line); the card-browser checkbox read out star/warning glyphs, bracketed meta and an English "new" in a Chinese UI; and the two search boxes never said which list they control. Focus now lands on Again when it would otherwise drop (a timer finish never steals it from a sheet), the theme button names its theme, the language button carries its own language, Blocks says the lives left in words on phone and desktop, browser rows are named in plain words, and search boxes point at their lists. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 無障礙再檢查、練習結束焦點交給再練一次、名稱照畫面念（白話）：以前選擇題、計時考試、學習模式或打字練習結束時，會把鍵盤焦點所在的選項或輸入框藏起來或停用，焦點就掉回頁面、明明再練一次就在旁邊，一般評分早就交接好了；主題按鈕念出來的名字從不說按鈕上寫的主題名，語言按鈕還用錯語言的聲音念；方塊落地也不說還剩幾條命（只有安靜狀態列裡的愛心）；卡片瀏覽的勾選格念的是星星／警告符號、括號裡的資訊，中文介面還夾一個英文 new；兩個搜尋框也沒說自己控制哪個清單。現在焦點本來會掉的時候會落到再練一次（計時結束不會從彈窗搶走焦點），主題按鈕會念出主題名，語言按鈕帶著自己的語言，方塊落地手機桌面都用白話說還剩幾條命，瀏覽列用白話命名，搜尋框也指著自己的清單。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.604] - 2026-12-31

v3.10.604 — PWA update re-checked, offline files survive a failed migration and private answers stay out of the offline cache (plain words): the root duplicate of index.html being evicted kept every older cache and its unmigrated offline files forever beside a whole shell; a wholesale migration failure (listing the caches or their keys rejecting) resolved as if nothing had failed, so activate deleted every older cache and the offline files that had not been copied; and a runtime answer that set a cookie, or was fetched with authorization, landed in the offline cache like a public file. Now cleanup needs the shell beside the root duplicate, a migration that cannot run keeps every source cache (a single failed copy still keeps just its source), and cookie-setting or authorized answers stay out of the cache, including on migration. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). PWA 更新再檢查、遷移失敗時離線檔案留得住、私人回答不進離線快取（白話）：以前根目錄那份跟 index.html 一樣的重複項被清掉，就會讓所有舊快取和還沒搬過來的離線檔案永遠留著，明明殼是完整的；遷移整體失敗時（列快取或列檔案出錯）還會被當成沒事，啟用時把所有舊快取和還沒複製的離線檔案一起刪掉；會設定 cookie 的檔案、或帶授權抓的檔案，也會跟公開檔案一樣進到離線快取。現在清理時不看根目錄重複項，遷移跑不起來就保留所有來源快取（單一檔案複製失敗照樣只保留它那份來源），會設定 cookie 或帶授權的回答不進快取，遷移時也一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.603] - 2026-12-31

v3.10.603 — Cross-tab sync re-checked, an unstar or unpause in the other tab stays removed and order and nested fields merge (plain words): a star or pause the other tab had just removed came back whenever this tab had only graded the card, and a pause expiry this tab had just shortened lost to the longer old one; a deck field beyond name/star/cards changed here vanished when the other tab edited a card, reordering a folder's decks lost to the other tab merely renaming the folder, the desktop folder list order lost to any file-side folder edit, and a nested structured setting both sides changed landed whole from one side. Flags and expiry are now three-way like the desktop, deck fields and nested settings merge per field all the way down, and folder order (the list and its membership) is a change like any other, on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 跨分頁同步再檢查、另一分頁取消的星星或暫停不會復活、順序和巢狀欄位都合併（白話）：以前另一分頁剛取消的星星或暫停，只要這邊評分過那張卡就會跑回來；這邊剛縮短的暫停到期也輸給舊的較長到期。這邊改的牌組欄位（名字／星星／卡片以外的）只要另一分頁編輯了卡片就不見，重新排資料夾裡的牌組順序輸給另一分頁只是改資料夾名字，桌面資料夾清單順序輸給檔案那邊任何資料夾編輯，巢狀的結構化設定兩邊都改時整包用一邊的。現在星星／暫停和到期都跟桌面一樣三方合併，牌組欄位和巢狀設定逐欄合併到底，資料夾順序（清單本身和裡面的牌組）跟其他變更一樣算數，手機和桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.602] - 2026-12-31

v3.10.602 — Restore re-checked, progress naming its card q/a re-keys onto that card and a day's counts read as written (plain words): a progress record naming its card the way a card itself is written (q/a, front/back, 題目/答案, lines or {text: ...}) stayed under its old key on restore beside the card it plainly names, so progress split in two; a day written total/複習 and right/答對 restored as 0/0 beside its counts; and recent decks written as a {deck: true} map or under 最近使用/最近牌組 dropped wholesale. All three now restore whole on phone and desktop, a junk canonical side still falls through to a usable twin, and ordinary backups are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 還原再檢查、進度用 q/a 寫卡面也回到那張卡、每日計數照寫的讀（白話）：以前進度紀錄如果用卡片本身的寫法命名卡面（q/a、front/back、題目/答案、逐行或 {text: ...}），還原時會留在舊編號旁邊、明明指的就是那張卡，進度就分裂成兩份；每日紀錄寫 total/複習、right/答對，還原成 0/0，明明數字就寫在那裡；最近牌組寫成 {牌組: true} 對照表，或寫在最近使用/最近牌組下面，也會整包被丟掉。現在三種在手機和桌面都完整還原，寫壞的正式欄位照樣讓旁邊好的那個接手，一般備份不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.601] - 2026-12-31

v3.10.601 — Backup re-checked, the plan reminder switch and its once-a-day stamp ride in the backup (plain words): the phone's notify switch (開啟 App 時通知提醒) and the day it last reminded were never written into a phone backup, so restoring one silently turned notifications back off and the reminder fired again the same day, beside the study plan that plainly travelled. Both now ride in settings as plan_notify / plan_reminded_date, the switch under planNotify / 通知提醒 reads as the same switch, a junk canonical switch no longer blocks a good twin, and restore keeps the later stamp so a reminder already shown today stays shown, on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 備份再檢查、計畫提醒開關和它一天一次的日期跟著備份走（白話）：以前手機的通知提醒開關（開啟 App 時通知提醒）和上次提醒的日期根本沒寫進手機備份，還原後通知默默被關掉、提醒同一天又跳一次，明明學習計畫有跟著走。現在兩個都寫進設定（plan_notify／plan_reminded_date），開關寫 planNotify／通知提醒也讀成同一個開關，寫壞的開關不再擋住旁邊好的那個，還原保留較晚的日期、今天已經提醒過就不再提醒，手機和桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.600] - 2026-12-31

v3.10.600 — Share re-checked, the image list a pack carries stops at the same limit the importer keeps and says when it was cut (plain words): making a pack listed every photo reference with no limit and no word about it — a deck whose cards referenced 30,000 photos shipped 30,000 image notes with truncated false, and the importer then silently kept 20,000; a 5,000-character photo description or file path likewise shipped whole from the maker and from a pack with no image list, although a listed note was already capped at 500 / 2,000 characters, and a 100,000-character exported-at, app-version or image note rode into the preview whole. Now phone and desktop cap the made and derived image lists at 20,000 notes, cap each description and path the same way a listed note is capped, cap the pack metadata, and mark the pack truncated whenever any of that cuts — the card text itself is untouched, and an ordinary pack is byte-for-byte the same. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 分享再檢查、分享包帶的圖片清單停在匯入端保留的同一個上限、截斷會明說（白話）：以前做分享包會把每個照片引用全部列出來、沒有上限也不講——卡片引用 30,000 張照片的牌組做出 30,000 個圖片註記、還寫著沒有截斷，匯入端再默默只留 20,000 個；5,000 字的照片說明或檔案路徑也一樣，從做包端和沒有圖片清單的分享包都整段送出，明明列好的註記早就上限 500／2,000 字，100,000 字的匯出時間、App 版號或圖片說明也整段進到預覽裡。現在手機和桌面把做出的和推導的圖片清單都上限 20,000 個註記，每個說明和路徑跟列好的註記用同一個上限，分享包的附加資訊也封頂，只要有任何一處被截就標明已截斷——卡片文字本身不動，一般分享包跟以前一模一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.599] - 2026-12-31

v3.10.599 — Print re-checked, a phone-number / place / file link keeps its destination on paper and a hint of pure markup prints no empty line (plain words): only http/https/mailto become anchors, so [call](tel:+886…), [map](geo:…), an ftp or relative file link and a #anchor printed as the bare label and the number, place or file the card pointed at was lost on the sheet, the same loss already fixed for web addresses; and a hint written as markup around nothing (bold or code around a space) still printed an empty Hint line because the HTML string was not empty. Contact, place and file destinations now print in plain parentheses after the label on phone and desktop (tel/sms/geo without the scheme word, like mailto), once after the whole label even when it carries bold words or a photo, a label that already is the number is not repeated, a dangerous scheme (javascript:/data:/file:) still never shows, and the hint line follows the same visible test as a card side. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 列印再檢查、電話／地點／檔案連結在紙上保留目的地、只有標記的提示不印空行（白話）：以前只有 http/https/mailto 會變成連結，所以 [call](tel:+886…)、[map](geo:…)、ftp 或相對路徑的檔案連結、#錨點都只印標籤，卡片指的號碼、地點或檔案在紙上就不見了，跟以前修過的網址遺失一樣；提示如果寫成標記包著空白（粗體或程式碼包著一個空格），也還會印一行空的提示，因為 HTML 字串不是空的。現在手機和桌面都會把聯絡、地點和檔案目的地印在標籤後面的括號裡（tel/sms/geo 不寫 scheme 字、跟 mailto 一樣），標籤裡有粗體字或照片也只印一次，標籤本身就是號碼時不重複，危險的 scheme（javascript:/data:/file:）照樣不顯示，提示行也跟卡片那一面用同一個看不看得到的判斷。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.598] - 2026-12-31

v3.10.598 — Export re-checked, a cloze card exported to CSV or Anki stays a cloze card (plain words): a cloze card is stored as "[...] is capital" plus the answer "Paris"; Markdown and share export restore the {{...}} form, but CSV and Anki wrote [...] verbatim, so the card came back as a plain card whose question literally contains [...] and the cloze was lost. CSV and Anki now restore {{...}} the same way on phone and desktop, a plain card's literal [...] stays literal, an ambiguous multi-blank card stays exactly as given, and an answer that is exactly the cloze contents joined ("Paris; Lyon") is no longer stuffed into the hint on the way back in. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯出再檢查、克漏字卡匯出 CSV 或 Anki 還是克漏字卡（白話）：克漏字卡存的是「[...] is capital」加答案「Paris」；Markdown 和分享包匯出會還原成 {{...}}，但 CSV 和 Anki 以前原樣寫 [...]，匯回來就變成一般卡、題目裡真的有 [...]，克漏字就不見了。現在手機和桌面匯出 CSV、Anki 都一樣還原 {{...}}，一般卡裡真的寫 [...] 照樣是原文，分不清的多格克漏字照樣不動；答案剛好是克漏字內容接起來（「Paris; Lyon」）時，匯回來也不再被塞進提示。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.597] - 2026-12-31

v3.10.597 — Import re-checked, a quoted Anki directive value and a #columns list written with \t read the same (plain words): #separator:"tab", #html:'false' and #tags column:"3" failed the exact-token check, so the directive became a card and the file imported nothing; #tags:"fruit food" kept its quotes in the tags, #columns:"Front,Back,Tags" lost the tags column, and #columns:Front\tBack read as one unknown column although the separator value already read \t. One matching pair of quotes around the whole directive value now comes off and the columns list splits on \t too, on phone and desktop; a directive-looking card whose value runs on into the answer stays data, and plain directives are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯入再檢查、Anki 指令值加引號和 #columns 用 \t 寫都讀得懂（白話）：以前 #separator:"tab"、#html:'false'、#tags column:"3" 過不了精確檢查，指令就變成一張卡、整份檔案匯入零張；#tags:"fruit food" 的標籤還帶著引號，#columns:"Front,Back,Tags" 掉了標籤欄，#columns:Front\tBack 讀成一個不認識的欄位，明明分隔符號的值早就認得 \t。現在手機和桌面都會拿掉指令值外面一對相配的引號，欄位清單也認 \t 分隔；長得像指令、值一路連到答案的卡照樣是資料，普通指令不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.596] - 2026-12-31

v3.10.596 — Search re-checked, a Greek letter reads as the name typed for it and plus-minus and degrees read as typed (plain words): pi already read as pi, but alpha found nothing on an alpha card, theta nothing on the angle card, and omega nothing on the resistance card, although nobody types Greek letters on a plain keyboard; +-5 also found nothing on a plus-minus card and 25 deg C nothing on a 25 degrees card. Greek letters now fold to their typed names (alpha, beta, theta, lambda, mu, sigma, omega and the rest) on phone and desktop, plus-minus reads as +- and the degree sign as deg, so 25 deg C and 25degc both find the card; typing the Greek letter itself still finds it, and ordinary words are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、希臘字母照英文名找得到、正負號和度數照鍵盤打法（白話）：以前 pi 讀成 pi，但打 alpha 找不到 alpha 那張卡、theta 找不到角度那張、omega 找不到電阻那張，明明一般鍵盤打不出希臘字母；打 +-5 也找不到正負號那張、25 deg C 找不到 25 度那張。現在手機和桌面都把希臘字母讀成英文名（alpha、beta、theta、lambda、mu、sigma、omega 等），正負號讀成 +-、度數符號讀成 deg，25 deg C 和 25degc 都找得到；直接打希臘字母照樣找得到，一般單字不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.595] - 2026-12-31

v3.10.595 — Shortcuts/gestures re-checked, desktop chords belong to the system and a dragged finger does not move the quick-search pick (plain words): on desktop a bare Escape binding matches every chord, so Ctrl/Alt+Escape (Start menu, window switching) also closed the sheet behind it; search and card-browser result navigation swallowed Shift/Ctrl/Alt+Arrow/Page/Home/End instead of leaving them to the query field or the OS; Ctrl+Enter in the new-card answer saved the card although every other confirm field is plain Enter only; and a middle-button chord mid-press still let a button or switch activate on release, unlike the right-button chord. On the phone, touch-scrolling the quick-search list dragged the highlighted row along under the finger, so Enter could run a row only scrolled past. Escape now closes only plain or with Shift, result navigation is the plain key (Shift alone still extends the browser selection, Ctrl+Home/End still jump), new-card Enter is plain only, a middle chord cancels the press, and quick-search hover follows a free pointer only. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 快捷鍵／手勢再檢查、桌面組合鍵歸系統、拖著的手指不移動快速搜尋的選擇（白話）：以前桌面只綁 Escape、任何組合鍵都算，Ctrl/Alt+Escape（開始功能表、切換視窗）會順便把後面的彈窗關掉；搜尋和卡片瀏覽的結果導覽會吞掉 Shift/Ctrl/Alt+方向鍵／換頁／Home／End，不留給查詢欄位或系統；新增卡片答案欄按 Ctrl+Enter 會存卡，明明其他確認欄位都只認普通 Enter；按住按鈕或開關時再按中鍵，釋放照樣作用，不像右鍵組合會取消。手機上用手指捲動快速搜尋清單時，高亮那一行會跟著手指跑，Enter 可能執行到只是捲過去的那一行。現在 Escape 只認普通鍵或加 Shift，結果導覽只認普通鍵（Shift 單獨按照樣擴大瀏覽器選取，Ctrl+Home/End 照樣跳到頭尾），新增卡片只認普通 Enter，中鍵組合會取消按壓，快速搜尋的高亮只跟著沒按住的指標走。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.594] - 2026-12-31

v3.10.594 — Desktop parity re-checked, every count knob reads the same number on phone and desktop (plain words): the Learn queue limit, Learn target, typed queue, Match pairs, preview limits, spell reveals and Blocks lives each healed junk their own way on the phone — a junk limit emptied the Learn queue, a junk target was NaN so no card could ever be mastered, true read as 1, "٣" and "1_0" were junk beside the 3 and 10 desktop read, and 999 target/lives stayed 999 beside the desktop 100/99 clamp, while "＋３" was junk on desktop beside the 3 it plainly says. One shared plain-integer count clean now reads them all: junk, blank and bool fall back to the default, other-script and full-width digits and 1_0 read as the number, floats truncate, and the result clamps the same on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面 parity 再檢查、每個計數旋鈕手機桌面讀成同一個數（白話）：以前學習佇列上限、學習目標、打字佇列、配對組數、預覽上限、拼字提示和方塊生命，手機遇到寫壞的值各修各的——上限寫壞學習佇列就變空的、目標寫壞變 NaN 永遠精熟不了、true 讀成 1、「٣」和「1_0」在桌面是 3 和 10、手機卻當寫壞，目標和生命寫 999 手機照樣 999、桌面卻夾在 100／99，「＋３」在桌面又被當寫壞、明明就是 3。現在全部共用同一個 plain 整數計數清理：寫壞、空白和布林回到預設，其他文字數字、全形數字和 1_0 照讀，小數截斷，夾限手機桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.593] - 2026-12-31

v3.10.593 — Copy re-checked, the terminal report says hard cards in plain words and one day left reads as one (plain words): the statistics report still called hard cards "Leeches" and explained them with "wrong >= 4 or ease <= 1.6", mastered cards with "reps >= 3 and accuracy >= 80%", and the --leeches-only help said the same, although the app itself dropped that jargon long ago; the study-plan printout said "1 days left" beside the one day it meant; an import that kept only the first card would have said "only the first 1 were imported"; and the README said four modes and then listed five rows without saying the fifth is the normal home flashcard practice. The report and help now say hard cards, wrong at least 4 times or very hard to remember, and right at least 3 times and at least 80% right; one day left reads as one day, the first card was imported, and the README names the home practice beside the four focused modes, on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 文案再檢查、終端機報告用白話說困難卡、剩一天就讀一天（白話）：以前統計報告還把困難卡叫「Leeches」，說明寫「wrong >= 4 or ease <= 1.6」，已精熟寫「reps >= 3 and accuracy >= 80%」，--leeches-only 的說明也一樣，明明 App 本身早就不用這種術語了；學習計畫印出來剩一天時寫「1 days left」；匯入只留下第一張時會說「only the first 1 were imported」；README 說四個模式、表格卻列五列，也沒講第五列是首頁的一般字卡練習。現在報告和說明都說困難卡、答錯至少 4 次或很難記住、答對至少 3 次而且至少八成答對；剩一天讀一天、第一張用 was，README 也把首頁練習和四個專注模式講清楚，手機和桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.592] - 2026-12-31

v3.10.592 — Performance re-checked, the deck list indexes your progress once and plain tags and cells skip the full clean (plain words): opening the deck sheet summarised every deck, and each summary re-indexed every progress record for look-alike spellings, so 20 decks over 10,000 records indexed the same map 20 times (about 90ms locally, more on a phone) before the sheet could show; the statistics page built the same index twice for its dashboard and forecast; a card never missed (wrong=0) or with no due day folded every unknown field name — "favorite" rebuilt character by character — on every whole-deck sweep although it cannot spell right/wrong/reps/due; and CSV export ran its line-separator substitution and the full tag clean (five passes) on every cell and tag although almost none carry a separator and "math" / "node.js" cannot change. One shared index now serves the header, every deck row and the folder editor (deck summaries about 90ms to 16ms locally), statistics builds it once, only field names that can start the wanted name fold, and plain tags/cells take the fast path (10,000-card CSV export about 138ms to 75ms on desktop, 56ms to 38ms on the phone, locally), with identical results — look-alike spellings (Wrong, full-width, padded) still read exactly as before. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 效能再檢查、牌組清單只索引一次進度、一般標籤和儲存格不用完整清理（白話）：以前打開牌組清單要逐副算摘要，每副都把全部進度紀錄重新索引一次看有沒有長得像的寫法，20 副牌組、10,000 筆紀錄就把同一份資料索引 20 次（本地約 90ms，手機上更久）清單才出得來；統計頁的儀表板和到期預測也各建一次同一份索引；從沒答錯的卡（wrong=0）或沒有到期日的卡，每次整副掃描都把每個不認識的欄位名逐字折疊一次——明明 "favorite" 不可能拼成 right／wrong／reps／due；CSV 匯出也對每個儲存格跑換行分隔符號替換、對每個標籤跑完整清理（五道程序），明明幾乎沒有儲存格帶分隔符號、"math"／"node.js" 也不會變。現在標題、每一列牌組和資料夾編輯共用同一份索引（牌組摘要本地約 90ms 降到 16ms），統計頁只建一次，只有開頭對得上的欄位名才折疊，一般標籤和儲存格走快速路徑（10,000 張卡 CSV 匯出桌面本地約 138ms 降到 75ms、手機 56ms 降到 38ms），結果完全一樣——長得像的寫法（Wrong、全形、多了空格）照樣讀得到。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.591] - 2026-12-31

v3.10.591 — Accessibility re-checked, a finished game hands focus to Restart and the warning banner waits while you use it (plain words): finishing the typing sprint or the blocks game disabled the input your keyboard focus was in, so focus fell to the page and Tab restarted from the top; the runtime warning banner auto-dismissed after 12 seconds even while focus was on its Reload/Dismiss buttons or the pointer was over it; quick search said its list was collapsed while the list was on screen, its no-match message was a plain paragraph inside the listbox, and its active-row pointer sat empty; and the sprint clock never announced the last 10 seconds the way the exam does. Focus now lands on Restart, the banner pauses while you are using it and resumes with the time left, quick search reports expanded with a disabled no-match option and no empty pointer, and the sprint announces its last 10 seconds once. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 無障礙再檢查、遊戲結束焦點交給再來一局、警告橫幅等你用完（白話）：以前打字競速或方塊遊戲結束時，會把鍵盤焦點所在的輸入框停用，焦點就掉回頁面，Tab 要從頭開始；執行錯誤的警告橫幅就算焦點在它的重新載入／知道了按鈕上、或滑鼠停在上面，12 秒到照樣消失；快速搜尋明明清單開著卻說自己是收起的，沒有符合的那一行是清單裡的一段普通文字，目前選到哪一行的指標還空著；打字競速的時鐘也不像考試那樣播報最後 10 秒。現在焦點會落到再來一局，橫幅在你使用時暫停、離開後用剩下的時間繼續，快速搜尋會正確說清單開著、沒有符合是停用的選項、指標不留空，打字競速最後 10 秒會播報一次。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.590] - 2026-12-31

v3.10.590 — PWA update re-checked, offline files survive the update and a rate-limit keeps the cached copy (plain words): runtime files (deck images, data) lived in the versioned shell cache, and activate deleted every older cache whole once the new shell was complete, so each update silently threw away every offline file and the next offline open had placeholders where the photos had been; a 429 for a runtime file replaced its cached copy with the error, a Vary header listing * among other fields was stored although the Cache API forbids it, and a desktop PWA window regaining focus never re-checked. Runtime entries now copy forward before the old cache goes (newest first, the 64 cap and no-store rule kept, a source whose copy fails is kept, a newer cache untouched), transient 408/425/429 answers fall back to the cached copy while a plain 404 still reads as gone, Vary:* in any spelling is never stored, and focus counts as returning. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). PWA 更新再檢查、離線檔案跟著更新留下來、被限流時留得住快取那份（白話）：以前牌組圖片、資料這類檔案跟程式殼放在同一個照版本命名的快取裡，新版殼完整後啟用時會把舊快取整包刪掉，所以每次更新都默默把所有離線檔案丟掉，下次離線打開照片就變成預留位置；檔案被回 429 時還會用錯誤換掉快取裡那份，Vary 寫成「Accept, *」這種清單也會被存進去、明明快取規則不准，桌面 PWA 視窗重新取得焦點也不會再檢查。現在舊快取刪除前會先把檔案複製過來（新的先、64 個上限和 no-store 規則照舊、複製失敗的來源保留、更新中的新版快取不碰），408／425／429 這種暫時性的回答會用快取裡那份、普通的 404 照樣讀成不見了，Vary:* 不管怎麼寫都不存，視窗取得焦點也算回來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.589] - 2026-12-31

v3.10.589 — Cross-tab sync re-checked, the active deck follows the deck itself and a structured setting keeps both sides' fields (plain words): the active deck was compared by its position number, so deleting a deck before it in this tab shifted every position and the other tab's switch landed on the next deck over, and reordering decks here moved the number with the same deck and swallowed the other tab's switch whole; a structured extra setting both sides changed also landed whole from this side, losing the other side's field, unlike cards, folders, covers and plans. The active deck now merges by deck identity (this tab only wins when it really switched decks; both switching keeps the pending local pick), and a structured setting merges per field on phone and desktop, fields unioning when both sides made it. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 跨分頁同步再檢查、目前牌組跟著牌組本身走、結構化設定兩邊的欄位都保留（白話）：以前目前牌組是用位置編號比的，在這個分頁刪掉它前面的一副牌組，位置全部往前移，另一個分頁切換的牌組就落到旁邊那副；這邊重新排牌組順序時編號跟著同一副牌組走，另一個分頁的切換就整個被吞掉；兩邊都改到的結構化額外設定也會整包用這邊的，另一邊改的欄位就不見，不像卡片、資料夾、封面和計畫那樣逐欄合併。現在目前牌組照牌組本身合併（這個分頁真的有切換才算這邊贏，兩邊都切換時保留這邊待送出的選擇），結構化設定在手機和桌面都逐欄合併，兩邊都新建時欄位取聯集。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.588] - 2026-12-31

v3.10.588 — Restore re-checked, the active deck named by name restores onto that deck and a same deck with stray spaces is not copied (plain words): a backup whose active_deck named the deck ("動物", its id, or an {id}/{name} object) restored onto deck 0 beside the name that plainly says which, on phone and desktop; merging the same deck whose cards carried stray spaces around question/answer/hint renamed it into a second copy on the phone although desktop recognised it; and a sprint/blocks best written as text ("12") was deleted or never healed on the phone while desktop and match bests restored it. Named active decks restore onto that deck (a junk name still falls through to a good twin), stray-space twins are skipped as the same deck, and text bests restore as numbers. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 還原再檢查、目前牌組用名字寫就回到那副、同副牌組多了空格不複製（白話）：備份裡的目前牌組如果用牌組名字、編號或 {id}/{name} 寫，以前手機和桌面都回到第一副，明明名字就寫在那裡；合併還原同一副牌組時，卡片題目／答案／提示多了前後空格，手機會改名成第二副，桌面卻認得是同一副；打字競速／方塊最佳成績寫成文字（"12"）時，手機會刪掉或不讀，桌面和配對最佳卻讀得到。現在用名字寫的目前牌組回到那副（寫錯的名字照樣讓好的備用值接手），多了空格的同副牌組照樣認成同一副略過，文字寫的最佳成績照樣讀成數字。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.587] - 2026-12-31

v3.10.587 — Local photo making re-checked, normal text cards only and no image strip pretending to be one (plain words): a real-device screenshot still showed an image strip tagged #AUTO, because phones without TextDetector fell through to ink-band crops. Local making now reads the words in the photo into plain question/answer text cards exactly like a normal card, with no auto tag; when this device cannot read words in the photo it makes no card and says so plainly (try a clearer photo, Gemini, or box the answer yourself), instead of an image strip. A typed question and answer still make one normal text card, and a legacy auto tag never shows as #AUTO again, on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 本機做卡再檢查、只做跟一般卡片一樣的文字卡、不拿圖片條冒充（白話）：真機截圖還是圖片條加 #AUTO，因為沒有 TextDetector 的手機會掉進墨跡條裁切。現在本機做卡只把照片裡讀到的文字做成一般題目／答案文字卡，不掛 auto 標籤；這台裝置讀不到照片裡的文字時就不做卡、直接講清楚（換清楚一點的照片、改用 Gemini、或自己框答案），不再拿圖片條冒充。自己打好的題目和答案照樣做成一張一般文字卡，舊卡的 auto 標籤也不再顯示成 #AUTO，手機和桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.586] - 2026-12-31

v3.10.586 — Backup re-checked, settings written as key/value entries and decks written as a name map restore whole (plain words): a backup whose settings were a list of {"key": "theme", "value": "dark"} entries (or [["theme", "dark"]] pairs) restored as settings literally named key and value, or not at all; and decks written as a name map lost cards — {"食物": [cards]} was skipped whole, while {"食物": {"cards": [...]}} kept the name only as an id and restored as a deck literally named "Deck". Settings entries and pairs now read as the settings they name, a name-map deck keeps its cards under that name, and a secret written as a key/value entry still stays on the device, on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 備份再檢查、設定寫成 key/value 條目、牌組寫成名稱對照表都完整還原（白話）：以前備份裡的設定如果寫成 {"key": "theme", "value": "dark"} 這種條目清單（或 [["theme", "dark"]] 這種配對），還原後會變成真的叫 key 和 value 的設定，或整個不見；牌組寫成名稱對照表也會掉卡——{"食物": [卡片]} 整副被略過，{"食物": {"cards": [...]}} 只把名字當編號、還原成一副真的叫「Deck」的牌組。現在設定條目和配對都照它寫的名字讀，名稱對照表的牌組照那個名字保留卡片，寫成 key/value 條目的密鑰照樣留在裝置上，手機和桌面都一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.585] - 2026-12-31

v3.10.585 — Share re-checked, a titled photo is listed in the pack and a parenthesised file name stays whole (plain words): a phone-made share pack read card photos with a simpler pattern than the renderer, so ![cat](assets/cat.png "title") listed no image at all and the share message warned about nothing, while ![dog](assets/dog(1).png) was listed as assets/dog(1 — a file that does not exist for the recipient to place. Share image notes now read the same image grammar as the card itself on phone and desktop, in the maker, the import preview and the share message; and image notes derived from card text on import cap at the same 20,000 as listed notes and say the pack was truncated, instead of previewing 24,000 on desktop and stopping silently at 20,000 on the phone. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 分享再檢查、有標題的照片會列進分享包、括號檔名保持完整（白話）：以前手機做分享包時讀卡片照片用的規則比顯示卡片時簡單，所以 ![cat](assets/cat.png "title") 這種有標題的照片完全沒列進圖片清單，分享訊息也沒警告；![dog](assets/dog(1).png) 則被列成 assets/dog(1——一個不存在的檔案，收到的人無從放起。現在手機和桌面在做分享包、匯入預覽和分享訊息時，圖片清單都照卡片本身的讀法讀；匯入時從卡片文字推導的圖片清單也跟列好的清單一樣上限 20,000 個、並會明說已截斷，不再桌面預覽 24,000 個、手機默默停在 20,000 個。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.584] - 2026-12-31

v3.10.584 — Print re-checked, a photo or bold words inside a link print as the link and its address shows once (plain words): a card written [![cat](assets/cat.png)](https://…) or a bold docs label printed as literal syntax on the desktop sheet while the phone rendered the linked photo and the bold label, and the linked-image warning counted a photo that never printed; a bold address label also repeated the address after it. The desktop now parses the link label itself (photo, bold, italic, code — a bracket inside code is code, a nested link stays literal), adjacent pieces of one link merge on paper so the address shows once, and a tag stored as "# #food" prints #food instead of ##food on phone and desktop. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 列印再檢查、連結裡的照片或粗體字照樣印成連結、網址只出現一次（白話）：卡片寫 [![cat](assets/cat.png)](https://…) 或 [**docs**](https://…) 時，桌面列印版以前印成一串原文符號，手機卻正常顯示連結照片和粗體標籤，圖片警告還把沒印出來的照片算進去；粗體的網址標籤後面還會把網址再印一次。現在桌面會把連結標籤本身讀懂（照片、粗體、斜體、程式碼——程式碼裡的括號是程式碼，連結裡的連結照樣是原文），同一個連結在紙上合併成一個、網址只出現一次，標籤存成「# #food」時手機桌面都印 #food、不再印 ##food。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.583] - 2026-12-31

v3.10.583 — Export re-checked, an Anki question starting with # stays a card and the file says how to read it (plain words): Anki ignores every line starting with # (a comment, or a #key:value header at the top), so a question starting "#fruit" or "#separator:comma" vanished in Anki although CardMark re-import read it back — only the #columns: spelling was escaped before. The Anki export also carried no headers, so Anki guessed the separator and, with Allow HTML off, showed <br> and entities literally instead of the line breaks and characters they stand for. The question's leading # / ＃ is now entity-escaped on phone and desktop (Anki renders it as #, import restores it exactly, an answer's # stays literal), and the file starts with #separator:tab and #html:true headers. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯出再檢查、Anki 題目用 # 開頭還是卡片、檔案自己講明怎麼讀（白話）：Anki 會忽略所有用 # 開頭的行（註解，或檔案最上面的 #key:value 表頭），所以題目用「#fruit」或「#separator:comma」開頭時，進 Anki 整張卡就不見了，雖然 CardMark 自己匯回來讀得到——以前只有 #columns: 那種寫法有跳脫。Anki 匯出以前也沒有表頭，Anki 要自己猜分隔符號，Allow HTML 沒開時還會把 <br> 和實體原樣顯示出來，不會變成它們代表的換行和字元。現在手機和桌面都會把題目開頭的 #／＃ 寫成實體（Anki 顯示成 #、匯入照原樣還原，答案裡的 # 照樣是原文），檔案開頭也加上 #separator:tab 和 #html:true 表頭。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.582] - 2026-12-31

v3.10.582 — Import re-checked, a separator inside quotes is card text and a named separator reads its full-width twin (plain words): a semicolon file whose quoted questions contain commas (or a comma file whose quoted questions contain tabs) imported zero cards, every row skipped as an empty answer, because the quoted separator stopped separator detection; Excel's sep line quoted or spelled out (sep=";" / sep=tab) became a fake card; and picking colon/comma for pasted cards typed with a Chinese IME (apple：蘋果) skipped every card. Separators are now judged outside quotes, the sep line reads quoted and spelled-out values, and a named separator also splits on its full-width twin while a custom separator stays literal. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯入再檢查、引號裡的分隔符號是卡片文字、選好的分隔符號也認全形（白話）：以前分號檔案只要引號裡的題目有逗號（或逗號檔案引號裡有定位鍵），整份匯入零張、每一列都被說答案是空的；sep 那一行加引號或寫成 sep=tab 會變成假卡；貼上用中文輸入法打的卡（apple：蘋果）選冒號也全部被略過。現在分隔符號只看引號外面的，sep 那一行加引號或寫文字都讀得懂，選好的分隔符號也認全形寫法，自己打的自訂分隔符號照舊不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.581] - 2026-12-31

v3.10.581 — Search re-checked, math symbols read as the keys typed for them and a long query still answers (plain words): a card written 3×4 / 12÷3 / a≤b / √9 / π could not be found from a plain keyboard — 3x4, 3*4, 12/3, a<=b, sqrt9 and pi all found nothing — and the typed spelling did not find the symbol card either; a pasted query of thousands of matching words also blew the desktop recursion limit and crashed the search instead of answering it, and repeated words counted again and again on the phone. Math symbols now fold to the keys typed for them on phone and desktop (a middle dot between CJK names is not multiplication), the matcher walks reachable positions instead of recursing, and repeated words count once everywhere. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、數學符號照鍵盤打的樣子找得到、再長的查詢也答得出來（白話）：以前卡片寫 3×4／12÷3／a≤b／√9／π，用普通鍵盤打 3x4、3*4、12/3、a<=b、sqrt9、pi 全部找不到，打好的寫法也找不到符號那張卡；貼上幾千個都對得上的字查詢時，桌面還會爆掉遞迴上限、搜尋直接出錯而不是回答，手機上重複的字還會重複算。現在數學符號在手機和桌面都照鍵盤打的樣子讀（中文名字中間的點不是乘號），比對改成一步一步走、不再遞迴，重複的字到處都只算一次。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.580] - 2026-12-31

v3.10.580 — Shortcuts and gestures re-checked, chords belong to the system everywhere (plain words): Ctrl/Alt/Meta+drag on the card, a sheet, a page edge or the photo canvas still graded, closed, popped back or drew a mark, although those chords are the system/browser gesture (Ctrl+click menu, Alt+drag window move); pressing Ctrl mid-drag also kept the swipe live. The deck-cover colour/icon radios were the one list still swallowing Ctrl/Shift+Arrow as a pick, and an open sheet swallowed Ctrl+Tab as focus wrap instead of letting the browser switch tabs. Chorded gestures now never start and chord away mid-drag, cover radios take the plain key only like every other list, and only plain Tab / Shift+Tab trap focus. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 快捷鍵／手勢再檢查、組合鍵到處都歸系統（白話）：以前在卡片、彈窗、頁面邊緣或照片畫布上按住 Ctrl／Alt／Meta 拖，照樣會評分、關閉、返回或畫標記，明明那些組合是系統／瀏覽器的手勢（Ctrl+點擊選單、Alt+拖移動視窗）；拖到一半按下 Ctrl，滑卡也還活著。牌組封面的顏色／圖示也是唯一還把 Ctrl／Shift+方向鍵吞成選擇的清單，彈窗開著時 Ctrl+Tab 還被吞成焦點繞圈、不讓瀏覽器切分頁。現在組合鍵手勢不會開始、拖到一半按組合鍵就取消，封面選擇跟其他清單一樣只認普通鍵，焦點只攔普通 Tab 和 Shift+Tab。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.579] - 2026-12-31

v3.10.579 — Desktop parity re-checked, the test count reads the same on phone and desktop (plain words): typing the question count with full-width digits ("３０") gave 30 questions on desktop but silently fell back to 20 on the phone, while "30abc" or "30.5" gave 20 on desktop and 30 on the phone; sprint seconds split the same way, and a junk question-type list crashed the phone cleaner while desktop read it as nothing picked. Counts and seconds now read as one plain integer spelling on both ends ("30題" / "90秒" included, junk falls back to the default on both), and junk kinds read as nothing picked everywhere. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面 parity 再檢查、測驗題數手機桌面讀成同一個數（白話）：題數用全形數字打「３０」，桌面是 30 題、手機卻默默變回 20 題；打「30abc」或「30.5」，桌面變 20、手機卻讀成 30；打字競速的秒數也一樣兩邊讀法不同，題型清單寫壞時手機還會直接出錯、桌面卻讀成沒選。現在題數和秒數兩邊都照同一種整數寫法讀（「30題」「90秒」也算，寫壞的兩邊都回到預設），題型寫壞兩邊都讀成沒選。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.578] - 2026-12-31

v3.10.578 — Copy re-checked, two cards read as two cards and one file contains (plain words): only the singular side read its count, so two plain cards, files and image references still showed as "2 card(s)", "2 file(s)" and "2 image reference(s)" on phone and desktop, "Loaded 1 file, but they contain no cards" kept the plural verb, the auto hint said "1 characters", and the terminal still printed a "1 day(s)" streak, "Next review in 1 day(s)" and help for "Markdown deck file(s) or directorie(s)". Bracketed count copy now reads as the plural it shows, the empty-deck verb agrees with its file count, and the hint, streak, next-review line and help read plainly. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 文案再檢查、兩張卡就讀成兩張卡、一個檔案用單數動詞（白話）：以前只有單數那邊照數量讀，所以明明是兩張卡、兩個檔案、兩個圖片引用，手機和桌面還是寫「2 card(s)」「2 file(s)」「2 image reference(s)」；「Loaded 1 file, but they contain no cards」明明只有一個檔案還用複數動詞；自動提示寫「1 characters」；終端機還印「1 day(s)」連續天數、「Next review in 1 day(s)」和「Markdown deck file(s) or directorie(s)」的說明。現在括號寫法照顯示的數量讀成複數，空牌組的動詞跟檔案數一致，提示、連續天數、下次複習和說明都照白話讀。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.577] - 2026-12-31

v3.10.577 — Performance re-checked, plain words stop taking the exotic-script detour (plain words): the first search over a big deck folded every card through every script rule — accents, katakana, Hebrew and Arabic marks, other-script digits, fractions, dates — even when the card was plain English and Chinese that none of those rules can touch, so a 10,000-card deck paid about 290ms on desktop and 260ms on the phone before the first result. Plain text now folds by case alone on phone and desktop (first search about 84ms and 50ms locally); anything with an accent, a joining hyphen, a fraction or another script still takes the full fold, with identical results. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 效能再檢查、一般文字不再繞異國文字的遠路（白話）：以前大牌組第一次搜尋，每張卡都要跑完所有文字規則——重音、片假名、希伯來和阿拉伯記號、其他文字的數字、分數、日期——明明卡片就是一般英文和中文，那些規則根本碰不到它，一萬張卡桌面要等約 290ms、手機約 260ms 才看到第一個結果。現在一般文字在手機和桌面只做大小寫折疊（第一次搜尋本地約 84ms 和 50ms）；有重音、連字號、分數或其他文字的，照樣完整折疊，結果完全一樣。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.576] - 2026-12-31

v3.10.576 — Accessibility re-checked, an Undo toast waits while you are on it and links say they open a new tab (plain words): a toast with a button (Undo / Update now) used to vanish on its timer even while keyboard focus was on its button or the pointer was over it, so focus fell back to the page and the action was gone before it could be used; a link on a card opened a new tab with no warning, and an e-mail link opened a blank tab as well; the week and forecast columns were named as one fact for a screen reader but their count and weekday were still read again as loose fragments; and the photo editor announced the same preview image twice, once for the picture and once for the drawing canvas over it. The toast countdown now pauses while focus or the pointer is inside it and resumes with the time left, card links say they open in a new tab and e-mail links stay in place, chart columns read once, and the preview image is named once. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 無障礙再檢查、復原提示等你用完、連結會說開新分頁（白話）：以前有按鈕的提示（復原／現在更新）就算鍵盤焦點已經在按鈕上、或滑鼠正停在上面，時間到照樣消失，焦點掉回頁面、還沒按到就沒了；卡片上的連結開新分頁完全沒提醒，電子郵件連結還會多開一個空白分頁；統計的每週與預測柱子明明已經用一句話講完，裡面的數字和星期還會再被讀一次、變成散掉的片段；照片編輯器同一張預覽圖會被讀兩次，一次是圖片本身、一次是蓋在上面的繪圖層。現在提示的倒數在焦點或滑鼠停在上面時會暫停、離開後用剩下的時間繼續，卡片連結會說在新分頁開啟、電子郵件連結不開空白分頁，圖表柱子只讀一次，預覽圖也只講一次。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.575] - 2026-12-31

v3.10.575 — PWA update re-checked, the hourly check runs hourly and a server error keeps the cached app (plain words): the foreground timer ticked exactly one hour after start but the last-check stamp lands when registration finishes, a moment later, so every tick fell just short of due and the update check slipped a whole extra hour; a worker another tab had already set installing fired no updatefound on this page, and an update that finished in another tab left this registration waiting in silence, so the new version was never announced here; a server error during a deploy replaced the app with the error page although a complete shell was cached, an evicted shell asset 404ed although the previous cache held it, and a runtime file answered 500 instead of its cached copy; and a response the server marked no-store or private was stored in the runtime cache to be served offline later. The timer now polls every five minutes with the hourly throttle unchanged, an installing or waiting worker is announced however it was found, a shell/navigation error (or a 500 for a runtime file) falls back to the cached copy while a plain 404 still reads as gone, and no-store/private/Vary:* responses are never stored. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). PWA 更新再檢查、每小時檢查真的每小時跑、伺服器出錯時留得住快取裡的程式（白話）：以前前景計時器在開始後剛好一小時跳一次，可是上次檢查的時間是註冊完成時才寫的、晚了那麼一下，所以每次跳都剛好差一點點沒到期，更新檢查就整整多拖一小時；另一個分頁已經開始安裝的新版，在這個頁面不會觸發 updatefound，另一個分頁裝完的新版也讓這個頁面默默等著、完全不通知，新版本在這裡永遠不會被宣布；部署時伺服器回錯誤，明明快取裡有完整的程式，卻被錯誤頁換掉，被擠掉的殼檔案明明上一版快取裡有、卻回 404，其他檔案回 500 也不用快取裡那份；伺服器標明 no-store 或 private 的回應還被存進快取、之後離線再拿出來。 現在計時器每五分鐘看一次、每小時的節流不變，安裝中或等著的新版不管怎麼被發現都會通知，殼或導覽出錯（其他檔案回 500）會用快取裡那份，普通的 404 照樣讀成不見了，no-store／private／Vary:* 的回應永遠不存。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.574] - 2026-12-31

v3.10.574 — Cross-tab sync re-checked, a reset best stays reset and both halves of a cover made in both tabs stay (plain words): bests merged by max/min against the other tab's copy, so a best this tab had just reset (or a restore had removed) came back whenever the other tab saved anything, even with its best untouched; a deck cover or study plan made in both tabs kept only one side whole, so a colour picked here vanished beside an icon picked there and a quota set there vanished beside a date set here; a pending change to an unknown extra setting silently reverted; and a pending restore that only reordered decks, cards or folders lost its order to the other tab's unrelated save. Bests and unknown settings now merge three-way against the last-saved base like everything else (only when both tabs changed a best does the better one win), a cover/plan field still at its default is filled by the other tab's choice on phone and desktop, and a reorder only this tab made keeps its order. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 跨分頁同步再檢查、重置過的最佳成績不會自己回來、兩個分頁各做一半的封面兩半都留得住（白話）：以前最佳成績是直接跟另一個分頁的副本比大小，所以這個分頁剛重置掉（或還原拿掉）的最佳成績，只要另一個分頁存任何東西就會回來，明明它的最佳成績根本沒動；牌組封面或學習計畫在兩個分頁各做一份時，以前只留一邊整份，所以這邊選的顏色會在那邊選的圖示旁邊不見、那邊定的每日張數會在這邊定的日期旁邊不見；還沒存好的未知額外設定會默默被還原；只改了牌組、卡片或資料夾順序的還原，也會被另一個分頁不相干的存檔蓋掉順序。現在最佳成績和未知設定都跟其他東西一樣、照上次存好的版本三方合併（兩個分頁都改了最佳成績時才比誰比較好），封面／計畫還停在預設值的欄位會由另一個分頁的選擇補上（手機和桌面都一樣），只有這個分頁改過的順序也會留住。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.573] - 2026-12-31

v3.10.573 — Restore re-checked, the same deck reads as itself however it was written (plain words): a desktop backup's cards always carry cloze: false and may carry bookkeeping extras, so merging that backup on the phone renamed the identical deck into a second copy beside itself; on desktop the same deck with its cards in another order, a full-width name or tags written Food / ＦＯＯＤ wrote a second file, and a retry after an earlier restore duplicated it again; and the restore confirm counts counted junk decks, cards, progress and days raw, a folders map as none and a covers list by its index keys, although restore drops the junk and reads those shapes. Only the card as it reads counts toward sameness, the desktop signature folds name and tags and ignores card order (an already-written file loads instead of duplicating), and the confirm counts read as what lands. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 還原再檢查、同一副牌組不管怎麼寫都讀成它自己（白話）：桌面備份的卡片永遠帶著 cloze: false、還可能帶著編號之類的額外欄位，所以在手機合併那份備份時，一模一樣的牌組會被改名成第二份、跟自己並排；桌面上同一副牌組如果卡片順序不同、名稱是全形、或標籤寫 Food／ＦＯＯＤ，也會再寫出第二個檔案，之前還原寫過的檔案重試時還會再複製一份；還原確認畫面的計數以前把損壞的牌組、卡片、進度和日期原樣算進去，資料夾寫成對照表算成 0 個，封面寫成清單還照編號算，明明還原會丟掉損壞的、也讀得懂那些形狀。現在只有卡片讀起來的樣子算不算同一副，桌面會折疊名稱和標籤、不看卡片順序（已經寫好的檔案直接載入、不再複製），確認計數照真的會進來的算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.572] - 2026-12-31

v3.10.572 — Local photo cards and theme switch re-checked, OCR text becomes the card and the switch stops repainting everything (plain words): on-device OCR stuffed the whole photo into every card question with a cover box, so a vocab page became twenty copies of the same photo and the recognised words only sat in the answer; ink bands repeated the whole photo too. OCR lines now split into text question/answer (apple 蘋果, apple: 蘋果, Q:/A:, a question line with its answer line, otherwise a context cloze from neighbouring lines) in reading order with no photo in the card, desktop uses local tesseract text the same way when present, and bands use a local context crop around the band. Theme switching put a colour transition on every node and pseudo-element and re-rendered every label inside the crossfade, so Android WebView held one long frame then jumped; transitions are scoped to visible surfaces at 220ms, a pick touches only the old/new swatch and theme button, and the save is deferred. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 本機拍照做卡與主題切換再檢查、OCR 文字直接變成卡片、切換不再重畫全部（白話）：以前本機 OCR 把整張照片塞進每一張卡的題目再加遮蓋框，一頁單字就變成二十份同一張照片，辨識到的文字只躺在答案裡；墨跡分段也把整張照片重複塞。現在 OCR 每一行直接拆成文字題目／答案（apple 蘋果、apple: 蘋果、Q:/A:、問題行配下一行答案，拆不了就用前後行做上下文挖空），照閱讀順序、卡裡不塞照片，桌面有本機 tesseract 時也一樣抽文字，分段改用該段附近的局部裁切。主題切換以前把顏色過渡加在每個節點和偽元素上、還在交叉淡化中重畫每個標籤，Android WebView 就卡住一幀再跳過去；現在過渡只加在看得到的表面、220ms，選主題只動舊／新色卡和主題按鈕，存檔延後。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.571] - 2026-12-31

v3.10.571 — Backup re-checked, a key under any spelling stays on the device and a listed-twice record keeps the stronger counts (plain words): only the exact folded secret names were stripped, so x-api-key, google_api_key, my_api_key, api_key_value, gemini_token and access_token rode through backup make/parse and share packs into the next file beside the clean top level; and progress/daily history in list shape kept the later entry even when it was weaker or smaller — the same card listed with Right: 10 then right: 1, the same day as 2026-01-01 then 20260101 — so a list-shaped backup restored less progress than it plainly carries. Any field naming an API key or password, or ending in token/secret, is stripped at every backup/share boundary on phone and desktop (token_count and secretary stay), and listed-twice records keep the stronger counts per card and per day. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 備份再檢查、金鑰不管怎麼寫都留在裝置上、清單裡重複的紀錄保留較強的那筆（白話）：以前只有完全對上的金鑰欄位名會被拿掉，所以 x-api-key、google_api_key、my_api_key、api_key_value、gemini_token、access_token 會跟著備份和分享包一起離開裝置，明明最上層看起來是乾淨的；進度和每日紀錄寫成清單時，同一張卡先寫 Right: 10、後面又寫 right: 1，或同一天先寫 2026-01-01、後面寫 20260101，以前都保留後面那筆比較弱、比較小的，還原回來的進度比備份裡明明有的還少。現在手機和桌面只要欄位名提到 API key 或密碼、或以 token／secret 結尾，在備份和分享的每個出口都會拿掉（token_count 和 secretary 照樣保留），清單裡重複的卡片和日期保留較強的那筆。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.570] - 2026-12-31

v3.10.570 — Share re-checked, the pack warns about the photos that are really missing (plain words): an image note pointing at a card the pack does not carry, or at an embedded data: photo that travels in the card text, inflated the preview and share-message image counts and warned about a placeholder that never appears, while a pack with no images list stayed silent about the photos its card text references although the importer derives them; alt text rode raw and uncapped, a web-copy line separator stayed inside a reference, exported_at could break the preview rows, the share message printed a hand-written name past the 120-character cap, and a share code split by zero-width marks from a chat copy reported damaged. Ghost and embedded notes no longer count (with none left, card-text photos are derived and warned about), alt is one capped line, references heal, metadata is one line, the message caps the name, and zero-width wrap marks rejoin the code. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 分享再檢查、分享包只提醒真的缺的照片（白話）：圖片清單如果指向分享包裡根本沒有的卡片，或指向已經內嵌在卡片文字裡的 data: 照片，以前會把預覽和分享訊息的圖片數量灌大、還提醒一個根本不會出現的預留位置；分享包如果沒有 images 清單，卡片文字裡明明有照片，分享訊息卻完全不提醒，明明匯入時會自己找出來；alt 文字以前原樣不動、也沒有上限，從網頁複製來的換行符還留在圖片路徑裡，exported_at 還能把預覽的列撐破，分享訊息會把手寫的牌組名稱印超過 120 字上限，分享碼被聊天軟體用零寬字元切開還會報損壞。現在指向不存在卡片和已內嵌照片的清單不算數（一個都不剩時，照卡片文字找出照片並提醒），alt 是一行有上限的文字，路徑會治癒，中繼資料是一行，訊息名稱有上限，零寬字元切開的分享碼會自己接回來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.569] - 2026-12-31

v3.10.569 — Print re-checked, a photo that cannot print keeps its words and a tag prints one hash (plain words): the desktop sheet treated HTTPS:// and DATA:IMAGE/ photos as no question at all while the phone rendered them, and the linked-image count missed the web photo; a photo that may not render (file:, javascript:, an absolute or parent path) vanished with its alt text on desktop — the sheet said no question — and printed "!cat diagram" on the phone; a percent-encoded parent path (assets/%2e%2e/cat.png) rendered and counted as linked on desktop but not on the phone, although the browser reads it as a parent segment; and a tag stored with its hash printed ##Food or #＃food, a hash-only tag ###. Scheme case is not meaning now, one safe-source decision drives both rendering and the linked count on phone and desktop, an encoded parent is not a relative photo, a photo that cannot print keeps its alt in plain words （圖片：cat diagram / image: cat diagram）, and the sheet adds the one hash itself. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 列印再檢查、印不出來的照片留得住它的文字、標籤只印一個 #（白話）：桌面列印以前把 HTTPS:// 和 DATA:IMAGE/ 的照片當成沒有題目，手機明明印得出來，連到網路的圖片還沒被算進提醒裡；不能印的照片（file:、javascript:、絕對路徑或上層路徑）在桌面會連 alt 文字一起不見、列印版寫沒有題目，手機則印成「!cat diagram」；用編碼寫的上層路徑（assets/%2e%2e/cat.png）桌面照印、還算成連到原檔案，手機不印，明明瀏覽器讀起來就是上層目錄；標籤存的時候帶著 # 的，列印會變 ##Food 或 #＃food，只有 # 的標籤還印成 ###。現在大小寫不影響能不能印，手機和桌面用同一個判斷決定印不印、算不算連到原檔案，編碼的上層路徑不算相對路徑照片，印不出來的照片會用白話留下 alt（圖片：cat diagram / image: cat diagram），標籤的 # 由列印版自己加一個就好。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.568] - 2026-12-31

v3.10.568 — Export re-checked, a web-copied line break stays inside its card and a #columns: question stays a card (plain words): CSV export left the line separators import splits on (NEL / LS / PS copied from a web page, VT / FF and the file/group/record separators) raw inside cells, and the writer did not quote U+0085 / U+2028 / U+2029, so re-import split the row there and the text before the separator and the hint after it were lost, while VT / FF / FS-GS-RS came back as replacement characters — although the Anki field already turned them into line breaks; and a question that itself reads like Anki's #columns: directive was eaten as that directive on Anki re-import, so the whole card vanished, although #separator: and #html: beside a tab read as card text. CSV cells now carry those separators as line breaks inside the quoted cell on phone and desktop, and the leading # of a #columns: question is entity-escaped so Anki renders it as # and import restores it exactly (a literal &#35; stays literal). Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯出再檢查、從網頁複製來的換行留在自己的卡裡、#columns: 開頭的題目還是卡片（白話）：CSV 匯出以前把匯入會切開的換行符號（從網頁複製來的 NEL／LS／PS、VT／FF 和檔案／群組／紀錄分隔符號）原封不動留在格子裡，U+0085／U+2028／U+2029 又沒有被引號包起來，重新匯入時那一列就在那裡被切開，分隔符號前面的文字和後面的提示都不見了，VT／FF／FS-GS-RS 還變成壞字——明明 Anki 欄位早就把它們變成換行了；題目本身長得像 Anki 的 #columns: 指令時，Anki 重新匯入會把它當指令吃掉，整張卡不見，明明 #separator: 和 #html: 旁邊有 tab 時都讀成卡片文字。現在手機和桌面 CSV 格子裡的這些分隔符號都變成引號裡的換行，#columns: 題目開頭的 # 會寫成實體，Anki 顯示成 #、匯入照原樣還原（真的寫 &#35; 的卡照樣是原文）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.567] - 2026-12-31

v3.10.567 — Import re-checked, Excel's sep= line declares the separator and extra columns stay (plain words): a CSV whose first line is Excel's "sep=;" had that line skipped as an empty-answer row and the separator sniffed instead, which picks a comma inside an answer over the declared semicolon and splits every card in the wrong place; a fifth positional column, a Page/Chapter header column and a second Question column vanished silently, although the .apkg reader keeps extra fields as the hint; and Anki media syntax was card text — [sound:apple.mp3] stayed literal in the question and <img alt="cat"> lost its alt text with the tag, so the row was skipped as an empty question. The declared separator wins (sep=banana stays a card), extra text lands in the hint while named metadata columns (source, guid, deck, notetype) are still skipped on purpose, [sound:...] drops and an image keeps its alt text; #html:false still keeps the literal text. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯入再檢查、Excel 的 sep= 那行就是它宣告的分隔符號、多出來的欄位留得住（白話）：CSV 第一行是 Excel 寫的「sep=;」時，以前那行被當成答案是空的一列跳過、分隔符號改用猜的，猜的時候還會挑到答案裡面的逗號、而不是宣告的分號，每張卡都切錯地方；第五欄、Page／章節這種表頭欄位、第二個題目欄位以前都默默不見，明明 .apkg 匯入會把多出來的欄位留成提示；Anki 的媒體寫法還被當成卡片文字——[sound:apple.mp3] 原封不動留在題目裡，<img alt="cat"> 的 alt 文字跟標籤一起被丟掉，整列被當成題目是空的跳過。現在宣告的分隔符號說了算（sep=banana 照樣是一張卡），多出來的文字進提示，寫明是資料欄位的（source、guid、deck、notetype）照樣故意跳過，[sound:...] 拿掉、圖片留 alt 文字；#html:false 照樣保留原文。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.566] - 2026-12-31

v3.10.566 — Search re-checked, the tag as shown and the fraction as typed find the card (plain words): a multi-word tag (Math 101, shown as #MATH 101) could not be searched by its tag at all — "#math 101" as shown, "#math101" and "#math-101" all found nothing although plain "math 101" matched; a vulgar fraction (½) was not the fraction typed (1/2), a spaced slash (1 / 2) was not 1/2, and a dot between letters kept node.js and U.S.A. apart from nodejs and usa, unlike the hyphen that already joined. The tag as shown consumes its words, the joined spelling counts, fractions read as typed, and a letter dot joins; #math alone still is not the Math 101 tag, "#food apple" still means tag plus keyword when no such tag exists, and a decimal point stays literal (3.14 is not 314). Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、標籤照顯示的樣子打、分數照打的樣子找得到（白話）：多字標籤（Math 101，畫面顯示 #MATH 101）以前根本沒辦法用標籤搜——照顯示打「#math 101」、打「#math101」或「#math-101」都找不到，明明普通打「math 101」就找得到；分數符號（½）以前不是你打的那個分數（1/2），有空格的斜線（1 / 2）也不是 1/2，字母中間的點還讓 node.js 和 U.S.A. 跟 nodejs、usa 對不上，明明連字號早就接在一起了。現在標籤照顯示的樣子打會把後面的字一起算、接在一起的寫法也算、分數照打的樣子讀、字母中間的點接在一起；只打 #math 照樣不是 Math 101 這個標籤，沒有那個多字標籤時「#food apple」照樣是標籤加關鍵字，小數點照樣照原樣（3.14 不是 314）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.565] - 2026-12-31

v3.10.565 — Shortcuts and gestures re-checked, chords belong to the system and a held key acts once (plain words): Ctrl/Alt/Meta/Shift chords were swallowed as plain navigation and activation — Ctrl+Home in quick search jumped the list instead of moving the caret, Shift+Arrow could not extend a text selection, Alt+Arrow never reached browser history, Ctrl+Space on a file label or a focused desktop button opened the picker or activated the button instead of toggling the IME, Ctrl+Enter submitted typed answers and confirm fields, and Ctrl/Alt+arrows stepped segmented, switch and dropdown controls; holding Space on a file label re-opened the picker on every repeat; and a right-click chord mid-swipe, mid-sheet-drag, mid-edge-drag or mid-photo-mark (or on a desktop button/switch) left the press live, so releasing after the menu could still grade, close or activate. Navigation and activation are the plain key only on phone and desktop (intentional chords — search Ctrl+Home/End, browser Shift+Down extend, Shift+Esc close — keep working), a held label Space acts once, and a context-menu chord cancels the gesture in progress. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 快捷鍵／手勢再檢查、組合鍵歸系統、按住只作用一次（白話）：Ctrl/Alt/Meta/Shift 組合以前被當成普通導航和啟動吞掉——快速搜尋裡 Ctrl+Home 跳清單而不是移游標、Shift+方向鍵不能延伸選取文字、Alt+方向鍵到不了瀏覽器上一頁、檔案標籤或桌面按鈕上 Ctrl+Space 開檔案選擇或啟動按鈕而不是切換輸入法、Ctrl+Enter 送出打字答案和確認欄位、Ctrl/Alt+方向鍵還會切換分段／開關／下拉控制項；按住檔案標籤的空白鍵會在每次重複時重開選擇器；滑卡、拖彈窗、邊緣返回或照片標記到一半按右鍵（桌面按鈕／開關也一樣），按壓還活著，關掉選單放開還可能評分、關閉或啟動。現在手機和桌面導航與啟動都只認普通鍵（刻意的組合——搜尋 Ctrl+Home/End、瀏覽器 Shift+下延伸選取、Shift+Esc 關閉——照樣能用），按住標籤空白鍵只作用一次，右鍵選單和弦會取消進行中的手勢。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.564] - 2026-12-31

v3.10.564 — Desktop parity re-checked, the phone counts characters the way the desktop does (plain words): truncation on the phone still counted UTF-16 units in places, so a rare CJK character or emoji at the boundary was halved into a broken character and caps landed early — folder ids (64), duplicate-import warnings (60), share-pack image references (2000), the saved session deck id/name and queue ids (200), typed local-photo question/meaning (1000) and the missed-card preview (40); a list pair whose question was 60 astral characters also read as too long to split although the desktop splits it. Caps now count whole characters everywhere, matching desktop Python. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面 parity 再檢查、手機照桌面方式數字元（白話）：手機有幾處截斷以前還在用 UTF-16 單位算，罕用漢字或 emoji 剛好落在邊界會被切成半個壞字、上限也提早到——資料夾編號（64）、匯入重複警告（60）、分享包圖片引用（2000）、存下來的練習牌組編號／名稱與佇列編號（200）、本機拍照先打的題目／意思（1000）、錯題預覽（40）；清單題目是 60 個罕用字時以前還被讀成太長不拆，桌面明明會拆。現在上限都照完整字元算，跟桌面 Python 一致。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.563] - 2026-12-31

v3.10.563 — Copy re-checked, one reads as one and the README names the modes that exist (plain words): count copy with a word in front still said "1 missed card(s)", "1 pairable pair(s)", "1 active days", "1 new cards are ready" and "1 damaged entries in saved data were skipped", a kept cover read "1 cover (hidden…); they are kept", and direct import/CLI copy said "Imported 1 card(s)", "1 duplicate(s)", "1 other warning(s)", "1 duplicate note(s) skipped" and "1 more warnings"; the Chinese README still advertised the deleted Write/Spell/Test/Blocks modes in the desktop and mobile mode lists and described only light/night themes. Counts and verbs now read as the count they show on phone, desktop and CLI (bulk warnings in the old "(s)" spelling still parse), and the README lists the four modes — Learn, multiple choice, timed exam, Match — plus More → More themes. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 文案再檢查、一個就讀成一個、README 只寫真的有的模式（白話）：計數前面有形容詞時以前還會寫「1 missed card(s)／1 pairable pair(s)／1 active days／1 new cards are ready／1 damaged entries in saved data were skipped」，保留的遮蓋寫「1 cover…; they are kept」，匯入和 CLI 直接印的文案還寫「Imported 1 card(s)／1 duplicate(s)／1 other warning(s)／1 duplicate note(s) skipped／1 more warnings」；中文 README 的桌面和手機模式清單還在宣傳已刪掉的書寫／拼字／測驗／方塊模式，主題也只寫淺色／夜晚。現在手機、桌面和 CLI 的計數與動詞都照它顯示的數量讀（舊的「(s)」寫法警告照樣讀得懂），README 只列四個模式——學習、選擇題、計時考試、配對——和「更多」→「更多主題」。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.562] - 2026-12-31

v3.10.562 — Performance re-checked, big decks stop re-reading their own labels (plain words): every dashboard, forecast, Learn and deck-list sweep folded every stored card id and every progress field name character by character, even when they were already in the exact stored shape, so a 10,000-card deck paid tens of milliseconds just re-reading its own labels before counting anything. Canonical ids and field names now take a fast path and only look-alike spellings (upper-case/full-width ids, Favorite, Suspended, Right) take the full fold, with identical results. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 效能再檢查、大牌組不再重讀自己的標籤（白話）：以前每次開儀表板、到期預測、學習和牌組清單，都把每個已存好的卡片編號和進度欄位名逐字重新折疊一次，明明就已經是標準寫法，一萬張卡光重讀標籤就要花幾十毫秒才開始算數字。現在標準編號和欄位名直接讀，只有長得像的寫法（大寫／全形編號、Favorite／收藏、Suspended、Right）才完整折疊，結果完全一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.561] - 2026-12-31

v3.10.561 — Accessibility re-checked, one dialog at a time and errors point at the field (plain words): stacked sheets left the lower dialog browsable and tappable by a screen reader under the top one, the full pages (stats, match, blocks, sprint) never isolated the background at all, and the toast went inert under a sheet so its Undo/Update button could not be reached; a form error was only a passing toast on the deck/folder name, card sides and hint, split/Quizlet/share text, the browser tag box and the test-kind group, so landing on the field never said it was the wrong one; and every folder row read Practice/Edit/Delete with no folder named. Only the topmost sheet or page stays live now (lower dialogs and background inert + aria-hidden, toast and announcements exempt, focus returns after un-isolating), errors mark the wrong field aria-invalid and focus it until typing or picking resumes, bulk actions with nothing selected land on the first checkbox, and folder buttons name their folder. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 無障礙再檢查、一次只開一個對話框、錯誤會指著錯的那格（白話）：彈窗疊在一起時，底下那個對話框以前螢幕閱讀器還讀得到、也按得到；全頁（統計、配對、方塊、計時考試）以前根本沒有把背景隔開；提示條在彈窗開啟時還會被一起停用，復原／更新按鈕按不到；牌組與資料夾名稱、卡片題目／答案／提示、貼上拆卡／Quizlet／分享碼、瀏覽器標籤格和測驗題型填錯時，以前只有一閃而過的提示，焦點落在那格也不會說它錯了；每個資料夾列的按鈕都只讀「練習／編輯／刪除」，沒說是哪個資料夾。現在只有最上面那個彈窗或全頁是活的（底下的對話框和背景停用並隱藏，提示條和朗讀除外，焦點在解除隔離後才回去），填錯會把那格標成錯誤並把焦點送過去、開始打字或選了就清除，批次操作沒選卡片時焦點落在第一個勾選格，資料夾按鈕會唸出資料夾名字。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.560] - 2026-12-31

v3.10.560 — PWA update re-checked, the new version waits for your tap and other files stay fresh (plain words): a downloaded update took over at once and deleted the old cache while the open page still ran the old shell, so anything it fetched next came from the new version mixed into the old page, although Update now already asked the waiting worker to take over; every other same-origin file was cache-first with the query ignored, so a deck image or data file changed on the server (or requested as cat.jpg?v=2) served the first copy forever, and runtime entries grew without a cap until the browser could evict the shell itself; a hard reload was answered from cache too; and a cached redirect could be handed to a navigation. The update now waits until Update now (or every tab closes; a first install still activates on its own), non-shell files go network-first with the exact URL and fall back to cache offline with the runtime cache capped (range requests are not stored), a reload/no-cache request bypasses the shell cache without storing the fresh copy into this version, and a redirected cached page is served as a plain 200. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). PWA 更新再檢查、新版等你點了才接手、其他檔案不會變舊（白話）：下載好的新版以前馬上接手、還把舊 cache 刪掉，可是開著的畫面還在跑舊版，之後它抓的任何檔案就變成新版混進舊畫面，明明「現在更新」早就會請等著的新版接手；其他同網站檔案以前都是先讀 cache、還忽略網址後面的參數，所以伺服器上換了的牌組圖片或資料檔（或寫成 cat.jpg?v=2）永遠讀到第一份，runtime cache 還一直長大、長到瀏覽器可能把殼本身清掉；強制重新整理也被 cache 回答；cache 裡的轉址還可能直接交給頁面導覽。現在新版等你點「現在更新」（或所有分頁都關掉；第一次安裝照樣自己啟用），非殼檔案先抓網路、照完整網址讀、離線才用 cache，runtime cache 有上限（範圍請求不存），重新整理／不讀 cache 的請求會繞過殼 cache、也不把新抓的存進這一版，轉址過的 cache 頁面會當普通 200 交出去。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.559] - 2026-12-31

v3.10.559 — Cross-tab sync re-checked, both tabs' new decks and folders stay (plain words): a new deck or folder takes the next free deck-N / folder-N id, so two tabs (or two desktop instances) creating one inside the same window minted the same id for two different decks or folders and the pending one vanished into the other's; the same-named deck or folder created twice lost the cards or members only one side had; both tabs editing different fields of the same card (hint here, tags there) kept only the remote copy whole; deleting one of two identical cards while the other tab edited a different card resurrected the copy, and adding a second identical card vanished; on desktop a structured setting both instances changed (folders, deck covers, study plan, favourite/recent decks, best scores) landed whole from one side; and a clear() in the other tab left the cleared Gemini key showing in an open More sheet and the first-run guide dismissed. Different names keep both under a fresh id with folder, cover and active-deck references following, the same name merges as one, card fields merge per field, identical copies count by delta, desktop structured settings merge per item and per field with the better best kept, and a clear clears the side keys too. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 跨分頁同步再檢查、兩個分頁新建的牌組和資料夾都留得住（白話）：新牌組和新資料夾的編號是下一個空的 deck-N／folder-N，所以兩個分頁（或兩個桌面程式）在同一個時間各自新建時，會給兩個不同的牌組或資料夾同一個編號，還沒存的那個就被另一個吃掉；同名的牌組或資料夾在兩邊各建一次，只有一邊有的卡片或成員會不見；兩個分頁改同一張卡的不同欄位（這邊改提示、那邊改標籤），以前只留下對方那一整份；刪掉兩張一模一樣卡片的其中一張、同時另一個分頁改別張卡，被刪的那張會復活，再加一張一模一樣的卡反而會不見；桌面上兩個程式同時改同一種設定（資料夾、牌組封面、學習計畫、收藏／最近牌組、最佳成績），以前整份只留一邊的；另一個分頁把資料全部清掉時，開著的「更多」裡還顯示著已被清掉的 Gemini 鑰匙，首次引導也還被當成看過了。現在不同名字就兩個都留、還沒存的那個換一個新編號，資料夾、封面和目前牌組的指向跟著走；同名就合併成一個；卡片逐欄合併；一模一樣的卡照張數增減合併；桌面設定逐項逐欄合併、最佳成績留比較好的那個；全部清掉時側邊的鑰匙和引導也一起清。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.558] - 2026-12-31

v3.10.558 — Restore merge re-checked, merging the same backup lands once (plain words): a current progress record under a legacy key beside the same card incoming merged as two records for one card with progress split in two, the same deck with its cards or tags in another order renamed into a second copy instead of reading as the deck already there, a skipped duplicate deck dropped its favourite star, and the restore choice named in plain words (restore merge, Merge（合併）, keep both / 保留兩邊, replace / 取代) raised unknown restore mode beside the buttons. One card keeps one record, the same deck reads as itself however its cards are ordered, the star lands on the deck that stays, and plain-word choices count; junk modes still raise. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 還原合併再檢查、同一份備份合併只進一次（白話）：目前進度如果寫在舊編號底下、旁邊進來的又是同一張卡，以前會合併成一張卡兩份紀錄、進度拆成兩半；同一副牌組如果卡片或標籤順序不同，以前會被改名成第二份，明明就是已經有的那副；被跳過的重複牌組還會把收藏星號一起丟掉；還原方式如果照白話寫（restore merge、Merge（合併）、keep both／保留兩邊、replace／取代），以前會報不支援的還原方式，明明按鈕上就是這個意思。現在一張卡只留一份紀錄、同一副牌組不管卡片怎麼排都讀成它自己、星號落在留下來的牌組上、白話的選擇都算；損壞的寫法照樣報錯。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.557] - 2026-12-31

v3.10.557 — Backup re-checked, the backup carries nothing else and reads the way it was written (plain words): a Gemini key nested inside a stats record, a settings sub-object or a card extra rode through parse, make and merge into the next backup although the top level was stripped; web-copy line separators (NEL / LS / PS, VT / FF) stayed raw in backup deck cards and stats question/answer on desktop and healed to � or glued on the phone; folders written as a map or one bare folder and covers written as a list counted as none in the restore summary and dropped on the phone although merge read them; and the active deck written "1" or 第2副 restored on deck 0. The key strip is deep, separators break lines and unsafe marks heal, folder/cover shapes count and land, and the plain active-deck spelling counts. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 備份再檢查、備份不多帶東西、也照它寫的樣子讀（白話）：Gemini 鑰匙如果巢狀寫在學習進度、設定子物件或卡片額外欄位裡，以前會跟著還原、製作與合併進到下一份備份，明明最上層已經剝掉了；從網頁複製來的換行符（NEL／LS／PS、VT／FF）以前在桌面備份牌組和進度題目／答案裡原樣不動，手機上還會變成 � 或黏成一行；資料夾寫成對照表或一筆裸資料夾、封面寫成清單，以前還原摘要算成 0 個、手機還直接丟掉，明明合併早就讀得懂；目前牌組寫「1」或「第2副」，以前會還原到第 0 副。現在鑰匙深層剝除、換行符照換行讀且不安全記號治癒、資料夾／封面形狀照算也照進、白話的目前牌組寫法都算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.556] - 2026-12-31

v3.10.556 — Share pack re-checked, the pack says what lands and carries nothing else (plain words): line separators copied from a web page (NEL / LS / PS, VT / FF) stayed raw inside share fields so the receiving end showed � or one glued line, and desktop skipped the display-safe pass so bidi/control marks rode along; a Gemini key nested inside a card or image note rode in the pack and share code although the top level was stripped; the share message counted blank cards and junk image notes the importer never keeps; an image in the hint was never listed under images; and an image note written 答案面 / 第2張 read as the question side of card 0. Separators break lines, unsafe marks heal, the key strip is deep, counts read as what lands, hint images are listed, and plain side/index spellings count. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 分享包再檢查、分享包講的就是真的會匯入的、也不多帶東西（白話）：從網頁複製來的換行符（NEL／LS／PS、VT／FF）以前原樣留在分享包欄位裡，對方收到會看到 � 或黏成一行，桌面還跳過顯示安全處理、雙向控制記號也跟著走；Gemini 鑰匙如果巢狀寫在卡片或圖片清單裡，以前會跟著分享包和分享碼一起出去，明明最上層已經剝掉了；分享訊息以前把空白卡和損壞的圖片清單也算進去，明明匯入時根本不會留下；提示裡的圖片以前從來沒列進 images 清單；圖片清單如果寫「答案面／第2張」，以前會讀成第 0 張卡的題目面。現在換行符照換行讀、不安全記號會治癒、鑰匙深層剝除、計數照真的會匯入的算、提示圖片會列出、白話的面與編號寫法都算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.555] - 2026-12-31

v3.10.555 — Print re-checked, the sheet shows the card the way it reads (plain words): a card teaching the photo-cover syntax in code printed empty backticks / an empty cell, line separators copied from a web page (NEL / LS / PS, VT / FF) printed as � or glued list items and fence lines into one line, a link label that already is the address spelled plainly (example.com for https://example.com) had the whole address repeated after it, a row with a 40-line hint or ten photos kept break-inside:avoid and could clip, and one card read “1 cards” / “1 image(s)”. Code stays literal, separators break lines, a plain address is not repeated, tall rows may break across pages, and counts read as the count they show; a label naming a different scheme still shows its address. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 列印再檢查、列印出來就是卡片讀起來的樣子（白話）：教遮蓋語法的卡如果把語法寫在程式碼裡，以前會印出空的反引號或空格子；從網頁複製來的換行符（NEL／LS／PS、VT／FF）以前會印成 �，或把清單項目和程式碼圍欄黏成一行；連結文字如果已經是白話寫的地址（example.com 對 https://example.com），以前還會把完整地址再印一次；一列如果有 40 行提示或十張照片，以前不准跨頁、可能被裁掉；一張卡還會寫「1 cards／1 image(s)」。現在程式碼照原樣印、換行符照換行讀、白話地址不重複印、高列可以跨頁、計數照它顯示的張數讀；連結文字如果寫的是不同協定，地址照樣印出來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.554] - 2026-12-31

v3.10.554 — Export re-checked, the deck and card written the way they read export as themselves (plain words): a deck object lost its own name in Markdown, print and share export (titled Imported / CardMark / CardMark deck), the phone Markdown export kept the name only in the filename, 填空: 開啟 exported as not cloze on the phone while desktop and share read it as cloze, web-copy line separators (NEL / LS / PS, VT / FF) stayed raw inside Anki and phone Markdown fields so one card could split on re-import, and format names written as a MIME type or in plain words (text/tab-separated-values, text/html; charset=utf-8, application/json, text/markdown, csv檔案, Anki匯出, 列印版, 分享包.json) raised unknown export format. Any spelling counts now, phone and desktop; an explicit title still wins, 填空: 關閉 stays plain, and pdf stays unknown. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯出再檢查、照讀起來的樣子寫的牌組與卡片匯出就是它自己（白話）：牌組物件在 Markdown、列印與分享包匯出時會丟掉自己的名字（變成 Imported／CardMark／CardMark deck），手機 Markdown 匯出只把名字留在檔名裡；「填空：開啟」在手機匯出時被讀成不是填空卡，桌面與分享包卻讀成填空卡；從網頁複製來的換行符（NEL／LS／PS、VT／FF）留在 Anki 與手機 Markdown 欄位裡原樣不動，重新匯入時一張卡可能被拆開；格式如果寫成 MIME 類型或白話（text/tab-separated-values、text/html; charset=utf-8、application/json、text/markdown、csv檔案、Anki匯出、列印版、分享包.json），以前會報不支援的匯出格式。現在任何寫法都算，手機桌面一致；明確給的標題照樣贏，「填空：關閉」照樣是普通卡，pdf 照樣不支援。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.553] - 2026-12-31

v3.10.553 — Import re-checked, the file written the way it reads imports as the same file (plain words): a format declared as a MIME type or in plain words (text/csv, text/tab-separated-values, comma-separated, 試算表) fell through to sniffing, which picked a tab inside an answer over the comma the format plainly declared; a header row labelled the way a person labels columns (1. Question:, question_text, Question (front), Q / 題目, Prompt/Response, Cue/Target, Labels/Notes) mapped to nothing and imported as a fake card beside the real ones; Anki directives written #separator:\\t, #separator:分號, #columns:Front|Back|Tags or #html:yes/關閉 failed the exact-token check, so the directive became a card and the file imported nothing; rows separated by a NEL or line/paragraph separator copied from a web page glued into one card, and a Quizlet separator named tab鍵/逗號/換行 stayed a literal string no file contains. Any spelling counts now, phone and desktop; a two-column question,answer row is still a card, junk directives still stay data, and a custom separator that merely contains full-width characters stays literal. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 匯入再檢查、照讀起來的樣子寫的檔案匯入就是同一份檔案（白話）：格式如果寫成 MIME 類型或白話（text/csv、text/tab-separated-values、comma-separated、試算表），以前會掉進自動猜測，把答案裡的 tab 猜成欄位分隔，蓋掉格式明明宣告的逗號；表頭如果照人標欄位的方式寫（1. Question:、question_text、Question (front)、Q / 題目、Prompt/Response、Cue/Target、Labels/Notes），以前會對不到任何欄位，整列表頭變成一張假卡混在真卡旁邊；Anki 指示寫成 #separator:\\t、#separator:分號、#columns:Front|Back|Tags 或 #html:yes／關閉，以前會被精確比對擋下，指示本身變成卡片、整份檔案匯入不到東西；從網頁複製來的 NEL 或行／段落分隔符以前會把兩列黏成一張卡，Quizlet 分隔符如果寫 tab鍵／逗號／換行，以前會留成一串沒有檔案會有的字。現在任何寫法都算，手機桌面一致；兩欄的 question,answer 照樣是卡片，損壞的指示照樣當資料，只含全形字的自訂分隔符照樣照原樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.552] - 2026-12-31

v3.10.552 — Search re-checked, the word you typed is the word on the card (plain words): an emoji typed with its variation selector or skin tone (❤️, 👋🏽) found nothing on the plain ❤/👋 card, invisible format marks copied with a word (word joiner, bidi controls) glued it into a token that matched nothing, on the phone Greek ᾳ was not found by typing αι (desktop casefold already read it that way; Armenian ligatures and old Cyrillic small letters likewise), a digit in another script or raised/lowered (١٢٣, H₂O, x²) was not the digit typed, a thousands comma or a date's slash/dot (1,000, 2026/12/31) was not the plain number/date, and a query separated by a NEL or file separator glued into one token on the phone while desktop split it. Invisible marks drop, digits read as digits, grouping/date punctuation reads as the number/date, and both ends split keywords the same way; ① still does not read as 1 and 10,20/3.14 stay literal. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 搜尋再檢查、你打的字就是卡片上的字（白話）：emoji 打了變體選擇符或膚色（❤️、👋🏽）以前找不到普通的 ❤／👋 卡；跟著文字複製進來的隱形格式記號（word joiner、雙向控制字元）會把字黏成一個什麼都對不上的關鍵字；手機上希臘文 ᾳ 以前打 αι 找不到（桌面早就這樣讀，亞美尼亞連字和舊西里爾小寫字母也一樣）；別的文字的數字或上下標數字（١٢٣、H₂O、x²）以前不是你打的那個數字；千分位逗號或日期的斜線／點（1,000、2026/12/31）以前不是普通的數字／日期；用 NEL 或檔案分隔符隔開的關鍵字在手機上會黏成一個，桌面明明會分開。現在隱形記號會去掉、數字照數字讀、千分位和日期標點照數字／日期讀、兩邊分關鍵字的方式一致；① 照樣不讀成 1，10,20／3.14 照樣照原樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.551] - 2026-12-31

v3.10.551 — Shortcuts and gestures re-checked, a held key and a held finger act once and only where they started (plain words): on the phone a Win/Super combo that reached the page was passed on as no modifier at all, so Win+N read as plain N and skipped a card behind the OS surface; on desktop holding 1 graded, then pressing Shift turned the held key's auto-repeat into a new keysym and Shift+1 graded the next card without the digit ever being released; a card swipe released after a sheet or page opened over it, or after the assessment lock landed mid-swipe, still graded behind it; and a sheet drag whose first move jittered 7px sideways, or started slightly upward on the grabber, was classified as a scroll and cancelled for the whole touch, so turning downward afterwards could never drag the sheet. Super combos belong to the OS, a held key is the same key however Shift renames it, a swipe only grades on the surface it started on, and an ambiguous first move waits for a clear direction instead of cancelling. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 快捷鍵／手勢再檢查、按住的鍵和手指只作用一次、也只在它開始的畫面作用（白話）：手機上 Win／Super 組合如果傳到頁面，以前會被當成完全沒按修飾鍵，Win+N 就變成普通的 N、在系統畫面後面跳過一張卡；桌面按住 1 評分後再按 Shift，按住的鍵自動重複會換一個名字，Shift+1 就在數字鍵根本沒放開的情況下評了下一張；卡片滑動到一半如果有彈窗或頁面蓋上來、或考試鎖在滑動中途生效，放開手指以前還是會在底下評分；彈窗拖曳如果第一下先橫向抖了 7px、或在把手上先稍微往上，以前會被判定成捲動、整次觸控取消，之後再往下拖也拖不動彈窗。現在 Super 組合歸系統、按住的鍵不管 Shift 怎麼改名都是同一顆鍵、滑動只在它開始的畫面評分、第一下方向不明就等方向清楚、不直接取消。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.550] - 2026-12-31

v3.10.550 — Desktop parity re-checked, the same card and the same limits on both ends (plain words): a backup restored on desktop kept 33 tags where the phone and share packs keep 32; a share pack whose tags sat under 標籤/tag/labels or as one string was cut to 32 on the phone but still called whole; importing a big desktop deck file on the phone silently kept only the first 10,000 cards and the toast counted just what landed, so the import looked complete; and length limits on the phone counted UTF-16 units, so a card of rare CJK or emoji saved on desktop was refused by the phone form and sat out of dictation, write, spell and blocks. Restore keeps 32 tags both ends, a cut share pack says so however its tags are spelled, a capped import names the file and the 10,000 it kept, and characters count as characters. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 桌面 parity 再檢查、同一張卡和同一套上限兩邊一致（白話）：備份在桌面還原以前會留下 33 個標籤，手機和分享包明明只留 32 個；分享包的標籤如果寫在「標籤／tag／labels」底下或寫成一串字，手機上被截到 32 個卻還說是完整的；手機匯入桌面做的大牌組檔案以前默默只留前面 10,000 張，提示還只數有進來的張數，看起來像匯入完整；手機的長度上限以前用 UTF-16 單位算，罕用字或 emoji 的卡在桌面存得起來、手機表單卻拒絕，還會被聽寫、書寫、拼字和方塊模式排除。現在還原兩邊都留 32 個標籤、被截短的分享包不管標籤怎麼寫都會講明、匯入被截斷會點名檔案和留下的 10,000 張、字數照字算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.549] - 2026-12-31

v3.10.549 — Copy re-checked, the words say what the app actually does (plain words): English count copy said "1 cards / 1 decks / 1 days" beside the one card, deck or day it plainly meant, a backup with no decks was called a desktop backup that restored progress only although settings restore too and any backup can carry no decks, the share message sent people to Share pack → Import instead of the real buttons (More → Share pack → Import pack file, or paste the code and tap Import from code), and the first-paint HTML plus README still described local photo cards as cover/draw/crop it yourself with the meaning optional, although they are made automatically with question and answer prefilled. Counts read as the count they show, restore and share instructions name the real path, and the defaults and README match the app; a deck named "1 cards" keeps its own name. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 文案再檢查、寫的字就是程式真的做的事（白話）：英文計數以前會寫「1 cards／1 decks／1 days」，旁邊明明就是一張卡、一副牌組或一天；沒有牌組的備份以前被說成桌面版備份、只還原進度，明明設定也會還原、任何備份都可能沒有牌組；分享訊息以前叫人去「分享包 → 匯入」，跟畫面上真的按鈕對不起來（「更多」→「分享包」→「匯入分享包檔案」，或貼上分享碼再點「用分享碼匯入」）；首屏 HTML 和 README 還把本機做卡寫成自己遮擋、繪製、裁切、意思可留空，明明現在是自動做成字卡、題目和答案先填好。現在計數照它顯示的張數讀、還原和分享說明照真的路徑寫、預設文案和 README 跟程式一致；牌組如果就叫「1 cards」，名字照樣保留。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.548] - 2026-12-31

v3.10.548 — Performance re-checked, a big deck deals a board without scanning every card (plain words): on the phone Match tile-texted, keyed and shuffled all 20,000 cards to deal 6 pairs although desktop sampled first since v3.8.5, multiple choice allocated a 20,000-entry index array on every question to sample a few dozen candidates, and both ends re-keyed every sampled candidate's numeric/date value and re-normalised its clean text on every question although that text was already cached per card. Match samples first like desktop, sampling is sparse, and the equiv/containment keys are cached per card; small decks and boards a sample cannot fill still run the exact full scan, so the same tiles and options come out. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 效能再檢查、大牌組發一盤不用掃每一張卡（白話）：手機配對以前為了發 6 對，會把 20,000 張卡全部做成磚文字、算鍵再洗牌，桌面明明 v3.8.5 就先抽樣了；選擇題每一題為了抽幾十個候選，會先配一條 20,000 格的索引陣列；兩邊還會在每一題把每個抽到的候選重新算數字／日期值、重新正規化乾淨文字，明明那份文字早就逐卡快取了。現在配對跟桌面一樣先抽樣、抽樣是稀疏的、等值／包含鍵逐卡快取；小牌組和抽樣填不滿的盤照樣跑精確全掃，出來的磚和選項規則不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.547] - 2026-12-31

v3.10.547 — Accessibility re-checked, what the screen reader hears is what is on screen (plain words): the rolling dashboard and statistics numbers carried their value as a label assistive tech ignores while every visual digit was hidden from it, so those numbers were silent; a theme card read out its preview sample ("Aa card, Start") before the theme's own name; the exam sheet focused the question-count box even when only the minutes were wrong, and neither box was marked invalid or tied to the hint that explains the range; a bad plan date never focused its field, and goal, retention and quota errors were a passing toast with nothing marked on the field; the photo tools and the photo stage had no labels at all. Numbers now carry screen-reader text, a theme card is named by its theme, the field that is actually wrong is marked and focused (phone and desktop), and the photo tools and stage say what they are. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 無障礙再檢查、朗讀聽到的就是畫面上的（白話）：首頁和統計頁滾動的數字以前把值放在輔助工具會忽略的標籤上，看得見的數字又全部對朗讀隱藏，所以那些數字是沒聲音的；主題卡以前會先念預覽範例（「Aa 字卡、開始」）才念主題名字；考試表單只有分鐘填錯時，焦點還是跳到題數欄，兩個欄位也都沒標記填錯、沒跟說明範圍的提示綁在一起；學習計畫日期填錯不會聚焦到那個欄位，每日目標、想記住多少和配額填錯也只有一閃而過的提示、欄位上什麼都沒標；照片工具和照片舞台更是完全沒有標籤。現在數字帶著朗讀文字，主題卡就叫主題的名字，真的填錯的那個欄位會被標記並聚焦（手機桌面一致），照片工具和舞台也會講明自己是什麼。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.546] - 2026-12-31

v3.10.546 — PWA update re-checked, the new version never mixes with the old shell (plain words): while a newer version was still downloading, a missing file in the current shell could be borrowed from that half-downloaded newer cache, pairing new code with the old page; activating could also delete the newer version's cache mid-download, and a missing icon or font could be filled from another app's cache on the same site. The update check could also read a browser-cached worker script and miss the new version, an app left in the foreground never checked again, a page restored from the back-forward cache neither checked nor re-showed the pending notice, and tapping Update now only reloaded — a worker still waiting to take over stayed waiting, so the same notice came back. Only older caches are borrowed from or cleaned up now, the worker script is fetched fresh, checks also run hourly and on cache-restore, and Update now asks the waiting worker to take over before reloading. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). PWA 更新再檢查、新版不會跟舊畫面混在一起（白話）：新版還在下載時，目前畫面缺的檔案以前可能去跟那份下載到一半的新版借，變成新程式配舊畫面；啟用時還可能把正在下載的新版快取刪掉，缺的圖示或字型也可能從同一個網站上別的程式的快取補進來。更新檢查以前也可能讀到瀏覽器快取裡的舊 worker、錯過新版；程式一直開在前景就不會再檢查；從上一頁快取還原回來時不會檢查、也不會把還沒處理的更新提示再顯示；按「現在更新」以前只是重新整理，還在等接手的 worker 會繼續等，同一個提示又跳回來。現在只跟舊版快取借、只清舊版，worker 一律抓新的，每小時和從快取還原時也會檢查，按更新會先請等著的 worker 接手再重新整理。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.545] - 2026-12-31

v3.10.545 — Cross-tab sync re-checked, neither tab's grades or edits vanish (plain words): on desktop a second instance or sync folder grading the same card the same day still merged more-answers-wins, so one side's right/wrong, recent results and daily counts silently dropped (the phone already merged this way); on the phone both tabs rewriting one card's answer, or both adding the same question, left the same question twice in the deck splitting its progress; and a tab whose saved data was removed or cleared by another tab kept its stale copy and resurrected it on the next save, a damaged synced write was silently dropped and then overwritten, and the Gemini key box and first-run guide never heard the other tab. Counts merge by delta both sides now, the same question stays one card, a clear is adopted, damaged writes are kept aside and said out loud. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 跨分頁同步再檢查、兩個分頁的成績和修改都不會不見（白話）：桌面上另一個程式或同步資料夾在同一天練同一張卡，以前合併還是「答得多的人贏」，一邊的答對／答錯、最近紀錄和每日張數會默默掉掉（手機早就這樣合併了）；手機上兩個分頁都改同一張卡的答案、或都加同一個題目，以前牌組裡會留下兩個一樣的題目，進度被拆成兩份；另一個分頁把本機資料刪掉或清掉時，這個分頁以前還留著舊的那份，下次儲存又把它復活，同步進來的損壞資料以前會默默被丟掉、再被下次儲存蓋掉，Gemini 鑰匙欄和首次引導也聽不到另一個分頁。現在兩邊的張數都照增量合併、同一個題目就是一張卡、清除會被接受、損壞的會保留原檔並講明。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.544] - 2026-12-31

v3.10.544 — Restore merge re-checked, the choice written the way the buttons read is the same choice (plain words): the restore mode written 合併 / 覆蓋 — the words on the restore sheet — or Merge / Overwrite with capitals or full-width letters raised "unknown restore mode" beside the button that plainly says it, and a backup in the alias fields and list/map shapes parse already reads (學習進度 as a list, 每日紀錄 as a list, 設定 as a list, 牌組 as a {key: deck} map) merged with its progress, daily, settings and decks silently left behind, or was blocked as an empty backup on overwrite; current progress stored as a list merged away to nothing, incoming decks as a map or one bare deck planned as no decks, and folders as a map / covers as a list dropped out of the union. Any spelling counts now, phone and desktop; junk mode still raises and an empty backup still cannot overwrite. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 還原合併再檢查、照按鈕讀起來的樣子寫的選擇就是同一個選擇（白話）：還原方式寫成「合併／覆蓋」——就是還原畫面按鈕上寫的字——或 Merge／Overwrite 加大寫、全形字母，以前會在明明這樣寫的按鈕旁邊報「不支援的還原方式」；備份寫成解析早就讀得懂的別名欄位和清單／對照表形狀（學習進度寫成一列一列、每日紀錄寫成一列一列、設定寫成清單、牌組寫成 {編號: 牌組} 對照表），以前合併時進度、每日紀錄、設定和牌組會默默留在原地，覆蓋時還會被擋下說是空備份；目前進度寫成清單以前合併後會整份不見，進來的牌組寫成對照表或一副裸牌組以前會規劃成沒有牌組，資料夾寫成對照表、封面寫成清單也會從合併裡掉掉。現在任何寫法都算，手機桌面一致；損壞的還原方式照樣報錯，空備份照樣不能覆蓋。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.543] - 2026-12-31

v3.10.543 — Backup re-checked, the backup written the way it reads is the same backup (plain words): a backup carrying 類型: 備份 / 版本: v1, 牌組 / 學習進度 / 每日紀錄 / 設定, decks as a {key: deck} map or one bare deck, stats/daily as a list of entries or settings as a list was rejected as not a backup or damaged, or restored with its settings gone, beside the words that plainly say otherwise, and a junk canonical field blocked a good twin beside it; the maker likewise read list-shaped progress/daily, list settings and map/bare decks as an empty backup. Any spelling counts now, phone and desktop; junk still counts as junk, a share pack is still not a backup, and a good canonical backup still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 備份再檢查、照讀起來的樣子寫的備份就是同一份備份（白話）：備份如果寫著「類型：備份／版本：v1」、牌組／學習進度／每日紀錄／設定，牌組寫成 {編號: 牌組} 對照表或一副裸牌組，進度／每日紀錄寫成一列一列、設定寫成清單，以前會被拒絕說不是備份或已損壞、或還原後設定不見，旁邊明明寫得很清楚；正式欄位是損壞值時，旁邊好的寫法也進不來。製作備份以前也把清單形狀的進度／每日紀錄、清單設定和對照表／裸牌組讀成空備份。現在任何寫法都算，手機桌面一致；損壞照樣算損壞，分享包照樣不是備份，好的正式備份照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.542] - 2026-12-31

v3.10.542 — Share pack re-checked, the pack written the way it reads is the same pack (plain words): a pack carrying 類型: 分享包 / 版本: v1, images as one note or a {key: note} map, an image under src / 圖片 on the 答案 side, or 填空: 開啟 was rejected as not a pack or damaged, lost its image notes, or un-clozed the card beside the words that plainly say otherwise, and the phone called a bare image reference damaged while the desktop read it; the maker and the share message read a deck object (牌組名稱 / 卡片), a {key: card} map or one bare card and a lines or {text: ...} name as an empty pack called "CardMark deck" with 0 cards, the truncated flag written 開啟 healed off, and a share code re-encoded as standard base64 (+/ and padding) or copied as CM1：… reported damaged or not found. Any spelling counts now, phone and desktop; junk still counts as junk, a backup is still not a share pack, and a good canonical pack still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 分享包再檢查、照讀起來的樣子寫的分享包就是同一個分享包（白話）：分享包如果寫著「類型：分享包／版本：v1」、圖片寫成一筆或 {編號: 圖片} 對照表、圖片存在「src／圖片」底下而且在答案面、或「填空：開啟」，以前會被拒絕說不是分享包或已損壞、圖片清單不見、或填空卡被取消填空，旁邊明明寫得很清楚；手機還會把一筆裸圖片引用說成損壞、桌面卻讀得到。製作分享包和分享訊息以前把牌組物件（牌組名稱／卡片）、{編號: 卡片} 對照表或一張裸卡、還有寫成清單或 {text: ...} 的名稱，讀成一包叫「CardMark deck」的空包、0 張卡；截斷旗標寫「開啟」以前會治癒成關閉；分享碼如果被轉成標準 base64（+/ 和 = 補齊）或複製成「CM1：…」，以前會報損壞或找不到。現在任何寫法都算，手機桌面一致；損壞照樣算損壞，備份照樣不是分享包，好的正式分享包照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.541] - 2026-12-31

v3.10.541 — Print re-checked, the deck written the way restore reads it prints as the same deck (plain words): on the phone a card stored as 題目/答案, a side as lines or {text: ...}, tags as one string or a {food: true} map, and a hint as lines printed as a blank row while the desktop sheet printed the card, junk entries counted in the sheet header, a title stored as lines or {text: ...} printed "[object Object]" / "My,Deck", and 簡體中文 / cht read as English; a deck object (牌組名稱 / 卡片, title / items), a {key: card} map or one bare card printed and exported as an empty sheet on both sides, without its own name, beside the cards it plainly holds. Any spelling counts now, phone and desktop; an explicit title still wins and junk still sits out. Gemini photo cards unchanged; 24 soft themes unchanged. 列印再檢查、照還原讀起來的樣子寫的牌組印出來就是同一副牌組（白話）：手機上卡片存在「題目／答案」底下、那一面寫成清單或 {text: ...}、標籤寫成一串或 {food: true} 對照表、提示寫成清單，以前會印成空白列，桌面卻印得出同一張卡；損壞的項目以前還會算進列印頁的張數；標題寫成清單或 {text: ...} 以前會印出「[object Object]」或「My,Deck」，「簡體中文／cht」以前還會被讀成英文；牌組物件（牌組名稱／卡片、title／items）、{編號: 卡片} 對照表或一張裸卡，以前兩邊都會印成、匯出成空頁，連牌組自己的名字都沒有，旁邊明明就是那些卡。現在任何寫法都算，手機桌面一致；明確給的標題照樣贏，損壞的照樣不算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.540] - 2026-12-31

v3.10.540 — Export re-checked, the card written the way restore reads it exports as the same card (plain words): a card stored as 題目/答案, a side stored as lines or {text: ...}, tags as one string or a {food: true} map, and a hint as lines — every shape restore already reads — exported as a header-only CSV, an empty Anki file, a share pack with card_count 0 and a print sheet with no rows on desktop, and crashed or printed "[object Object]" on the phone; the format named the way the buttons and files read (tsv/txt, html, json, md, 列印/分享包/試算表) raised "unknown export format" beside the button that plainly says it. Any spelling counts now, phone and desktop, in CSV, Anki, Markdown deck, print and share export; junk entries still sit out and a stored tag list keeps its first spelling. Gemini photo cards unchanged; 24 soft themes unchanged. 匯出再檢查、照還原讀起來的樣子寫的卡匯出就是同一張卡（白話）：卡片存在「題目／答案」底下、那一面寫成清單或 {text: ...}、標籤寫成一串或 {food: true} 對照表、提示寫成清單——還原早就這樣讀了——以前桌面匯出會變成只有表頭的 CSV、空的 Anki 檔、card_count 0 的分享包和沒有列的列印頁，手機上還會出錯或印出「[object Object]」；格式照按鈕和檔案讀起來的名字寫（tsv/txt、html、json、md、列印／分享包／試算表），以前會在明明這樣寫的按鈕旁邊報「不支援的匯出格式」。現在任何寫法都算，手機桌面一致，CSV、Anki、Markdown 牌組、列印和分享匯出都一樣；損壞的項目照樣不算，存好的標籤清單照樣保留第一種寫法。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.539] - 2026-12-31

v3.10.539 — Import preview re-checked, the preview says the real count and the sample reads like a person (plain words): the .apkg parser and the already-in-your-decks check report skips in bulk ("5 duplicate note(s) skipped"), but the preview summary only knew per-row warnings, so it said 0 skipped, not truncated and not failed beside warnings plainly saying otherwise, and on the phone the bulk rows counted as one and the import cap counted as a skipped card; a photo-only card previewed as its raw ![photo](data:...) markup and base64 instead of saying there is a photo, a long or multi-line side flooded the sample rows, an emoji at the clip could split in half on the phone, the share preview silently cut its tag list at 12, and a junk preview limit read as no samples on the phone beside desktop's five. Bulk counts count now, the cap and an unreadable collection say so, samples are plain words on one line, the tag count rides along, and the limit heals the same both sides. Gemini photo cards unchanged (photo cards Gemini; suspend removed); 24 soft themes unchanged. 匯入預覽再檢查、預覽說的張數就是真的張數、樣本照人讀的樣子（白話）：.apkg 和「已有相同題目」的檢查是一次報一批略過（例如「5 duplicate note(s) skipped」），但預覽摘要以前只認逐列警告，旁邊明明寫著略過、上限和讀不到，它卻說略過 0 張、沒達上限、沒失敗；手機上整批還只算 1 張、匯入上限還被算成略過的卡。純照片卡以前預覽會印出 ![photo](data:...) 語法和一串 base64，不會講明這是照片；太長或多行的那一面會把樣本列淹掉，手機上裁切處的 emoji 還可能被切成半個；分享預覽的標籤清單以前默默只留 12 個；預覽張數填損壞值時，手機變成沒有樣本、桌面卻是 5 張，兩邊不一致。現在整批照張數算、上限和讀不到照實講、樣本是白話一行、標籤總數一起帶著、張數兩邊同樣治癒。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.538] - 2026-12-31

v3.10.538 — Deck editing re-checked, the deck written the way the deck form reads is the same deck (plain words): a deck whose name sat under 牌組名稱 / title or whose cards sat under 卡片 / items, or whose id sat under deck_id — the words on the deck form — restored with the whole deck gone in backups, or as an empty deck called "Deck" on the phone, share packs included; a name stored as lines or {text: ...}, the shapes card sides already read, healed to "Deck", and cards stored as a {key: card} map or one bare card object dropped the same way, and a blank or junk name/cards blocked the good 牌組名稱/卡片 twin beside it. Any spelling counts now, phone and desktop; junk still counts as junk and a good canonical deck still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 牌組編輯再檢查、照牌組表單讀起來的樣子寫的牌組就是同一副牌組（白話）：牌組名稱如果存在「牌組名稱／title」底下、卡片存在「卡片／items」底下，或編號存在「deck_id」底下——就是牌組表單上寫的字——以前還原備份時整副牌組會不見，手機上會變成一副叫「Deck」的空牌組，分享包也一樣；名稱寫成清單或 {text: ...}，卡片那一面早就這樣讀了，以前會治癒成「Deck」；卡片寫成 {編號: 卡片} 對照表或一張裸卡物件，也會整批掉掉；正式欄位是空白或損壞值時，旁邊好的「牌組名稱／卡片」也進不來。現在任何寫法都算，手機桌面一致；損壞照樣算損壞，好的正式牌組照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.537] - 2026-12-31

v3.10.537 — Card editing re-checked, the side written the way the form reads is the same side (plain words): a card whose question sat under 題目 / 問題 / front / 正面 or whose answer sat under 答案 / back / 背面 — the words on the edit form and the deck markers — restored with the whole card gone, in backups, share packs and Gemini rows, phone and desktop; a side stored as lines (["line1", "line2"]) or {text: ...}, the shapes hint and tags already read, dropped the same way, and a blank or junk q/a blocked the good 題目/答案 twin beside it. Any spelling counts now; junk still counts as junk and a good canonical side still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 卡片編輯再檢查、照表單讀起來的樣子寫的那一面就是同一面（白話）：題目如果存在「題目／問題／front／正面」底下，或答案存在「答案／back／背面」底下——就是編輯表單上寫的字和牌組標記——以前還原時整張卡會不見，備份、分享包和 Gemini 回傳都一樣，手機桌面一致；那一面寫成清單（["line1", "line2"]）或 {text: ...}，提示和標籤早就這樣讀了，以前也會整張掉掉；正式欄位是空白或損壞值時，旁邊好的「題目／答案」也進不來。現在任何寫法都算；損壞照樣算損壞，好的正式那一面照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.536] - 2026-12-31

v3.10.536 — Appearance settings re-checked, the appearance written the way it reads is the same appearance (plain words): the theme stored under 主題 / 更多主題 / 外觀 / appearance / color_theme survived as an unknown key while the UI flipped back to light beside it, the remembered picks under 淺色主題 / 夜晚主題 and the switches under 減少動畫 / 震動 did too, the choice written "dark mode" / 深色模式 / 櫻吹雪粉主題 / {id: "sakura"} healed to light or dropped on restore, a junk canonical theme blocked a good 主題 twin, and a switch written 開啟 / enabled healed off beside the word. Any spelling counts now, phone and desktop, in backup settings, stored phone state and first paint; junk still counts as junk and a good canonical appearance still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 外觀設定再檢查、照讀起來的樣子寫的外觀就是同一份外觀（白話）：主題如果存在「主題／更多主題／外觀／appearance／color_theme」底下，以前會變成未知欄位，旁邊的介面自己翻回淺色；記住的淺色／夜晚選擇存在「淺色主題／夜晚主題」、開關存在「減少動畫／震動」也一樣；選擇寫成「dark mode／深色模式／櫻吹雪粉主題」或 {id: "sakura"}，以前會治癒回淺色、或還原時被丟掉；正式欄位是損壞值時，旁邊好的「主題」也進不來；開關寫「開啟／enabled」以前還會治癒成關閉。現在任何寫法都算，手機桌面一致，備份設定、手機儲存狀態和首屏都一樣；損壞照樣算損壞，好的正式外觀照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.535] - 2026-12-31

v3.10.535 — Language setting re-checked, the language written the way it reads is the same language (plain words): a language stored under 語言 / locale / ui_language survived as an unknown key while the UI flipped back to Chinese beside it, the choice written "en-US" / "eng" / "英文" or "zh-Hans" / "cht" / "簡體中文" healed to Chinese or dropped on restore, a junk canonical language blocked a good 語言 twin, and "中文" read as English in labels while "EN" / "en-US" fell through checks that only knew "en". Any spelling counts now, phone and desktop; junk still counts as junk and a good canonical language still wins. Gemini photo cards unchanged; 24 soft themes unchanged. 語言設定再檢查、照讀起來的樣子寫的語言就是同一種語言（白話）：語言如果存在「語言／locale／ui_language」底下，以前會變成未知欄位，旁邊的介面自己翻回中文；選擇寫成「en-US／eng／英文」或「zh-Hans／cht／簡體中文」，以前會治癒回中文、或還原時被丟掉；正式欄位是損壞值時，旁邊好的「語言」也進不來；「中文」在標籤裡以前還會被讀成英文，「EN／en-US」也會掉出只認「en」的檢查。現在任何寫法都算，手機桌面一致；損壞照樣算損壞，好的正式語言照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.534] - 2026-12-31

v3.10.534 — Read-aloud settings re-checked, the rate and language written the way they read are the same setting (plain words): a rate written "65%" / full-width / "x0.65" / "0.65倍" / the displayed 慢速 label healed to normal speed beside the slow rate it plainly says, a negative rate clamped to the floor on desktop while the phone healed it to normal, and a language written "zh_TW" / "zh-Hant" / "中文" found no macOS voice beside the voice that fits while a junk or missing language crashed or rode into the engine as-is; on the phone a zh-Hant voice lost to a zh-CN voice listed first and the device default voice lost to a novelty voice listed before it, and Czech/Urdu/Pashto/Macedonian/Serbian/Kazakh cards read as English/Russian/Persian. Any spelling counts now, phone and desktop; junk still counts as junk and a language with no voice still says so plainly instead of misreading. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). 朗讀設定再檢查、照讀起來的樣子寫的語速和語言就是同一份設定（白話）：語速寫成「65%」、全形、「x0.65」、「0.65倍」或畫面顯示的「慢速」，以前會治癒回正常速度，旁邊明明寫著慢速；負數語速在桌面會被夾到最慢、手機卻治癒回正常，兩邊不一致；語言寫成「zh_TW／zh-Hant／中文」，以前在 Mac 上找不到明明合適的語音，損壞或沒寫的語言還會讓桌面出錯、或原樣丟給語音引擎。手機上 zh-Hant 語音以前會輸給排在前面的 zh-CN 語音，裝置預設語音也會輸給排在前面的搞怪語音；捷克文／烏爾都文／普什圖文／馬其頓文／塞爾維亞文／哈薩克文的卡以前還會被當英文／俄文／波斯文唸。現在任何寫法都算，手機桌面一致；損壞照樣算損壞，真的沒有語音的語言照樣白話講明、不硬唸錯。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.533] - 2026-12-31

v3.10.533 — FSRS settings re-checked, the setup written the way the sheet reads is the same setup (plain words): the FSRS setup stored under 排程 / 想記住多少 / scheduler / retention survived as unknown keys while FSRS un-chose itself and retention reset to 90% beside them, the choice written as its displayed label (依記憶調整 FSRS / 經典排程 SM-2) healed back to SM-2 or dropped on restore, "95%" healed to the 90% default, a boolean healed to 97%/80% instead of counting as junk, and typing 90% in the box labelled 80-97% was refused. Any spelling counts now, phone and desktop, in backup settings and stored phone state; a junk canonical setting no longer blocks a good 排程 twin, junk still counts as junk and a good canonical setting still wins. Gemini photo cards unchanged; 24 soft themes unchanged. FSRS 設定再檢查、照畫面讀起來的樣子寫的設定就是同一份設定（白話）：FSRS 設定如果存在「排程／想記住多少／scheduler／retention」底下，以前會變成未知欄位，旁邊的 FSRS 自己取消、保留率重置回 90%；選擇寫成畫面顯示的名字（依記憶調整 FSRS／經典排程 SM-2），以前會治癒回經典排程、或還原時被丟掉；「95%」以前會治癒成預設 90%，布林值還會治癒成 97%／80%，不算損壞；在標著 80–97% 的欄位打「90%」以前也會被拒絕。現在任何寫法都算，手機桌面一致，備份設定和手機儲存狀態都一樣；正式欄位是損壞值時，旁邊好的「排程」也進得來，損壞照樣算損壞，好的正式設定照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.532] - 2026-12-31

v3.10.532 — Study plan quotas re-checked, the quota written the way the box reads is the same quota (plain words): a plan whose quotas sat under 每日新卡 / 每日複習 / new_quota / review_quota / DailyNew / daily-new, or whose target sat under 目標日期 / exam_date / deadline, was no plan at all — it cleaned to nothing beside the quotas it could not see, and a plan stored under 學習計畫 survived as an unknown key with no plan active; a junk canonical plan also blocked a good 學習計畫 twin beside it, in backup settings and in stored phone state. Typing 30張 in the box labelled 每日新卡（張） was refused as invalid too, though a stored "30張" already healed to 30. Any spelling counts now, phone and desktop; 30.5 / 30abc still count as junk, an explicit 0 stays 0, a good canonical plan still wins over its twin, and an explicit null still clears the plan. Gemini photo cards unchanged; 24 soft themes unchanged. 學習計畫配額再檢查、照欄位讀起來的樣子寫的配額就是同一個配額（白話）：配額如果存在「每日新卡／每日複習／new_quota／review_quota／DailyNew／daily-new」底下，或目標日期存在「目標日期／exam_date／deadline」底下，以前會變成根本沒有計畫——看不見的配額旁邊，整份計畫被清成不存在；計畫如果存在「學習計畫」底下，也會變成未知欄位、旁邊沒有任何計畫在跑；正式欄位是損壞值時，旁邊好的「學習計畫」也進不來，備份設定和手機儲存狀態都一樣。在標著「每日新卡（張）」的欄位打「30張」以前也會被當填錯，明明存起來的「30張」早就治癒成 30。現在任何寫法都算，手機桌面一致；30.5／30abc 照樣算損壞，明確填 0 照樣是 0，好的正式計畫照樣贏過雙胞胎，明確清除照樣清除。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.531] - 2026-12-31

v3.10.531 — Daily goal re-checked, the goal written the way the box reads is the same goal (plain words): a goal stored under 每日目標 / 每日目標張數 / 今日目標 / daily_target / goal / target survived as an unknown key while the goal reset to the default beside it, and a goal written "30張" / "30 cards" with a full-width sign, or as {cards: 30} / [30] from another app's export, restored as junk and healed to 20 over the local goal; a junk canonical goal also blocked a good 每日目標 twin beside it, in backup settings and in stored phone state. Typing 30張 in the box labelled 每日目標（張） was refused as invalid too. Any spelling counts now, phone and desktop; 30.5 / 30abc still count as junk and a good canonical goal still wins over its twin. Gemini photo cards unchanged; 24 soft themes unchanged. 每日目標再檢查、照欄位讀起來的樣子寫的目標就是同一個目標（白話）：目標如果存在「每日目標／每日目標張數／今日目標／daily_target／goal／target」底下，以前會變成未知欄位、跟重置回預設的目標並排留著；目標寫成「30張」／「30 cards」、全形正負號，或別的程式匯出的 {cards: 30}／[30]，還原時以前會算成損壞、治癒成 20 蓋掉本地目標；正式欄位是損壞值時，旁邊好的「每日目標」也進不來，備份設定和手機儲存狀態都一樣。在標著「每日目標（張）」的欄位打「30張」以前也會被當填錯。現在任何寫法都算，手機桌面一致；30.5／30abc 照樣算損壞，好的正式目標照樣贏過雙胞胎。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.530] - 2026-12-31

v3.10.530 — Statistics charts re-checked, the bars beside the number count the same progress (plain words): progress stored under a look-alike card id or as Due / LastReviewed / Right-Wrong-Reps counted as due and answered beside the chart, yet the next-14-days forecast bars stayed empty, the mastery progress bar read unseen, and the statistics report called the card new with no mastered count. Any spelling counts in the charts too now, phone and desktop; a suspended alias still stays out of the forecast and junk days still count as nothing. Gemini photo cards unchanged; 24 soft themes unchanged. 統計圖表再檢查、數字旁邊的柱子算的是同一份進度（白話）：進度如果存在看起來一樣的卡片編號下，或寫成 Due／LastReviewed／Right-Wrong-Reps，圖表旁邊明明算得到到期和作答，未來 14 天預測柱子卻是空的，掌握進度條讀成還沒學，統計報告還把卡片算成新卡、沒有精熟數。現在圖表也照任何寫法算，手機桌面一致；暫停別名照樣不進預測，損壞日期照樣不算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.529] - 2026-12-31

v3.10.529 — Gemini review follow-up (plain words): the question and meaning typed before on-device photo making now cap at 1000 characters like the recognised text beside them, phone and desktop, so a pasted wall of text cannot ride into every card. The other Gemini item — a cross-tab reset during the multiple-choice pause grading twice — was checked and is not a defect: sync bumps the session token before settling and every pending-answer flush checks that token, so the stale answer can never grade and re-answering grades once; a test now pins that proof. Gemini photo cards unchanged; 24 soft themes unchanged (photo cards Gemini; suspend removed). Gemini 查錯跟進（白話）：本機做卡前先打的題目和意思，現在跟旁邊辨識出來的文字一樣上限 1000 字，手機桌面一致，貼上一整面文字不會跟著進每一張卡。Gemini 另一項——跨分頁同步在選擇題停留內重置會重複計分——查證後不屬實：同步會先換掉 session token 才結算，每個待計分答案的沖銷也都檢查 token，舊答案永遠計不了分，重新作答只計一次；現在有測試釘住這個證明。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.528] - 2026-12-31

v3.10.528 — Achievement badges re-checked, the progress beside the badge is the progress in it (plain words): progress stored under a look-alike card id (upper-case or full-width) ranked as mastered in Learn, yet the badge and dashboard sweeps read only the exact key, so the stats page counted zero answers and zero mastered beside it; on the phone the answer count also read only exact right/wrong fields, so Right/Wrong progress unlocked the mastered badge while the answer badges read zero. A match best written match_best_6 / matchBest06 or as text (full-width digits) also counted for the cleaner and the other end but not for the badge collector, and a 60.04-second best displayed as "60" beside the still-locked one-minute badge because the current value and the detail both rounded to whole seconds. The badge summary also counted unlocked written "false" / 未解鎖 as unlocked. Any spelling counts now, phone and desktop, the best shows its hundredths, and 已解鎖 / ✓ counts as unlocked while "false" / 未解鎖 does not. Gemini photo cards unchanged; 24 soft themes unchanged. 成就徽章再檢查、徽章旁邊的進度就是徽章裡的進度（白話）：進度如果存在看起來一樣的卡片編號下（大寫或全形），學習模式就讀得到、算掌握，但徽章和首頁統計只認精確的編號，統計頁旁邊卻算成零題、零張掌握；手機上答案數也只認精確的 right/wrong 欄位，所以 Right/Wrong 的進度能解鎖掌握徽章，答案徽章卻讀成零。配對最佳成績寫成 match_best_6／matchBest06、或寫成文字（全形數字），清理和其他一端都算，徽章收集時卻不算；60.04 秒的最佳成績還會顯示成「60」，旁邊的一分鐘徽章明明還沒解鎖，因為目前值和明細都四捨五入成整秒。徽章摘要還把寫成「false」／「未解鎖」的算成已解鎖。現在任何寫法都算，手機桌面一致，最佳成績顯示到百分之一秒，「已解鎖」／✓ 算解鎖，「false」／「未解鎖」不算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.527] - 2026-12-31

v3.10.527 — Reminders re-checked, off stays off and once a day means once (plain words): the reminder switch written under its other names — reminders, notification, daily_reminder, reminder_enabled, 提醒開關, 每日提醒 — with the switch off healed back on, and a switch value written the way it reads (開啟 / enabled / ✓) healed off, so a hand-edited backup or another app's export flipped the switch both ways; the phone notify switch read 開啟 as off too. The once-a-day stamp under reminded_date, last_reminded or 提醒日期 was an unknown key beside the one name read, so restoring fired the reminder again the same day, and a stamp of tomorrow (the clock went back after today's reminder fired) fired again instead of counting as already reminded, while a far-future junk stamp now heals instead of muting reminders. Any spelling counts now, phone and desktop, stamp twins keep the latest valid day. Gemini photo cards unchanged; 24 soft themes unchanged. 提醒再檢查、關了就是關了、一天一次就是一次（白話）：提醒開關如果寫在其他名字底下——reminders、notification、daily_reminder、reminder_enabled、提醒開關、每日提醒——而且是關的，以前會治癒回開啟；開關的值寫成讀起來的樣子（開啟／enabled／✓），以前反而會治癒成關閉，手改過的備份或別的程式匯出，兩邊都會把開關翻反；手機的通知開關把「開啟」讀成關也一樣。一天一次的日期戳如果寫在 reminded_date、last_reminded 或提醒日期底下，以前是未知欄位、跟唯一讀的那個名字並排留著，還原後同一天會再跳一次提醒；日期戳是明天（今天的提醒跳過之後時鐘往回調）以前也會再跳，不算已經提醒過；日期戳寫到很久以後那種損壞值，現在會治癒、不會把提醒悶掉。現在任何寫法都算，手機桌面一致，日期戳雙胞胎留最新的一天。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.526] - 2026-12-31

v3.10.526 — Quick search re-checked, every row findable by its own words (plain words): searching 今日 / 錯題 / 收藏 / 洗牌 found nothing though the today card and mode sheet are right there, and camera / album / draw a card, the Gemini key row, deck cover, daily goal / FSRS scheduler and the damaged-data recovery row were missing from quick search too — 拍照 found only the generic image row and Gemini / 繪製 / 封面 / 每日目標 found nothing. All of them are rows now, in both languages; today runs the start itself so an empty today says so instead of closing quietly. A deck row is that deck, not its slot: rows keyed by index pointed at the next deck after another tab deleted or reordered decks, and running the current deck restarted the session the deck sheet leaves alone — rows resolve by stable deck id, the current deck says so and does nothing. The theme entry also reads 更多主題 / More themes, the name asked for, on phone and desktop, and searching it finds the picker. Gemini photo cards unchanged; 24 soft themes unchanged. 快速搜尋再檢查、每一列都用自己的字找得到（白話）：以前搜「今日／錯題／收藏／洗牌」什麼都找不到，明明今日推薦和練習模式就在那裡；拍照／選圖／繪製字卡、Gemini 鑰匙那一列、牌組封面、每日目標／FSRS 排程，還有損壞資料救援，也都不在快速搜尋裡——搜「拍照」只找到泛用的圖片列，搜「Gemini／繪製／封面／每日目標」什麼都沒有。現在這些都是快速搜尋的列，中英文都找得到；今日推薦直接跑開始本身，今天沒東西時會講明，不會默默關掉。牌組列就是那副牌組、不是它的位置：以前照位置編號，另一分頁刪掉或重排牌組後，選中的列會變成下一副牌組；選目前牌組還會重開練習，牌組清單明明不會。現在照牌組自己的編號找，目前牌組會標明、選了也不做事。主題入口也改成要求的名字「更多主題 / More themes」，手機桌面一樣，搜這個名字也找得到主題選單。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.525] - 2026-12-31

v3.10.525 — Keyboard shortcuts re-checked, one press one action and Shift is not plain (plain words): Shift+Space (scroll-up) used to reveal the answer and Shift+Right (extend-selection) skipped the card, though Shift+letter already refused to be the plain shortcut; Win/Super combos in the browser also acted as Ctrl combos behind the OS surface (Win+N/V/Z/K/F), which desktop fixed long ago; NumLock-off keypad navigation was dead on desktop (keypad 6 did nothing while Right skipped, menus ignored keypad arrows) while the keypad grades; a held Enter activated a focused phone button or file label on every auto-repeat, and desktop Ctrl+Shift+V or a held Ctrl+V pasted a photo through a side binding the shortcut rules reject. Keys that look like the listed keys also work now — an Arabic-layout digit row (١-٤), a French ² key, Cyrillic с/х for C/X — like fullwidth twins already did. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤快捷鍵再檢查、一次按壓一個動作、Shift 不是普通鍵（白話）：Shift+空白鍵（往上捲）以前會顯示答案，Shift+右方向鍵（延伸選取）會跳過卡片，明明 Shift+字母早就拒絕當普通快捷鍵；瀏覽器裡的 Win／Super 組合也會在系統畫面底下當成 Ctrl 組合觸發（Win+N/V/Z/K/F），桌面版早就修好了；桌面版數字鍵盤關掉 NumLock 後方向鍵是死的（數字鍵盤 6 按了沒反應，右方向鍵卻會跳下一張，選單也不理數字鍵盤方向鍵），明明數字鍵盤可以評分；手機上長按 Enter 會讓焦點所在的按鈕或選檔標籤被重複觸發，桌面版 Ctrl+Shift+V 或長按 Ctrl+V 也會繞過快捷鍵規則貼上照片。看起來跟清單上一樣的按鍵現在也能用——阿拉伯鍵盤的數字列（١-٤）、法文鍵盤的 ² 鍵、西里爾字母 с/х 當 C/X——跟全形鍵早就一樣。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.524] - 2026-12-31

v3.10.524 — Drag-and-drop re-checked, one sheet at a time and nothing vanishes quietly (plain words): a photo, a backup and a share pack dropped together used to open all three sheets stacked, even though the note said one at a time, and confirming the backup replaced the decks under the open photo editor; the first interactive file runs now and the rest are reported, drop them again. A folder some browsers hand over with no file at all vanished silently beside the files that did import, and handing files to the import input failing outright (older Safari) was a silent skip — both say so in plain words now. A photo named .avif, .bmp, .heif, .jfif, .svg or .tiff, a deck name with a look-alike trailing space, and a Markdown or PDF file with no extension also route the way they look instead of "unsupported". Gemini photo cards unchanged; 24 soft themes unchanged. 拖放再檢查、一次一個畫面、什麼都不會默默消失（白話）：照片、備份和分享包一起拖進來，以前會三個畫面疊著開，明明提示就寫一次只能處理一份，確認備份還原還會把開著的照片編輯底下的牌組換掉；現在第一份互動檔案先跑，其餘會講明、請再拖一次。有些瀏覽器把資料夾交過來時根本沒有檔案，以前會在有匯入的檔案旁邊默默消失；把檔案交給匯入欄位直接失敗（舊 Safari）以前也是默默跳過——現在都會用白話講明。照片副檔名是 .avif、.bmp、.heif、.jfif、.svg 或 .tiff，牌組檔名尾巴黏著看起來一樣的空格，還有沒有副檔名的 Markdown 或 PDF，現在也照看起來的樣子分流，不再說不支援。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.523] - 2026-12-31

v3.10.523 — Copy/paste re-checked, pasted notes read the way they look (plain words): the separator split used priority order, so "apple: 蘋果 - fruit" split at the hyphen inside the answer and made the wrong card; a bold term beside a separator became a cloze blank instead of the term; Q:/A: lines copied inside a list became two fake cards; a pasted Markdown table made no cards at all and its header counted as skipped; look-alike separators (full-width hyphen, minus, arrow) and CR-only or Unicode line breaks glued or skipped whole lines on the phone, and blockquote/checkbox/heading furniture polluted questions. The earliest separator splits now, a bold/code/link term or answer reads as the word inside, list Q:/A: is the same marker, table rows are cards with header and separator rows as furniture, and look-alike separators and line breaks read the same, phone and desktop; a bold sentence still makes a cloze card. Copy also tells the truth: the phone fallback selects read-only with an explicit range (iOS Safari), and a desktop clipboard failure says so in plain words instead of raising or claiming success. Gemini photo cards unchanged; 24 soft themes unchanged. 複製貼上再檢查、貼上的筆記照看起來的樣子讀（白話）：以前分隔符號照優先順序切，所以「apple: 蘋果 - fruit」會切在答案裡的連字號、做出錯的卡；粗體詞放在分隔符號旁邊會變成填空空格、不是詞本身；Q:/A: 如果是從清單裡複製的，會變成兩張假卡；貼上的 Markdown 表格以前一張卡都做不出來、表頭還算成跳過；看起來一樣的分隔符號（全形連字號、減號、箭頭）和只有 CR 或 Unicode 換行，在手機上會把整行黏住或跳過，引言、核取方塊、標題這些裝飾也會污染題目。現在最早出現的分隔符號就是切點，粗體／程式碼／連結包住的詞或答案照裡面的字讀，清單裡的 Q:/A: 就是同一個標記，表格列就是卡、表頭和分隔列是裝飾，看起來一樣的分隔符號和換行都照同樣方式讀，手機桌面一致；粗體句子照樣做填空卡。複製也講實話：手機備援改成唯讀加明確選取範圍（iOS Safari），桌面剪貼簿失敗會用白話講明，不再出錯或假裝成功。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.522] - 2026-12-31

v3.10.522 — Hint re-checked, the hint written the way the field reads is the same hint (plain words): only Hint:/提示： lines were read in a deck file, so an 例句：, Example:, Sentence: or 提示欄： line — the spellings the hint key and the CSV header already accept — fell through as answer text, polluting the answer and losing the hint. A hint stored as lines or as {text: ...} in a hand-edited backup or another app's export also restored with the hint silently gone, while tags already read every shape. And a hint spelling the answer with a look-alike letter or digit — a Cyrillic а in Pаris, x² for x2, ٢ for 2 — printed verbatim before reveal, though multiple-choice options already read those as the same option. All of these read the same now, phone and desktop; a literal 例句： line inside an answer still round-trips escaped, and a genuinely different hint still shows. Gemini photo cards unchanged; 24 soft themes unchanged. 提示欄再檢查、照欄位讀起來的樣子寫的提示就是同一個提示（白話）：牌組檔裡以前只認 Hint:／提示：，所以例句：、Example:、Sentence: 或提示欄：這一行——提示欄位和 CSV 表頭早就接受的寫法——會掉進答案文字裡，把答案弄髒、提示也不見。提示如果在手改過的備份或別的程式匯出裡寫成清單、或 {text: ...}，還原時以前也會默默消失，標籤卻早就什麼形狀都讀。提示如果用看起來一樣的字母或數字拼出答案——Pаris 裡的西里爾 а、x² 就是 x2、٢ 就是 2——以前會在翻面前原樣印出來，明明選擇題選項早就把這些讀成同一個選項。現在這些都照同樣方式讀，手機桌面一致；答案裡真的有例句：這一行，寫出時照樣跳脫、往返不變；真的不同的提示照樣顯示。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.521] - 2026-12-31

v3.10.521 — Starred re-checked, the star written the way it reads is the same star (plain words): a star written under 收藏 (the word on the button), favorited, or is_favorite / isFavorite used to sit as an unknown extra beside favorite/starred/star, so the card or deck showed unstarred and sat out starred practice, and a star value written as the filled-star mark or 收藏 healed to unstarred the same way, while a star alias twin surviving on a phone deck resurrected the star after un-starring. The starred scope written favorite, favourite, starred, 收藏 or 收藏專練 (the words on the chip and the quick entry) also healed to all, silently practising the whole deck, and starred decks stored under 收藏牌組 / favourite_decks / starred_decks, as one deck name or a deck map, dropped wholesale on restore. All of these read the same now, phone and desktop; the hollow-star mark and 未收藏 stay unstarred, and a junk scope still means all. Gemini photo cards unchanged; 24 soft themes unchanged. 收藏星號再檢查、照讀起來的樣子寫的星號就是同一顆星（白話）：星號如果寫在「收藏」（按鈕上就是這個字）、favorited 或 is_favorite／isFavorite 欄位下，以前會被當成未知欄位留著，卡片或牌組看起來沒收藏、也進不了收藏專練；星號的值寫成實心星星符號或「收藏」，以前也會治癒成沒收藏；手機牌組上留著的星號別名雙胞胎，取消收藏後還會把星號復活。收藏範圍寫成 favorite、favourite、starred、「收藏」或「收藏專練」（選項和快速入口上就是這些字），以前會治癒成全部，默默練整副牌組；收藏牌組存在「收藏牌組」／favourite_decks／starred_decks 欄位下，或寫成一個牌組名、或對照表，還原時以前整份被丟掉。現在這些都照同樣方式讀，手機桌面一致；空心星星符號和「未收藏」照樣是沒收藏，真的損壞的範圍照樣是全部。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.520] - 2026-12-31

v3.10.520 — Tags re-checked, tags written any way are the same tags (plain words): only a list under the exact "tags" spelling was read, so a hand-edited backup or share pack (or a Gemini row) carrying tags as one string ("food bar"), a {food: true} map, or under tag/標籤/labels restored with every tag silently gone, while the desktop backup cleaner kept Food/food/ＦＯＯＤ as three tags beside the phone's one and tag counts split between spellings, counting a card twice for two spellings of one tag. Any spelling or shape counts now, phone and desktop: the canonical spelling wins, a blank or junk one falls through to a look-alike, look-alike tags dedupe to the one canonical tag, and counts count a card once per tag. Gemini photo cards unchanged; 24 soft themes unchanged. 標籤再檢查、標籤怎麼寫都是同一批標籤（白話）：以前只認精確的 tags 欄位名加清單形狀，手改過的備份或分享包（或 Gemini 回傳的一列）把標籤寫成一串（「food bar」）、{food: true} 的對照表，或放在 tag／標籤／labels 欄位下，還原時標籤會整批默默不見；桌面備份清理還把 Food／food／ＦＯＯＤ 留成三個標籤，手機卻只有一個，標籤計數也跟著寫法分裂，一張卡寫了同一標籤的兩種寫法還會算兩次。現在任何寫法或形狀都算，手機桌面一致：正式寫法優先，空白或損壞的會往下找看起來一樣的寫法，看起來一樣的標籤收成同一個，計數每張卡每個標籤只算一次。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.519] - 2026-12-31

v3.10.519 — Deck covers re-checked, a cover written the way it reads is the same cover (plain words): only the exact color/icon field spellings and id values were read, so a hand-edited settings file or backup (or one written with the IME left in full-width mode) carrying Color/Icon, colour/glyph or 顏色/圖示, or the names the picker itself shows (天空藍 / Sky blue, 星星 / Star, the hex, the emoji), restored with the custom cover silently back at the derived default. A cover with only one half chosen — or the other half junk — also dropped wholesale instead of keeping the chosen half, setting one half alone cleared the whole cover, and on the phone a cover stored under a look-alike key spelling was invisible to lookup while desktop found it. Any spelling counts now, phone and desktop: the canonical spelling wins, a blank or junk one falls through to a look-alike, the chosen half sticks with the other half from the cover already showing, and "sky/star" or ["sky", "star"] reads as the pair it names. Gemini photo cards unchanged; 24 soft themes unchanged. 牌組封面再檢查、照讀起來的樣子寫的封面就是同一個封面（白話）：以前只認精確的 color/icon 欄位名和編號值，手改過的設定檔或備份（或輸入法停在全形寫的）用 Color/Icon、colour/glyph 或顏色/圖示，或寫成選擇器自己顯示的名字（天空藍 / Sky blue、星星 / Star、色碼、emoji），還原時自訂封面會默默變回預設。只選了一半的封面——或另一半是損壞值——以前也整份被丟掉，不會保留選好的那一半；只設定一半還會把整個封面清掉；手機上封面如果存在看起來一樣的鍵寫法下，查的時候找不到，桌面卻找得到。現在任何寫法都算，手機桌面一致：正式寫法優先，空白或損壞的會往下找看起來一樣的寫法，選好的那一半會留著、另一半用現在顯示的封面，"sky/star" 或 ["sky", "star"] 也照它寫的那一對讀。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.518] - 2026-12-31

v3.10.518 — Folders re-checked, a look-alike folder is the same folder (plain words): only the exact id/name/decks spellings were read, so a hand-edited settings file or backup (or one written with the IME left in full-width mode) carrying Name/Decks or the full-width keys restored as an empty folder literally called "Folder", its decks gone, while two folders whose names look the same (full-width ENGLISH beside english) survived cleaning as indistinguishable twins even though creating and renaming refuse duplicates and backup merge folds them into one. A membership written as one deck key, a {deck: true} map or member objects also dropped wholesale, a duplicated deck key counted as two decks present and two missing in the folder summary, and renaming or creating onto another folder's name succeeded in the core functions because only the caller checked. Any spelling counts now, phone and desktop: the canonical spelling wins and a blank one falls through, same-named folders merge with their decks unioned, a look-alike folder id is the same folder, and duplicate create/rename is refused in the core. Gemini photo cards unchanged; 24 soft themes unchanged. 資料夾再檢查、看起來一樣的資料夾就是同一個資料夾（白話）：以前只認精確的 id/name/decks 寫法，手改過的設定檔或備份（或輸入法停在全形寫的）用 Name/Decks 或全形欄位名還原時，會變成一個真的叫「Folder」的空資料夾，裡面的牌組不見；兩個名字看起來一樣的資料夾（全形 ENGLISH 旁邊放 english）清理後還會並排活著、長得一模一樣分不出來，明明建立和改名都拒絕重複、備份合併也會把它們折成一個。成員寫成一個牌組編號、{牌組: true} 的對照表或成員物件，以前也整份被丟掉；同一個牌組編號重複寫，資料夾摘要會算成兩副在、兩副不見；改名或建立成另一個資料夾的名字，在核心函式裡還會成功，因為只有呼叫端在檢查。現在任何寫法都算，手機桌面一致：正式寫法優先、空白的會往下找看起來一樣的寫法，名字一樣的資料夾會合併、牌組取聯集，看起來一樣的資料夾編號就是同一個資料夾，建立／改名重複在核心就拒絕。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.517] - 2026-12-31

v3.10.517 — Mistake book re-checked, a miss written the way it reads is still a miss (plain words): the recent-answers window written with the words and marks the book itself shows — "wrong"/"correct", "✗"/"✓", "錯"/"對", full-width "ｆａｌｓｅ", "1.0" — or as one string ("0,1,0", "010", "✗✓✗"), or under a look-alike key (recentResults), used to drop wholesale, so a just-missed card silently left the mistake book and lifetime counters decided instead. Legacy counters written Right/Wrong/Reps never entered the book on raw sweeps either, a miss stamped LastWrong sorted as junk on a score tie, and suspended written under a look-alike key stayed in every scope. All of these read the same now, phone and desktop; two correct in a row still graduate, junk still stays junk. Gemini photo cards unchanged; 24 soft themes unchanged. 錯題本再檢查、照讀起來的樣子寫的答錯還是答錯（白話）：最近作答紀錄如果寫成錯題本自己顯示的字和符號——「wrong」/「correct」、「✗」/「✓」、「錯」/「對」、全形「ｆａｌｓｅ」、「1.0」——或寫成一串（「0,1,0」、「010」、「✗✓✗」），或放在看起來一樣的欄位名下（recentResults），以前會整份被丟掉，剛答錯的卡默默離開錯題本，改由累積次數決定。舊紀錄的次數寫成 Right/Wrong/Reps，以前也不會進錯題本；答錯日期寫成 LastWrong，同分時會被當損壞排到最後；暫停寫在看起來一樣的欄位名下，還會留在每個範圍裡。現在這些都照同樣方式讀，手機桌面一致；連續答對兩次照樣畢業，真的損壞的照樣不算。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.516] - 2026-12-31

v3.10.516 — Match re-checked, the same value is the same tile (plain words): tiles that are the same value written another way used to share a board — "2" beside "2.0", "1e3" beside "1000", "50%" beside "50 percent", "2026/12/31" beside "2026-12-31" — so either answer tile looked right for either question, and a card asking "2" with answer "2.0" paired with itself. Same-value tiles never share a board now, phone and desktop. A raw cloze span that reached a card without parsing also printed its syntax on the tile ("Paris is in c1::France" beside the France tile); the question tile masks it like a parsed cloze card and the answer tile reads as its answer word. The 6-pair best written matchBest06 / match_best_06 also survived beside the real key — it counted for badges yet was ignored when a finish was compared with the record — and a best written as text (full-width digits) dropped as junk; look-alike best keys merge to the faster time and text bests heal. Junk pair counts and an endless clock also dealt different boards (or crashed the report) on phone vs desktop; both heal the same now. Gemini photo cards unchanged; 24 soft themes unchanged. 配對模式再檢查、同一個值就是同一張磚（白話）：同一個值換一種寫法的磚以前會出現在同一盤——「2」旁邊放「2.0」、「1e3」旁邊放「1000」、「50%」旁邊放「50 percent」、「2026/12/31」旁邊放「2026-12-31」——所以哪一張答案磚看起來都對，題目是「2」、答案是「2.0」的卡還會跟自己配成一對。現在同值的磚不會出現在同一盤，手機桌面一致。沒有經過解析就進到卡片的填空語法以前也會原樣印在磚上（「Paris is in c1::France」旁邊就是 France 磚）；現在題目磚會像解析過的填空卡一樣遮起來，答案磚讀成它的答案字。6 對的最佳成績如果寫成 matchBest06／match_best_06，以前會跟真正的鍵並排活著——徽章算得到，結算時卻不拿來跟紀錄比；最佳成績寫成文字（全形數字）還會被當損壞丟掉。現在看起來一樣的最佳成績鍵會合併成較快的那個，文字寫的成績也會治癒。對數亂填、時鐘無限大，以前手機桌面還會發不同的盤（或讓成績單當掉）；現在兩邊治癒一致。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.515] - 2026-12-31

v3.10.515 — Timed exam re-checked, what you type is what you get (plain words): on the phone, blank or junk question/time fields silently became 20 questions / 10 minutes, 2.9 questions became 2, 20abc became 20, and 9999 minutes became a week-long exam, while desktop kept the sheet open and explained the range. Both read the same now: 1 to however many can be asked, 1-180 minutes, invalid input keeps the sheet open with the range in plain words, full-width digits count the same, and the sheet never opens already invalid when the scope is smaller than 20. "Available" is now questions that can actually be asked, counted once each — duplicate copies and cards with no possible options used to inflate it (desktop counted the whole scope and opened the sheet even when nothing could be asked, then probed every card against the whole deck). Desktop also announced "under a minute" / "last 10 seconds" up to a second early; the score sheet can no longer pass 100 points, an endless time no longer prints as Infinity hours, and a clock moved backwards mid-exam no longer shows more time left than the limit. Gemini photo cards unchanged; 24 soft themes unchanged. 計時考試再檢查、填多少就是多少（白話）：手機上題數或時間留空、亂填，以前會默默變成 20 題／10 分鐘，題數填 2.9 變 2 題、填 20abc 變 20 題，時間填 9999 分鐘就變成考一個禮拜；桌面卻會把表單留著、講清範圍。現在手機桌面一致：題數 1 到可出題的張數、時間 1–180 分鐘，填錯表單不關、用白話講清範圍，全形數字照樣算，範圍不到 20 張時表單也不會一打開就已經填錯。「可出題」現在是真的出得了的題目、每張只算一次——重複的卡和湊不出選項的卡以前會把數字灌水（桌面算的是整個範圍，連一題都出不了也會打開表單，開始時還逐張拿去跟整副牌比）。桌面「剩不到 1 分鐘」「最後 10 秒」以前會提早將近一秒講，現在不會；成績單不會再超過 100 分，時間也不會再印出無限小時，考試中把時鐘往回調，剩餘時間不會比上限還多。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.514] - 2026-12-31

v3.10.514 — Multiple choice re-checked, options that look the same are the same option (plain words): a letter that looks exactly like a Latin one — Cyrillic а in Pаris, Greek ο in Tοkyo — used to sit next to its twin as two options that look identical and are both right, and superscript or subscript digits did the same (x² next to x2, H₂O next to H2O), while a digit written in another script (٢ for 2) was a different option on the phone and the same number on desktop. The same value written another way also shared a question: 1e3 next to 1000, 50 percent next to 50%, 1'000 next to 1000, 2026/12/31 next to 2026-12-31, and a full-width percent sign broke the mixed-fraction key. All of these read as the same option now, phone and desktop; genuinely different letters and spellings (café is not cafe) still distinguish. Gemini photo cards unchanged; 24 soft themes unchanged. 選擇題再檢查、看起來一樣的選項就是同一個選項（白話）：長得跟英文字母一模一樣的字母——Pаris 裡的西里爾 а、Tοkyo 裡的希臘 ο——以前會跟它真正的寫法並排變成兩個選項，看起來完全一樣、兩個都對；上標和下標數字也一樣（x² 旁邊放 x2、H₂O 旁邊放 H2O），用其他文字寫的數字（٢ 就是 2）在手機上是不同選項、在桌面卻是同一個數字。同一個值換一種寫法也會出現在同一題：1e3 旁邊放 1000、50 percent 旁邊放 50%、1'000 旁邊放 1000、2026/12/31 旁邊放 2026-12-31，全形的百分號還會把帶分數的判定弄壞。現在這些都讀成同一個選項，手機桌面一致；真的不同的字母和拼法（café 不是 cafe）照樣分得出來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.513] - 2026-12-31

v3.10.513 — Learn re-checked, look-alike progress is the same progress (plain words): only exact progress spellings were read, so a hand-edited backup or stats file (or one written with the IME left in full-width mode) carrying Right/Wrong/Reps/Due or recentResults restored "successfully" with the counters kept as unknown extras — Learn read a mastered card as unseen and due, queued it first, and grading started its counters again from zero beside the stale alias. An upper-case or full-width card id in the stats map never matched its card either. All of these read the same now, phone and desktop: known progress fields canonicalise on clean (counts keep the stronger spelling, twins drop so they cannot resurrect, unknown fields survive), the stats key folds to the card's real id, and backup export/merge agree. Gemini photo cards unchanged; 24 soft themes unchanged. 學習模式再檢查、看起來一樣的進度就是同一份進度（白話）：以前只認精確寫法，手改過的備份或進度檔（或輸入法停在全形寫的）用 Right/Wrong/Reps/Due 或 recentResults 還原時會顯示成功，數字卻被當成未知欄位留著——學習模式把已經學會的卡讀成還沒學、又到期，排在最前面先問，作答後數字還從零重新算、舊寫法留在旁邊。進度表裡的卡片編號寫成大寫或全形，也永遠對不到那張卡。現在這些都照同樣方式讀，手機桌面一致：已知的進度欄位清理時會收成正式寫法（數字保留較強的那種、雙胞胎清掉不會復活、未知欄位保留），卡片編號會折回它真正的編號，備份匯出和合併也一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.512] - 2026-12-31

v3.10.512 — On-device photo cards are made for you, no typing (plain words): the Make on this device button used to only scroll to the cover/draw tools and leave a blank required answer to type (real-device screenshot), and saving a photo card with the meaning blank was blocked. It makes ready cards now, phone and desktop: device text recognition when offered covers each text block with the recognised words as the prefilled answer, otherwise the photo's content bands are covered one per card with the band itself as the answer, and even a photo with neither makes one ready card — question and answer prefilled and editable, quiz starts at once, photo never leaves the device. Gemini photo cards unchanged; 24 soft themes unchanged. 本機做卡直接幫你做好、不用打字（白話）：「本機做卡」以前只會捲到遮擋／繪製工具，留一個空白的必填答案要自己打（真機截圖），照片卡意思留空按儲存還會被擋。現在手機桌面都直接做成現成的字卡：裝置有文字辨識就遮住每段文字、辨識到的字就是先填好的答案；沒有就把照片內容一條一條遮起來做卡、那一條本身就是答案；連內容都分不出來也做一張現成的卡——題目和答案先填好、可以改，馬上開始測驗，照片不會傳出去。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.511] - 2026-12-31

v3.10.511 — Theme page fixed, no more overlapping names (plain words): the 24 theme cards used to live inline in More, and picking one rebuilt the whole grid twice in the middle of the colour crossfade over the blurred sheet — on a real phone the old names stayed painted under the new ones, text overlapped and the layout scrambled. More now has one Theme row (showing the current theme) that opens its own theme page, phone and desktop; the grid is built once and a pick only moves the ring and check in place, names are never redrawn, both columns stay equal width so a long name wraps inside its own card, and the picker flips instantly without the blur while colours change. Gemini photo cards unchanged; 24 soft themes unchanged. 主題頁修好、名字不再疊在一起（白話）：24 張主題卡以前直接塞在「更多」裡，點一個主題會在顏色漸變到一半、隔著模糊的畫面把整個格子重建兩次——真機上舊名字還留在新名字底下，文字重疊、版面錯亂。現在「更多」裡只有一個「主題」選項（會顯示現在的主題），點進去才是主題頁，手機桌面一致；格子只建一次，點選只原地移動外框和勾勾，名字不會重畫，兩欄一樣寬、長名字在自己的卡裡換行，換色時主題頁直接換好、不疊模糊。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.510] - 2026-12-31

v3.10.510 — Themes re-checked, the name on screen is the same theme (plain words): a theme written the way the picker actually shows it — "櫻吹雪粉" / "Sakura Pink" / "夜晚", or the plain word "dark" / "深色" — in a hand-edited state, settings file or backup used to heal back to light or drop on restore, silently un-choosing the pick, and first paint flashed light before the app healed it. The displayed name reads as itself now, phone and desktop: state heal, remembered light/dark picks, backup restore and first paint all agree, while a genuinely junk theme still heals to light and drops on restore, keeping the local choice. Gemini photo cards unchanged; 24 soft themes unchanged. 主題再檢查、畫面上顯示的名字就是同一個主題（白話）：主題如果寫成選單裡實際顯示的名字——「櫻吹雪粉」／「Sakura Pink」／「夜晚」，或白話的「dark」／「深色」——在手改過的狀態、設定檔或備份裡，以前會被治癒回淺色、或還原時被丟掉，默默把選好的主題取消，第一次載入還會先閃一下淺色。現在顯示的名字照樣讀成它自己，手機桌面一致：狀態治癒、記住的淺色／夜晚選擇、備份還原和首屏都一樣；真的損壞的主題照樣治癒成淺色、還原時照樣丟掉、保留本機選擇。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.509] - 2026-12-31

v3.10.509 — Settings re-checked, a look-alike setting is the same setting (plain words): only the exact spellings were read, so a hand-edited settings file or backup (or one written with the IME left in full-width mode) carrying Theme, Language, DailyGoal or SchedulerAlgorithm restored "successfully" with every choice silently reset to its default — the night theme back to light, English back to Chinese, FSRS back to SM-2, the daily goal gone. Look-alike values read as junk too: "Night", "EN", "zh-TW" and full-width FSRS all healed to defaults. The phone's own state written with snake or capitalised keys (daily_goal, Language) lost the same choices on load, and a shuffle/haptics switch written "false" dropped on restore while the desktop reduce-motion twin restored. All of these read the same as the plain spelling now, phone and desktop, in the settings file, in a backup restore and on load; the canonical spelling wins over a look-alike twin, twins are dropped so a stale copy cannot resurrect, and a genuinely junk value still drops on restore and keeps the local choice. Gemini photo cards unchanged; 24 soft themes unchanged. 設定再檢查、看起來一樣的設定就是同一個設定（白話）：以前只認精確寫法，手改過的設定檔或備份（或輸入法停在全形寫的）用 Theme、Language、DailyGoal、SchedulerAlgorithm 還原時會顯示成功，每個選擇卻默默被重置成預設——夜晚主題變回淺色、英文變回中文、FSRS 變回 SM-2、每日目標不見。看起來一樣的值也被當成損壞：「Night」、「EN」、「zh-TW」和全形的 FSRS 都治癒成預設。手機自己的狀態用蛇形或大寫鍵（daily_goal、Language）寫，載入時同樣丟掉這些選擇；隨機／觸感開關寫成「false」還原時會被丟掉，桌面的減少動態同類寫法卻能還原。現在這些都照普通寫法讀，手機桌面一致，設定檔、備份還原和載入都一樣；正式寫法優先於看起來一樣的雙胞胎，雙胞胎會被清掉、舊副本不會復活，真的損壞的值還原時照樣丟掉、保留本機選擇。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.508] - 2026-12-31

v3.10.508 — Statistics re-checked, every number on the page counts the same days (plain words): a day recorded under a look-alike spelling — compact 20261231, with a time attached, or typed full-width with the IME left in full-width mode — counted toward the lifetime total and badges, yet the week bars, the heatmap, today's goal and the home-screen count all read zero for that day, because they looked the day up by its plain spelling only. Recording a new review on such a day also started a second entry beside it, and the totals then kept only the stronger spelling, so the new review vanished. Counts written under a look-alike field name (Reviewed, Correct, the full-width key) read as zero everywhere too. All of these read the same now, phone and desktop: one cleaned daily map feeds the goal, bars, heatmap, streak and total, a new review folds into the day already recorded, and a full-width day is the same day. Gemini photo cards unchanged; 24 soft themes unchanged. 統計再檢查、同一頁的每個數字都數同樣的日子（白話）：用看起來一樣的寫法記錄的日子——緊湊格式 20261231、後面帶時間、或輸入法停在全形打的日期——以前會算進累積總數和徽章，可是週柱、熱力圖、今天的目標和主畫面的今日數字卻都讀成零，因為它們只用普通寫法查那一天。在這樣的日子再複習一次，還會在旁邊開第二筆紀錄，總數之後只留比較強的那種寫法，新的複習就消失了。數字寫在看起來一樣的欄位名下（Reviewed、Correct、全形欄位名）以前也到處讀成零。現在這些都照同樣方式讀，手機桌面一致：同一份整理過的每日紀錄餵給目標、週柱、熱力圖、連續天數和總數，新的複習會併進已經記錄的那一天，全形打的日期就是同一天。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.507] - 2026-12-31

v3.10.507 — Search re-checked, the words you can see and hear are the words you can find (plain words): a photo's description (its alt text, what a screen reader reads) was stripped with the picture, so searching "red" never found the red-apple photo card, while a cover label and a cloze answer were searchable; the description counts now, and the picture's file path still does not. Syntax written inside code — a card teaching {{c1::Paris}} or ![cat](...) — also had its invisible parts removed as if it were live markup, though on the card it is literal text you can read; code stays literal now, and prose syntax still does not match. Half-width katakana (ｶﾀｶﾅ, ｶﾞ) found nothing from カタカナ or かたかな, a vocalised Hebrew or Arabic word (שָׁלוֹם, السَّلَام) was missed by the plain spelling everyone types, Hebrew final letters and look-alike apostrophes, hyphens and a small ＃ (﹟food) were different words, and keywords separated the Chinese way (apple，banana, 蘋果、香蕉) were one glued token that matched nothing; all read the same now, phone and desktop, while an ASCII comma stays literal (10,20 is still one token) and apple copied with its emphasis marks finds apple. Gemini photo cards unchanged; 24 soft themes unchanged. 搜尋再檢查、看得見聽得到的字就找得到（白話）：照片的說明文字（螢幕閱讀器會唸的那句）以前跟著圖片一起被拿掉，所以搜尋「red」找不到紅蘋果的照片卡，可是遮擋標籤和填空答案卻找得到；現在說明文字也算，圖片的檔案路徑照樣不算。寫在程式碼裡的語法——教 {{c1::Paris}} 或 ![cat](...) 的卡片——以前也被當成真的標記、把看不見的部分拿掉，可是它在卡片上明明是讀得到的原文；現在程式碼照樣原樣可搜，內文裡的語法照樣不算。半形片假名（ｶﾀｶﾅ、ｶﾞ）以前用カタカナ或かたかな都找不到，希伯來文和阿拉伯文帶母音符號的字（שָׁלוֹם、السَّلَام）用大家平常打的普通寫法也找不到，希伯來文字尾形、看起來一樣的撇號和連字號、小小的＃（﹟food）都被當成不同的字，用中文方式分隔的關鍵字（apple，banana、蘋果、香蕉）還黏成一個字、什麼都找不到；現在這些都照同樣方式讀，手機桌面一致，英文逗號照樣是字的一部分（10,20 還是一個字），連粗體符號一起複製的 apple 也找得到。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.506] - 2026-12-31

v3.10.506 — Share re-checked, a look-alike field is the same field and a wrapped code is the same code (plain words): only the exact spellings were read, so a hand-edited share pack (or one written with the IME left in full-width mode) carrying Cards was rejected as damaged, Name silently became "CardMark deck", cards written Question/Answer/Tags/Cloze dropped as no usable cards, and a full-width kind was rejected as not a pack at all. A newer shareVersion: 2 also read as version 0 on desktop and was accepted, while the phone called the same pack damaged; True, -5 and a missing version passed on desktop and failed on the phone, and "1_0" read as a newer version on one side and damaged on the other. One version reading now, phone and desktop: a whole number from 1 up, plain or full-width digits. A share code copied through a chat app also arrives wrapped across lines, or full-width (ＣＭ１．…) or lower-cased (cm1.…), and only the exact one-line CM1. spelling used to decode — the rest reported damaged or not found; look-alike prefixes and token characters are the same code, and a whitespace-split code is rejoined without gluing on the prose after it or swallowing a second code. A Gemini key under a look-alike top-level key also rode into a share code; it is stripped under every spelling. Gemini photo cards unchanged; 24 soft themes unchanged. 分享再檢查、看起來一樣的欄位就是同一個欄位、被換行的分享碼就是同一份分享碼（白話）：以前只認精確寫法，手改過的分享包（或輸入法停在全形寫的）用 Cards 會被當成損壞拒絕，Name 會默默變成預設牌組名，卡片寫 Question/Answer/Tags/Cloze 會被當成沒有可用卡片丟掉，kind 寫成全形會被拒絕說這不是分享包。較新版的 shareVersion: 2 在桌面會被當成第 0 版直接接受，手機卻說同一份分享包已損壞；True、-5 和沒寫版號在桌面過得了、手機過不了，「1_0」一邊讀成較新版、一邊讀成損壞。現在版號只有一種讀法，手機桌面一致：1 以上的整數，普通數字或全形數字都算。分享碼從聊天軟體複製過來也會被換行切開，或變成全形（ＣＭ１．…）、小寫（cm1.…），以前只有剛好一行、剛好 CM1. 的寫法解得開，其餘都報損壞或找不到；現在看起來一樣的前綴和字元就是同一份分享碼，被空白切開的碼也會接回去，不會把後面的文字黏上去、也不會吞掉第二份分享碼。Gemini 金鑰如果存在看起來一樣的頂層欄位名下，以前也會跟著分享碼一起出去；現在不管哪種寫法都會被清掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.505] - 2026-12-31

v3.10.505 — Backup re-checked, a look-alike field is the same field (plain words): only the exact spellings were read, so a hand-edited backup (or one written with the IME left in full-width mode) carrying Stats, full-width decks or backupVersion restored "successfully" with the progress and decks silently left behind, a newer backupVersion: 2 was read as version 0 and accepted, a full-width kind was rejected as not a backup at all, and a deck written Name/Cards with cards Q/A was rejected as damaged. The phone also rejected a full-width version digit the desktop accepted, while the desktop accepted "1_0" the phone rejected. Worst, a Gemini key stored under a look-alike settings key (Gemini_Api_Key, the full-width key, gemini-api-key) rode through the secret strip and into the next backup export. All of these read the same as the plain spelling now, phone and desktop, the canonical spelling wins over a look-alike twin, and the key is stripped under every spelling. Gemini photo cards unchanged; 24 soft themes unchanged. 備份再檢查、看起來一樣的欄位就是同一個欄位（白話）：以前只認精確寫法，手改過的備份（或輸入法停在全形寫的）用 Stats、全形牌組欄位或 backupVersion 還原時會顯示成功，進度和牌組卻默默留在原地沒有進來；較新版的 backupVersion: 2 會被當成第 0 版直接接受；kind 寫成全形會被拒絕說這不是備份；牌組寫 Name/Cards、卡片寫 Q/A 會被當成損壞拒絕。手機還會拒絕桌面接受的全形版號數字，桌面卻接受手機拒絕的「1_0」。最嚴重的是，Gemini 金鑰如果存在看起來一樣的設定欄位名下（Gemini_Api_Key、全形欄位名、gemini-api-key），會躲過清除、跟著下一份備份一起匯出去。現在這些都照普通寫法讀，手機桌面一致，正式寫法優先於看起來一樣的雙胞胎，金鑰不管哪種寫法都會被清掉。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.504] - 2026-12-31

v3.10.504 — Import re-checked, look-alike spelling imports the same (plain words): a header row typed with the IME left in full-width mode (Ｑｕｅｓｔｉｏｎ,Ａｎｓｗｅｒ,Ｔａｇｓ), or with a zero-width character or look-alike space glued in from a web copy, was not recognised as a header and became a fake card. Anki directive lines written the same way (＃separator：ｔａｂ, #columns：Ｂａｃｋ…) were skipped or became data — columns came out reversed with the tags landing in the hint, global tags were lost, and #html：false was ignored so literal markup was stripped anyway. A separator typed full-width in the data itself (apple，蘋果 / apple；蘋果) imported zero cards misreported as empty answers, the desktop tags column glued fruit，food；red into one tag nobody could filter by while the phone split it, a full-width format name (ＣＳＶ) fell back to sniffing and picked the tab inside an answer over the real comma, and a Quizlet separator named or escaped full-width (ｔａｂ, ＼ｔ) was unknown. All of these read the same as the plain spelling now, phone and desktop; card text itself is never folded, and a directive-looking card (#separator:tab with an answer after a tab) stays data. Gemini photo cards unchanged; 24 soft themes unchanged. 匯入再檢查、看起來一樣的寫法匯入結果一樣（白話）：輸入法停在全形打的表頭（Ｑｕｅｓｔｉｏｎ,Ａｎｓｗｅｒ,Ｔａｇｓ），或從網頁複製時黏了看不見字元、看起來一樣的空格，以前不被認得是表頭，會變成一張假卡。Anki 的指令行用同樣寫法（＃separator：ｔａｂ、#columns：Ｂａｃｋ…）以前會被跳過或變成資料——欄位順序反過來、標籤跑進提示欄，全域標籤不見，#html：false 也被忽略、本來要原樣保留的標記還是被清掉。資料裡的分隔符號打成全形（apple，蘋果／apple；蘋果）以前匯入零張、還誤報答案是空的；桌面的標籤欄把 fruit，food；red 黏成一個沒辦法篩選的標籤，手機卻會拆開；格式名打成全形（ＣＳＶ）以前會退回去猜分隔符號，猜到答案裡的 tab 而不是真的逗號；Quizlet 的分隔符號名稱或跳脫打成全形（ｔａｂ、＼ｔ）也不被認得。現在這些都照普通寫法讀，手機桌面一致；卡片文字本身不會被折疊，長得像指令的卡片（#separator:tab 後面接 tab 和答案）照樣是資料。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.503] - 2026-12-31

v3.10.503 — Export re-checked, what you export is what comes back (plain words): look-alike tags (Food / food / full-width Ｆｏｏｄ) exported three times and re-imported as one, and Anki received three tags for one tag; they export once now, phone and desktop. A tag with a full-width separator inside (a，b) also split into two tags on re-import, a full-width ＃ stayed glued to the tag, and on the phone a quote inside a tag exported differently from desktop; all read the same way now. A formula hiding behind a look-alike space (a web-copied NBSP or ideographic space before =SUM(...)) exported bare while the plain-space twin was escaped; look-alike spaces count, and it still round-trips exactly. An export filename of 80 emoji is 320 bytes, over the 255-byte filename limit, so the saved file lost its extension to truncation; names cap at 180 bytes now, reserved names like com¹ are safe, and desktop share export no longer suggests the raw deck name (a/b:c) as a filename. An export format typed full-width (ＣＳＶ) or with a trailing dot is the same format. Gemini photo cards unchanged; 24 soft themes unchanged. 匯出再檢查、匯出什麼就回來什麼（白話）：看起來一樣的標籤（Food／food／全形 Ｆｏｏｄ）以前會匯出三次、匯回來變一個，Anki 還會收到三個標籤；現在只匯出一次，手機桌面一致。標籤裡有全形分隔符號（a，b）以前匯回來會拆成兩個標籤，全形 ＃ 會黏在標籤上，手機上標籤裡的引號匯出還跟桌面不一樣；現在都照同樣方式讀。公式躲在看起來一樣的空格後面（從網頁複製的 NBSP 或全形空格在 =SUM(...) 前面）以前會原樣匯出，普通空格的卻有跳脫；現在看起來一樣的空格都算，往返也照樣精確。80 個 emoji 的匯出檔名是 320 bytes，超過 255 bytes 的檔名上限，存檔時副檔名就被截掉；現在檔名最多 180 bytes，com¹ 這類保留名也安全，桌面分享匯出也不再拿原始牌組名（a/b:c）當檔名。匯出格式打成全形（ＣＳＶ）或尾巴多一個點，現在都是同一個格式。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.502] - 2026-12-31

v3.10.502 — Reminders re-checked, off stays off and once a day means once (plain words): the reminder switch read only the exact "reminder" key, so a plan with it off under Reminder / full-width / remind / notify / 提醒 healed to the missing-key default and reminders the user turned off came back on; any spelling counts now, phone and desktop. The once-a-day stamp also compared exact strings, so today written compact (20261231), with a time, in full-width digits, or as a number never matched and the reminder fired again the same day after a restore; look-alike day spellings are the same day. And the dashboard re-renders under sheets and during an assessment, so the toast fired over the exam or sheet, expired unseen, and the day was stamped reminded anyway; it waits unstamped until the app is in front with nothing covering it, and a second tab's notice replaces the first instead of stacking. Gemini photo cards unchanged; 24 soft themes unchanged. 提醒再檢查、關掉就是關掉、一天一次就是一次（白話）：以前提醒開關只讀剛好寫成 reminder 的欄位，寫成 Reminder／全形／remind／notify／提醒而且是關的，會被當成沒寫、變回預設開啟，關掉的提醒就自己回來了；現在任何寫法都算，手機桌面一致。一天一次的日期紀錄以前也只比對一模一樣的字串，今天寫成緊湊格式（20261231）、帶時間、全形數字或數字，還原後就對不上，同一天會再提醒一次；現在看起來一樣的日期寫法就是同一天。畫面在彈出畫面底下和考試中也會重畫，以前提醒就跳在考試或畫面上、沒看到就消失，當天還被記成已提醒；現在會先等著、不蓋章，等 App 回到前景、沒有東西蓋住時再提醒，第二個分頁的通知也會取代第一個、不會疊起來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.501] - 2026-12-31

v3.10.501 — Print re-checked, the sheet shows what paper needs (plain words): a link printed only its word — "docs" — and the address was lost on paper, because the sheet relied on the link being clickable; the address prints in plain parentheses after the link now (the e-mail address for a mail link), unless the label already is the address. An image written inside code (a card teaching the image syntax) also counted as a linked photo, so the sheet warned a picture was missing from the file when no picture was ever going to print; only prose images count now, and a real linked photo still warns. A blank question or answer cell read as a printing mistake — an empty side says "no question" / "no answer" in plain words, and a cloze card's answer cell says the answer is in the question. A row taller than a page also could not honour "do not break rows", so browsers clipped it or left a blank page; long rows may break across pages now. Look-alike tags printed three times for one tag (#Food #food #Ｆｏｏｄ); they print once. Gemini photo cards unchanged; 24 soft themes unchanged. 列印再檢查、紙上需要的都印得出來（白話）：以前連結只印出那個詞——「docs」——網址在紙上就沒了，因為列印版假設連結可以點；現在網址會用白話括號印在連結後面（寄信連結印信箱地址），標籤本身就是網址時不重複。寫在程式碼裡的圖片（教圖片語法的卡片）以前也被算成連到原檔案的照片，所以列印版會警告有圖片沒包在檔案裡，明明根本不會印出任何圖片；現在只有內文裡的圖片才算，真的連到原檔案的照片照樣會警告。空白的題目／答案格以前看起來像印壞了——現在空的那一面會白話寫「沒有題目／沒有答案」，填空卡的答案格會寫答案在題目裡。比一頁還高的列以前也沒辦法遵守「不要把列切開」，瀏覽器會把它裁掉或留一頁空白；現在長列可以跨頁。看起來一樣的標籤以前會印三次（#Food #food #Ｆｏｏｄ），現在只印一次。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.500] - 2026-12-31

v3.10.500 — Performance re-checked, big decks stay smooth (plain words): checking whether a card is starred used to run three regex passes over every field name of every progress record — right, wrong, due and the rest can never spell "favorite", yet each paid the full look-alike fold, so one aggregate scan of 20,000 cards cost about 45ms on the phone and the star check alone about 188ms a scan on desktop; a first-letter check rejects ordinary fields at once now (aggregate about 22ms, desktop star scan about 39ms, local headless), and the hint check on load/restore got the same treatment. Reading a photo card aloud also cleaned its whole megabyte photo data before removing the image; the image is stripped first now, like desktop, plain text skips the markdown passes, and browser/search rows cache per card instead of re-scanning the photo on every keystroke. The occlusion-cover regex also scanned the whole photo even when no cover could exist; it is skipped when there is no cover syntax. Gemini photo cards unchanged; 24 soft themes unchanged. 效能再檢查、大牌組也順（白話）：以前檢查一張卡有沒有收藏，會對每一筆進度紀錄的每個欄位名跑三次正規表達式 — right、wrong、due 這些欄位根本不可能拼成 favorite，卻每個都要付完整的看起來一樣折疊成本，所以手機掃一次 20,000 張卡的總計要約 45ms，桌面光星號檢查一次掃描就要約 188ms；現在先看第一個字母，普通欄位馬上排除（總計約 22ms、桌面星號掃描約 39ms，本地 headless 量測），載入／還原時的提示欄檢查也一樣。朗讀照片卡以前還會先把整串 MB 級的照片資料清一遍才移除圖片；現在跟桌面一樣先移除圖片，普通文字也跳過 markdown 處理，瀏覽／搜尋列還會按卡快取，不再每按一個鍵就重掃照片。遮擋封面的正規表達式以前在根本不可能有封面時也會掃完整張照片；現在沒有封面語法就直接跳過。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.499] - 2026-12-31

v3.10.499 — Screen reader re-checked, what you hear is what is on screen (plain words): a search result for a photo-answer card printed the photo's whole data URI into the row (only the question side had its image syntax swapped for a picture glyph), and occlusion/cloze syntax read out raw; both sides read as plain words now, a photo-only side keeping the picture glyph. A photo card's image also usually carries no alt text, so that side of the card said nothing at all; it says photo now. The stats heatmap is one image to a screen reader, so it announced only the chart's name and no numbers — it summarises the 12 weeks in words now, and each week/forecast column names its date and count as one fact instead of loose fragments. Right/wrong on multiple-choice options and matched match tiles were colour only when browsing back over them; the option/tile names say correct answer / your pick / matched now. And the same toast shown again while still up set identical text into the live region, so it was never re-announced; it announces again now. Gemini photo cards unchanged; 24 soft themes unchanged. 螢幕閱讀器再檢查、聽到的就是畫面上的（白話）：搜尋結果裡，答案是照片的卡片會把照片的整串資料印進那一列（以前只有題目那邊把圖片語法換成圖片符號），遮擋／填空語法也會原樣唸出來；現在兩邊都唸白話，只有照片的那邊保留圖片符號。照片卡的圖片通常也沒有替代文字，所以卡片那一面什麼都不說；現在會說「照片」。統計的熱力圖對螢幕閱讀器是一張圖，以前只唸圖的名字、一個數字都沒有——現在會用白話總結這 12 週，每一週／預測柱也把日期和張數講成一句完整的話，不再是散的片段。選擇題選項的對錯、配對磚的已配對，以前回頭瀏覽時只有顏色分得出來；現在選項／磚的名字會說正確答案／你選的／已配對。同一個提示還在畫面上時再顯示一次，以前因為文字一模一樣就不會再唸；現在會再唸一次。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.498] - 2026-12-31

v3.10.498 — Keyboard navigation re-checked, arrows walk every list and focus stays put (plain words): deck rows, folder rows, card-browser checkboxes, theme cards and match tiles were Tab-only — arrows scrolled the sheet, so the last of 100 checkboxes took 100 Tabs. Arrows/Home/End/Page keys walk them now (grids step a row), moving never selects or runs anything, and ArrowUp/Esc in the browser list returns to its search box; search results and the command palette gained the same jumps. The focus trap also counted tabindex=-1 buttons (the unchecked cover radios) as Tab stops, so Shift+Tab at the first reachable control escaped the sheet to the inert page behind instead of wrapping; it counts real Tab stops now. Rebuilding a list (another tab's sync, bulk star/tag) removed the focused row and dropped focus to the page body, restarting Tab at the sheet's first control; the rebuilt twin of the focused row takes focus back now. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤導航再檢查、方向鍵走遍每個清單、焦點不亂跑（白話）：牌組列、資料夾列、卡片瀏覽的勾選框、主題卡和配對磚以前只能用 Tab 一個一個跳，方向鍵只會捲動畫面——100 個勾選框的最後一個要按 100 次 Tab。現在方向鍵／Home／End／Page 鍵都能走（格子狀的會跳一列），移動不會選取或執行任何東西，在瀏覽清單按上或 Esc 會回到搜尋框；搜尋結果和命令面板也多了同樣的跳轉。焦點陷阱以前把 tabindex=-1 的按鈕（沒選的封面顏色）也算成 Tab 停靠點，所以在第一個能到的控制上按 Shift+Tab 會逃出畫面、掉到後面不能動的頁面，而不是繞回來；現在只算真的 Tab 停靠點。清單重建時（另一個分頁同步、批次收藏／加標籤）以前也會把有焦點的那列移除、焦點掉到頁面本體，下一次 Tab 又從畫面第一個控制重來；現在重建後同樣的那列會把焦點接回來。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.497] - 2026-12-31

v3.10.497 — PWA update re-checked, a missed update notice comes back (plain words): the update toast expired like any toast but was told exactly once — miss it mid-exam or with the phone in your pocket and the resumed app stayed on the old version with no way to update, and a second, newer version was never announced at all. The notice stays pending now: it queues behind an Undo or any other toast instead of erasing it, re-queues if a newer button toast replaces it, and re-shows when the app comes back to the front or back online; reloading is still your tap, never forced. Registration was also one shot: a transient failure fetching the worker meant no offline shell and no update checks for the whole session, because the retry listeners were only attached after it succeeded. Listeners attach first now, and a failed registration, a failed update check, or a worker that could not precache retries in five minutes instead of an hour or never; a clock that moved backwards no longer blocks checks either. The worker also intercepted every same-origin request, so another app on the same origin could be cached here or answered with our page offline — it only handles its own folder now. A fresh shell file fetched after a new deploy was stored into the old version's cache, pairing new code with the old shell on the next load; it is served but not kept. And a shell entry evicted after install failed offline while the previous complete cache sat unused; it falls back to that cache now. Gemini photo cards unchanged; 24 soft themes unchanged. PWA 更新再檢查、錯過的更新提示會回來（白話）：更新提示以前跟一般提示一樣會消失，卻只講一次——考試中或手機放口袋沒看到，恢復的 App 就一直停在舊版、沒有辦法更新，之後又有更新的版本也不會再講。現在提示會留著等：它排在復原或其他提示後面、不會把別人的提示擦掉，被新的按鈕提示換掉時會重新排隊，App 回到前景或網路回來時會再顯示；要不要重新載入還是你自己點，不會硬來。註冊以前也只有一次機會：抓更新程式時剛好失敗，整個工作階段就沒有離線殼、也不會檢查更新，因為重試的監聽是成功後才掛上的。現在監聽先掛上，註冊失敗、檢查失敗、或新版沒抓完整，五分鐘後就重試，不用等一小時、更不會永遠不試；時鐘往回走也不會再擋住檢查。更新程式以前還會攔下同一個網站的所有請求，同一網站的另一個 App 可能被存進這裡、或在離線時被回答我們的頁面——現在只處理自己的資料夾。新版上架後抓到的新殼檔案，以前會被存進舊版的快取，下次載入就新程式配舊殼；現在只送出、不留著。安裝後被清掉的殼檔案，以前離線就失敗，旁邊明明還有一份完整的舊快取沒在用；現在會退回去用那一份。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.496] - 2026-12-31

v3.10.496 — Remote lock re-checked, a lock cannot outlive its heartbeat (plain words): a tab whose clock runs ahead, or a damaged lock record, could claim an expiry hours or years out, locking every other tab long after that tab died; a lock now lives at most 90 seconds past the last heartbeat seen, and a running exam's own heartbeat keeps re-extending it, so nothing unlocks mid-exam. A crashed tab's lock record also sat in storage forever, one more dead record per crash for every read to walk; expired or unreadable foreign records are cleaned up when read, never this tab's own. Republishing the same lock on every render also wrote storage and woke every other tab on every tap; it goes out at heartbeat cadence now, while starting, switching or ending an assessment still goes out at once. And a tab restored from the back/forward cache, whose lock was removed when it froze and which missed the others' changes, republishes and re-reads at once instead of waiting for the heartbeat. Gemini photo cards unchanged; 24 soft themes unchanged. 遠端鎖再檢查、鎖不會活得比心跳久（白話）：時鐘跑太快的分頁、或損壞的鎖紀錄，以前可以宣稱幾小時甚至幾年後才到期，那個分頁早就關了，其他分頁卻還被鎖著；現在鎖最多活到最後一次看到心跳之後 90 秒，考試進行中自己的心跳會一直延長，所以不會考到一半被解鎖。當機分頁的鎖紀錄以前也會永遠留在儲存空間裡，每當機一次就多一筆死紀錄、每次讀都要走一遍；現在讀的時候會清掉過期或讀不懂的別人的紀錄，自己的不動。以前每次畫面重畫還會把同一把鎖重新發布一次，寫儲存空間、把其他分頁都叫醒；現在照心跳的節奏發就好，開始、切換或結束考試還是馬上發。從上一頁快取恢復的分頁，以前鎖在凍結時被拿掉、也錯過其他分頁的變化，現在會馬上重新發布並重讀，不用等心跳。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.495] - 2026-12-31

v3.10.495 — Cross-tab sync re-checked, both tabs' grades count and open sheets stay current (plain words): grading in two tabs inside the save window used to lose counts — the day's reviewed/correct and a card's right/wrong kept only the larger side, so one tab's grade vanished from the totals, and an undo in the other tab was resurrected whenever this tab had any unrelated pending write. Counts merge by delta against the last saved state now, recent results merge their appends, a record this tab never touched adopts the other tab's version whole, and a star the other tab added survives this tab's grade. Open surfaces also stayed stale until closed, because rendering defers under a sheet: the mode sheet's scope counts and active chip, the stats numbers, the haptics switch (tapping it flipped against what it showed), the share summary and the exam hint all refresh on sync now. Gemini photo cards unchanged; 24 soft themes unchanged. 跨分頁同步再檢查、兩個分頁的作答都算數，開著的畫面也保持最新（白話）：在存檔空窗裡兩個分頁都作答，以前次數會少算——當天的複習／答對數和一張卡的答對／答錯數只留比較大的那邊，一個分頁的作答就從總數裡消失；另一個分頁的復原（把次數減少）也會在本分頁有任何不相干的待存變更時被復活。現在次數照上次存檔的狀態用差額合併，最近作答紀錄也合併兩邊新增的，本分頁沒動過的紀錄就整份採用另一個分頁的版本，另一個分頁加的星號也不會被本分頁的作答蓋掉。開著的畫面以前也會舊到關閉為止，因為畫面重畫在彈出畫面底下會延後：模式畫面的範圍數量和選取、統計數字、觸感開關（點下去跟它顯示的相反）、分享摘要和考試提示，現在同步時都會刷新。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.494] - 2026-12-31

v3.10.494 — Command palette re-checked, every import is findable and the open palette stays current (plain words): quick search claimed every non-destructive More action, but the three file-picker rows — import .md, import CSV/Anki and import backup — were missing, so searching import or restore never found them; they are rows now, opening the same pickers with the same guards. An open palette also kept the catalog it was built with: another tab renaming or deleting decks left its deck rows pointing at stale positions, so Enter could switch to the wrong deck, and an assessment lock arriving from another tab left it runnable over the exam; the catalog rebuilds on sync (keeping your query and selection) and the lock closes it. Running a row twice during the exit fade flipped theme/language/haptics back to where they started, held Enter reopened the palette through the opener button, and reopening within the fade closed the closing sheet and showed nothing; each opening runs once now. Gemini photo cards unchanged; 24 soft themes unchanged. 命令面板再檢查、每個匯入都找得到，開著的面板也保持最新（白話）：快速搜尋以前說涵蓋所有非破壞性的「更多」動作，但三個選檔匯入列——匯入 .md、匯入 CSV／Anki、匯入備份——根本不在裡面，搜尋「匯入」或「還原」都找不到；現在它們是正式列了，開的是同一個選檔畫面、守衛也一樣。開著的面板以前還留著打開當下的目錄：另一個分頁改名或刪掉牌組後，面板的牌組列指到舊位置，按 Enter 可能切到錯的牌組；另一個分頁的考試鎖到來時，面板還能在考試上繼續操作。現在同步時目錄會重建（保留你打的搜尋和選取），考試鎖也會把它關掉。關閉動畫中再執行一次，以前會把主題／語言／觸感翻回原點；長按 Enter 會透過開啟按鈕把面板重開；淡出中重開則會把正在關閉的面板「關掉」、什麼都不顯示。現在每次打開只執行一次。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.493] - 2026-12-31

v3.10.493 — Drag-and-drop re-checked, every dropped file counts (plain words): dropping several csv/tsv files together used to import only the first and silently throw the rest away, because that handler read files[0]; they import as several decks now, like .md already did, and the picker takes several too. A second photo, backup or share pack in the same drop also vanished silently (each opens its own sheet, so only the first can run) — the app now says plainly how many were left out and to drop them again, and a dropped folder is named as a folder instead of failing as a damaged deck. A file name typed with the IME left in full-width (deck．ＭＤ, deck。csv), glued with invisible joiners, or saved with a trailing dot/space routed nowhere and toasted "unsupported"; it is the same name now, and a file with no extension routes by the type the drag carries. Dragging a link or an image out of another window carried no files, so the browser navigated away from the app; it is refused plainly now, while dragging text into a field still works. The drop overlay could also stick for good when the node under the cursor re-rendered mid-drag; leaving the window always ends it now. Gemini photo cards unchanged; 24 soft themes unchanged. 拖放再檢查、拖進來的每一份檔案都算數（白話）：一次拖入好幾份 csv/tsv 以前只匯入第一份、其餘默默丟掉，因為那個處理只讀第一份；現在跟 .md 一樣匯入成好幾個牌組，選檔也可以一次選好幾份。同一次拖入的第二張照片、第二份備份或分享包以前也默默消失（每一份都要開自己的畫面，只能先處理一份）— 現在會講明有幾份沒有匯入、請再拖一次，拖入資料夾也會講明是資料夾，而不是當成損壞的牌組失敗。檔名用全形打的（deck．ＭＤ、deck。csv）、黏著看不見字元、或存檔時尾巴多一個點／空格，以前都找不到路、跳「不支援的檔案格式」；現在就是同一個檔名，沒有副檔名的檔案也會照拖放帶的類型分流。從別的視窗拖連結或圖片進來以前不帶檔案，瀏覽器會直接離開程式跳去那個連結；現在會白話拒絕，把文字拖進輸入框照樣可以。拖放提示層以前在游標下的畫面重畫時可能卡住不消失；現在離開視窗就一定結束。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.492] - 2026-12-31

v3.10.492 — Copy/paste re-checked, pasted look-alikes are the same text and Copy copies (plain words): notes pasted with full-width Ｑ：/Ａ： markers (IME left in full-width mode) became two fake cards in paste-split (Ｑ -> apple, Ａ -> 蘋果) and no card at all in a deck file, while Ｈｉｎｔ already worked; Ｑ/Ａ/Ｔａｇｓ markers and ## Ｑ/## Ａ headings count now, phone and desktop, and content lines that merely look like them still round-trip escaped. Web-copied notes also carry look-alike spaces (NBSP, thin, ideographic) around the separator and invisible BOM/zero-width space glued to terms — "apple\u00a0-\u00a0蘋果" matched no separator and the whole line was skipped; they are the same spaces now. Bullet/enumeration prefixes copied with the notes (• term, 1、term, (1) term, ① term) polluted the question, and full-width ＊＊bold＊＊ made no cloze card; both read as what they look like. On the phone the Copy share text/code buttons opened the system share sheet instead of copying whenever navigator.share existed, and cancelling it copied nothing; Copy copies now, like desktop, with an honest failure toast. Gemini photo cards unchanged; 24 soft themes unchanged. 複製貼上再檢查、貼上的看起來一樣就是同一份文字，複製就是複製（白話）：用全形 Ｑ：/Ａ： 標記貼上的筆記（輸入法停在全形），以前在貼上切卡會變成兩張假卡（Ｑ 變題目、Ａ 變題目），在牌組檔裡則整張不見，而 Ｈｉｎｔ 早就認得；現在 Ｑ/Ａ/Ｔａｇｓ 標記和 ## Ｑ/## Ａ 標題都算，手機桌面一致，只是長得像標記的內容行往返時照樣跳脫。從網頁複製的筆記還帶著看起來一樣的空格（NBSP、細空格、全形空格）在分隔符號兩邊，詞上還黏著看不見的 BOM／零寬空格 — 以前整行對不到分隔符號、直接被跳過；現在它們就是同樣的空格。跟筆記一起複製的項目符號／編號（• 詞、1、詞、(1) 詞、① 詞）以前會污染題目，全形 ＊＊粗體＊＊也做不出填空卡；現在都照它們看起來的樣子讀。手機上「複製分享文字／複製分享碼」按鈕以前只要有系統分享就會打開分享選單而不是複製，取消掉就什麼都沒複製到；現在複製就是複製，跟桌面一樣，失敗也會老實講。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.491] - 2026-12-31

v3.10.491 — Hints re-checked, look-alike hint spellings are the same hint (plain words): a hint spelling the answer full-width (Ｐａｒｉｓ), with a decomposed accent (cafe + combining acute for café), or straße as STRASSE printed verbatim before reveal, because the answer-hiding fold kept those code points distinct; look-alike spellings fold the same way now, phone and desktop. A whitespace-only hint also printed as a blank hint bubble instead of the auto hint, and a full-width Ｈｉｎｔ： marker line fell through as answer text, polluting the answer and losing the hint. The hint under a look-alike key was lost too: question/answer already read their long spellings in share packs and backups, but the hint read only "hint", so 提示 / Hint / example / sentence / 例句 or the full-width key vanished on restore/import (Gemini rows included); any spelling counts now, the canonical key winning when it carries text. Gemini photo cards unchanged; 24 soft themes unchanged. 提示欄再檢查、看起來一樣的提示寫法就是同一個提示（白話）：提示把答案寫成全形（Ｐａｒｉｓ）、用分解重音（cafe 加組合重音符號拼 café），或把 straße 寫成 STRASSE，以前會在翻面前原樣印出來，因為防洩漏的折疊把這些寫法當成不同字；現在看起來一樣的寫法折疊方式一致，手機桌面一致。只有空白的提示以前也會印成一個空白的提示框，而不是自動提示；全形的 Ｈｉｎｔ： 標記行還會被當成答案文字，污染答案、提示也不見。提示寫在看起來一樣的欄位名底下也會不見：題目／答案在分享包和備份裡早就讀長寫法，提示卻只讀 hint，所以寫成提示／Hint／example／sentence／例句或全形鍵，還原／匯入時就默默消失（Gemini 回傳的也一樣）；現在任何寫法都算，有內容的正式欄位優先。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.490] - 2026-12-31

v3.10.490 — Stars re-checked, look-alike star spellings are the same star (plain words): a star written favourite/starred/star, Favorite, or with a full-width key — or a value in full-width "ｔｒｕｅ" / "１" — sat as an unknown extra field while every starred surface read only "favorite", so the card showed unstarred and sat out starred practice, and un-starring deleted only "favorite" so the alias resurrected the star on the next clean. Any spelling counts now, phone and desktop, cleaning canonicalises to one star, and un-starring removes every spelling; deck stars heal the same way. Desktop also truncated a restored list of 50 favourite decks to 20 when starring one more deck, silently un-starring thirty — the cap aligns at 50 — and editing a card starred it when its stored favorite was the string "false". Gemini photo cards unchanged; 24 soft themes unchanged. 收藏星號再檢查、看起來一樣的星號寫法就是同一顆星（白話）：星號寫成 favourite／starred／star、Favorite、全形鍵，或值寫成全形「ｔｒｕｅ」／「１」，以前會被當成不認識的額外欄位，所有收藏畫面只讀 favorite，卡片看起來沒收藏、也進不了收藏專練；取消收藏只刪 favorite，別名下一次整理又把星號復活。現在任何寫法都算，手機桌面一致，整理時會收成一顆星，取消收藏會把每種寫法都拿掉；牌組收藏也一樣。桌面以前收藏一副牌組時，還會把還原回來的 50 副收藏牌組切到剩 20 副，默默取消三十副的收藏 — 上限現在對齊 50；編輯卡片時，存好的 favorite 是字串「false」也會被誤收藏。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.489] - 2026-12-31

v3.10.489 — Achievement badges re-checked, look-alike day spellings are one day (plain words): two spellings of one day ("2026-12-31" plus "20261231") summed twice in the badge answer count, so 600 reviews unlocked the 1,000-answer badge, while the lifetime total beside it read 600; a compact or datetime day key alone also counted for badges yet dropped out of that total, and a streak recorded under those keys read as broken. Badges, the total and the streak all count the cleaned daily map now, phone and desktop, and future days still have not happened. The match best heals one way too: full-width "２５" unlocked on desktop only, "0x10" and [25] on the phone only. Gemini photo cards unchanged; 24 soft themes unchanged. 成就徽章再檢查、看起來一樣的日期寫法就是同一天（白話）：同一天的兩種寫法（「2026-12-31」加「20261231」）以前在徽章的作答數裡會算兩次，600 次複習就解鎖了千題徽章，旁邊的累積總數卻只讀到 600；只有緊湊或帶時間的日期寫法時，又會算進徽章、卻從總數裡掉出去，用那些寫法記錄的連續天數還會被讀成中斷。現在徽章、總數和連續天數都數整理過的每日紀錄，手機桌面一致，未來的日子照樣還不算。配對最佳成績的治癒也一致了：全形「２５」以前只在桌面解鎖，「0x10」和 [25] 只在手機解鎖。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.488] - 2026-12-31

v3.10.488 — Study plan re-checked, look-alike quotas and dates are the same plan (plain words): a daily quota written with full-width digits (３０) read as 30 on desktop but fell back to the 10/50 defaults on the phone, while "30abc" read as the default on desktop and 30 on the phone and "1e2" read as 1; both heal the same way now, like the daily goal. A plan written with camelCase fields (dailyNew, targetDate) was active on the phone and no plan at all on desktop, a junk target_date blocked a good targetDate, and a target date in full-width digits healed to no target; either spelling counts now, the first usable one wins, and an explicit 0 quota stays 0. A junk study_plan in a backup also adopted on desktop and wiped your local plan, while the phone kept it; a non-object plan keeps your local plan on both, and null still clears it on purpose. Gemini photo cards unchanged; 24 soft themes unchanged. 學習計畫再檢查、看起來一樣的配額和日期就是同一個計畫（白話）：每日配額用全形數字寫（３０）以前桌面讀成 30、手機卻變回 10／50 的預設，「30abc」則是桌面讀成預設、手機讀成 30，「1e2」還會讀成 1；現在兩邊治癒方式一致，跟每日目標一樣。用 camelCase 欄位寫的計畫（dailyNew、targetDate）以前在手機是生效的計畫、在桌面卻整個不算計畫，壞掉的 target_date 還會擋住好的 targetDate，目標日期用全形數字寫也會變成沒有目標；現在兩種寫法都算、先能用的那個為準，明寫的 0 配額照樣是 0。備份裡壞掉的 study_plan 以前在桌面會被採用、把你本機的計畫清掉，手機卻會保留；現在不是物件的計畫兩邊都保留本機計畫，null 照樣是故意清除。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.487] - 2026-12-31

v3.10.487 — Daily goal re-checked, look-alike numbers are the same goal (plain words): a stored goal written with full-width digits (３０) read as 30 on desktop but fell back to 20 on the phone, while "30abc" read as 30 on the phone and 20 on desktop; both heal the same way now. A backup carrying the goal as text also split: desktop adopted "30.5"/"1e2" and healed them to 20, overwriting your goal, while the phone dropped every text goal; a plain integer spelling (full-width included) restores on both, anything else keeps your local goal. Typing full-width digits in the goal box was refused too; it saves as the number it looks like. Gemini photo cards unchanged; 24 soft themes unchanged. 每日目標再檢查、看起來一樣的數字就是同一個目標（白話）：存好的目標用全形數字寫（３０）以前桌面讀成 30、手機卻變回 20，「30abc」則是手機讀成 30、桌面 20；現在兩邊治癒方式一致。備份裡目標寫成文字也會分家：桌面會採用「30.5」「1e2」再治癒成 20、蓋掉你的目標，手機則把文字目標全丟掉；現在寫成整數的（全形也算）兩邊都還原，其他寫法保留你本機的目標。在目標輸入框打全形數字以前也會被拒絕，現在會照它看起來的數字存。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.486] - 2026-12-31

v3.10.486 — Deck covers re-checked, the cover icon is readable and the newest cover sticks (plain words): the phone drew every cover icon white, washed out on amber, mint, teal and coral (2.0-2.8:1) while the desktop already used dark ink on light covers; the icon ink follows the cover colour now, phone and desktop. Picking a 201st custom cover also silently vanished — the stored map held 201 entries and the next clean cut it back to the first 200, losing the cover just picked (desktop at once, phone on reload); the oldest entry, often an orphan from a deleted deck, makes room so the newest choice sticks. A desktop backup merge let a full incoming cover map eat the whole cap and dropped every local-only cover; local covers come first now, like the phone. Stored look-alike colour/icon spellings (" Sky ", full-width letters) and cover keys with surrounding spaces heal instead of dropping the custom cover, repeated spellings of one deck no longer eat cap slots, and emoji keys count characters, not halves. Gemini photo cards unchanged; 24 soft themes unchanged. 封面圖示再檢查、圖示看得清楚、最新選的封面留得住（白話）：手機以前把每個封面圖示都畫成白色，在琥珀黃、薄荷綠、藍綠色和珊瑚紅上被洗掉（對比只有 2.0–2.8:1），桌面早就在淺色封面上用深色圖示；現在圖示顏色跟著封面色走，手機桌面一致。選第 201 個自訂封面以前也會默默消失 — 存好的清單有 201 個，下一次整理就切回前 200 個，剛選的封面不見了（桌面馬上、手機重開後）；現在最舊的那個（常常是已刪牌組留下的）會讓位，最新選的留得住。桌面合併備份時，進來的封面清單滿了會吃掉整個上限、把本機獨有的封面全丟掉；現在跟手機一樣本機封面優先。存好的顏色／圖示寫法看起來一樣（「 Sky 」、全形字母）或封面編號前後有空格，現在會治癒、不再把自訂封面丟掉；同一副牌組重複的寫法不再吃掉上限名額，emoji 編號也按字元算、不切一半。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.485] - 2026-12-31

v3.10.485 — Folders re-checked, emoji names count characters and look-alike names are one folder (plain words): the phone counted each emoji in a folder name as two characters, so a 40-emoji name (40 characters, inside the 60 limit desktop allows) was refused as too long, a stored name was cut to 30 emoji, and a name ending near the limit could be cut mid-emoji leaving a broken character; the name boxes also silently cut pasted names at 60. Folder names count characters like desktop now, and an over-long name is explained instead of cut. A full-width ＭＡＴＨ folder could also sit next to MATH — tags already folded full-width letters, folder/deck names did not; look-alike names are one name now, phone and desktop. Desktop backup merge also kept a colliding folder id from the incoming backup (both folder-1); the merged list is cleaned like the phone's, so the incoming folder gets its own id. Gemini photo cards unchanged; 24 soft themes unchanged. 資料夾再檢查、emoji 名稱按字元算、看起來一樣的名稱是同一個資料夾（白話）：手機以前把資料夾名稱裡的每個 emoji 算成兩個字，所以 40 個 emoji 的名稱（40 個字，在桌面允許的 60 字內）會被當太長擋下，存好的名稱會被切到剩 30 個 emoji，名稱尾巴靠近上限時還會切在 emoji 中間、留下壞掉的字元；名稱輸入框也會把貼上的名稱默默切在 60。現在資料夾名稱跟桌面一樣按字元算，太長會講明、不會默默切掉。全形的 ＭＡＴＨ 資料夾以前也能跟 MATH 並排 — 標籤早就折全形字母，資料夾／牌組名稱卻沒有；現在看起來一樣的名稱就是同一個名稱，手機桌面一致。桌面備份合併以前還會留下來自備份、跟本機撞號的資料夾編號（兩個都是 folder-1）；現在合併後的清單跟手機一樣會整理，進來的資料夾會有自己的編號。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.484] - 2026-12-31

v3.10.484 — Scheduling re-checked, practising ahead does not push a card away (plain words): not-yet-due cards show in all/missed/favourite practice, and every early passing grade used to move the schedule — classic scheduling multiplied the gap daily (6, 15, 38, 95 days), so a week of early practice vanished the card for months, and memory-adjusted scheduling pushed the due day out daily so the card never came due. A passing grade before the due day counts as practice only now, phone and desktop; Again still brings it back tomorrow, and the due-day review still sees the full gap. Grade previews also say when the card really returns (due tomorrow reads tomorrow, not the 6-day gap). Gemini photo cards unchanged; 24 soft themes unchanged. 排程再檢查、提前練習不會把卡推遠（白話）：還沒到複習日的卡會出現在全部／錯題／收藏練習裡，以前每提前答對一次，排程就被往後推 — 經典排程每天把間隔乘大（6、15、38、95 天），提前練一個星期，卡就消失好幾個月；依記憶調整的排程也會每天把複習日往後推，卡永遠等不到複習日。現在到期前答對只算練習，手機桌面一致；答錯照樣明天再來，到了複習日那次也照樣看得到完整的間隔。評分按鈕的預覽也改講真的回來的日子（明天到期就講明天，不再講 6 天後）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.483] - 2026-12-31

v3.10.483 — Learn re-checked, photo cards can learn (plain words): Learn is flip + self-grade, yet a photo question with its meaning written (or a word question with a photo answer) sat out entirely, because eligibility only counted words — an all-photo deck was told to add the meaning it already had. A side with words or a photo learns now, phone and desktop; a blank side or a cover with no photo under it still sits out, and the empty note says words or a photo. A photo side also labels as a photo in the round's own records instead of an empty option or raw image markup. Gemini photo cards unchanged; 24 soft themes unchanged. 學習模式再檢查、照片卡也能學（白話）：學習模式是翻卡自己評分，但題目是照片、意思已經填好的卡（或題目是文字、答案是照片）以前整張被排除，因為資格只算文字 — 整副都是照片卡時，還會被告知先補上早就填好的意思。現在一面有文字或照片就能學，手機桌面一致；空白的一面、或只有遮蓋沒有照片的，照樣不進來，提示也改成講文字或照片。照片那一面在學習紀錄裡也會標成照片，不再是空選項或原始圖片語法。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.482] - 2026-12-31

v3.10.482 — Multiple choice re-checked, look-alike options never share a question (plain words): a composed café and the same word with a decomposed accent could both appear as options — they look identical, so two options were right — and full-width Ｐａｒｉｓ could sit next to Paris; a card whose question only differed that way could also distract for its twin. Options that look the same are the same option now, on phone and desktop, while real spelling differences still distinguish (café is not cafe). Mixed numbers keyed wrong too: "1 1/2" lost its space and counted as 11/2, so 3/2 could distract for it, and "½", "1½" and "1⁄2" counted as nothing next to "1/2"; they key as their plain fraction now. Desktop wrong-answer feedback also cut a long correct answer at 60 characters with no sign it was cut; it ends with an ellipsis now. Gemini photo cards unchanged; 24 soft themes unchanged. 選擇題再檢查、看起來一樣的選項不會同時出現（白話）：café 用組合字元和分解字元兩種打法以前會同時出現在選項裡 — 看起來一模一樣，等於有兩個正確答案 — 全形的 Ｐａｒｉｓ 也會跟 Paris 並排；題目只差這種寫法的卡還會被拿來當干擾選項。現在看起來一樣的選項就是同一個選項，手機桌面一致，真的拼法不同照樣分得出來（café 不是 cafe）。混數以前也算錯：「1 1/2」空格被吃掉、變成 11/2，所以 3/2 會被拿來當干擾選項，「½」「1½」「1⁄2」跟「1/2」放在一起又完全沒被認出來；現在都按真正的分數算。桌面答錯回饋以前把長的正確答案在 60 個字直接切掉、看不出有切；現在結尾會加省略號。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.481] - 2026-12-31

v3.10.481 — Timed exam re-checked, time up means time up (plain words): on desktop, handing in after the limit (a delayed timer, a slept laptop) cleared the expired flag, so a 10-minute exam could report 60 minutes used and never say time ran out; time used now stops at the limit. An answer tapped before the limit whose feedback pause crossed it also graded the card's progress on desktop yet dropped out of the exam score, while the phone counted it; both count it now. On the phone the reverse slipped through: an answer tapped after the limit — the timer throttled in the background — still counted when the tick finally handed the exam in; the tap itself checks now and hands in unscored, like desktop. The phone report also floors whole seconds like desktop instead of rounding 59.6s up to a minute not reached yet. Gemini photo cards unchanged; 24 soft themes unchanged. 計時考試再檢查、時間到就是時間到（白話）：桌面版以前在限時過後才交卷（計時器延遲、筆電睡著），逾時標記會被清掉，10 分鐘的考試可能報告用了 60 分鐘、還不說時間到了；現在用時最多算到限時為止。在限時前點的答案，如果回饋停留跨過限時，桌面以前會算進卡片進度、卻不算進考試分數，手機卻有算；現在兩邊都算。手機則有相反的漏洞：限時過後才點的答案（計時器在背景被節流）等計時器終於交卷時還會被算進去；現在點下去當下就檢查，直接交卷、不計分，跟桌面一致。手機成績單的秒數也跟桌面一樣無條件捨去，不再把 59.6 秒進位成還沒到的 1 分鐘。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.480] - 2026-12-31

v3.10.480 — Match re-checked, a clean board is not refused (plain words): one early card could block two later cards that pair cleanly with each other, so the board reported one pair and refused to start although a clean two-pair board was right there; the selection now flips a blocking pair out of the way, phone and desktop. The phone also counted each emoji as two characters toward the tile length limit, so a short emoji question sat out on the phone only; it counts characters like desktop now. A stored best time of 0 — which backup merge writes for never played — was an unbeatable 0:00.0 record on both sides; it means no best yet now. Restarting on the phone could also leave the old tiles on screen with no game behind them when the cards had changed in another tab, and stacked a Back-history entry every restart; it closes like desktop and Back stays one press. Gemini photo cards unchanged; 24 soft themes unchanged. 配對模式再檢查、湊得成的牌局不會被拒絕（白話）：以前一張排在前面的卡會擋住後面兩張明明配得起來的卡，牌局只湊到一對就拒絕開始，其實乾淨的兩對就在那裡；現在選牌時會把擋路的那一對換掉，手機桌面一致。手機以前還把每個 emoji 算成兩個字，短短的 emoji 題目只在手機被排除；現在跟桌面一樣按字元算。存好的最佳成績如果是 0（備份合併用它表示還沒玩過），以前在手機和桌面都會變成打不破的 0:00.0 紀錄；現在它就是還沒有最佳成績。手機按重玩時，如果卡片在別的分頁被改掉、湊不出新牌局，以前舊磚還留在畫面上、背後卻沒有遊戲；現在跟桌面一樣直接關閉，重玩也不再每次疊加一層返回紀錄。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.479] - 2026-12-31

v3.10.479 — Gestures re-checked, the stamp keeps its promise (plain words): a diagonal swipe could light the Good/Again stamp yet grade nothing on release, because the drag-follow and the release check disagreed on how horizontal a swipe must be; they agree now, like the sheet and edge drags already did. A flick that paused before release also still graded: the measured still-finger velocity of zero was read as "not measured" and the whole-press average took over, so flick-pause-release inside a third of a second counted as a flick; a measured zero is a measurement now, and only a truly unmeasured swipe uses the average. And a swipe that started on one card could grade the next if the card changed under the finger (a keyboard or other-hand grade plus reveal mid-swipe); the swipe belongs to the card it started on now. Gemini photo cards unchanged; 24 soft themes unchanged. 手勢再檢查、徽章亮了就真的會評分（白話）：斜斜地滑以前會亮起「記得／不會」的徽章，放開卻什麼都沒評到，因為卡片跟著手指動的判定和放開時的判定，對「要多水平才算滑動」看法不一樣；現在兩邊一致了，跟下拉關閉和邊緣返回一樣。快速滑一下、停住再放開，以前也還是會評分：量到的「手指停住、速度是零」被當成「沒量到」，改用整段按壓的平均速度，所以滑一下停住再放開、只要在三分之一秒內，還是被算成快速滑動；現在量到的零就是零，只有真的沒量到才用平均。另外，滑動開始後如果卡片在手指底下被換掉（用鍵盤或另一隻手評分又顯示答案），放開時會評到下一張卡；現在滑動只屬於它開始的那張卡。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.478] - 2026-12-31

v3.10.478 — Read-aloud re-checked, every script read by its own voice (plain words): only Chinese, Japanese kana and Korean syllables were recognised, so Bopomofo, halfwidth kana, Korean jamo and every other script — Russian, Greek, Hebrew, Arabic, Thai, Hindi and more — were handed to the English voice, which garbled them, and the plain "no voice for this language" note never appeared because an English voice exists. The script now decides the language on phone and desktop, marker letters name Spanish/German/Turkish/Vietnamese and friends too, a missing voice is named in plain words (Russian, Thai…), and macOS uses that language's standard voice or honestly says it cannot read instead of misreading. Gemini photo cards unchanged; 24 soft themes unchanged. 語音朗讀再檢查、每種文字用自己的語音唸（白話）：以前只認得中文、日文假名和韓文音節，注音、半形假名、韓文字母，還有俄文、希臘文、希伯來文、阿拉伯文、泰文、印地文等其他文字，都會被丟給英文語音硬唸、唸得亂七八糟，而且因為裝置有英文語音，「沒有這個語言的語音」的提醒也永遠不會出現。現在手機和桌面都先看文字本身決定語言，西班牙文、德文、土耳其文、越南文等有專屬字母的也認得；真的沒有那個語言的語音時，會用白話講明是哪個語言（例如俄文、泰文）；macOS 會用那個語言的系統語音，沒有就誠實說唸不出來，不再硬唸。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.477] - 2026-12-31

v3.10.477 — Flip animation re-checked, no grading a card you have not seen yet (plain words): on desktop the buttons already acted on the new card while the old one was still flipping or sliding out, so pressing Show answer then a grade key inside the flip graded a card whose answer had never appeared, grading then Show answer revealed the next card before its question showed, and star/edit/delete hit the next card while the old one was still visible; study input now waits until the new card is actually on screen, like the phone already did. On the phone, switching mode, scope or deck (or rotating) inside the reveal animation forced the old card's height onto the new card and clipped it; that animation is cancelled on switch now. Gemini photo cards unchanged; 24 soft themes unchanged. 翻卡動畫再檢查、還沒看到的卡不能先評分（白話）：桌面版以前舊卡還在翻面或滑出時，按鈕就已經作用在新卡上了 — 按顯示答案後馬上按評分鍵，會評到一張答案根本還沒出現的卡；評分後馬上按顯示答案，下一張卡會在題目出現前就被揭曉；星號、編輯、刪除也會作用到下一張卡，而不是畫面上看到的那張。現在要等新卡真的出現在畫面上才能操作，跟手機本來的做法一樣。手機版以前在答案浮起動畫中切換模式、範圍或牌組（或旋轉手機），舊卡的高度會被硬套到新卡上把內容切掉；現在切換時會取消那個動畫。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.476] - 2026-12-31

v3.10.476 — Saving re-checked, steady grading actually lands (plain words): desktop coalesced its progress writes behind a half-second timer, but every grade cancelled and re-armed that timer, so answering steadily faster than twice a second kept pushing the save back and a crash in a long burst lost the whole burst; the phone already let the first deadline win, and desktop does now too, for progress and for the session-resume record alike. A failed direct save also stays marked unsaved now, so reloading the deck (edit/delete/import) after a disk-full failure keeps the unsaved progress instead of re-reading the stale file over it. Gemini photo cards unchanged; 24 soft themes unchanged. 存檔再檢查、連續作答真的會存下來（白話）：桌面版把進度寫入合併在半秒計時器後面，但以前每答一題就把計時器取消重設，所以只要穩定地每秒答超過兩題，存檔就一直被往後推，長串作答中途當機就整串不見；手機版本來就是第一個期限為準，現在桌面版也一樣，進度和續練紀錄都是。直接存檔失敗時現在也會保持「還沒存下來」的狀態，磁碟滿了之後重新載入牌組（編輯／刪除／匯入都會重新載入）不會再用舊檔案蓋掉還沒存的進度。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.475] - 2026-12-31

v3.10.475 — Performance re-checked, photo cards no longer stall scans (plain words): an embedded photo is stored as a megabyte-long data: path inside the card text, and finding where that path ends used to walk it character by character — about 330ms per photo card on desktop and 70ms on the phone every time search, speech text or the duplicate check first scanned the deck, so a deck full of photo cards froze for seconds. The scan now jumps straight to the characters that can end the path (under 1ms per photo card, same grammar: balanced parentheses, angle-bracket paths and titles unchanged), the phone's image/link rendering jumps the same way, and the phone's card-id hash no longer copies the whole photo text just to hash it (same ids, progress untouched). Gemini photo cards unchanged; 24 soft themes unchanged. 效能再檢查、照片卡不再卡住掃描（白話）：內嵌照片是存在卡片文字裡一長串 data: 路徑，以前找這條路徑在哪裡結束要一個字一個字走 — 桌面每張照片卡約 330 毫秒、手機約 70 毫秒，搜尋、朗讀文字、重複檢查第一次掃牌組時每張都要付一次，照片卡多的牌組會凍結好幾秒。現在掃描直接跳到能結束路徑的字元（每張不到 1 毫秒，規則不變：括號配對、角括號路徑、標題都照舊），手機的圖片／連結顯示也一樣跳掃，手機算卡片編號時也不再把整張照片文字複製一份才算（編號不變、進度不受影響）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.474] - 2026-12-31

v3.10.474 — Accessibility re-checked, results speak and are not colour alone (plain words): in Match, a matched or wrong pair was colour, a shake and a status line screen readers never hear (its timer keeps it silent), so a screen-reader player heard neither result; matched and wrong now announce with the counts, and the tiles carry a ✓/✗ glyph like the MC options do, so red-green colour vision is not the only signal. The timed exam likewise only turned its countdown red and warning-coloured — a screen-reader user heard nothing until the exam handed itself in, and desktop had no warning words at all; crossing into the last minute and the last 10 seconds now announces once on the phone, and desktop appends the same warning words. Gemini photo cards unchanged; 24 soft themes unchanged. 無障礙再檢查、結果會播報、不只靠顏色（白話）：配對模式配對成功或配錯以前只有顏色、震動和一行螢幕閱讀器聽不到的狀態（計時一直更新所以它保持安靜），用螢幕閱讀器玩的人兩個結果都聽不到；現在配對成功和配錯都會播報並帶上目前的對數／配錯次數，磚上也加上 ✓／✗ 記號，選擇題選項一樣，不再只靠紅綠分辨。計時考試以前也只有倒數變紅和警告色 — 用螢幕閱讀器的人要等到自動交卷才知道時間到了，桌面版甚至連警告文字都沒有；現在手機在剩不到 1 分鐘和最後 10 秒時各播報一次，桌面也會加上同樣的警告文字。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.473] - 2026-12-31

v3.10.473 — Keyboard shortcuts re-checked, Ctrl+? opens the sheet and the Win key stays the system's (plain words): Ctrl+Shift+/ is reported by a real keyboard as the key "?", not "/", so Ctrl+? never opened the shortcut sheet on phone or desktop, and on desktop Ctrl+/ itself was dead too. Both spellings open the sheet now. On desktop the Win/Super key also resolved through the Cmd mapping, so Win+N opened a new card, Win+V pasted a photo and Win+Z undid a grade behind the system surface those combos belong to; off macOS they belong to the system again, while Ctrl combos and macOS Cmd combos are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤快捷鍵再檢查、Ctrl+? 打得開一覽、Win 鍵還給系統（白話）：真的鍵盤按 Ctrl+Shift+/ 時送出的鍵是「?」不是「/」，所以 Ctrl+? 以前在手機和桌面都打不開快捷鍵一覽，桌面連 Ctrl+/ 本身也是死的；現在兩種寫法都打得開。桌面上 Win／Super 鍵以前還會被當成 Cmd，Win+N 會開新增卡片、Win+V 會貼上照片、Win+Z 會復原評分，藏在系統畫面後面偷偷做；現在非 macOS 時這些組合還給系統，Ctrl 組合和 macOS 的 Cmd 組合不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.472] - 2026-12-31

v3.10.472 — Tags re-checked, look-same tags are one tag (plain words): café typed two ways (composed vs decomposed accent), a tag with an invisible zero-width character copied from a web page, full-width ＭＡＴＨ from an IME left in full-width mode, and straße/STRASSE used to make two indistinguishable tags — the tag list showed both, counts split, and filtering by one missed cards carrying the other; they are one tag now, phone and desktop, and old stored spellings still match the filter. Inline tags also harvest whole: a full-width ＃ works, the accent in #café stays with its letter instead of orphaned in the question, and #node.js / #c++ no longer leave ".js" / "++" behind. Gemini photo cards unchanged; 24 soft themes unchanged. 標籤再檢查、看起來一樣的標籤就是同一個（白話）：café 用兩種打法（組合字元）、從網頁複製帶看不見字元的標籤、輸入法沒切回來打出的全形 ＭＡＴＨ、straße/STRASSE，以前都會變成兩個分不出來的標籤 — 標籤清單出現兩個、數量被拆開、用其中一個篩選還會漏掉帶另一個的卡；現在是同一個標籤，手機桌面一致，舊的寫法也篩得到。寫在題目裡的標籤也收得完整：全形 ＃ 可以用、#café 的重音不會被留在題目裡、#node.js／#c++ 不會留下 .js／++。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.471] - 2026-12-31

v3.10.471 — Print sheet re-checked, code stays code (plain words): cloze or cover syntax inside a code span or fenced block is the lesson itself (a card teaching the syntax), but the print sheet rewrote it into the answer word and corrupted the card; code stays literal now, phone and desktop, while prose still prints in plain words. A whitespace-only hint also printed an empty hint line, and a relative assets/ or web photo printed as a bare image link in the downloaded file, so moving the file or printing offline left a broken picture with no explanation — the sheet now counts those linked images and says so in plain words; embedded photos travel with the file. Gemini photo cards unchanged; 24 soft themes unchanged. 列印再檢查、程式碼就是程式碼（白話）：填空或遮蓋語法如果寫在程式碼裡，那就是卡片在教的內容本身，以前列印時卻會被改寫成答案字、把卡片弄壞；現在程式碼保持原樣，手機桌面一致，一般文字照樣用白話印出。只有空白的提示以前也會印出一行空的提示；assets/ 或網路照片以前在下載的列印檔裡只是一個圖片連結，把檔案搬走或沒網路時就變成壞圖、還沒人講為什麼 — 現在列印檔會數有幾張這種連外圖片並用白話講明，包在檔案裡的照片照樣跟著走。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.470] - 2026-12-31

v3.10.470 — Mistake book re-checked, missed cards stay collected (plain words): a hand-edited backup whose recent answers were written as text ("0" instead of 0) used to drop those answers entirely, so a just-missed card silently left the mistake book and old lifetime counters decided instead; text spellings heal now like every other stored field, phone and desktop. A last-missed date in the future (clock skew, a backup from another timezone) also used to sort ahead of every real miss and jump the whole queue on a tie; future days do not count yet, so that stamp caps at today. Gemini photo cards unchanged; 24 soft themes unchanged. 錯題本再檢查、答錯的卡不會默默消失（白話）：手改過的備份如果把最近作答寫成文字（"0" 而不是 0），以前會整段被丟掉，剛答錯的卡就默默離開錯題本，改由舊的總次數決定；現在文字寫法跟其他欄位一樣會治癒，手機桌面一致。最後答錯日期如果是未來（時鐘誤差、別的時區的備份），以前還會排在所有真的錯題前面、同分時插隊到最前面；未來的日子還不算，現在最多算到今天。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.469] - 2026-12-31

v3.10.469 — Reminders/notifications re-checked, off means off (plain words): a stored reminder of "false" or "off" healed back to on on phone and desktop, unlike every other on/off setting; off spellings stay off now, and a missing reminder still defaults on. The phone's notification button also only ever turned notifications on — tapping it again re-asked for permission and fired a notification on the spot, even with the reminder switch off, the plan already done, or today's reminder already shown — and it showed no state, with no way back off. It is a switch now: the state is visible, tapping again turns notifications off (in-app reminder only), and turning them on sends nothing until the next app open, at most once a day like the in-app reminder. Gemini photo cards unchanged; 24 soft themes unchanged. 提醒通知再檢查、關就是關（白話）：存好的提醒如果是 "false" 或 "off"，以前在手機和桌面都會被治癒回開啟，跟其他開關不一樣；現在關的寫法就是關，沒寫提醒照樣預設開啟。手機的通知按鈕以前也只能開不能關 — 再按一次會重新問授權、還立刻發一則通知，就算提醒開關是關的、計畫已經完成、或今天已經提醒過也一樣 — 而且看不出目前狀態。現在它是開關：狀態看得見，再按一次就關掉通知（只用 App 內提醒），打開時也不會立刻發通知，要等下次開啟 App 才提醒、一天最多一次，跟 App 內提醒一樣。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.468] - 2026-12-31

v3.10.468 — Themes re-checked, your pick is remembered (plain words): picking a colour theme like sakura on the phone while another tab saved kept the theme but quietly reverted the remembered light-side pick, so flipping to night and back lost sakura; the remembered pick for each side now merges across tabs like the theme itself. An open More sheet also kept the old check ring when the other tab picked a theme; it refreshes now without losing keyboard focus. And a damaged saved theme name (for example "constructor") could paint a bogus theme for the first frame before the app healed it; only the 24 soft themes paint now. Gemini photo cards unchanged. 主題再檢查、選過的主題會記住（白話）：在手機選了櫻吹雪粉這類彩色主題時，如果另一個分頁剛好存檔，主題本身留著、但記住的淺色選擇會被默默改回去，切到夜晚再切回來櫻吹雪粉就不見了；現在淺色／夜晚各自記住的選擇會跟主題本身一樣跨分頁合併。別的分頁換了主題時，開著的「更多」畫面以前還留著舊的勾選圈，現在會跟著更新、鍵盤焦點也不會跑掉。存壞的主題名稱（例如 constructor）以前還會在第一個畫面先塗上一個不存在的主題，現在只認 24 套柔和主題。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.467] - 2026-12-31

v3.10.467 — Photo cards re-checked, covers stay on the photo (plain words): cropping a photo remapped a cover crossing the crop's right or bottom edge at its full width, so the cover overflowed past the photo; covers are intersected with the crop now, and a box left outside (or as a sliver) drops out. A Gemini photo cards cover entirely outside the photo was likewise shifted back in over unrelated content; it intersects or drops now, phone and desktop. A multi-line answer used as a cover label broke the cover syntax across lines; the label collapses to one line. Editing an imported photo card on the phone also only kept embedded photos aside — an assets/ or web photo sat raw in the text box where deleting a character broke it, like desktop already handled; every photo is kept aside now and an unchanged photo keeps its original form on save. Cropping a photo that had not loaded replaced it with a tiny white square; it refuses in plain words instead, and the photo-side hint no longer keeps the previous card's side. 24 soft themes unchanged. 照片卡再檢查、遮蓋不超出照片（白話）：裁切照片時，跨過裁切右邊或下邊的遮蓋以前會保留原本寬度、超出照片外面；現在遮蓋會跟裁切範圍取交集，落在外面或只剩一小條的就拿掉。Gemini 自動做卡給的遮蓋如果整塊在照片外面，以前也會被硬移回照片裡、蓋住不相干的內容；現在一樣取交集或拿掉，手機桌面一致。答案是多行文字又被當遮蓋標籤時，以前會把遮蓋語法拆成好幾行；現在標籤會收成一行。手機編輯匯入的照片卡以前也只有內嵌照片會先收好，assets/ 或網路照片會原樣塞在文字框裡，刪掉一個字就壞掉（桌面早就收好了）；現在每張照片都先收好，沒改的照片儲存時保留原樣。照片還沒載入就按裁切，以前會把照片換成一小塊白方塊；現在會用白話擋下，照片放哪一面的提示也不會再留著上一張卡的說明。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.466] - 2026-12-31

v3.10.466 — Card editing re-checked, cloze carries its answer (plain words): typing 法國首都是{{巴黎}} in the add/edit form used to refuse to save until the same word was typed again in the answer box, while import derived it; a labelled cover likewise saved an empty answer on the phone and was refused on desktop. The form derives the answer now ({{c1::Paris::city}} derives Paris, and deck text deriving that answer no longer stores the raw Anki syntax). Editing a photo card on desktop also showed the raw ![photo](assets/...) — or a giant data URL — in the text boxes, where deleting a character silently broke the photo; photos are kept aside with a plain note and re-attached on save, like covers, and a second photo on the phone no longer sits raw in the box either. Saving an edit that changed nothing used to restart practice (and warn about a pre-existing duplicate); it just closes now, and an untouched field restores the stored text verbatim so a mid-text photo does not jump to the front. Pasting over 100,000 characters into one box is refused in plain words before it can fill phone storage and fail every later save. Gemini photo cards unchanged; 24 soft themes unchanged. 卡片編輯再檢查、填空自己帶答案（白話）：在新增／編輯表單打「法國首都是{{巴黎}}」，以前要把同一個字再打進答案欄才肯存，匯入卻會自己推導；有標籤的遮蓋在手機會存成空答案、桌面則被擋下。現在表單會自己推導答案（{{c1::Paris::city}} 推導出 Paris，牌組文字推導也不再把原始 Anki 語法存成答案）。桌面編輯照片卡以前還會把 ![photo](assets/...) 原始語法（或一長串 data URL）放在文字框裡，刪掉一個字照片就默默壞掉；現在照片跟遮蓋一樣先收好、附白話說明，儲存時再放回去，手機上第二張照片也不再原樣塞在框裡。什麼都沒改按儲存，以前會重啟練習（還會警告本來就存在的重複題目）；現在直接關閉就好，沒動的欄位也原樣還原，文字中間的照片不會跳到最前面。一格貼超過 100,000 個字會先用白話擋下，不會把手機儲存塞滿、之後每次存檔都失敗。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.465] - 2026-12-31

v3.10.465 — Deck management re-checked, look-alike names are the same name (plain words): manual rename already refused a name that differed only by case, but imports and backup merge compared exact strings, so importing ENGLISH beside English (or a name copied with invisible zero-width characters, or café spelled with a combining accent) made a second, indistinguishable deck, and a same-named folder in a backup likewise split into two instead of merging. One name identity now (case, composed/decomposed accents and zero-width characters fold together; real punctuation still distinguishes) across deck/folder create and rename, import auto-rename, backup deck/folder merge and the exact-duplicate skip, phone and desktop. A deck name over 80 characters also used to be silently cut on save, so the deck appeared under a name never typed; it is refused with a plain explanation now, like folder names. Gemini photo cards unchanged; 24 soft themes unchanged. 牌組管理再檢查、看起來一樣的名稱就是同一個名稱（白話）：手動改名以前就會擋下只差大小寫的名稱，但匯入與備份合併卻用完全相同的字串比對，所以在 English 旁邊匯入 ENGLISH（或名稱帶著從網頁複製來的看不見字元、或 café 用組合字元拼）會多出一副分不出來的牌組，備份裡同名的資料夾也會變成兩個、而不是合併成一個。現在牌組／資料夾新增與改名、匯入自動改名、備份牌組／資料夾合併與完全相同跳過，都用同一套名稱判定（大小寫、組合／分解重音與看不見字元視為相同，真的標點仍可區分），手機桌面一致。牌組名稱超過 80 個字以前也會被默默切掉、存完變成沒打過的名字；現在跟資料夾名稱一樣會擋下並講明。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.464] - 2026-12-31

v3.10.464 — Settings re-checked, stale forms and missing fields do not overwrite your setup (plain words): the daily-goal sheet only guarded the goal itself, so when another tab changed the goal while the sheet was open, saving closed it and silently dropped a scheduler pick made in the sheet, while an untouched scheduler or retention reverted the other tab's newer values — and saving untouched rounded a stored 90.5% retention to the 91% the box displays (desktop dialog too). Only fields changed in the sheet apply now, like the study-plan sheet. Restoring a backup on desktop also healed a junk language to Chinese and a junk theme to light over the local setup, and an old backup with no language at all flipped an English UI to Chinese; corrupt or absent appearance settings are simply not adopted now, like the scheduler guard. Stored boolean settings heal honestly on the phone too: shuffle 'false' no longer turns shuffle on and haptics 0/'off' stays off. Gemini photo cards unchanged; 24 soft themes unchanged. 設定再檢查、舊表單與缺欄位不覆蓋你的設定（白話）：每日目標畫面以前只守目標本身 — 別的分頁在畫面開著時改了目標，按儲存會直接關掉、把在畫面裡選的排程默默丟掉；沒動的排程／想記住多少又會把別的分頁較新的設定改回去；什麼都不改按儲存，還會把存好的 90.5% 四捨五入成畫面顯示的 91%（桌面對話框也一樣）。現在跟學習計畫一樣，只套用在這個畫面真的改過的欄位。桌面還原備份以前也會把壞掉的語言治癒成中文、壞掉的主題治癒成淺色，蓋掉本機設定；完全沒有語言欄位的舊備份還會把英文介面翻成中文。現在損壞或缺席的外觀設定直接不採用，跟排程的守衛一致。手機上存好的開關設定也誠實治癒：洗牌存成 'false' 不會再被當成開啟，觸感 0／'off' 就是關。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.463] - 2026-12-31

v3.10.463 — Statistics re-checked, future days do not count yet (plain words): future-dated daily entries (a backup from another timezone, a skewed clock) used to unlock achievement badges — 1000 future reviews unlocked every answer badge and a future run counted as a streak — while the statistics total already excluded those days, so the page said 0 total reviews beside unlocked badges. Badges now count only days up to today, like the total. A stored day also could not have more correct answers than reviews: reviewed 2 / correct 99 flowed into the week bars and heatmap because the clamp lived only in backup merge; every daily read clamps now, and two spellings of one day keep the stronger count per field instead of dropping the correct count when the other spelling had one more review. The CLI statistics report also claimed 0.0% accuracy for a deck with no answers; it shows a dash now, like the statistics page. Gemini photo cards unchanged; 24 soft themes unchanged. 統計再檢查、未來的日子還不算（白話）：未來日期的每日紀錄（別的時區的備份、時鐘誤差）以前會解鎖成就徽章 — 一千次未來複習就解鎖全部作答徽章、未來的連續日子也算連續學習 — 但統計總數早就把那些日子排除，畫面變成總複習 0、旁邊徽章卻已解鎖。現在徽章跟總數一樣只算到今天。同一天答對數也不能超過複習數：以前複習 2、答對 99 這種紀錄會流進每週長條與熱力圖，因為上限只寫在備份合併裡；現在每次讀每日紀錄都會夾住，同一天的兩種日期寫法也改成每欄取較強的數字，不再因為另一種寫法多一次複習就把答對數丟掉。命令列統計報告以前還會說沒作答的牌組正確率 0.0%，現在跟統計頁一樣顯示 —。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.462] - 2026-12-31

v3.10.462 — Backup/restore re-checked, damaged decks reported (plain words): a deck whose cards were damaged or missing used to survive on the phone as an empty deck with no warning, so overwrite restore replaced real decks with it and the confirm sheet never said anything was dropped; it is dropped and counted now like desktop, and a backup with nothing usable left is refused. A Gemini key smuggled into backup settings also passed the core make/parse/merge path untouched — the key is device-only and is stripped at every backup boundary now. And one version rule both sides: backup_version true/1.9/-3 restored on desktop while the phone rejected or misread the same file as a newer version, and null read as absent on the phone only; junk versions are simply damaged now, absent still means the oldest backups. Duplicate deck ids kept both copies on desktop, so folder/cover remapping landed on the last deck with that id; the first deck keeps the id like the phone. Gemini photo cards unchanged; 24 soft themes unchanged. 備份還原再檢查、損壞牌組會講明（白話）：牌組的卡片欄位損壞或不見時，以前在手機上會變成一副空牌組、還不警告，覆蓋還原就把真的牌組換成空的，確認畫面也沒說有東西被略過；現在跟桌面一樣會略過並計數，整份備份沒有能用的東西就直接拒絕。夾帶在備份設定裡的 Gemini Key 以前也會原樣通過核心的建立／解析／合併 — Key 只存這台裝置，現在每個備份邊界都會拿掉。版本規則也統一：backup_version 是 true／1.9／-3 時以前桌面能還原、手機卻拒絕或誤報成較新版本，null 還只有手機當成沒寫；現在壞掉的版本就是損壞，沒寫版本照樣是舊備份。重複的牌組 id 以前桌面兩副都留，資料夾／封面對應會落到最後一副同 id 的牌組；現在跟手機一樣第一副保留 id。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.461] - 2026-12-31

v3.10.461 — Import/export re-checked, wrong extension still imports (plain words): a comma-separated .txt (Quizlet comma export) or a tab-separated .csv used to import zero cards, every row misreported as an empty answer, because the extension forced the separator; the separator actually leading the file wins now, and punctuation inside an answer no longer steals it (apple,蘋果;好吃 and apple;蘋果,好吃 both split at the real separator). Dropping a comma .txt on the phone also reaches the import grammar instead of stopping at no cards. Common spreadsheet headers are recognised too — 問題/解答、正面/背面、英文/中文/例句、單詞/釋義 (and English/Chinese) — instead of the header row landing as a junk card and the example sentence becoming tags. Gemini photo cards unchanged; 24 soft themes unchanged. 匯入匯出再檢查、副檔名不對也匯得進來（白話）：逗號分隔的 .txt（Quizlet 逗號匯出）或 Tab 分隔的 .csv 以前會匯入零張、每一列都被誤報答案是空的，因為副檔名硬決定了分隔符號；現在改看檔案實際用的分隔符號，答案裡的標點也不會搶走它（apple,蘋果;好吃 與 apple;蘋果,好吃 都切在真的分隔符號）。手機拖放逗號 .txt 也會進到匯入解析、不再停在找不到卡。常見試算表表頭也認得了 — 問題/解答、正面/背面、英文/中文/例句、單詞/釋義（和 English/Chinese）— 不再把表頭列變成一張垃圾卡、例句變成標籤。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.460] - 2026-12-31

v3.10.460 — Search re-checked, typing variants find cards (plain words): cafe now finds café, don't and dont find don’t, well-known finds well known, e-mail and email match each other, かたかな finds カタカナ, and words copied with invisible zero-width characters still match. #tag now means that exact tag (#body no longer also matches #bodybuilding, #數 does not match #數學); a lone # finds cards that have any tag. Gemini photo cards unchanged; 24 soft themes unchanged. 搜尋再檢查、打法不同也找得到（白話）：cafe 找得到 café，don't／dont 找得到 don’t，well-known 找得到 well known，e-mail 與 email 互相找得到，かたかな 找得到 カタカナ，從網頁複製帶看不見字元的詞也找得到。#標籤現在是那個標籤本身（#body 不再連 #bodybuilding 一起中，#數 不中 #數學）；只打 # 找有標籤的卡。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.459] - 2026-12-31

v3.10.459 — Four modes re-checked, switching settles (plain words): answering a card and then switching scope, mode or deck inside the short feedback pause used to drop that answer ungraded — only the end buttons settled it, while start() cleared every pending answer and entering Learn, the timed exam or multiple choice cleared the old round first. Every way out of Learn, multiple choice and the exam now settles the just-answered card first, like desktop already did, and leaving a Learn round by switching also collects the wrong answers into the mistake book once, like the end button. Match needs no settle (tiles count on tap, best time on finish). Gemini photo cards unchanged; 24 soft themes unchanged. 四模式再檢查、切換也會結算（白話）：答完一張卡、在短短的回饋停留裡切換範圍、模式或牌組，以前那一題會直接消失不計分 — 只有按結束鈕才會結算，切換時待結算的答案被清掉，進學習、計時考試或選擇題前舊的一輪也被先清掉。現在離開學習、選擇題、計時考試的每一條路都會先把剛答的那張結算，跟桌面版一樣；用切換離開學習模式時，答錯的卡也會收進錯題本一次，跟按結束一樣。配對不用結算（點下去就算、完成時記最佳時間）。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.458] - 2026-12-31

v3.10.458 — Share re-checked (plain words): a deck name can no longer fake a share-code line. On the phone the pack name kept its newlines, so a name containing a line break printed a fake “分享碼： CM1.…” line ahead of the real one in the share text (desktop already collapsed names to one line); make/parse/share-text names are one line now, and the share text counts the actual cards instead of a hand-written count. Embedded photo cards also counted as missing image files in the import preview — warning about a placeholder that never appears — and a hostile pack could list 50,000 image references; both match desktop now (embedded photos are not missing, references cap at 20,000). The phone share-code encoder happily produced a 240k code its own decoder rejects as too large, and copying share text encoded a whole photo deck just to throw the code away; oversized codes are refused up front like desktop. Long emoji fields were cut mid-character at the UTF-16 cap; fields cap by character like desktop. Exporting also says what the limits cut before you send: desktop exported an over-limit deck silently, the phone hid shortened cards, and the share-text note said “0 cards left out” when only a long card was shortened — all three now name what was left out or shortened. Gemini photo cards unchanged; 24 soft themes unchanged. 分享再檢查（白話）：牌組名稱不能再假造分享碼那一行。手機版分享包名稱以前保留換行，名稱裡有換行時，分享文字會在真的分享碼前面印出一行假的「分享碼： CM1.…」（桌面版早就把名稱收成一行）；現在建立、匯入與分享文字的名稱都收成一行，分享文字的卡片數也改數真的卡片、不再相信手寫的數字。內嵌的照片卡以前還會被算成缺失的圖片檔案，匯入預覽警告一個根本不會出現的預留位置；惡意分享包也能列出五萬個圖片引用 — 現在都跟桌面一致（內嵌照片不算缺失、引用上限兩萬）。手機版分享碼以前能做出 24 萬字的碼、自己的匯入卻拒絕它太大，複製分享文字時還會把整副照片牌組編碼完再丟掉；現在太大的分享碼會先擋下、跟桌面一致。很長的 emoji 欄位以前會在字元中間被切斷，現在跟桌面一樣以字元數為上限。匯出前也會講明上限切掉了什麼：桌面以前默默匯出超限牌組、手機藏起被截短的卡，分享文字還會在只有長卡被截短時說「0 張卡未包含」— 現在三處都會講清少了哪幾張、截短了哪幾張。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.457] - 2026-12-31

v3.10.457 — Error recovery re-checked (plain words): the most important warning keeps the banner now. One recovery banner serves damaged data, storage-full and stray hiccups, but any later notice replaced the current one — a small runtime error could take the banner from “damaged data is not backed up yet, saves paused” (or storage-full) and then auto-dismiss, so the warning that still needed action vanished; a storage warning likewise took the held-data banner and its export/reset buttons with it. Lesser notices now wait behind a more important one, important ones queue and show next, and a queued storage warning clears itself once a save lands. Exporting the damaged data also said the print-file message; it now says the damaged data was downloaded and to keep the file. Gemini photo cards unchanged; 24 soft themes unchanged. 錯誤復原再檢查（白話）：最重要的警告現在會留在畫面上。復原橫幅只有一條，同時管損壞資料、空間不足和小毛病，但以前後來的提示會直接蓋掉前面的 — 一個小錯誤就能把「損壞資料還沒備份好、先暫停存檔」（或空間不足）的警告蓋掉，然後自己消失，需要處理的警告就不見了；空間不足的提示也會蓋掉損壞資料橫幅，連匯出／重置按鈕一起不見。現在比較不重要的提示會等重要的先講完，重要的會排隊接著顯示，排隊中的空間不足警告在存檔成功後會自己取消。匯出損壞資料以前還會跳列印檔的訊息，現在會講明損壞資料已下載、檔案要留著。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.456] - 2026-12-31

v3.10.456 — Typography re-checked, nothing overflows (plain words): feedback and confirm lines carry your own text — the correct answer when you miss a multiple-choice or typed card, the deck or folder name in a delete confirm — but they only had the default wrap, so one unbroken word or URL widened past the card or sheet instead of wrapping inside it, unlike the card text itself. Every prose surface that can carry your text now wraps anywhere on the phone, and the desktop feedback title wraps to the window instead of running past a narrow one. Gemini photo cards unchanged; 24 soft themes unchanged. 文字排版再檢查、不溢出（白話）：回饋與確認訊息會帶你自己的文字 — 選擇題或打字答錯時的正確答案、刪除確認裡的牌組或資料夾名稱 — 但以前只有預設換行，一個沒空格的長字或網址會撐出卡片或 sheet，不像字卡本身會在裡面換行。現在手機上每個可能帶使用者文字的表面都會在框內換行，桌面回饋標題也會依視窗寬度換行、不再超出窄視窗。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.455] - 2026-12-31

v3.10.455 — Keyboard/IME re-checked, Enter never misfires (plain words): holding Enter now acts once. Before, only the global shortcuts ignored key repeat, so holding Enter in the typed answer submitted card after card (empty or wrong), and holding it on a confirm field clicked save over and over; the shared IME guard now swallows repeat Enter on the phone, and desktop text fields get the same repeat guard as the custom controls. The study-plan fields (target date, daily new, daily review) and the test question count were also the last single-line fields where Enter did nothing — Enter confirms them now, still IME-safe, so confirming a Chinese candidate never submits. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤／輸入法再檢查、Enter 不誤送（白話）：按住 Enter 現在只會作用一次。以前只有全域快捷鍵會忽略按鍵重複，在打字答題欄按住 Enter 會一張接一張送出（空的或錯的），在確認欄位按住也會一直點儲存；現在手機共用的輸入法守衛會擋下重複的 Enter，桌面文字欄位也加上跟自訂控制項一樣的重複守衛。學習計畫欄位（目標日期、每日新卡、每日複習）與測驗題數也是最後幾個按 Enter 沒反應的單行欄位，現在 Enter 就確認，一樣不會誤觸輸入法選字。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.454] - 2026-12-31

v3.10.454 — Gestures re-checked, no misfire (plain words): only the primary contact — touch, pen tip or left mouse button — starts a gesture now, on every surface. Before they disagreed: the study card only excluded right/middle mouse, so a pen barrel or eraser swipe could grade; the sheet never checked for a second finger, so one finger alone could drag it while the first was busy elsewhere; and the photo canvas checked nothing, so right-click drew on the photo. Pressing another button mid-drag, or a move that no longer reports the button held, now cancels instead of grading, closing or drawing, and losing pointer capture or window focus springs the sheet/page home and drops the half-drawn mark instead of stranding them mid-travel. Gemini photo cards unchanged; 24 soft themes unchanged. 手勢再檢查、不誤觸（白話）：現在每個畫面都只有主要接觸（手指、筆尖或滑鼠左鍵）能啟動手勢。以前各畫面不一致：字卡只擋滑鼠右鍵／中鍵，筆的側鍵或橡皮擦滑過去也能評分；sheet 沒檢查第二根手指，一根手指就能在另一根忙別的事時把它拖走；照片畫布什麼都沒擋，滑鼠右鍵也能在照片上畫。拖曳中再按其他按鍵、或移動時發現按鍵已放開，現在會取消，不會評分、關閉或畫下去；指標被系統收走或視窗失焦時，sheet／頁面會彈回原位、畫一半的筆畫會丟掉，不會卡在半路。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.453] - 2026-12-31

v3.10.453 — Animation re-checked, iOS-smooth (plain words): every CSS keyframe now moves transform/opacity only — the masthead title animated letter-spacing (layout every frame) and a dead background-position skeleton sweep still sat in the sheet. The study-card reveal and MC feedback height morphs had no cap, so a photo/long answer laid out the whole column every frame; past 180px they snap like the sheet morph already did, and the answer rise still glides. Main had two animation owners: a mode switch during the 420ms card entrance stacked a second animation on the same transform/opacity and the older one cleared will-change mid-slide; mode slide and card advance now cancel each other (an exit commit still runs its guards, so a switched-away grade never lands). Match tiles cascaded 35ms apart with backwards fill, leaving the last tile invisible yet tappable for 385ms and unsettled until ~845ms; the stagger caps at 140ms. Desktop stats slide re-packed its label on every 120Hz tick even when the pixel had not moved; it now re-packs only on a real pixel change. Gemini photo cards unchanged; 24 soft themes unchanged. 動畫再檢查、iOS 絲滑（白話）：每個 CSS keyframe 現在只動 transform／opacity — 標題以前動 letter-spacing（每幀排版），還有一段已失效的 background-position 骨架掃描留在樣式裡。字卡顯示答案與選擇題回饋的高度 morph 以前沒有上限，照片或長答案會讓整欄每幀排版；超過 180px 改直接到位（跟 sheet morph 一樣），答案升起的動畫照樣滑順。主畫面以前有兩個動畫主人：換卡進場 420ms 中切換模式會疊上第二個動畫、舊的還會在半路清掉 will-change；現在模式滑動與換卡動畫會互相取消（退場結算的守衛照跑，切走的評分不會誤記）。配對磚以前每張間隔 35ms、最後一張看不見卻能點 385ms、要 845ms 才停穩；交錯延遲現在封頂 140ms。桌面統計滑入以前每個 120Hz tick 都重新 pack，就算像素沒變；現在像素真的變才重排。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.452] - 2026-12-31

v3.10.452 — Icons re-checked, nothing clipped (plain words): every icon surface was measured with its real path geometry plus half the stroke — the 34 phone registry glyphs, the 27 More-menu chips, the inline page icons and the desktop glyphs. Two hugged the edge: the undo-grade icon painted to 23.95 of its 24 grid (only saved by overflow:visible) and the new-deck plus to 23.45; both now sit well inside with at least a full unit of margin, and a guard test measures every glyph so a future icon cannot ship touching its box. The precached icon.svg was also a stale star design matching no shipped icon; it now matches the two white cards with an M, and every manifest icon size was verified against the real PNG. Gemini photo cards unchanged; 24 soft themes unchanged. 圖示再檢查、不裁切（白話）：每個圖示表面都用實際路徑幾何加半個筆畫量過 — 手機 34 個 registry 圖示、27 個「更多」選單 chip、頁面 inline 圖示與桌面圖示。兩個貼到邊：復原評分圖示畫到 24 格的 23.95（只靠 overflow:visible 沒被切）、新增牌組的加號到 23.45；現在都收回安全範圍、至少留一格邊距，並加了守衛測試逐一量測每個圖示，之後的圖示不能貼邊出貨。預先快取的 icon.svg 以前是跟現行圖示完全不一樣的舊星星設計，現在換成兩張白卡加 M；manifest 每個圖示尺寸也對過實際 PNG。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.451] - 2026-12-31

v3.10.451 — Plain words sweep (plain words): leftover jargon now says what it means, phone and desktop. English "Leech"/"Leeches" (zh already said 常答錯) is "Often missed" everywhere; damaged-data recovery no longer says "quarantined"/「隔離備份」but that the original was set aside safely and not overwritten; the spacing tune-up no longer mentions "logged FSRS reviews" or 「預設參數」; the study plan drops 「配額」/quota for "how many cards per day"; exam lock no longer says 「評量」; paste-split drops 「本地解析」; delete confirmations say review timing carries on instead of 「恢復排程」; encoding warnings name the likely language format and the UTF-8 next step instead of Big5/GB18030 codes; and the schedule buttons themselves now read Classic SM-2 / Memory-based FSRS (經典排程／依記憶調整) with a not-sure hint, instead of bare SM-2/FSRS. Gemini photo cards unchanged; 24 soft themes unchanged. 白話文案全掃：剩下的術語都改講人話，手機桌面一致。英文 Leech／Leeches（中文早已是「常答錯」）改為 Often missed；資料損壞提示不再說「隔離備份」，改講原本的資料已另外存好、沒有被蓋掉；間隔調整不再提「預設參數」；學習計畫拿掉「配額」，改講每天學幾張；考試鎖定不再說「評量」；貼上切卡拿掉「本地解析」；刪除確認改講複習時間會接著算；檔案格式提示改講繁體／簡體常見格式與另存 UTF-8 的下一步，不再丟 Big5／GB18030 代碼；排程按鈕本身也改成「經典排程 SM-2／依記憶調整 FSRS」並補不確定就用經典排程，不再只有 SM-2／FSRS 兩個代號。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.450] - 2026-12-31

v3.10.450 — Every button checked (plain words, no hollow buttons): editing an existing photo card showed the Gemini auto-make button, but tapping it did nothing at all — auto-make only runs for a new photo, and the handler silently returned while editing. It now says plainly that this card is already made, to edit the question and meaning here, or cancel and add a new photo card to auto-make more. Every static button on the phone page (166 buttons) was also checked to be wired to a handler, with a guard test so a future unwired button fails the suite instead of shipping hollow; desktop buttons all carry a command. Gemini photo cards unchanged; 24 soft themes unchanged. 所有按鈕檢查（白話、無空殼按鈕）：編輯已經做好的照片卡時，畫面上有「Gemini 自動做卡」按鈕，但按下去完全沒反應 — 自動做卡只給新照片用，編輯中被默默擋下。現在會講明這張卡已經做好了，直接改題目與意思就好；想自動做新卡，先取消編輯，再拍照新增。手機版全部 166 個按鈕也逐一檢查都有接線，並加了守衛測試，之後有按鈕沒接線會先被測試擋下、不會變成空殼出貨；桌面版按鈕也都有指令。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.449] - 2026-12-31

v3.10.449 — Toast messages checked (plain words, never covering the buttons): the phone toast pill ignores taps so it cannot block the controls under it — but that also made its own button untappable, so Undo delete and Update now were hollow buttons; only the button takes taps now, and only while showing, and a hidden toast's leftover button is no longer an invisible keyboard stop. A plain toast also no longer erases a button toast before it can be tapped: it waits and shows right after, while a newer button toast still wins. On desktop, long guidance was cut to one line with "…" — usually losing the next-step half — and got the same fixed dwell as "Saved"; it now wraps onto up to three lines and stays long enough to read, matching the phone. Gemini photo cards unchanged; 24 soft themes unchanged. 提示訊息檢查（白話、不遮按鈕）：手機的提示條不吃點擊，才不會擋住下面的按鈕 — 但它自己的按鈕也因此點不到，「復原刪除」和「現在更新」其實是空殼按鈕；現在只有按鈕本身可以點、而且只在顯示時可以點，提示消失後留下的按鈕也不再是看不見的鍵盤停靠點。普通提示也不會再把帶按鈕的提示蓋掉：它會等一下、接著顯示，新的帶按鈕提示照樣優先。桌面版長提示以前被切成一行加「…」，被切掉的常常正是下一步，而且停留時間跟「已儲存」一樣短；現在會換行到最多三行、停留夠久看得完，跟手機一致。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.448] - 2026-12-31

v3.10.448 — Empty states checked (plain words): an empty deck no longer reads as a rest day. Today's picks on a deck with no cards said "nothing to review — rest", and starting it said only that the picks were empty; both now say the deck has no cards yet and to add a card, import a deck or make one from a photo, phone and desktop, while a real rest day now also offers switching to All for new cards. Folder practice likewise always said "no decks" even when the member decks were there but held no cards; it now names the real cause and next step. The CLI --today empty case says the same (empty deck / empty filter / rest). Gemini photo cards unchanged; 24 soft themes unchanged. 空狀態檢查（白話）：空牌組不再被講成休息日。牌組還沒有卡時，今日推薦以前寫「今天沒有要複習的，休息一下」、按開始也只說推薦是空的；現在會講明這個牌組還沒有卡，先新增卡、匯入牌組或拍照做卡，手機桌面一致，真的休息日時也會補上可以換「全部」學新卡。資料夾合併練習以前不管原因都說「還沒有牌組」，就算牌組已經在裡面、只是還沒有卡；現在會講清真正原因與下一步。命令列 --today 的空結果也一樣分清楚（空牌組／篩選沒卡／休息）。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.447] - 2026-12-31

v3.10.447 — Landscape and tablet checked (plain words, not clipped, not cramped): wide screens now use their width. Multiple-choice and exam options were one portrait column even sideways — four options took about 268px of a 390px-tall landscape screen — so landscape and tablet use two roomy columns and the options block halves. The 24-theme menu kept two columns in the widened landscape sheet (12 rows to scroll); three columns there are still wider than the phone theme card, so it stays roomy in 8 rows. The deck list likewise uses two columns sideways, and the study card steps down from its 284px portrait minimum so Show answer and the grades are not pushed far below the fold. Portrait, foldable and the tablet column are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged. 橫向／平板檢查（白話、不裁切、不擠）：寬螢幕現在會用它的寬度。選擇題和考試的選項以前橫著放還是一欄 — 四個選項佔了 390px 高的橫向畫面約 268px — 現在橫向和平板改兩欄寬鬆排列，選項區高度減半。24 個主題選單以前在加寬的橫向畫面裡還是兩欄、要捲 12 列；現在三欄，每張還是比手機版的主題卡寬，一樣寬敞、只要 8 列。牌組清單橫向也改兩欄；字卡不再堅持直向的 284px 最低高度，「顯示答案」和評分按鈕不會被推到畫面下方很遠。直向、摺疊機和平板的欄寬都不變。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.446] - 2026-12-31

v3.10.446 — Keyboard shortcuts checked (plain words): the shortcut sheet now lists the keys that really work. U undoes the last grade on the phone too (it was desktop-only while the README implied it everywhere; Shift+U and typing still pause it), search shows / / Ctrl+F (Ctrl+F always worked but was hidden), and Ctrl+V pastes a copied picture as a photo card on the phone like desktop — outside text fields only, so text paste still wins while typing, and never over a sheet or exam. The sheet hint no longer claims every Ctrl combo works while typing: Ctrl+Z there undoes text. Multiple-choice options also say 1-4 works beside A-D. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤快捷鍵檢查（白話）：快捷鍵一覽現在列的是真的能用的鍵。U 在手機也能復原上一次評分了（以前只有桌面能用，說明卻寫得像到處都能用；Shift+U 與打字輸入時照樣不觸發）；搜尋改列 / / Ctrl+F（Ctrl+F 本來就能用，只是沒寫出來）；Ctrl+V 在手機也能貼上複製好的圖片做照片卡，跟桌面一致 — 只在輸入欄外，打字時貼文字照常優先，彈窗或考試中也不會疊上去。一覽的提示也不再說打字時所有 Ctrl 組合都能用：那時 Ctrl+Z 是復原文字。選擇題選項也補明除了 A–D，1–4 也能選。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.445] - 2026-12-31

v3.10.445 — First use checked (plain words, not crowded): the phone guide's "Practise the sample" button only dismissed the guide and started nothing — it now dismisses, starts practising the sample deck and brings the card into view. Editing only a sample card's answer, hint or tag also kept the guide showing (only questions were compared); the whole card is compared now, so an engaged user is not nagged. The guide now also mentions importing a file you already have. A first desktop launch landed straight on a built-in example card with nothing saying it was only an example or how to make your own cards; it now says so once, in plain words. Gemini photo cards unchanged; 24 soft themes unchanged. 首次使用檢查（白話、不擠）：手機引導的「先練範例」以前按了只關掉引導、根本沒開始練習 — 現在會真的開始練範例牌組，並把卡片帶到眼前。只改了範例卡的答案／提示／標籤時，引導以前還會一直出現（只比對題目）；現在比對整張卡，已經上手的人不會被一直提醒。引導也補上可以匯入現成的檔案。桌面第一次開啟以前直接落在一張內建範例卡上，沒講明那只是範例、也不講怎麼做自己的卡；現在會用白話講一次。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.444] - 2026-12-31

v3.10.444 — Mistake book checked (plain words): starting mistake-book practice with Shuffle on still announced "weakest first" while the queue was shuffled — the start message now says the order is shuffled when Shuffle is on, phone and desktop. Desktop mistake-book practice with a tag filter compared tags exactly, so a capitalised tag (Math) matched nothing while every other scope matched it; it now normalises like the other scopes. The entry/exit rule is said plainly everywhere: a wrong answer collects the card, one correct keeps it in, two correct in a row moves it out, and Match misses / unanswered exam cards do not enter. Gemini photo cards unchanged; 24 soft themes unchanged. 錯題本檢查（白話）：洗牌開啟時開始錯題本專練，提示還說「最弱的先練」，但順序其實已打亂 — 現在洗牌開啟時會講明順序已打亂，手機桌面一致。桌面錯題本加標籤篩選以前標籤要一模一樣才配得到，大寫標籤（Math）會配不到、其他範圍卻配得到；現在跟其他範圍一樣不分大小寫。進出規則也講清：答錯自動收集、答對一次還在、連續答對兩次離開，配對配錯和考試沒作答不會進來。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.443] - 2026-12-31

v3.10.443 — Tags and starred cards checked (plain words): tags typed with full-width separators (數學，英文 / 數學、英文；生物) used to stay one glued tag — search found it by substring, but the tag filter matched nothing; the tag field, bulk add, card form, photo tags, Tags: lines and CSV tag cells now split on spaces, commas (full-width too), 、；| and trim sentence punctuation after a tag (#數學。), phone and desktop, while inner dots/pluses (node.js, c++) stay. Bulk star/tag also reported already-done cards as newly done; it now counts only cards that actually changed and says plainly when everything selected was already starred/tagged. Gemini photo cards unchanged; 24 soft themes unchanged. 標籤／收藏檢查（白話）：用全形分隔打的標籤（數學，英文／數學、英文；生物）以前會黏成一個標籤 — 搜尋靠子字串找得到，但標籤篩選完全配不到；現在標籤欄、批次加標籤、卡片表單、照片標籤、Tags: 行與 CSV 標籤欄都認空格、逗號（全形也算）、、；|，標籤後面的句號（#數學。）也會去掉，手機桌面一致，node.js、c++ 這種中間的點與加號保留。批次收藏／加標籤以前把早就收藏好、早就有的標籤也算成新做的；現在只算真的有變的卡，選的都已經弄好時會講明。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.442] - 2026-12-31

v3.10.442 — Print / save as PDF checked (plain words): cloze cards printed their raw syntax ({{c1::Paris::city}} in the question cell, answer cell blank) and a photo cover's label vanished with its syntax, so the sheet read as gibberish or lost the word the cover hid — a cloze now prints its answer word with the hint in plain words, and a cover prints what it hid, phone and desktop. The phone print page had also drifted from desktop: list items printed a double marker, a fenced code block could blow the page wide, a multi-line deck title rode into the page title raw, "zh-Hant" read as English, and junk entries could crash the export — all aligned with the desktop sheet (viewport, single-line title, wrapping code, labelled rows). Empty decks stay blocked with plain guidance on both. Gemini photo cards unchanged; 24 soft themes unchanged. 列印／存成 PDF 檢查（白話）：填空卡以前會把原始語法印出來（題目格是 {{c1::Paris::city}}、答案格空白），照片遮蓋的標籤也跟著語法一起消失，印出來像亂碼、或少了被遮住的那個字 — 現在填空會印出答案字（提示講人話），遮蓋會講明遮住的是什麼，手機桌面一致。手機的列印頁也跟桌面走偏了：清單項目印出雙重符號、程式碼區塊可能把整頁撐寬、多行牌組名原樣進了頁面標題、zh-Hant 被當英文、壞資料還可能讓匯出當掉 — 現在全部跟桌面列印版對齊（viewport、標題收成一行、程式碼會換行、列有標籤）。空牌組兩邊一樣擋下並講明下一步。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.441] - 2026-12-31

v3.10.441 — Read-aloud checked (plain words): no voice for the card's language no longer reads it garbled with the default voice and no explanation. On the phone, when the loaded voice list has no fitting voice it now says plainly which language voice is missing and where to add one (or say it out loud yourself) and reads nothing; an empty voice list on the first tap (engine still loading) waits once for the list instead of falling back to the default voice, and a paused engine is resumed instead of queueing silently. Desktop Windows matched the exact culture only, so a Chinese card on a machine with only another Chinese voice fell back to the default voice — it now prefers the exact voice, then any voice for the same language, and explains when there is none. Gemini photo cards unchanged; 24 soft themes unchanged. 朗讀檢查（白話）：沒有這張卡語言的語音時，不再用預設語音硬唸成怪腔怪調、還不講原因。手機上，語音清單裡沒有合適的語音時，現在會講明缺哪個語言的語音、去哪裡加裝（或自己唸出聲練習），並且先不唸；第一次按時語音清單還沒載入（清單是空的），會等清單載入再唸，不再直接用預設語音；引擎被暫停卡住時也會先恢復，不再排進去卻沒聲音。桌面 Windows 以前只認完全相同的地區語音，只有另一種中文語音時會掉回預設語音硬唸 — 現在先找完全相同的、再找同語言的，都沒有就講明原因。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.440] - 2026-12-31

v3.10.440 — Reminders and goals checked (plain words, no pressure): reminder lines no longer say "0 cards left in today's plan" — the streak, due-today and behind lines dropped the plan count that could be zero, a passed target date no longer reads "-3 days left" or toasts every day (it gets its own gentle line on the plan card), and quotas you switched off (0 new / 0 reviews) are no longer nagged about due or new cards. The resting line no longer claims nothing is due when reviews are simply switched off, and the stats goal line says no rush. Gemini photo cards unchanged; 24 soft themes unchanged. 提醒／目標檢查（白話、不給壓力）：提醒不再出現「今日計畫還差 0 張」— 連續學習、今天要複習、進度落後這幾句拿掉了可能為零的計畫張數；目標日期過了不再顯示「目標剩 -3 天」、也不再每天跳提醒，改在計畫卡上輕輕講一句就好；你關掉的額度（新卡 0／複習 0）不再被提醒催促。休息那句也不再在只是關掉複習時誤說「今天沒有要複習的」，統計的目標那行也改講不用急。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.439] - 2026-12-31

v3.10.439 — Data safety checked (plain words): a desktop backup export no longer silently cuts a big library — exporting used the restore safety caps, so a 20,000-card deck exported "successfully" with only the first 10,000 cards (and only the first 200 decks); your own backup now carries everything, while restoring an untrusted backup stays capped and still says what was dropped. On the phone, partly damaged saved data whose original could not be quarantined (storage full) now pauses saving and offers the damaged-data export instead of letting the next save overwrite the only copy of the dropped entries; the same quarantine now happens for partly damaged data arriving from another tab, which previously claimed the original was quarantined without doing it. Desktop progress saving likewise refuses to overwrite a damaged stats file when preserving it first fails, on every save path. Gemini photo cards unchanged; 24 soft themes unchanged. 資料安全檢查（白話）：桌面備份匯出不再默默截斷大牌組 — 以前匯出用了還原時的安全上限，2 萬張卡的牌組匯出「成功」卻只帶了前 10,000 張（牌組也只帶前 200 副）；現在你自己的備份會完整帶走全部，還原外來備份仍有上限、也會講明略過了什麼。手機上，部分損壞的本機資料若因空間不足沒能隔離備份原文，現在會先封鎖存檔並提供匯出損壞資料，不再讓下一次存檔覆寫掉被略過資料的唯一副本；其他分頁同步過來的部分損壞資料也一樣先隔離 — 以前那條路徑根本沒隔離，卻提示說已隔離。桌面進度存檔也一樣：損壞的進度檔沒先備份成功，就拒絕覆寫，每條存檔路徑都算。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.438] - 2026-12-31

v3.10.438 — Performance checked (big decks, plain words): on a 20,000-card deck the phone scanned every card for every multiple-choice question (about 100ms a question measured locally, more on a phone), so multiple choice, exam and Learn stuttered between questions — desktop already sampled a small batch, the phone had missed it. It now samples the same batch and only scans the rest when the batch cannot fill the options, so small decks and the no-distractor case stay exact. Entering multiple choice or exam also counted the whole deck seven ways (about 150ms); four mutually different cards now prove the deck askable, with exact counting kept for mostly-duplicate decks. Measured locally at 20,000 cards: one question about 100ms to 3ms, entering the mode about 150ms to 7ms. Gemini photo cards unchanged; 24 soft themes unchanged. 效能檢查（大牌組、白話）：2 萬張卡時，手機每一道選擇題都掃完整副牌組（本機量測約 100ms 一題，手機上更久），選擇題、考試、學習模式換題都會頓 — 桌面早就改成抽一小批，手機漏了。現在手機也抽同一小批，湊不滿選項才掃剩下的，小牌組與「湊不出選項」的判斷完全不變。進入選擇題／考試以前也要把整副牌組用七種方式數一遍（約 150ms）；現在只要找到四張互不相同的卡就證明整副都能出題，幾乎全是重複卡的牌組仍走精確計數。本機量測（2 萬張）：每題約 100ms→3ms，進入模式約 150ms→7ms。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.437] - 2026-12-31

v3.10.437 — Accessibility checked (touch, spoken labels, contrast, plain words): live text dimmed with opacity sank below AA — the grade interval preview ("in about 2 days", 11px at 75% opacity) measured only 3.05-3.37:1 on light panels, and the sublabels on accent surfaces (current mode, starred/folder meta, mode-tile sub) fell to 3.78-4.33:1 in the soft light themes. They now render at full opacity; size and weight already carry the hierarchy, and disabled controls keep their dim. Cover colour/icon choices are colour/icon-only buttons whose spoken name was the English code id ("ink", "book") even in the Chinese UI; they now speak plain names in the UI language (墨黑/書本, Ink black/Book), phone and desktop. The toast Undo action was 44px tall but only about 40px wide; it now meets the 44px touch floor both ways. Everything else measured at or over the floor (checkbox 44x44 hit box, draw colours 44px, exits 44px, plan switch and palette rows 48px) and every other icon-only button already carries a spoken label. Gemini photo cards unchanged; 24 soft themes unchanged. 無障礙檢查（觸控、朗讀標籤、對比、白話）：用半透明變淡的活文字對比掉到 AA 以下 — 評分按鈕的下次複習預覽（11px、75% 透明）在淺色面板上只有 3.05–3.37:1，點綴色表面上的副標（目前模式、收藏／資料夾說明、模式磚副標）在柔和淺色主題掉到 3.78–4.33:1。現在都改回不透明，層次本來就靠字級與粗細分，停用的控制項維持變淡。封面顏色／圖示是只有顏色或圖示的按鈕，以前朗讀出來的是英文代號（ink、book），中文介面也一樣；現在改唸介面語言的白話名稱（墨黑／書本），手機桌面一致。提示上的「復原」按鈕以前高 44px、寬只有約 40px，現在兩個方向都到 44px 觸控下限。其他量過都達標（勾選框 44x44、繪圖顏色 44px、結束按鈕 44px、計畫開關與快速搜尋列 48px），其他純圖示按鈕也都有朗讀標籤。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.436] - 2026-12-31

v3.10.436 — Themes checked (24 soft themes, plain words): all 24 themes re-measured — text, muted and accent clear AA on every surface, and the two-column theme menu stays roomy down to foldable width. Two real defects fixed: twelve bright More-row chips on the phone (import, camera, album, trash, calendar, table, cards and friends) left the white glyph at only 3.1-3.9:1 and stood out against the soft themes — deepened to the desktop palette so every chip clears 4.5:1 (desktop was fixed earlier, the phone was missed); and the light colour themes inherited the plain-light red/orange/green, which as text on the tinted panel fell to 4.38-4.48:1 in caramel/plum — now the ink steps on phone and desktop. The theme preview button also uses each theme's real accent text colour instead of its background. Gemini photo cards unchanged. 主題檢查（24 個柔和主題、白話）：24 個主題全部重新量測 — 文字、次要文字與點綴色在每個表面都過 AA，兩欄主題選單到摺疊機寬度都保持寬敞。修了兩個真缺陷：手機「更多」有十二個太亮的彩色 chip（匯入、拍照、選圖、刪除、日曆、表格、字卡等），白圖示只有 3.1–3.9:1，在柔和主題上很突出 — 現在加深到桌面版同一套色票，每個都過 4.5:1（桌面先前修過、手機漏了）；淺色主題沿用普通淺色的紅／橘／綠，當文字放在染色面板上在焦糖布丁／梅灰紫只有 4.38–4.48:1 — 現在手機桌面都改用較深的 ink 步階。主題預覽的按鈕文字也改用該主題真正的點綴文字色，不再用背景色代替。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.435] - 2026-12-31

v3.10.435 — Photo cards in plain words: the Gemini option now says plainly that the photo is uploaded to Gemini (network and key needed) and to use on-device making if you do not want to upload; the on-device option says the photo never leaves this device, phone and desktop. A busy Gemini (503, common on the free tier) and a timeout now get their own plain messages instead of "made no cards" or "no network", and an empty or blocked reply on the phone is reported as a failure instead of "nothing in this photo could be split into cards". Occlusion boxes Gemini answers in 0-1 fractions are scaled to percents instead of vanishing. Desktop photo save failures say what to do (free space or check permissions, photo still here) instead of a raw OS error with a file path. Gemini photo cards and 24 soft themes otherwise unchanged. 照片做卡檢查（白話）：Gemini 選項現在講明照片會上傳給 Gemini（需要網路和 Key）、不想上傳就用本機做卡；本機選項講明照片不會傳出去，手機桌面一致。Gemini 忙不過來（503，免費層常見）和等太久，現在有自己的白話提示，不再講成「沒做成卡」或「沒網路」；手機上 Gemini 回空白或被擋下，也改報失敗，不再誤說「這張照片找不到可以切成卡的內容」。Gemini 用 0–1 小數回的遮擋框現在會換算成百分比，不再消失。桌面照片存檔失敗改講下一步（清空間或檢查權限、照片還在），不再顯示帶檔案路徑的原始錯誤。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.434] - 2026-12-31

v3.10.434 — Card editing in plain words: deleting a card on the phone can now be undone — the deleted note carries an Undo button for a few seconds and the card goes back to its original position, for one card and for a bulk delete in the card browser alike; the confirmation now says so instead of only cannot-be-undone. Cancelling an edit no longer leaves that card's text in the form, so the next add-card sheet opened prefilled with the old card (an add draft is still kept; desktop dialogs always started fresh). Desktop delete confirmations now say plainly that desktop has no Undo button and to export a backup first to get cards back. Gemini photo cards unchanged; 24 soft themes unchanged. 卡片編輯檢查（白話）：手機刪卡現在可以復原 — 刪除提示上有「復原」按鈕，幾秒內按下去卡片就回到原本的位置，單張刪除和卡片瀏覽器批次刪除都一樣；刪除確認也改講清這件事，不再只說無法復原。取消編輯不再把那張卡的文字留在表單裡 — 以前接著按新增卡片，會開出一張填好舊卡內容的表單（新增的草稿照樣保留；桌面對話框本來就每次全新）。桌面刪除確認改講明桌面版沒有復原按鈕、想救回卡片先匯出備份再刪。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.433] - 2026-12-31

v3.10.433 — Deck management in plain words: a folder name typed with double spaces used to be stored as-is on the phone, so it looked identical to the single-space folder yet slipped past the duplicate check — two indistinguishable folders. Folder names now collapse whitespace everywhere (create, rename, stored data), like desktop and deck names already did. A folder name over 60 characters used to be silently cut to 60 on save; it is now refused with a plain message and nothing changes, phone and desktop. Delete confirmations say what really happens: deleting a deck deletes its cards (photos included) and cannot be undone, progress is kept, export a backup first to get cards back; deleting a folder only ungroups its N decks, decks and progress are kept. Renaming a deck now says only the name changes. Gemini photo cards unchanged; 24 soft themes unchanged. 牌組管理檢查（白話）：手機資料夾名稱打了兩個空格以前會原樣存起來，看起來跟一個空格的資料夾一模一樣、卻繞過同名檢查，變成兩個分不出來的資料夾。現在資料夾名稱到處都會把多餘空白收成一個（建立、改名、已存資料），跟桌面和牌組名稱一致。資料夾名稱超過 60 個字以前會被默默切掉，現在會講人話擋下、原本不變，手機桌面都一樣。刪除確認改講清後果：刪牌組會連卡片一起刪（照片也一樣）、不能復原，進度保留，想救回卡片先匯出備份；刪資料夾只是把裡面 N 副牌組拆開不再歸在一起，牌組與進度都保留。牌組改名也講明只改名字。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.432] - 2026-12-31

v3.10.432 — Settings in plain words: typed settings no longer silently change on save. Clearing "how much to remember" used to heal back to 90 and typing 10 or 999 clamped to 80/97 while the sheet closed as if saved as typed; clearing a study-plan daily amount healed back to the 10/50 defaults and over-cap amounts clamped the same way, on phone and desktop. The sheet now stays open with a plain message and the current setting is unchanged, like the daily goal already did. Labels now say the range and the sensible default up front (80-97%, 90 is a good default; new cards 0-500, reviews 0-1000). Gemini photo cards unchanged; 24 soft themes unchanged. 設定檢查（白話）：打進去的設定不再儲存時被默默改掉。「想記住多少」清空以前會自己變回 90、打 10 或 999 會被默默夾到 80／97，畫面還直接關掉像存好了一樣；學習計畫每日張數清空會變回預設 10／50、超過上限也會被默默夾住，手機桌面都一樣。現在畫面會留著、講人話提示，原本的設定不變，跟每日目標一樣。標籤也先講清範圍與一般建議（80–97%、90 是一般建議；新卡 0–500、複習 0–1000）。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.431] - 2026-12-31

v3.10.431 — Statistics in plain words: recorded answers with no daily entries (imported or restored progress) no longer hide behind "no study history yet" — the empty state now keys on real history, phone and desktop. Accuracy never lies at the edges: 199 right of 200 no longer rounds to a clean-sweep 100%, 1 of 1000 no longer reads 0%, and no answers shows a dash instead of 0% (desktop showed 0% for daily-only history). Future-dated daily entries (clock skew, another timezone's backup) no longer inflate the lifetime total before they happen. The streak line now says what it means today: counted through today, or one card today keeps it going. Gemini photo cards unchanged; 24 soft themes unchanged. 統計檢查（白話）：有答題紀錄但沒有每日紀錄（匯入或還原的進度）不再被「還沒有學習紀錄」藏起來 — 空狀態改看真實紀錄，手機桌面一致。正確率不再在邊緣說謊：200 題答對 199 題不再捨入成全對的 100%，1000 題答對 1 題不再顯示 0%，還沒作答顯示 — 而不是 0%（桌面以前只有每日紀錄時會顯示 0%）。未來日期的每日紀錄（時鐘誤差、別的時區的備份）不再提前灌進總複習數。連續天數那行改講清意思：算到今天，或今天複習一張就延續下去。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.430] - 2026-12-31

v3.10.430 — Backup restore in plain words: the desktop restore sheet now shows what is actually in the backup (decks, cards, progress records, daily entries) and warns when damaged entries were dropped, instead of showing only the date — a partially damaged backup used to look whole, so overwrite could be chosen blind and make the loss permanent (the phone already warned). Both sides now say plainly that merge never deletes your current decks or progress, what overwrite really replaces, and to choose merge if unsure. Gemini photo cards unchanged; 24 soft themes unchanged. 備份還原檢查（白話）：桌面還原畫面現在會先講清備份裡有什麼（幾副牌組、幾張卡、幾筆進度、幾天紀錄），有損壞資料被略過也會警告，不再只顯示日期 — 以前部分損壞的備份看起來像完整的，覆蓋下去遺失就變永久（手機本來就有警告）。兩邊都講明：合併不會刪掉你現在的牌組與進度、覆蓋到底取代什麼，不確定就選合併。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.429] - 2026-12-31

v3.10.429 — Import / export in plain words: a semicolon- or pipe-separated file now imports instead of landing zero cards. Excel in many locales saves .csv with ";" between columns, and some tools export "|" — the file extension forced comma/tab, so every row was misreported as an empty answer and nothing imported, on phone and desktop. The importer now sniffs the separator the file actually uses (a normal comma/tab file is untouched, even when answers contain semicolons; one broken row warns on its own instead of sinking the file), and the no-cards message now says in plain words that each row needs a question and an answer separated by a comma, semicolon or tab, with an example. Gemini photo cards unchanged; 24 soft themes unchanged. 匯入匯出檢查（白話）：分號或直線分隔的檔案現在匯得進來，不再整份變成零張。很多地區的 Excel 存 .csv 是用分號分欄，有些工具匯出用直線 — 以前只看副檔名硬用逗號／Tab，每一列都被誤報答案是空的、整份匯入失敗，手機桌面都一樣。現在匯入會看檔案實際用的分隔符號（正常的逗號／Tab 檔案不受影響，答案裡有分號也沒事；某一列壞掉只警告那一列，不會拖垮整份），匯不到卡時的提示也改講人話：每一列要有題目和答案，中間用逗號、分號或 Tab 分隔，附範例。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.428] - 2026-12-31

v3.10.428 — Search in plain words: search now matches only the words a person sees — typing "occ" or a cover's coordinates no longer finds every photo-cover card, "c1" no longer finds every cloze card, and a link's hidden URL no longer matches (its label, a cover's label and a cloze answer still do), on phone and desktop. A word copied with its punctuation ("apple,", "「蘋果」", "#body,") finds its card again; punctuation alone finds nothing instead of everything. Quick search answers to both languages — "export" works in a Chinese UI and 匯出 in an English one — and its first Escape clears the search to show everything, like the card browser. No-match guidance now says clear the search to see everything. Gemini photo cards unchanged; 24 soft themes unchanged. 搜尋檢查（白話）：搜尋現在只認看得見的文字 — 打「occ」或遮蓋座標不再找出所有照片遮蓋卡，打「c1」不再找出所有填空卡，連結藏起來的網址也不再被搜到（連結文字、遮蓋標籤、填空答案照樣找得到），手機桌面一致。連標點一起複製的詞（apple,、「蘋果」、#body,）現在找得到卡；只打標點不會再變成全部。快速搜尋中英都通 — 中文介面打 export、英文介面打匯出都找得到；第一下 Esc 先清掉搜尋看全部，跟卡片瀏覽器一樣。找不到時的提示補上清掉搜尋看全部。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.427] - 2026-12-31

v3.10.427 — Learn mode in plain words: ending Learn on the phone inside the self-grade exit transition used to drop the just-graded card (a wrong card never reached the mistake book, a mastering answer never recorded; desktop commits at once) — it now settles first, and if that finishes the round the done screen stays. The progress bar now gives halfway credit (answered right once of the two needed) instead of sitting at zero until the first card is fully mastered, on phone and desktop. Plain words: the card chip says how many right answers it needs instead of Lv.1/2, the reversed prompt says see the answer and think of the question (flip to check) instead of pick the question, cannot-start now says question and answer both need words (add a written meaning to photo cards) instead of too few cards — a single card can learn — and the finish line says the time in plain words. Gemini photo cards unchanged; 24 soft themes unchanged. 學習模式檢查（白話）：手機自評後在退場動畫期間按結束學習，以前剛評的那張會直接消失（答錯的沒進錯題本、學會的那張沒記錄；桌面是立刻結算），現在先結算再離開，剛好學完就停在完成畫面。進度條現在答對一次（需要兩次）就算半格，不再等第一張完全學會才動，手機桌面一致。文案白話：卡片標籤改講答對幾次就學會、不再寫 Lv.1/2；反過來問改講先看答案想題目、翻面對答案，不再說選出題目；不能開始時改講題目和答案都要有文字（照片卡先補文字意思），不再說卡片太少（一張卡也能學）；完成訊息用時改講人話。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.426] - 2026-12-31

v3.10.426 — Multiple choice in plain words: a photo-only or occlusion-only answer used to become the correct option as raw markup (![cat](data:...) or {{occ:...}}), and equivalent answers like 2 vs 2.0, 1,000 vs 1000, 1/2 vs 0.5, or Paris vs Paris, France could appear as distractors, making two options correct. Those cards are now skipped with a plain reason (you need at least two cards with different answers; photo answers need a written meaning first), and desktop MC now asks only buildable cards and says how many were skipped, like mobile, instead of refusing the whole mode when the first card could not build. Feedback rhythm unchanged: correct 900ms, wrong 1200ms. Gemini photo cards unchanged; 24 soft themes unchanged. 選擇題檢查（白話）：照片答案或遮擋答案以前會把原始語法（![cat](data:...) 或 {{occ:...}}）直接當正確選項；2 與 2.0、1,000 與 1000、1/2 與 0.5、Paris 與 Paris, France 這種其實一樣對的答案也會被拿來當干擾選項，變成兩個選項都對。現在這類卡會被略過並講清原因（需要至少兩張答案不一樣的卡，照片答案要先補上文字意思），桌面選擇題也跟手機一樣只出能產生選項的卡、並講明略過幾張，不再因為第一張卡湊不出選項就整個模式進不去。答題節奏不變：答對停 900ms、答錯停 1200ms。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.425] - 2026-12-31

v3.10.425 — Match game in plain words: tapping two questions (or two answers) used to count as a mistake, but the tiles carry no question/answer label so there was no way to tell — it now just moves your pick and says pair one question with one answer, on phone and desktop. Too-few-cards now says how many pairable pairs were found and the next step everywhere (desktop hid the count, English mobile hid the next step), and the finish line says the time in plain words instead of a compact clock code (best time keeps its tenths). Gemini photo cards unchanged; 24 soft themes unchanged. 配對模式檢查（白話）：點兩張題目（或兩張答案）以前會被算配錯，但磚面上根本沒標哪張是題目、哪張是答案，使用者無從分辨 — 現在只會改選這張並講明要一張題目配一張答案，手機桌面一致。卡太少時現在到處都講清找到幾對、下一步怎麼做（桌面以前不講數量、英文版手機不講下一步），完成訊息的用時也改講人話、不再是縮寫時鐘（最佳成績保留小數）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.424] - 2026-12-31

v3.10.424 — Timed exam in plain words: ending an exam on the phone inside the answer-feedback pause used to drop the just-answered card ungraded (desktop settled it, time-up settled it) — it now counts, and the exit message says answered cards count and unanswered ones do not. The score sheet now reads in plain words: points out of 100, questions correct, and time taken as minutes and seconds instead of a compact code; the phone's wrong/unanswered list now says how many more are waiting behind retry (desktop already did), and an all-correct desktop report no longer shows both zero missed and all correct. Time-up auto-hand-in and the last-minute warnings checked unchanged. Gemini photo cards unchanged; 24 soft themes unchanged. 計時考試檢查（白話）：手機在答題回饋停留期間按結束考試，以前剛答的那題會直接消失不計分（桌面和時間到都會結算），現在照算，結束訊息也講明答過的照算、沒答的不計分。成績單改講人話：幾分（滿分 100）、答對幾題、用了幾分幾秒，不再是看不懂的縮寫；手機答錯或沒作答清單補上還有幾張、重練會全部練到（桌面原本就有），桌面全部答對時不再同時顯示零張和全部答對。時間到自動交卷與最後一分鐘提醒檢查正常未改。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.423] - 2026-12-31

v3.10.423 — Share pack / share code in plain words: the hint now says small deck copy a code, big deck send the file, photo files do not travel; the import preview says importing adds a new deck and never replaces yours, and now shows cards that were left out or shortened (desktop hid both, mobile hid shortened). Fixed: desktop Copy share code on a huge deck raised with no feedback — it now says use the pack file; on the phone a stray or truncated code earlier in a paste no longer hides the real code after it, share text discloses truncation and labels the code like desktop, and importing a same-name deck auto-renames it instead of duplicating the name. Gemini photo cards unchanged; 24 soft themes unchanged. 分享功能檢查（白話）：說明改講小牌組複製分享碼、大牌組傳分享包檔案、照片檔案不會跟著走；匯入預覽講明會新增一副牌組、不會蓋掉你現在的，並顯示被略過或截短的卡（桌面以前兩個都不顯示、手機漏了截短）。修缺陷：桌面牌組太大按複製分享碼以前直接拋錯沒反應，現在會講改用分享包檔案；手機貼上內容裡前面有殘缺的分享碼不再擋住後面真的那個，分享文字補上截斷說明與分享碼標籤（跟桌面一致），匯入同名牌組會自動改名不再重複同名。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.422] - 2026-12-31

v3.10.422 — Save-failure recovery in plain words: on the phone, a change that could not be saved (storage full) now retries by itself when you come back to the app or the network returns, instead of sitting unsaved until the next edit; pasting a Gemini key that cannot be stored now says so at once (key not saved, free up space or use on-device cards) instead of looking saved until auto-cards ask again. On desktop, the not-saved warning appears once per failure instead of flashing on every grade, and it now says do not close yet, free up disk space or check permissions, your progress is still on screen and saving retries on the next action or when you close (closing still keeps the window open while unsaved). Gemini photo cards unchanged; 24 soft themes unchanged. 錯誤復原檢查（白話）：手機上存不下來的變更（空間不足）現在回到 App 或網路回來時會自動重試，不再等下一次編輯才存；貼 Gemini Key 存不進去時會馬上講明（Key 沒存下來、先清空間或改用本機做卡），不再看起來像存好了、用到自動做卡才發現沒有。桌面版「還沒存下來」提示改為每段失敗只跳一次，不再每次評分都閃，並講清先不要關閉、清出磁碟空間或檢查權限、進度還在畫面上、之後操作或關閉時會自動重試（未存時關閉一樣會留著視窗）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.421] - 2026-12-31

v3.10.421 — Typography in plain words: big numbers no longer spill out of their column — the dashboard and stats numbers are one-line tabular digits in half-width cells, so five digits already overflowed the stats cell on a 320px phone and six overflowed the dashboard (a 20,000-card deck, or total reviews in five digits). Narrow screens now step the number size down as the count grows, so the whole number stays inside its cell; ordinary counts keep the big display size. Card-text surfaces that could be widened by one unbroken word or URL (match tiles, exam review, import preview) now wrap anywhere like the card itself. Right-to-left card text (Arabic/Hebrew) gets dir=auto on the question, answer, hint, choices, match tiles and card browser, so its punctuation lands on the correct side. Chinese line-breaking (kinsoku) now applies everywhere, not just on the card, so closing punctuation never starts a line. Desktop: a long session-summary count ("12345/20000") steps down instead of running into the next metric. Gemini photo cards unchanged; 24 soft themes unchanged. 文字排版檢查（白話）：大數字不再超出自己的欄位 — 主畫面和統計的數字是半欄寬裡的一行等寬數字，五位數在 320px 手機上就已經超出統計欄、六位數超出主畫面欄（例如兩萬張卡的牌組，或總複習數到五位數）。現在窄螢幕會隨數字變大自動縮小字級，整個數字都留在欄位裡；一般數字維持原本的大字。可能被一個沒空格的長字或網址撐寬的文字表面（配對磚、考試回顧、匯入預覽）現在跟字卡本身一樣可以任意換行。由右到左的卡片文字（阿拉伯文／希伯來文）在題目、答案、提示、選項、配對磚和卡片瀏覽器都加上 dir=auto，標點會落在正確的一邊。中文斷行規則（標點不落行首）現在全 App 都適用，不只字卡上。桌面版：學習總結的長數字（例如 12345/20000）會自動縮小，不再撞到旁邊的數字。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.420] - 2026-12-31

v3.10.420 — Every icon checked one by one, in plain words: the desktop More menu's coloured icon chips were too pale for their white glyphs (the folder chip was about 1.7:1 contrast, the orange and green rows about 2:1 — washed out); every chip is now deep enough for the white icon to clear 4.5:1, like mobile long ago. The desktop cards icon sat one grid step low and the speaker arc touched the grid edge; both are centred inside the safe area now, and the mobile chart icon's baseline no longer runs to the very edge. All 34 mobile glyphs, 27 More-menu glyphs and every desktop glyph were measured: none clipped, none missing. Gemini photo cards unchanged; 24 soft themes unchanged. 圖示逐一檢查（白話）：桌面「更多」選單的彩色圖示底色太淺、白圖示看不清（資料夾那格對比只有約 1.7:1，橘色和綠色那幾列約 2:1，整個洗掉）；現在每一格都加深到白圖示對比 4.5:1 以上，跟手機版一樣。桌面字卡圖示以前偏低一格、喇叭弧線貼到邊界，現在都置中收進安全範圍；手機統計圖示的底線也不再跑到最邊。手機 34 個圖示、「更多」27 個、桌面全部圖示都量過：沒有裁切、沒有缺圖。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.419] - 2026-12-31

v3.10.419 — Motion rhythm / reduced motion in plain words: multiple-choice feedback now keeps the same rhythm everywhere — correct answers dwell 900ms and wrong ones 1200ms before the next card pushes in, and with reduced motion on, mobile now matches desktop's short 250ms dwell instead of keeping the full wait and then subtracting an exit animation that never plays. The deck sheet's slide is now named in the reduced-motion rules like every other sheet, and the global reduced-motion guard also stops looping shimmer animations from flashing. Sheet, page, theme and card-advance motion otherwise checked: transform/opacity only, interruptible, reduced motion lands instantly. Gemini photo cards unchanged; 24 soft themes unchanged. 動畫節奏／減少動畫檢查（白話）：選擇題答完的停留現在到處一致 — 答對停 900ms、答錯停 1200ms 再滑入下一題；開了減少動畫時，手機現在跟桌面一樣只停短短 250ms，不再是停滿全程還扣掉根本沒播的退場動畫。牌組選單的滑入也補進減少動畫規則，跟其他選單一樣；全域減少動畫保護也擋住循環閃爍動畫。其他動畫（選單、頁面、主題、換卡）檢查正常：只動位置與透明度、可中斷、減少動畫直接到位。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.418] - 2026-12-31

v3.10.418 — Gestures in plain words: a second finger now cancels every drag instead of misfiring it. Before, only the card swipe cancelled on a second finger — putting another finger down (pinch, palm) while dragging a sheet down or edge-swiping back could still dismiss the sheet or pop the page when the first finger lifted, and drawing on a photo kept going under the second finger. A photo stroke interrupted by the system (pointercancel) also stayed half-drawn and saved; it is now dropped like the occlusion box always was. A page already animating closed can no longer be re-grabbed into a double close. Swipe-to-grade, sheet drag and edge-back thresholds are unchanged. Gemini photo cards unchanged; 24 soft themes unchanged. 手勢檢查（白話）：第二根手指現在會取消所有拖曳，不再誤觸。以前只有字卡滑動評分會被第二根手指取消 — 拖 sheet 或從左緣滑回時放上第二根手指（捏合、手掌碰到），第一根手指放開時還是可能把 sheet 關掉或把頁面滑回去，在照片上繪製也會在第二根手指下繼續畫。照片繪製被系統中斷時，以前會留下半筆還存起來，現在跟遮擋框一樣直接丟掉。已經在關閉動畫中的頁面也不能再被抓住造成重複關閉。滑動評分、sheet 拖曳、左緣返回的門檻都不變。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.417] - 2026-12-31

v3.10.417 — Keyboard / Chinese input (IME) in plain words: pressing Enter to confirm a Chinese candidate no longer submits by mistake — Safari ends composition before that Enter, so it used to send the answer, rename the deck or open the first result while you only picked a character; the deck-rename field also missed the 229 guard other fields had. Enter now confirms the folder name, bulk tag, daily goal and exam setup fields (mobile + desktop folder/tag/retention), instead of doing nothing while you hunt the button. Gemini photo cards unchanged; 24 soft themes unchanged. 鍵盤／中文輸入檢查（白話）：用輸入法選字按 Enter 確認，不再被誤當送出 — Safari 會先結束組字、那個 Enter 以前會直接送出答案、改掉牌組名或開啟第一筆結果，明明只是選了一個字；改牌組名的欄位也補上其他欄位早有的防護。新增資料夾、批量加標籤、每日目標、考試設定這些欄位現在按 Enter 就確認（手機＋桌面資料夾／標籤／保留率同步），不用再找按鈕。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.416] - 2026-12-31

v3.10.416 — Landscape / tablet / small-screen layout in plain words: fixed three squeezes from recent additions. The grade buttons' next-review line ("in about 2 months") spilled past its pill on most phones in English — it now wraps inside the pill. A portrait photo in the photo editor stood about 950px tall in a 390px landscape viewport, pushing the tools screens below — the photo now caps at 56% of the screen height with its shape kept, so occlusion/drawing coordinates stay exact. The next-14-days chart's Today label overlapped neighbouring weekday labels on narrow screens — gaps tighten and foldable widths keep only the Today label. The theme menu uses one roomy column at foldable width instead of squeezing names beside the check badge. Tablet portrait keeps its deliberate centred column; short landscape keeps the widened sheet. Gemini photo cards unchanged; 24 soft themes unchanged. 橫向／平板／小螢幕版面檢查（白話）：修三個近期新增造成的擠壓。評分按鈕的下次複習（英文 in about 2 months）以前會超出按鈕，現在在按鈕裡換行。直向照片在橫向編輯時高達約 950px、工具被推到好幾屏下面，現在照片最高佔螢幕 56%、形狀不變，遮擋／繪製座標照舊準確。未來 14 天圖表的「今天」標籤在窄螢幕會跟旁邊星期標籤重疊，現在間距收緊、摺疊機寬度只留「今天」。主題選單在摺疊機寬度改一欄寬敞版，不再把名稱擠在勾勾徽章旁。平板直向維持置中欄寬，短橫向維持加寬 sheet。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.415] - 2026-12-31

v3.10.415 — Offline / PWA in plain words: with no network the bar now says your decks and practice still work and only Gemini auto cards need the network (use on-device cards for now), instead of cached-content jargon. Fixed: a PWA resumed from memory for days never learned about new versions (browsers only re-check on navigation) — the app now checks when it returns to the front or the network returns, throttled to hourly; the update note appears once with an Update now button that actually reloads (reopening often just brought the old page back), and your decks and progress stay. The first-install 'you can practise with no network now' note could never fire before; the installed app also no longer locks to portrait, so landscape layouts work. Gemini photo cards unchanged; 24 soft themes unchanged. 離線／PWA 白話化：沒網路時提示改講牌組和練習照常可用、只有 Gemini 自動做卡需要網路（先用本機做卡），不再講快取術語。修缺陷：PWA 從背景回來好幾天都不會知道有新版本（瀏覽器只在重新開啟頁面時檢查），現在回到前景或網路回來時會檢查（最多一小時一次）；更新提示只出現一次，附「現在更新」按鈕真的重新載入（以前說重新開啟常常只是把舊畫面叫回來），牌組和進度不會不見。第一次安裝的「沒網路也能練了」以前永遠不會出現，現在會；安裝版也不再鎖直向，橫向版面可以用了。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.414] - 2026-12-31

v3.10.414 — Light/night toggle remembers your theme, in plain words (mobile + desktop): the main button still only flips light/night, but flipping back now returns to the colour theme you picked in More instead of plain light/night — pick sakura for daytime and deep ocean for night, and the button swaps between your two picks. The remembered picks travel in backups, and picking a theme in the menu now crossfades smoothly like the main button instead of snapping. Gemini photo cards unchanged; 24 soft themes unchanged. 主題切換記住你的選擇（手機＋桌面）：主按鈕一樣只切淺色／夜晚，但切回來會回到你在「更多」選好的主題，不再變回預設淺色／夜晚 — 白天選櫻吹雪粉、晚上選深海藍調，按鈕就在你的兩個選擇之間切換。記住的選擇會跟著備份走；在選單點主題現在也跟主按鈕一樣柔和過渡，不再硬閃。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

All notable changes to CardMark (formerly md-flashdrill) are documented here.

## [3.10.413] - 2026-12-31

v3.10.413 — Statistics charts in plain words (mobile + desktop): the last-7-days and next-14-days panels now say what the bars mean (reviews per day / cards coming back, which bar is today, leftovers count as today), and an all-zero chart explains itself instead of looking broken — a quiet week says review a few cards today and bars will appear, and nothing scheduled says upcoming review days will show after you learn or review. Today is labelled in words on both charts, not only by colour and a hover tooltip (useless on touch). The 12-week panel is titled reviews per day. Gemini photo cards unchanged; 24 soft themes unchanged. 統計圖表白話化（手機＋桌面）：近 7 天與未來 14 天面板現在會講柱子是什麼意思（每天複習幾張／那天要複習幾張、哪一根是今天、之前沒複習完的算今天），全是零的圖表也會自己說明，不再看起來像壞掉 — 近 7 天沒紀錄會講今天複習幾張就會出現柱子，未來 14 天沒排定會講學新卡或複習後就會顯示之後的日子。今天那根柱子直接寫「今天」，不再只靠顏色和滑鼠提示（手機根本沒滑鼠）。近 12 週面板也改講每天複習多少。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.412] - 2026-12-31

v3.10.412 — Review intervals in plain words (mobile + desktop): grade buttons now say when the card comes back for each grade (明天 / 6 天後 / 約 2 個月後 — tomorrow / in 6 days / in about 2 months) before you pick, instead of leaving you to guess what 記得 does; long FSRS gaps read as months/years, never thousands of days. Fixed on desktop: the 下次複習 / Next review message existed but was never shown — grading now says when the card returns. The FSRS optimize message drops the interval-scale jargon and just says gaps will get a bit longer/shorter. Gemini photo cards unchanged; 24 soft themes unchanged. 複習間隔白話化（手機＋桌面）：評分按鈕現在會先講每種評分下次何時複習（明天／6 天後／約 2 個月後），不用猜「記得」會怎樣；FSRS 的長間隔講成幾個月／幾年，不再是幾千天。修桌面缺陷：「下次複習」訊息以前寫了卻從沒顯示，現在評分後會講這張卡何時回來。FSRS 間隔調整訊息拿掉「間隔倍率」術語，只講間隔會拉長或縮短一點。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.411] - 2026-12-31

v3.10.411 — Image-occlusion editing in plain words (mobile + desktop): editing a cover card used to show the raw {{occ:...}} syntax in the question box — gibberish that was easy to delete by accident — while the covers themselves were invisible in the editor. Now the box shows plain text only, the covers are drawn on the photo with a plain count (已有 N 個遮蓋 / You have N cover(s)), there is a Clear covers button, and saving keeps the covers with no syntax to type. Fixed on mobile: a too-small drag for a cover or a crop used to vanish silently — now it says drag a bigger box. Practice is unchanged: covers stay hidden until you flip the card. Gemini photo cards unchanged; 24 soft themes unchanged. 圖片遮擋編輯白話化（手機＋桌面）：以前編輯遮擋卡時，題目欄會露出 {{occ:...}} 原始語法，看不懂又容易不小心刪掉，照片上也看不到既有遮蓋。現在題目欄只顯示白話文字，遮蓋直接畫在照片上並講清有幾個，還有「清除遮蓋」按鈕，儲存時自動保留、不用打任何語法。修手機缺陷：框太小的拖曳以前直接消失、沒任何反應，現在會講拖大一點。練習不變：遮蓋翻面才看得到。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.410] - 2026-12-31

v3.10.410 — Paste-text auto-split in plain words: the preview now shows the first few real cards (question → answer) before you save, not just a count; an empty box explains with an example instead of reporting an error, and no-cards-found says how to write a line and that your decks were not changed. Fixed: pasting more than 10,000 cards used to save only the first 10,000 silently — the preview and the done message now say so; the CLI --split-text no-cards case exited silently, now it explains the format. Gemini photo cards unchanged; 24 soft themes unchanged. 貼上文字切卡白話化：預覽現在會先給你看前幾張真的切出來的卡（題目 → 答案），不只給數字；還沒貼東西時會用範例說明，不再一打開就報錯，切不出卡時也會講怎麼寫、原本牌組沒被改動。修缺陷：貼超過 10,000 張以前只默默存前面 10,000 張，現在預覽與完成訊息都會講明；命令列 --split-text 切不出卡以前完全沒訊息，現在會說明格式。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.409] - 2026-12-31

v3.10.409 — Import in plain words (Anki / CSV / Markdown): desktop now imports Anki .apkg packages directly with a preview (the parser existed but only the CLI used it — picking an .apkg in the app used to read it as text and blame empty answers); duplicates already in your decks are skipped and counted. On the phone, picking or dropping an .apkg, a spreadsheet or another binary file now says the real problem and the next step (export plain text .txt from Anki, or save the sheet as CSV) instead of missing-column blame, and the import row says Import CSV / Anki like desktop. Empty CSV/Markdown imports show the simplest example row / Q:/A: form. Gemini photo cards unchanged; 24 soft themes unchanged. 匯入白話化（Anki／CSV／Markdown）：桌面版現在能直接匯入 Anki .apkg 並先預覽（解析器早就有了、以前只有命令列能用，在 App 裡選 .apkg 會被當文字讀、還怪答案是空的）；已有相同題目會略過並計數。手機選到或拖入 .apkg、試算表或其他二進位檔，現在會講真正的原因與下一步（在 Anki 匯出純文字 .txt，或把試算表另存 CSV），不再怪欄位不對；匯入列也跟桌面一樣寫「匯入 CSV／Anki」。CSV／Markdown 匯不到卡時會給最簡單的範例列／Q:/A: 寫法。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.408] - 2026-12-31

v3.10.408 — Mistake book in plain words (mobile + desktop): how cards get in (missed answers collect automatically), how to drill them (weakest first) and how they leave (two correct in a row) is now said at the start, in the empty book and in the scope toast. The lifetime scope next to it is renamed 錯多於對 / More misses so it no longer reads like the mistake book, and its empty message explains the rule. Fixed: mobile empty-scope toasts gave only a title with no next step, and desktop due/missed/often-missed empty scopes got the generic scope message — every empty scope now names itself and the next step. Gemini photo cards unchanged; 24 soft themes unchanged. 錯題本白話化（手機＋桌面）：怎麼進來（答錯自動收集）、怎麼練（最弱的先練）、怎麼離開（連續答對兩次）現在開始時、空的時候、切範圍提示都會講清。旁邊的歷來範圍改名「錯多於對」，不再跟錯題本混淆，空的時候也講明規則。修缺陷：手機空範圍提示以前只有標題、沒有下一步；桌面今天要複習／錯多於對／常答錯的空範圍以前只有通用訊息，現在每個空範圍都講清自己是誰、下一步做什麼。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.407] - 2026-12-31

v3.10.407 — Tags and starred cards in plain words (mobile + desktop): the tag box now says tags are optional and you find cards later by searching #tag, and starring or tagging selected cards says what happened and where to practise them instead of a generic 'cards updated'. Fixed on desktop: Star selected / Add tags with nothing selected (or no tag typed) used to do nothing at all — now it says select cards first / type a tag first, like mobile. Desktop and README also say 收藏專練 like mobile instead of 星號專練, and the empty starred message says tap the star while practising. Gemini photo cards unchanged; 24 soft themes unchanged. 標籤與收藏白話化（手機＋桌面）：標籤欄講明可留空、之後搜 #標籤 找卡；批量收藏／加標籤完成時講清做了什麼、去哪裡專練，不再只說「已處理」。修桌面缺陷：沒勾選卡片（或沒輸入標籤）就按批量收藏／加標籤，以前完全沒反應，現在跟手機一樣講先勾選／先輸入標籤。桌面與 README 統一講「收藏專練」，跟手機一致；還沒有收藏卡時也講明練習時點星星。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.406] - 2026-12-31

v3.10.406 — Print / save as PDF in plain words (mobile + desktop): the button no longer says Print HTML, it says Print / save as PDF, and after exporting it tells you the next step (open the file in your browser, then Print, or Save as PDF). Fixed on mobile: an empty deck used to download an empty print file with no feedback at all — now it says add or import cards first, like the other exports; the mobile print page also catches up with desktop (readable grey instead of #888, scoped headers and caption, labelled hint/tags, an honest empty row, long words wrap instead of blowing the page wide). Gemini photo cards unchanged; 24 soft themes unchanged. 列印／存成 PDF 白話化（手機＋桌面）：按鈕不再寫「列印 HTML」，改講「列印／存成 PDF」，匯出後也會講下一步（用瀏覽器開啟檔案，按列印或另存為 PDF）。修手機缺陷：空牌組以前會下載一份空白列印檔、還完全沒回饋，現在跟其他匯出一樣先講新增或匯入卡片；手機列印頁也跟桌面對齊（灰字改清楚的對比、標題列與說明、提示／標籤有文字標籤、空牌組有誠實空列、長字會換行不撐破頁面）。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.405] - 2026-12-31

v3.10.405 — Quick search and shortcuts in plain words (mobile + desktop): the command palette is now called Quick search, its empty result tells you the next step (try another word, or clear the search to see everything), and the English search box mentions features too. Fixed: the phone shortcut sheet still graded Again/Hard/Good/Easy while the buttons say Forgot/Shaky/Got it/Easy — now they match; on desktop Ctrl+K opens card search, so the shortcut sheet now says Quick-search cards instead of promising a palette. The shortcut sheet also says no need to memorise, press ? any time. Gemini photo cards unchanged; 24 soft themes unchanged. 快速搜尋與快捷鍵白話化（手機＋桌面）：命令面板改叫「快速搜尋」，搜不到時會講下一步（換個關鍵字，或清掉搜尋看全部），英文搜尋框也補上功能。修缺陷：手機快捷鍵一覽的評分還寫再來一次／困難／良好／簡單，跟按鈕的不會／有點難／記得／很熟對不上，現在一致；桌面 Ctrl+K 開的是搜尋卡片，一覽改講「快速搜尋卡片」，不再寫命令面板。快捷鍵一覽也講明不用背、忘了按 ? 回來看。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.404] - 2026-12-31

v3.10.404 — Reminders and daily goal in plain words, never nagging (mobile + desktop): an empty or mistyped daily goal used to silently become 20 (or clamp to 500) and close the dialog — now the dialog stays open, says enter a whole number from 1 to 500, and your current goal is unchanged; the goal box also explains reaching it gets one gentle note. Reminder copy drops the pressure (no more streak guilt or 'behind' scolding, at your own pace), and the reminder switch says it fires on app open at most once a day. Gemini photo cards unchanged; 24 soft themes unchanged. 提醒與每日目標白話化、不打擾（手機＋桌面）：每日目標沒填或打錯，以前會默默變成 20（或被夾到 500）還直接關掉視窗，現在視窗留著、講明請填 1 到 500 的整數，原本的目標不動；目標欄也說明達到了只會輕輕提示一次。提醒文案拿掉壓力（不再用連續紀錄嚇人、不再說落後，照自己的步調就好），提醒開關也講清開啟 App 時提示、一天最多一次。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.403] - 2026-12-31

v3.10.403 — Read-aloud checked, in plain words (mobile + desktop): tapping the speaker on a photo-only side used to do nothing at all, and when the phone's voice engine failed (no voice for the language, audio busy) it failed in silence — both now explain and give the next step (flip the card or try the next one; check the volume and tap again). Cancelling the previous reading when a new one starts stays silent, as before. The no-voice message also says what to do instead, and desktop drops the SAPI jargon from its cannot-read message, matching the phone. Gemini photo cards unchanged; 24 soft themes unchanged. 朗讀檢查白話化（手機＋桌面）：照片卡那面沒文字時按喇叭以前完全沒反應，手機語音唸不出來（沒裝這個語言的語音、音訊忙碌）也靜默失敗，現在都會講清楚並給下一步（翻面或換一張；確認音量再按一次）。開始新朗讀時取消上一段照舊不跳提示。沒有語音功能時也講替代做法；桌面版拿掉 SAPI 術語，跟手機一致。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.402] - 2026-12-31

v3.10.402 — Folders in plain words (mobile + desktop): a blank folder name no longer silently creates a folder called 資料夾/Folders, and duplicate folder names are refused with a plain message (same rules as deck names). On desktop, deleting a folder now asks first (decks and progress are kept), the edit list puts decks already in the folder first so they can always be removed and says how many decks are not shown, and picking past the per-folder deck limit is explained instead of silently truncated on save. Gemini photo cards unchanged; 24 soft themes unchanged. 資料夾管理白話化（手機＋桌面）：沒取名字就按新增，以前會默默建一個叫「資料夾」的資料夾，同名也照收，現在會擋下並講清楚（規則跟牌組名稱一樣）。桌面版刪除資料夾現在會先確認（牌組與進度保留）；編輯清單把已在資料夾裡的牌組排前面、隨時可移除，並講明還有幾副沒顯示；勾超過上限會說明，不再儲存時默默切掉。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.401] - 2026-12-31

v3.10.401 — First run in plain words (mobile): a new user only had the sample deck and no way to make their own, so their first cards landed inside the sample. Now a calm first-run card explains the sample and offers Create my deck / Practise the sample (dismissal remembered on this device), More gains New deck (blank/duplicate names refused, same rules as rename), and the last-deck message says to create your own deck first. Desktop already kept own cards separate from the built-in examples. Gemini photo cards unchanged; 24 soft themes unchanged. 首次使用白話化（手機）：新使用者以前只有範例牌組、沒有新增牌組的入口，自己的第一批卡會混進範例裡。現在首次開啟有一張引導卡講清範例是什麼，可選「新增自己的牌組」或「先練範例」（關掉後這台裝置不再顯示）；「更多」新增「新增牌組」（空白／同名會擋下，規則跟改名一樣），只剩一副不能刪時也會講先新增自己的牌組。桌面版原本就會把自己的卡與內建範例分開。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.400] - 2026-12-31

v3.10.400 — Docs match the app, in plain words: README (English + 繁體中文) and the APK/EXE release notes now describe what is actually there — 24 soft themes (home screen only toggles light/night; roomy two-column picker under More), no suspend/pause-card feature, photo cards two ways (Gemini photo cards online with your key, or on this device offline, no key and no network), and only the four modes (Learn / multiple choice / timed exam / Match). Removed from the docs: the six deleted modes (Write/Spell/Dictation/Test/Blocks/Sprint) as app features, the old 18-theme wording, and the suspended-cards-auto-restore-after-7-days line. A new test guards the README against those stale claims coming back. 文件跟 App 對齊（白話）：README 中英文與 APK/EXE 發布說明改講現況——24 套柔和主題（主畫面只切淺色／夜晚、更多裡兩欄大卡選單）、沒有暫停字卡、照片字卡兩條路（Gemini 線上需 Key／本機離線不用 Key 不用網路）、只有四個模式（學習／選擇題／計時考試／配對）。文件拿掉已刪的六個模式、舊的 18 主題說法與「暫停七天後還原」。新增測試守住這些舊說法不再回來。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.399] - 2026-12-31

v3.10.399 — Backup safety in plain words (mobile + desktop): a damaged backup can no longer erase your progress. On desktop, a backup whose study records or daily history are all damaged, or whose decks are damaged, is now refused with a plain message instead of silently restoring nothing (or wiping progress on overwrite) — matching the phone. A backup made with no decks open (either app) now restores its progress on the phone too, keeping your local decks. Gemini photo cards unchanged. 備份安全：損壞的備份不能再清掉你的進度。桌面版現在會擋下學習紀錄／每日紀錄全損壞、或牌組損壞的備份並講清楚，不再假裝還原成功、也不會在覆蓋還原時把進度清掉，跟手機一致。沒開任何牌組時做的備份（任一版做的）現在手機也能還原進度，本機牌組不會被動到。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.398] - 2026-12-31

v3.10.398 — Big decks stay smooth, in plain words (mobile + desktop): opening, searching and sorting a 20,000-card deck in the card browser does less repeated work — desktop weakest-first and review-date sorts no longer re-read unused counters or re-parse the same shared date for every card, and neither app copies the whole deck between search, filter and sort when nothing is filtered. Same order, same results. Gemini photo cards unchanged. 大牌組不卡：卡片瀏覽器開啟／搜尋／排序少做重複工作——桌面「最弱的在前」與複習日期排序不再重讀用不到的計數、不再把同一天日期解析兩萬次；手機與桌面在沒篩選時也不再把整副牌複製來複製去。順序與結果完全一樣。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.397] - 2026-12-31

v3.10.397 — Accessibility checked in plain words (mobile): the photo draw-pen colours were only 32px to tap, labelled in English only, and the picked colour/tool showed by colour alone — now 44px touch targets, labels follow the app language (紅色筆/黑色筆/藍色筆), and the picked pen and cover/draw/crop tool report their selected state to assistive tech; the theme group label also follows the language, the toast action (e.g. Undo) gets a 44px tap height, and browser checkboxes are bigger and easier to see. Focus rings, sheet focus trap, switch states and progress bars checked, no change needed. Gemini photo cards unchanged. 無障礙檢查：照片繪製的顏色鈕以前只有 32px 很難點、標籤永遠英文、選了哪支筆／哪個工具只靠顏色看，現在放大到 44px 好點、標籤跟著 App 語言、選中狀態輔助科技也讀得到；主題群組標籤跟著語言、提示條的動作鈕（例如復原）也有 44px 可點高度、瀏覽器勾選框變大更好看。焦點框、選單焦點鎖定、開關狀態、進度條都檢查過，沒問題不用改。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.396] - 2026-12-31

v3.10.396 — Theme menu checked in plain words (mobile + desktop): all 24 soft themes re-measured, text and accent contrast stay AA (lowest about 5.2:1) so nothing shouts; the picked theme now shows a filled check badge plus a soft ring instead of a bare tick, long English names wrap instead of squeezing, and narrow phones keep two roomy columns. Fixed on mobile: tapping a theme rebuilt the menu and dropped keyboard focus to the page, losing your place — focus now stays on the swatch you picked; the preview card/button also follow the app language (was always Chinese). Gemini photo cards unchanged. 主題選單再檢查：24 個柔和主題逐一量測，文字與點綴色對比都維持 AA（最低約 5.2:1），不突出不刺眼；選中的主題改成實心勾勾徽章加柔和外圈，一眼看得出選了哪個，英文長名稱會換行不擠壓，窄手機兩欄一樣留白不擠。修手機缺陷：點主題後選單重建會把鍵盤焦點弄丟、找不到剛才的位置，現在焦點留在你選的那格；預覽卡與按鈕也跟著 App 語言（以前永遠中文）。Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.395] - 2026-12-31

v3.10.395 — Photo cards in plain words (mobile + desktop): both ways to make a card from a photo checked — Gemini photo cards online with your key, or on this device offline. Every Gemini stop now says the next step (quota used up / key does not work / nothing found / no key yet) and points to making it on this device; no auto payment, photo stays put. Cover/draw/crop hints say what happens in everyday words. Fixed on mobile: Apply crop with nothing boxed, and undo/clear drawing with nothing drawn, used to do nothing silently — now they explain what to do first. 照片建卡白話化：兩條路都檢查過——連 Gemini 自動做卡，或本機離線自己做。Gemini 每種停下（額度用完／Key 不能用／找不到內容／還沒貼 Key）都講下一步並指到本機做卡，不會自動付費、照片還在。遮住／繪製／裁切說明改日常說法。修手機缺陷：沒框選就按套用裁切、沒畫就按復原／清除，以前按了沒反應，現在會先告訴你怎麼做。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.394] - 2026-12-31

v3.10.394 — Home and deck list in plain words (mobile + desktop): deck rows say how many cards and how many to review today — or "nothing to review today", and an empty deck says to add or import cards instead of a wall of zeros; mastery reads "not started / learning / learned" with how far along you are; today's picks and reminders drop the "due" jargon; the masthead no longer shows SM-2. Fixed on desktop: deck and folder rows still said "到期" after mobile changed, and the folder-edit row dropped its card count after the first tap. Roomier deck list; empty check/mastery slots no longer squeeze deck names. Gemini photo cards unchanged. 主畫面與牌組列表白話化：牌組列講清幾張卡、今天要複習幾張，沒得複習就說「今天不用複習」，空牌組直接告訴你先新增或匯入，不再堆一排 0；熟練度改「還沒學／學習中／已學會」；今日推薦與提醒拿掉「到期」術語；標題列不再顯示 SM-2。修桌面缺陷：牌組與資料夾列還寫「到期」（手機早已改）、資料夾編輯列點一次就掉卡數。牌組列表留白加大，空的勾選與熟練度欄不再擠壓牌組名稱。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.393] - 2026-12-31

v3.10.393 — Multiple choice / timed exam / match in plain words, checked (mobile + desktop): desktop MC feedback now dwells 900ms when correct and 1200ms when wrong, matching mobile (was a fixed 950ms); ending multiple choice inside the feedback pause now settles the answered card instead of dropping it ungraded, and re-tapping the MC/Learn mode tile uses the same exit path; MC progress shows how many are correct so far; match says "配錯 N 次" and explains how to get pairable cards; exam report says "答錯或沒作答" so unanswered cards are not double-labelled. Gemini photo cards unchanged. 選擇題／計時考試／配對流程檢查：桌面選擇題停留改答對 900ms／答錯 1200ms，跟手機一致（以前固定 950ms）；選擇題答完立刻結束不再漏記那一題，模式磚再點一次也走同一條結束路徑；選擇題進度顯示已答對幾題；配對改說「配錯 N 次」並說明怎麼湊到可配對的卡；考試成績改「答錯或沒作答」，未作答不再重複標示。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.392] - 2026-12-31

v3.10.392 — Learn flip + self-grade in plain words (mobile + desktop): grade buttons now read "Forgot / Shaky / Got it / Easy" (不會／有點難／記得／很熟), progress says "learned m/n". Fixed on desktop: Learn reveal/grade buttons were disabled (only keyboard worked) and a single-card deck could not start Learn — both now match mobile. Leaving Learn early now records missed unmastered cards so the mistake book collects them instead of losing the wrong answers. Gemini photo cards unchanged. 學習模式翻卡自評白話化：按鈕改「不會／有點難／記得／很熟」、進度改「已學會」。修桌面缺陷：學習模式顯示答案與評分按鈕以前被停用（只剩鍵盤）、單卡牌組不能開始學習，現在跟手機一致。中途結束學習時，答錯還沒學會的卡會收進錯題本，不再消失。 Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.391] - 2026-12-31

v3.10.391 — Settings in plain words (mobile + desktop): the More sheet groups now read "Add cards / Deck / Import & export / Settings & appearance", the haptics switch explains the buzz (and that phones without vibration feel nothing), shuffle says the order mixes every session, and the review-schedule setting explains SM-2 vs FSRS in everyday words (English retention label too). Fixed on desktop: under SM-2 the FSRS-only "how much to remember" field and spacing-tune button stayed editable and saved with no effect — they now grey out like mobile. Desktop switches renamed plainly (answer-first, reduce animation); study-plan hint no longer mentions SM-2 jargon. Gemini photo cards unchanged. 設定頁白話化：更多選單分組改「新增卡片／牌組／匯入匯出／設定與外觀」、觸感開關說明會輕震（不支援震動的手機沒效果）、洗牌說明每次順序打亂、複習排程用日常話講 SM-2 與 FSRS 差別。修桌面缺陷：選 SM-2 時 FSRS 專屬的「想記住多少」與間隔調整以前還能按、存了卻沒效果，現在跟手機一樣變灰停用。 Local headless checks only; real-device unverified。

## [3.10.390] - 2026-12-31

v3.10.390 — Add/edit card form now names the empty field in plain words and focuses it (photo/occlusion side counts as filled), and a duplicate question in the same deck warns once before saving — press Save again to add it anyway (mobile + desktop). Gemini photo cards unchanged. 新增/編輯卡片白話防呆：哪一欄沒填就講哪一欄並跳到那欄（照片/遮擋面算已填）；同牌組已有相同題目先提醒，再按一次儲存才加入（手機+桌面）。 Local headless checks only; real-device unverified.

## [3.10.389] - 2026-12-31

v3.10.389 — Search/filter/sort plain words (mobile + desktop): sort buttons say which cards come first (weakest / newest / question A-Z), mastery filter reads "All (no filter) / Not studied yet", empty browser/search results name the cause (empty deck vs mastery filter vs search) with the next step, and mobile export of an empty deck explains instead of downloading an empty file (deck rename/delete flow checked, unchanged). 搜尋/篩選/排序白話化：排序講清誰在前、篩選改「全部（不篩選）/還沒學過」、空結果分原因給下一步、手機空牌組匯出先說明不下載空檔；牌組改名/刪除流程檢查無誤。 Local headless checks only; real-device unverified.

## [3.10.388] - 2026-12-31

v3.10.388 — Statistics and empty states now guide the next step in plain words: cleared due/missed scopes say so instead of telling you to add cards, favourites/mistakes explain how cards get there, stats with no history shows guidance instead of zero metrics (mobile + desktop), and all-clear only suggests new cards when some exist. 統計與空狀態白話引導下一步：到期/錯題清完就明說、收藏/錯題本說明卡怎麼來、沒紀錄時只給引導不堆 0（手機+桌面）、沒新卡就不叫人學新卡。 Gemini photo cards unchanged. Local headless checks only; real-device unverified。牌組封面＋今日推薦。

## [3.10.387] - 2026-12-31

v3.10.387 — Import/export/backup/share failures now say what happened and what to do next in plain words (newer-version backup, empty backup, oversized or missing share code); Gemini photo cards explain offline and point to on-device cards; Markdown export confirms. 匯入/匯出/備份/分享失敗改白話+下一步；Gemini 離線提示改用本機做卡；Markdown 匯出有確認。 Local headless checks only; real-device unverified.

## [3.10.386] - 2026-12-31

v3.10.386 — Four modes (learn / multiple choice / timed exam / match) checked end to end, no hollow buttons; plainer wording (due, leech and FSRS jargon replaced with everyday words); roomier theme menu and photo-card screen. 四模式流程完整檢查、無空殼按鈕；文案白話化；主題選單與照片建卡畫面留白打磨。 Local headless checks only; real-device unverified.

## [3.10.385] - 2026-12-31

v3.10.385 — Release notes corrected to match actual features (suspend removed; photo cards Gemini online vs on-device offline; 24 soft themes); tests now read the current version dynamically instead of hard-coding it in 400+ files, while still cross-checking every version stamp; icon clipping guards (SVG flex/overflow) and softer UI. 發布說明修正；測試動態讀取版號；圖示防裁切、介面更柔和。 MC rhythm unchanged (900ms correct / 1200ms wrong). Local headless checks only; real-device unverified.

## [3.10.384] - 2026-12-31

v3.10.384 — Suspend feature removed (previously suspended cards return to practice automatically); toast no longer overlaps bottom action row; 24 soft themes in a roomy 2-column preview menu (main button light/night only); photo cards split into Gemini (key) vs on-device (no key/network) with clear question/answer-side wording. 移除暫停功能（舊暫停卡自動回練習）；提示不再重疊底部按鈕；24 主題柔和配色、2 欄預覽選單（主按鈕只切淺色/夜晚）；照片建卡分 Gemini（需 Key）與本機（不用 Key/網路），題目面/答案面文案清楚。 Local headless checks only; real-device unverified.

## [3.10.383] - 2026-12-30

v3.10.383 — True/false antonym lookup prototype-safe. 是非題反義詞查表安全。 Local headless checks only; real-device unverified.

## [3.10.382] - 2026-12-30

v3.10.382 — Inline code fence in question no longer swallows following cards on edit/delete; print HTML strips occlusion syntax. 行內 fence 不吞牌組、列印不洩漏遮擋語法。 Local headless checks only; real-device unverified.

## [3.10.381] - 2026-12-30

v3.10.381 — MC buildable check excludes same-question cards like makeMultipleChoice. 選擇題可用性與出題一致。 Local headless checks only; real-device unverified.

## [3.10.380] - 2026-12-30

v3.10.380 — Share pack dropped cards disclosed on mobile make/parse. 分享包丟卡揭露。 Local headless checks only; real-device unverified.

## [3.10.379] - 2026-12-30

v3.10.379 — Backup record question/answer junk shapes heal instead of re-keying to fake cards. 備份垃圾欄位不產生假卡。 Local headless checks only; real-device unverified.

## [3.10.378] - 2026-12-30

v3.10.378 — Share pack non-scalar fields heal to empty instead of [object Object] cards. 分享包垃圾欄位不做假卡。 Local headless checks only; real-device unverified.

## [3.10.377] - 2026-12-30

v3.10.377 — Share tags scan for 32 unique, deck cover __proto__ merge safe. 分享標籤與封面合併修正。 Local headless checks only; real-device unverified.

## [3.10.376] - 2026-12-30

v3.10.376 — Suspend undo resets reveal/hint, share tag iteration capped with truncation disclosure. 復原不洩漏答案、分享標籤不凍結。 Local headless checks only; real-device unverified.

## [3.10.375] - 2026-12-30

v3.10.375 — Suspend undo session guard, dictation cloze crash/eaten-answer fixes, share tag code-point cap. 復原不污染其他模式、聽寫不崩潰。 Local headless checks only; real-device unverified.

## [3.10.374] - 2026-12-30

v3.10.374 — More navigation no longer reopens photo sheet, dictation cloze single-pass fill, suspend undo reinserts card, Gemini tag code-point cap. 導覽與聽寫修正。 Local headless checks only; real-device unverified.

## [3.10.373] - 2026-12-30

v3.10.373 — More-row navigation abandons photo resume, suspend duplicate removal keeps queue index, negated-only true/false answers get antonyms, dictation cloze blanks/parts match and $-safe replacement, Gemini tag cap on desktop and code-point-safe truncation on mobile. 導覽不誤開照片、暫停不跳卡。 Local headless checks only; real-device unverified.

## [3.10.372] - 2026-12-30

v3.10.372 — Mobile suspend keeps session progress (queue removal, no restart), Gemini no-key keeps the photo and resumes after key entry, theme background syncs on switch and preload fallback covers all 18 themes, desktop Gemini image pixel cap + draft decode, negated numeric true/false, Gemini tag length cap, share cloze cleanBool, dictation cloze flag-only. 暫停不重置進度、無 Key 照片不遺失。 Local headless checks only; real-device unverified.

## [3.10.371] - 2026-12-30

v3.10.371 — Same-day Again/Good alternation can no longer bypass the lapse freeze: lapse_day is recorded and FSRS stability/difficulty and SM-2 ease move at most once per day (desktop + mobile); true/false false statements handle already-negated and boolean answers with antonyms; share-pack cloze comes from the flag only, literal [...] stays literal. 同日交替不再連續扣分、是非題否定正確。 Local headless checks only; real-device unverified.

## [3.10.370] - 2026-12-30

v3.10.370 — Theme preload bgMap defined (18 themes no white flash, dark color-scheme), photo draft box preview follows drag, Gemini cards sanitized (no external images/links/occ injection, scalar-only, dedupe, occ clamp) with honest error kinds and async guards/timeout, suspended list photo title, grade-transition suspend guard, desktop theme pill/track distinct, Gemini finish clears filters and jumps to new cards, suspend cannot resurrect via undo, restore blocked during assessment, MC never uses same-prompt cards as distractors, multi-blank cloze typed grading in exam/blocks/sprint, backup merge dates normalized. 主題首屏、Gemini 消毒、選擇題同題排除、暫停不復活。 Local headless checks only; real-device unverified.

## [3.10.369] - 2026-12-30

v3.10.369 — Desktop parity: Gemini full-auto photo cards (own key device-local only, quota stops and notifies) and 18-theme swatch picker with instant preview in settings; mobile 360px card-action icon row back above the 44px touch floor (six buttons, tighter gap, wraps under 340px). 桌面 Gemini 拍照做卡與主題色票、360px 圖示列修復。 Local headless checks only; real-device unverified.

## [3.10.368] - 2026-12-30

v3.10.368 — Gemini full-auto photo cards: photo/import image goes to Gemini with the user own key (device-local only, never backup/share), meaning and occlusion annotations generated ready to quiz and editable; quota exhaustion stops and notifies, no payment or account switching. 拍照全自動 Gemini 做卡，額度不夠停並通知。 Local headless checks only; real-device unverified.

## [3.10.367] - 2026-12-30

v3.10.367 — 18 themes: 12+ colour themes (sakura, matcha, apricot, lagoon, lavender, butter, aurora and more) with settings picker and instant preview on mobile, derived palettes on desktop; theme persists and survives backup. 18套主題設定挑選即時預覽。 Local headless checks only; real-device unverified.

## [3.10.366] - 2026-12-30

v3.10.366 — True/false false-statement number bump uses string arithmetic on desktop and mobile (a 5000-digit answer crashed desktop paper building and became Infinity on mobile); a study-plan daily quota of 0 now really assigns nothing today and in the forecast, instead of required pace overriding the explicit cap. 超長數字不崩潰、配額 0 就是 0。 Local headless checks only; real-device unverified.

## [3.10.365] - 2026-12-30

v3.10.365 — Paste-text auto-split keeps Hint/Tags/cloze and multiline continuations on desktop and mobile (Chinese markers too); "Tags: geo" no longer becomes a fake card, hints are no longer dropped, and bold-span cards carry the cloze flag. 貼上自動切卡保留提示與標籤。 Local headless checks only; real-device unverified.

## [3.10.364] - 2026-12-30

v3.10.364 — Desktop cloze import matches mobile: cloze contents are always the answer (a Back Extra that appears in the question is no longer mistaken for it), and mixed cloze + image-occlusion cards import with the occlusion rectangle preserved in both text and .apkg import instead of being skipped or masked away. cloze 匯入答案與遮擋保留。 Local headless checks only; real-device unverified.

## [3.10.363] - 2026-12-30

v3.10.363 — Backup merge exact ties keep the current record (FSRS state and due no longer regress to an older equal-counter backup) on desktop and mobile; a surviving suspend keeps its 7-day auto-restore expiry through desktop merge and external-file merge instead of becoming permanent. 合併同分不退步、暫停期限不遺失。 Local headless checks only; real-device unverified.

## [3.10.362] - 2026-12-30

v3.10.362 — Backup deck import keeps previously open decks in the session and a deck-import IO failure no longer reports the whole restore as failed; README backup row updated. 還原不關閉原牌組。 Local headless checks only; real-device unverified.

## [3.10.361] - 2026-12-30

v3.10.361 — Backups move decks between phone and desktop: desktop export includes decks with photo assets embedded, desktop restore imports mobile backup decks as .md files with data-URL photos extracted to assets, de-duplicated on re-restore. 備份牌組跨平台互通。 Local headless checks only; real-device unverified.

## [3.10.360] - 2026-12-30

v3.10.360 — External stats merge mutates in place so the live session's later grades are not stranded in a replaced dict. 外部合併不遺失後續評分。 Local headless checks only; real-device unverified.

## [3.10.359] - 2026-12-30

v3.10.359 — Desktop photo display draft-decodes near display size and thumbnails before RGB conversion; absurd pixel counts are refused. 桌面照片不全尺寸解碼。 Local headless checks only; real-device unverified.

## [3.10.358] - 2026-12-30

v3.10.358 — BOM-less CJK UTF-16/32 files decode by text-likeness scoring on desktop and mobile instead of failing the NUL-distribution test. 無 BOM 中文 UTF-16/32 可匯入。 Local headless checks only; real-device unverified.

## [3.10.357] - 2026-12-30

v3.10.357 — .apkg import scans up to 200k notes in rowid order and warns if the package has more, instead of silently starving valid notes behind early duplicates. .apkg 掃描上限揭露。 Local headless checks only; real-device unverified.

## [3.10.356] - 2026-12-30

v3.10.356 — Mobile cloze is flag-driven like desktop: parseDeck/edit set the flag, and a literal [...] in a plain question is no longer rewritten as cloze on export/share/typed grading. 字面 [...] 不再被誤判 cloze。 Local headless checks only; real-device unverified.

## [3.10.355] - 2026-12-30

v3.10.355 — Desktop deck list scrolls and missing files no longer consume slots; favourites beyond the old 14-row cap are reachable, and each deck parses once per row. 桌面牌組清單可捲動。 Local headless checks only; real-device unverified.

## [3.10.354] - 2026-12-30

v3.10.354 — Desktop gets suspend/restore: pause button parks the current card for 7 days with auto-restore, restore-all in Organize, and suspendedUntil timestamps survive desktop JSON/record cleaning instead of clamping to 2001. 桌面暫停/還原＋期限不遺失。 Local headless checks only; real-device unverified.

## [3.10.353] - 2026-12-30

v3.10.353 — Mobile cloze scanning is linear; an unclosed-{{ flood no longer freezes deck parsing/import (280ms to 4ms locally on 20k braces). cloze 掃描線性化。 Local headless checks only; real-device unverified.

## [3.10.352] - 2026-12-30

v3.10.352 — CLI --today respects tag/search filters and its banner goes to stderr when stdout carries an export, so CSV stays clean. CLI 今日推薦尊重篩選。 Local headless checks only; real-device unverified.

## [3.10.351] - 2026-12-30

v3.10.351 — Ambiguous Big5/GB18030 import decoding now warns the user instead of silently importing possible mojibake. 編碼不確定會提醒。 Local headless checks only; real-device unverified.

## [3.10.350] - 2026-12-30

v3.10.350 — Exports during folder practice (md/CSV/Anki/share/print) carry the folder name matching the merged cards, not the active deck's name. 資料夾練習匯出檔名正確。 Local headless checks only; real-device unverified.

## [3.10.349] - 2026-12-30

v3.10.349 — Cross-tab merge respects un-star/unsuspend: a flag only this tab changed wins over a remote record that graded more, and a surviving suspend keeps its auto-restore expiry. 跨分頁取消收藏/暫停不再復活。 Local headless checks only; real-device unverified.

## [3.10.348] - 2026-12-30

v3.10.348 — Typed near-miss grading judges each answer variant against its own threshold; a short variant no longer masks a long variant that is genuinely close. 打字判分 near 修正。 Local headless checks only; real-device unverified.

## [3.10.347] - 2026-12-30

v3.10.347 — Corrupt scheduler/FSRS/daily-goal values in a backup are dropped on restore instead of healing to defaults that overwrite the local setup (desktop and mobile). 損壞備份設定不覆寫本機。 Local headless checks only; real-device unverified.

## [3.10.346] - 2026-12-30

v3.10.346 — Quizlet semicolon-separated export (one line) is detected as semicolon cards instead of merging into one newline card, on desktop and mobile. Quizlet 分號匯入偵測修復。 Local headless checks only; real-device unverified.

## [3.10.345] - 2026-12-30

v3.10.345 — Mobile markdown emphasis no longer corrupts link/image URLs (__main__.html stays intact); match clock never reads 0:60.0; Learn reverse speak-answer reads the revealed side. 連結不被粗體弄壞；計時與朗讀修正。 Local headless checks only; real-device unverified.

## [3.10.344] - 2026-12-30

v3.10.344 — Suspended cards get a list: More opens every parked card with its deck and auto-restore countdown, one-tap restore per card or restore-all, with the purpose explained at the top. 暫停清單＋逐張一鍵還原。 Local headless checks only; real-device unverified.

## [3.10.343] - 2026-12-30

v3.10.343 — Desktop backup restore no longer wipes game bests: sprint/blocks keep the higher score, match keeps the lower time, mirroring mobile. 還原備份不清除最佳成績。 Local headless checks only; real-device unverified.

## [3.10.342] - 2026-12-30

v3.10.342 — .apkg import no longer turns Image Occlusion notes into garbage cloze cards or silently drops image-only/empty/duplicate notes; each skipped kind is counted in warnings. .apkg 略過項目有警告計數。 Local headless checks only; real-device unverified.

## [3.10.341] - 2026-12-30

v3.10.341 — Anki custom field names import: Word/Meaning/Example (and any unknown names, by note order) map to question/answer/hint on desktop and mobile instead of zero cards or a fake header card. 自訂欄名匯入修復。 Local headless checks only; real-device unverified.

## [3.10.340] - 2026-12-30

v3.10.340 — Suspend expiry survives backup merge as a real timestamp (was booleanised, auto-restoring instantly); mobile cloze import no longer copies the answer into hint; typed grading folds Greek final sigma like desktop. 暫停期限合併不遺失；cloze hint 不洩答案。 Local headless checks only; real-device unverified.

## [3.10.339] - 2026-12-30

v3.10.339 — Cloze answers with colons import correctly. Cloze 冒號答案正確。 Local headless checks only; real-device unverified.

## [3.10.338] - 2026-12-30

v3.10.338 — Unclosed fence export safe; boolean healing consistent; suspendedUntil merges. 匯出不吞卡。 Local headless checks only; real-device unverified.

## [3.10.337] - 2026-12-30

v3.10.337 — Suspend explains itself, auto-restores in 7 days, toast has Undo. 暫停自動還原＋復原按鈕。 Local headless checks only; real-device unverified.

## [3.10.336] - 2026-12-30

v3.10.336 — Suspend cannot abort Learn/MC sessions. 暫停不中斷測驗。 Local headless checks only; real-device unverified.

## [3.10.335] - 2026-12-30

v3.10.335 — Cloze import masks the answer in the question. Cloze 答案不外洩。 Local headless checks only; real-device unverified.

## [3.10.334] - 2026-12-30

v3.10.334 — .apkg image-only cards are not false duplicates. 圖片卡不誤刪。 Local headless checks only; real-device unverified.

## [3.10.333] - 2026-12-30

v3.10.333 — Photo edit state clears; side switch bakes drawing; image URI guard safe. 照片編輯狀態正確。 Local headless checks only; real-device unverified.

## [3.10.332] - 2026-12-30

v3.10.332 — Single-photo edit side toggle moves, not copies. 照片切面移動不複製。 Local headless checks only; real-device unverified.

## [3.10.331] - 2026-12-30

v3.10.331 — Symbols keep meaning in dedupe/grading; print strips occlusion syntax. 符號不再誤判重複。 Local headless checks only; real-device unverified.

## [3.10.330] - 2026-12-30

v3.10.330 — U+2028/U+2029 no longer drop mobile cards. 特殊換行不掉卡。 Local headless checks only; real-device unverified.

## [3.10.329] - 2026-12-30

v3.10.329 — Occlusion labels never leak via speech/match; mobile image paths guarded. 遮擋答案不洩漏。 Local headless checks only; real-device unverified.

## [3.10.328] - 2026-12-30

v3.10.328 — Fence answers round-trip and delete safely. 程式碼答案不吞卡。 Local headless checks only; real-device unverified.

## [3.10.327] - 2026-12-30

v3.10.327 — Printable HTML image paths guarded like desktop. 列印圖片路徑防護。 Local headless checks only; real-device unverified.

## [3.10.326] - 2026-12-30

v3.10.326 — Anki cloze Text/Back Extra columns import. Cloze 欄位匯入。 Local headless checks only; real-device unverified.

## [3.10.325] - 2026-12-30

v3.10.325 — Auto-make switches to its target deck safely; photo side toggle switches preview. 自動做卡不覆寫別牌組。 Local headless checks only; real-device unverified.

## [3.10.324] - 2026-12-30

v3.10.324 — Editing/deleting a fence card no longer swallows later cards. 編輯程式碼卡不吞後續。 Local headless checks only; real-device unverified.

## [3.10.323] - 2026-12-30

v3.10.323 — Code fence on the Q:/A: line parses as a card. 程式碼卡不消失。 Local headless checks only; real-device unverified.

## [3.10.322] - 2026-12-30

v3.10.322 — Edit cannot save empty cards; crop occlusion clamp exact; image ../ cannot escape deck folder. 編輯防空卡、路徑圍堵。 Local headless checks only; real-device unverified.

## [3.10.321] - 2026-12-30

v3.10.321 — Occlusion cards are not cloze on import; .apkg Back Extra goes to hint. 遮擋卡匯入不毀答案。 Local headless checks only; real-device unverified.

## [3.10.320] - 2026-12-30

v3.10.320 — README matches the four focused modes and photo auto cards. README 與現況一致。 Local headless checks only; real-device unverified.

## [3.10.319] - 2026-12-30

v3.10.319 — Auto cards store a smaller shared photo copy. 自動卡照片縮小存放。 Local headless checks only; real-device unverified.

## [3.10.318] - 2026-12-30

v3.10.318 — Desktop window clamps to screen at high DPI. 高 DPI 視窗不超出螢幕。 Local headless checks only; real-device unverified.

## [3.10.317] - 2026-12-30

v3.10.317 — Sheet inert covers all background; scheduler label fixed. 背景 inert 完整。 Local headless checks only; real-device unverified.

## [3.10.316] - 2026-12-30

v3.10.316 — Desktop batch auto-make advances the queue instead of dropping remaining images. 批次自動做卡不丟圖。 Local headless checks only; real-device unverified.

## [3.10.315] - 2026-12-30

v3.10.315 — Auto-make rolls back on storage failure instead of quizzing unsaved cards. 存檔失敗不假裝成功。 Local headless checks only; real-device unverified.

## [3.10.314] - 2026-12-30

v3.10.314 — Dark-background screenshots split correctly; transparency flattens on white. 深色截圖可切卡。 Local headless checks only; real-device unverified.

## [3.10.313] - 2026-12-30

v3.10.313 — Auto-make guards: folder-readonly, editing, cancel race, target deck pinned. 自動做卡守衛。 Local headless checks only; real-device unverified.

## [3.10.312] - 2026-12-30

v3.10.312 — Crop remaps occlusion boxes. 裁切後遮擋位置正確。 Local headless checks only; real-device unverified.

## [3.10.311] - 2026-12-30

v3.10.311 — Desktop auto cards honour EXIF orientation, flatten transparency on white, and reload the target deck. 桌面自動卡方向正確。 Local headless checks only; real-device unverified.

## [3.10.310] - 2026-12-30

v3.10.310 — Editing an auto card keeps both front and back images. 編輯自動卡正反圖都保留。 Local headless checks only; real-device unverified.

## [3.10.309] - 2026-12-30

v3.10.309 — Mobile FSRS optimizer collection bounded; log loss divides by used samples. 行動版優化一致。 Local headless checks only; real-device unverified.

## [3.10.308] - 2026-12-30

v3.10.308 — FSRS optimizer collection itself is bounded, not only the grid search. 優化收集不凍結。 Local headless checks only; real-device unverified.

## [3.10.307] - 2026-12-30

v3.10.307 — Mobile cloze text import matches desktop. 行動版 cloze 匯入一致。 Local headless checks only; real-device unverified.

## [3.10.306] - 2026-12-30

v3.10.306 — Anki cloze text import converts like .apkg; Back Extra becomes hint. Cloze 匯入一致。 Local headless checks only; real-device unverified.

## [3.10.305] - 2026-12-30

v3.10.305 — Typed interval brackets scan linearly. 打字檢查線性。 Local headless checks only; real-device unverified.

## [3.10.304] - 2026-12-30

v3.10.304 — Deck images cannot point at UNC or absolute paths outside the deck folder. 圖片路徑防護。 Local headless checks only; real-device unverified.

## [3.10.303] - 2026-12-30

v3.10.303 — daily_goal NaN/Infinity heals in settings instead of blocking every save. 設定不再卡存檔。 Local headless checks only; real-device unverified.

## [3.10.302] - 2026-12-30

v3.10.302 — Suspended cards no longer enter desktop all/tag practice or CLI drill. 暫停卡不進練習。 Local headless checks only; real-device unverified.

## [3.10.301] - 2026-12-30

v3.10.301 — Anki special-column directives cap at 64; huge values no longer freeze import. 匯入欄位上限。 Local headless checks only; real-device unverified.

## [3.10.300] - 2026-12-30

v3.10.300 — Reminder wording is honest: it notifies when the app opens, not while closed. 提醒文案誠實。 Local headless checks only; real-device unverified.

## [3.10.299] - 2026-12-30

v3.10.299 — Background goes inert while a sheet is open (screen readers cannot wander behind aria-modal). Sheet 開啟時背景 inert。 Local headless checks only; real-device unverified.

## [3.10.298] - 2026-12-30

v3.10.298 — Undo grade gets a touch button, not only Ctrl+Z. 復原評分有觸控按鈕。 Local headless checks only; real-device unverified.

## [3.10.297] - 2026-12-30

v3.10.297 — Stats subtitles say current scope, matching the numbers computed. 統計範圍標籤正確。 Local headless checks only; real-device unverified.

## [3.10.296] - 2026-12-30

v3.10.296 — Card links open in a new tab instead of leaving the app (exam progress survives). 外連新分頁開啟。 Local headless checks only; real-device unverified.

## [3.10.295] - 2026-12-30

v3.10.295 — .md import and paste-to-cards honour the 10,000-card cap like CSV/Quizlet. 匯入上限一致。 Local headless checks only; real-device unverified.

## [3.10.294] - 2026-12-30

v3.10.294 — Import/photo auto-make cards with no typing: device OCR (TextDetector) when available, otherwise ink-band splitting into cover-the-band cards; cards are prefilled and editable (photo edit shows preview + text only), and Learn starts immediately. 匯入圖片自動做卡免打字、內容預填可修改、直接開始測驗。 Local headless checks only; real-device unverified.

## [3.10.293] - 2026-12-30

v3.10.293 — Photo cards can be drawn on (colours, undo, clear, baked into the image), cropped, and placed on the front or back; a blank-canvas Draw a card entry makes hand-drawn cards. 拍照可繪製標註、裁切、正反面，也可空白繪製字卡。 Local headless checks only; real-device unverified.

## [3.10.292] - 2026-12-30

v3.10.292 — Share packs disclose field truncation on mobile like desktop, and embedded data-URL photos are no longer duplicated into the images list. 分享包截斷揭露、照片不重複。 Local headless checks only; real-device unverified.

## [3.10.291] - 2026-12-30

v3.10.291 — Editing a card into an existing card keeps the numerically stronger progress record (array comparison compared as strings, deleting 10-review progress over 9) and ORs favourite/suspended. 編輯撞卡不再刪較強進度。 Local headless checks only; real-device unverified.

## [3.10.290] - 2026-12-30

v3.10.290 — FSRS optimizer caps at a deterministic 20,000-sample subsample on desktop and mobile instead of freezing for tens of seconds on a large review log; total sample count is reported. FSRS 優化不再凍結。 Local headless checks only; real-device unverified.

## [3.10.289] - 2026-12-30

v3.10.289 — Records carrying fsrs_log take the clean fast path (shape-validated, entries copied, cacheable) instead of the recursive heal on every save. FSRS 紀錄存檔不再數秒凍結。 Local headless checks only; real-device unverified.

## [3.10.288] - 2026-12-30

v3.10.288 — Match tiles keep keyboard focus after a match (aria-disabled + focus moves to the next tile), speech cancels on session/card switches, and the deck sheet keyboard transition selector gets its missing kb-open prefix. 配對焦點與朗讀取消修復。 Local headless checks only; real-device unverified.

## [3.10.287] - 2026-12-30

v3.10.287 — Mobile .md export restores cloze {{...}} from [...] placeholders like desktop, so re-importing keeps cloze cards instead of downgrading them to plain Q/A. 行動版匯出保留 cloze。 Local headless checks only; real-device unverified.

## [3.10.286] - 2026-12-30

v3.10.286 — Mobile imports decode like desktop (BOM, BOM-less UTF-16, strict UTF-8, Big5/GB18030 with marker scoring) instead of fixed UTF-8, so Taiwan Excel Big5 CSVs no longer become mojibake cards. 行動版匯入支援 Big5/UTF-16。 Local headless checks only; real-device unverified.

## [3.10.285] - 2026-12-30

v3.10.285 — Modern .apkg packages (collection.anki21b + dummy anki2) are refused with legacy-export instructions instead of importing the placeholder deck; extra note fields land in hint; Anki cloze conversion is a linear scanner. 新版 .apkg 不再假匯入。 Local headless checks only; real-device unverified.

## [3.10.284] - 2026-12-30

v3.10.284 — Anki text import honours notetype/deck/guid/tags column directives, #html:false, #tags global tags and space/colon separators on desktop and mobile, instead of shifting every field. Anki 匯入欄位不再錯位。 Local headless checks only; real-device unverified.

## [3.10.283] - 2026-12-30

v3.10.283 — Mobile drop-to-import routes .cardmark.json share packs to the share importer and Anki TSV .txt falls back to the import grammar; share-pack download names use safeFileName and pack names truncate by code point; merge/cross-tab keep suspended like favourite. 拖放分享包與 Anki 檔正確匯入。 Local headless checks only; real-device unverified.

## [3.10.282] - 2026-12-30

v3.10.282 — Mobile deck/folder/sample/restore-suspended entries no longer silently discard a running exam or Learn/MC session (lock toast instead, rows dim), and the paste-to-cards sheet closes with Esc, drag and backdrop like every other sheet. 考試中誤觸不再清掉進度；切卡 sheet 可正常關閉。 Local headless checks only; real-device unverified.

## [3.10.281] - 2026-12-30

v3.10.281 — Stats merge keeps favourite/suspended per-field three-way (the side that changed the flag wins, un-starring included), and backup stronger-record merge ORs suspended like favourite. 合併不再丟星號與暫停。 Local headless checks only; real-device unverified.

## [3.10.280] - 2026-12-30

v3.10.280 — Editing a desktop card into cloze (or inline-tag) form migrates progress to the actually-parsed card id and returns that card, instead of orphaning progress and returning the last card; suspended survives the merge. 編輯成 cloze 不再遺失進度。 Local headless checks only; real-device unverified.

## [3.10.279] - 2026-12-30

v3.10.279 — FSRS same-day repeated Again now moves stability/difficulty once like SM-2 ease, on desktop and mobile; later presses only count as practice. FSRS 同日重複 Again 只扣一次。 Local headless checks only; real-device unverified.

## [3.10.278] - 2026-12-30

v3.10.278 — Desktop normal practice, multiple-choice and session resume now use the chosen FSRS scheduler/retention/scale instead of silently grading with SM-2. 桌面主練習、選擇題與續練正確使用 FSRS。 Local headless checks only; real-device unverified.

## [3.10.277] - 2026-12-30

v3.10.277 — Desktop settings no longer crash startup on deeply nested JSON, and an unknown NaN/Infinity value heals instead of making every save fail; unknown keys still survive for forward compatibility. 設定深層巢狀不再崩潰、NaN 不再讓存檔失敗。 Local headless checks only; real-device unverified.

## [3.10.276] - 2026-12-30

v3.10.276 — Paint-only UI polish: iOS landscape text inflation is off (pinch zoom untouched), text selection uses a restrained accent tint instead of browser blue (Highlight in forced-colors), and optical sizing is enabled for the system face. No layout moves. 橫向文字膨脹關閉、選取色克制、光學字級開啟。 Local headless checks only; real-device unverified.

## [3.10.275] - 2026-12-30

v3.10.275 — MC/Learn entry is leaner at 20,000 cards (measured locally, throttled CPU: makeMultipleChoice ~19→12ms, mcBuildableCards ~43→33ms, learnQueue ~30→20ms per call). Distractor selection keeps a bounded sorted list instead of an entry object plus closure per pool card, Learn ranking uses flat fields (junk wrong counters heal instead of NaN), speech keys self-replace their lazy getters, and the buildable check sweeps the pool once. Selection semantics and rng draw order are unchanged. 選擇題與學習模式入口更快，選擇結果不變。 Local headless checks only; real-device unverified.

## [3.10.274] - 2026-12-30

v3.10.274 — CSV export tags are export-shaped on mobile like desktop. A raw "my tag" or "x;y" cell re-imported as two tags each and "#hash" kept its hash; the CSV writer now uses the same exportTags cleaning as the Anki export, so tags round-trip exactly. CSV 匯出標籤與桌面一致，可完整再匯入。 Local headless checks only; real-device unverified.

## [3.10.273] - 2026-12-30

v3.10.273 — Mobile exports Anki plain text like desktop. The More menu (and palette) gain Export Anki: tab-separated question/answer/tags with desktop-identical field escaping (HTML entities, <br> newlines, formula-apostrophe protection, export-shaped tags), re-importable in CardMark and Anki, and locked during assessments like the other exports. 行動版可匯出 Anki，與桌面格式完全一致。 Local headless checks only; real-device unverified.

## [3.10.272] - 2026-12-30

v3.10.272 — Command palette covers the whole More menu. Export .md, backup export, print HTML, Quizlet import, image, edit card, restore suspended, sample deck and haptics were only reachable by scrolling the More sheet; every non-destructive More action is now searchable in the palette (destructive deletes and file-picker labels stay in the menu). 命令面板可搜尋全部非破壞性功能。 Local headless checks only; real-device unverified.

## [3.10.271] - 2026-12-30

v3.10.271 — Leech detection clamps corrupt negative counters on desktop like mobile. right=-1 subtracted from the review total, so wrong=3 with ease 1.6 was a leech on the phone but not on desktop (dashboard and stats report inlined the same raw sum); all three now clamp counts at zero. 困難卡判斷與行動版一致，負計數不再扣減。 Local headless checks only; real-device unverified.

## [3.10.270] - 2026-12-30

v3.10.270 — Export filenames survive Windows and emoji. A deck named CON/AUX/LPT1 (any extension) produced a download Windows refuses to save, a leading dot made a hidden file, and the 80-character cut could split an emoji into a lone surrogate; reserved names get a "_" prefix, leading dots strip, and truncation is by code point. 匯出檔名避開 Windows 保留名與 emoji 截斷。 Local headless checks only; real-device unverified.

## [3.10.269] - 2026-12-30

v3.10.269 — Pathological markdown no longer freezes the card. Bracket floods ("![a](" × 20000, "[" × 50000) made the image/link regexes and scanners quadratic (seconds to tens of seconds in render, TTS and duplicate checks, desktop included); path/title scans are now charged to the scanner budget and links use linear scanners on both platforms, with identical output on ordinary cards. 病態 markdown 不再凍結，桌面與行動版皆線性。 Local headless checks only; real-device unverified.

## [3.10.268] - 2026-12-30

v3.10.268 — Card images with nested parentheses or single-quoted titles render on mobile. The renderer regex truncated x(y(z)).png at the second ")" (broken src plus literal tail) and showed ![a](x.png 'title') as raw text; a scanner with the desktop grammar (balanced parens, angle destinations, both title quotes, scheme allowlist unchanged) replaces it. 巢狀括號與單引號 title 的圖片正確顯示。 Local headless checks only; real-device unverified.

## [3.10.267] - 2026-12-30

v3.10.267 — Duplicate detection ignores occlusion and image markup on mobile like desktop. Two photo cards differing only in occlusion rect/label were distinct questions here (the cloze unwrap keyed on "occ … lab"), so imports kept both; normalizeQuestion now strips occlusions and images (real grammar) before keying. 重複偵測與桌面一致，遮擋標記不再算題目差異。 Local headless checks only; real-device unverified.

## [3.10.266] - 2026-12-30

v3.10.266 — Speech text uses the real image grammar. A parenthesised photo filename (photo(1).jpg) leaked ".png)" into TTS, MC options and typed answers, and a spaced bare path was stripped even though the renderer shows it as literal text; a scanner mirroring desktop _image_spans (balanced parens, angle destinations, single/double-quoted titles) now decides. 朗讀文字的圖片判斷與桌面一致，括號檔名不再殘留。 Local headless checks only; real-device unverified.

## [3.10.265] - 2026-12-30

v3.10.265 — Typed answers with emoji before a math symbol no longer lose a character. The shield array was code points while every index was UTF-16, so "😀 a|b" normalised to "a|" on mobile (desktop: "a|b"); C#, a>b, 2*3 and |x| after astral characters all match desktop now. 打字作答在 emoji 後的數學符號不再吃字，與桌面一致。 Local headless checks only; real-device unverified.

## [3.10.264] - 2026-12-30

v3.10.264 — Sheet blur is single-layer (container only) and dashboard numbers clamp on narrow screens. 毛玻璃單層、數字不溢出。 Local headless checks only; real-device unverified.

## [3.10.263] - 2026-12-30

v3.10.263 — Desktop .apkg import caps decompressed collection size and notes read; archive always closed. .apkg 匯入加上限。 Local headless checks only; real-device unverified.

## [3.10.262] - 2026-12-30

v3.10.262 — Share pack parity: single-sided cards excluded at make time; parse scans past blanks to fill the cap. 分享包與桌面一致。 Local headless checks only; real-device unverified.

## [3.10.261] - 2026-12-30

v3.10.261 — Mobile import caps at 10,000 cards and 100 warnings like desktop, with truncation disclosed. 匯入上限與桌面一致。 Local headless checks only; real-device unverified.

## [3.10.260] - 2026-12-30

v3.10.260 — Mobile deck writer cleans tags like desktop (comma/space/case/dupes), so exports round-trip. 標籤寫入與桌面一致。 Local headless checks only; real-device unverified.

## [3.10.259] - 2026-12-30

v3.10.259 — Mobile parseDeck no longer copies the tail for every bullet (quadratic on large list decks). 大牌組解析加速。 Local headless checks only; real-device unverified.

## [3.10.258] - 2026-12-30

v3.10.258 — Suspended cards no longer count as due anywhere (mobile dashboard, desktop stats, deck list); suspended flag heals like favorite. 暫停卡不再計入到期數。 Local headless checks only; real-device unverified.

## [3.10.257] - 2026-12-30

v3.10.257 — Browser bulk actions explain themselves when nothing is selected instead of silently doing nothing. 批量按鈕未選取時提示先勾選。 Local headless checks only; real-device unverified.

## [3.10.256] - 2026-12-30

v3.10.256 — Deck rename sheet overlay fixed (it shipped without fixed positioning, so Rename looked dead); generic sheet overlay prevents recurrence. 改名 sheet 定位修復。 Local headless checks only; real-device unverified.

## [3.10.255] - 2026-12-30

v3.10.255 — Command palette gains Rename deck and Export CSV, so the new actions are searchable like every other feature. 命令面板可搜尋改名與匯出 CSV。 Local headless checks only; real-device unverified.

## [3.10.254] - 2026-12-30

v3.10.254 — Deck rename sheet: Enter saves (IME composition excluded). 改名按 Enter 儲存。 Local headless checks only; real-device unverified.

## [3.10.253] - 2026-12-30

v3.10.253 — Export filenames follow the deck name (.md/.csv/print), sanitised for Windows-hostile characters. 匯出檔名跟隨牌組名稱。 Local headless checks only; real-device unverified.

## [3.10.252] - 2026-12-30

v3.10.252 — Mobile CSV export. The More menu now exports the active deck as CSV (same columns and formula escaping as desktop, UTF-8 BOM for Excel), re-importable in CardMark. 行動版可匯出 CSV，與桌面格式一致可再匯入。 Local headless checks only; real-device unverified.

## [3.10.251] - 2026-12-30

v3.10.251 — Mobile deck delete. Deleting the active deck asks first, removes folder membership and cover, keeps progress records so re-importing restores the schedule, and refuses to delete the last deck. 行動版可刪除牌組（需確認、進度保留）。 Local headless checks only; real-device unverified.

## [3.10.250] - 2026-12-30

v3.10.250 — Mobile deck rename. Rename the active deck from More; the deck id is kept so folders, covers and progress follow, and blank/duplicate names are refused. 行動版可改名牌組。 Local headless checks only; real-device unverified.

## [3.10.249] - 2026-12-30

v3.10.249 — Release notes aligned with the shipped run (match crash, cloze leak, parity and motion fixes). 發布說明對齊實際內容。 Local headless checks only; real-device unverified.

## [3.10.248] - 2026-12-30

v3.10.248 — Star/suspend disabled on empty deck. Both stayed tappable with no card and silently did nothing; they now disable like next/hint/speak. 空牌組時收藏／暫停按鈕正確停用。 Local headless checks only; real-device unverified.

## [3.10.247] - 2026-12-30

v3.10.247 — MC entry check faster. Pair counts are built only for degenerate decks that need them, roughly halving the 20k-card entry cost with exact equivalence. 選擇題入口檢查加速。 Local headless checks only; real-device unverified.

## [3.10.246] - 2026-12-30

v3.10.246 — Desktop hint template no longer mangled. A blanket answer-replace broke hints for answers like "a", "字" or "characters"; tag leakage stays filtered and behaviour matches mobile. 桌面提示不再被短答案打爛。 Local headless checks only; real-device unverified.

## [3.10.245] - 2026-12-30

v3.10.245 — Number healing parity. Fullwidth digits were discarded and hex strings accepted on mobile (the opposite of desktop), skewing ease/retention/scale up to 4x intervals; a shared Python-grammar parser now heals counts, ease, retention, FSRS scale and seed. 全形數字與 hex 的修復與桌面一致。 Local headless checks only; real-device unverified.

## [3.10.244] - 2026-12-30

v3.10.244 — Mobile markdown boundary parity. snake_case and multiplication signs no longer italicise, and angle-bracket / titled / parenthesised image destinations render like desktop (photo cards with spaces in filenames now show on mobile). 手機 markdown 與桌面對齊，含空白檔名圖片可顯示。 Local headless checks only; real-device unverified.

## [3.10.243] - 2026-12-30

v3.10.243 — Cloze answers no longer leak. Text-split bold cards and manually added {{cloze}} questions stored the answer inside the question text; both now mask to [...] like import (occlusion markers preserved), desktop text-split included. 文字切卡與手動新增不再洩漏答案。 Local headless checks only; real-device unverified.

## [3.10.242] - 2026-12-30

v3.10.242 — Match-unavailable crash fixed (P0). Opening Match with too few pairable cards nulled the game before reading its pair count for the toast, throwing instead of explaining; the count is saved first. 配對對數不足時不再崩潰，正確顯示說明。 Local headless checks only; real-device unverified.

## [3.10.241] - 2026-12-30

v3.10.241 — MC unbuildable mid-session explains itself. If the pool changed mid-session so a card could no longer build options, the options area went blank with no explanation; it now shows the too-few-cards message (Next still skips). 選擇題中途無法產生選項時顯示說明。 Local headless checks only; real-device unverified.

## [3.10.240] - 2026-12-30

v3.10.240 — Changelog Chinese version numbers corrected. Four entries carried a later version in their Chinese summary (bump drift); corrected and guarded by a test scanning headings against mentions. 修正中文摘要版號誤寫並加守衛測試。 Local headless checks only; real-device unverified.

## [3.10.239] - 2026-12-30

v3.10.239 — Theme switching keeps transform transitions. The colour crossfade shorthand replaced every transition for 380ms, so closing a sheet or pressing a button right after toggling jumped; moving surfaces now keep their transform curve alongside the colour fade. 主題切換後關閉 sheet／按壓不再跳變。 Local headless checks only; real-device unverified.

## [3.10.238] - 2026-12-30

v3.10.238 — Reveal morph cancelled on advance. The 340ms height morph and answer rise were never cancelled, so a fast swipe-grade left the next card clipped at the old height until the morph ended; advance/exit now cancel them. 快速滑動評分後下一張卡不再被舊高度裁切。 Local headless checks only; real-device unverified.

## [3.10.237] - 2026-12-30

v3.10.237 — Sheet drag keeps the keyboard lift. Dragging a sheet while the keyboard was open painted a plain translate, dropping the sheet by the keyboard height on the first frame; drag paint now subtracts --kb, grab offset accounts for it, and close travel clears it. 鍵盤開啟時拖曳 sheet 不再瞬間掉落。 Local headless checks only; real-device unverified.

## [3.10.236] - 2026-12-30

v3.10.236 — Match-unavailable toast explains itself. Long-definition decks could not open Match with only a generic "too few" message; the toast now states how many pairable pairs were found and the 80-character Q/A limit (tile readability, desktop parity). v3.10.236 配對開不起來時說明對數與 80 字限制。 Four modes real-played; no console errors.

## [3.10.235] - 2026-12-30

v3.10.235 — Release-notes alignment. The top notes line in both build workflows still described an old theme/stats release under the current version number (the bump rewrites the number, not the text); it now summarises the shipped v3.10.166-234 work, guarded by a test so stale notes fail CI. v3.10.235 發布說明對齊實際內容。 Four modes real-played; no console errors.

## [3.10.234] - 2026-12-30

v3.10.234 — Timed exam filters unbuildable cards; dead Show-answer removed. Exam questions are MC-built, but unbuildable cards entered with no options and a Show-answer button that refused to act; the exam now filters like MC mode (with a skipped toast), the setup hint counts buildable cards, and Show-answer never renders in MC/exam. v3.10.234 計時考試過濾不可建卡、移除死按鈕。 Four modes real-played; no console errors.

## [3.10.233] - 2026-12-30

v3.10.233 — Stats metric subtitles show scope/denominator. Accuracy already showed right/wrong; streak, total reviews and due now carry subtitles (reviewed today / cards in all decks) instead of bare numbers. v3.10.233 統計列副標補範圍與分母。 Four modes real-played; no console errors.

## [3.10.232] - 2026-12-30

v3.10.232 — Suspended check before due parse (performance). Deck/folder summaries parsed the due day before checking suspended; the cheap boolean check now short-circuits first. v3.10.232 暫停檢查先於到期解析。 Four modes real-played; no console errors.

## [3.10.231] - 2026-12-30

v3.10.231 — Stats due-day parsed once per card (performance). statsSummary parsed each due day twice (isDueOn, then forecast bucket); the parsed key now feeds both. v3.10.231 統計到期日只解析一次。 Four modes real-played; no console errors.

## [3.10.230] - 2026-12-30

v3.10.230 — Aggregate due-day parsed once per card (performance). aggregateCounts parsed each card's due day twice (isDueOn, then plan dueKey); the parsed key now computes once and feeds both. v3.10.230 aggregate 到期日只解析一次。 Four modes real-played; no console errors.

## [3.10.229] - 2026-12-30

v3.10.229 — recentResults fast path (performance). Mistake scoring allocated filter+map arrays per card per aggregate frame; already-clean 0/1 recent tails (the stored shape) now return directly. v3.10.229 recentResults 快速路徑。 Four modes real-played; no console errors.

## [3.10.228] - 2026-12-30

v3.10.228 — Due-day parse memoised (performance). Aggregate scans parsed every card's due day (regex + calendar math) per frame; due strings repeat heavily and now memoise in a bounded cache. v3.10.228 到期日解析快取。 Four modes real-played; no console errors.

## [3.10.227] - 2026-12-30

v3.10.227 — safeNum fast path (performance). Aggregate scans call safeNum per card per frame; already-clean integer counts now return directly instead of running the heal pipeline. v3.10.227 safeNum 快速路徑。 Four modes real-played; no console errors.

## [3.10.226] - 2026-12-30

v3.10.226 — displaySafe fast path (performance). Every cleaned card field ran a global regex replace even when clean; strings with no display-unsafe characters now return directly. v3.10.226 displaySafe 快速路徑。 Four modes real-played; no console errors.

## [3.10.225] - 2026-12-30

v3.10.225 — HTML escape fast path (performance). esc/escapeHtml ran a regex replace with per-match object allocation even for strings with nothing to escape; clean strings now return directly. v3.10.225 HTML 跳脫快速路徑。 Four modes real-played; no console errors.

## [3.10.224] - 2026-12-30

v3.10.224 — Translation fast path (performance). t() ran a regex replace for every label on every render/tick, including the majority with no placeholders; strings without "{" now return directly. v3.10.224 翻譯快速路徑。 Four modes real-played; no console errors.

## [3.10.223] - 2026-12-30

v3.10.223 — speechText memoised for game ticks (performance). Blocks/sprint ticks re-cleaned the same prompt through seven regexes every 50-100ms; short strings now memoise in a bounded cache. v3.10.223 speechText 快取。 Four modes real-played; no console errors.

## [3.10.222] - 2026-12-30

v3.10.222 — Blocks draw layout reads cached (performance). drawBlocks read clientHeight/offsetHeight after a text write on every 50ms tick, forcing layout; travel now caches per prompt+field size and the transform writes only on change. v3.10.222 方塊繪製版面讀取快取。 Four modes real-played; no console errors.

## [3.10.221] - 2026-12-30

v3.10.221 — Scroll-lock node lists cached (performance). syncBodyScrollLock ran two document-wide selector queries on every sheet open/close/heal; the sheet/page set is static shell HTML, so the node lists now cache after first use. v3.10.221 捲動鎖節點清單快取。 Four modes real-played; no console errors.

## [3.10.220] - 2026-12-30

v3.10.220 — Stats/blocks/sprint page show writes guarded (render paint sweep). Opening those pages rewrote their hidden flags unconditionally; they now use the equality-guarded setHidden. v3.10.220 統計/方塊/衝刺頁顯示寫入守衛。 Four modes real-played; no console errors.

## [3.10.219] - 2026-12-30

v3.10.219 — Match page/done writes guarded (render paint sweep). Opening/finishing match rewrote page/done hidden flags and done text unconditionally; they now use the equality-guarded helpers. v3.10.219 配對頁/完成寫入守衛。 Four modes real-played; no console errors.

## [3.10.218] - 2026-12-30

v3.10.218 — Game input disabled writes guarded (render paint sweep). Blocks/sprint open/finish rewrote input/submit/skip disabled flags unconditionally; they now use the equality-guarded setDisabled. v3.10.218 遊戲輸入 disabled 寫入守衛。 Four modes real-played; no console errors.

## [3.10.217] - 2026-12-30

v3.10.217 — Session bar hide writes guarded (render paint sweep). Mode/session starts rewrote learn/typed/test/exam bar hidden flags unconditionally; they now use the equality-guarded setHidden. v3.10.217 會話條隱藏寫入守衛。 Four modes real-played; no console errors.

## [3.10.216] - 2026-12-30

v3.10.216 — Done-screen/mode-lock writes guarded (render paint sweep). The per-render mode locks and finished-screen re-apply rewrote hidden/disabled/style flags every frame; they now use the equality-guarded helpers. v3.10.216 完成畫面/模式鎖寫入守衛。 Four modes real-played; no console errors.

## [3.10.215] - 2026-12-30

v3.10.215 — Session bar/empty hidden writes guarded (render paint sweep). Every render rewrote the empty-state and learn/test/typed/MC bar hidden flags; they now use the equality-guarded setHidden. v3.10.215 會話條/空狀態 hidden 寫入守衛。 Four modes real-played; no console errors.

## [3.10.214] - 2026-12-30

v3.10.214 — Stats empty-state hidden write guarded (render paint sweep). renderStats rewrote the empty-state hidden flag on every aggregate frame while stats was open; it now uses the equality-guarded setHidden. v3.10.214 統計空狀態 hidden 寫入守衛。 Four modes real-played; no console errors.

## [3.10.213] - 2026-12-30

v3.10.213 — More/lock/offline writes guarded (render paint sweep). More-sheet card rows, the exam-lock notice relabel and the offline bar rewrote disabled/aria/hidden/text unconditionally; they now use the equality-guarded helpers. v3.10.213 更多/鎖定/離線寫入守衛。 Four modes real-played; no console errors.

## [3.10.212] - 2026-12-30

v3.10.212 — Exam sheet labels guarded (render paint sweep). Opening the exam sheet rewrote its title/labels/start text unconditionally; they now use the equality-guarded setText. v3.10.212 考試表標籤寫入守衛。 Four modes real-played; no console errors.

## [3.10.211] - 2026-12-30

v3.10.211 — Plan preview debounced (performance). Typing in the study-plan sheet re-ran the full-deck forecast on every keystroke; inputs now coalesce through the search debouncer, and preview/switch writes are equality-guarded. Opening the sheet and the reminder toggle stay immediate. v3.10.211 計畫預覽去抖。 Four modes real-played; no console errors.

## [3.10.210] - 2026-12-30

v3.10.210 — Palette selection updates in place (render paint sweep). Hovering or arrowing through the command palette rebuilt and re-filtered the whole list per row; selection now updates classes/aria in place, full rebuild only on filter change. v3.10.210 命令面板選取原地更新。 Four modes real-played; no console errors.

## [3.10.209] - 2026-12-30

v3.10.209 — Occlusion drag paint quantised (render paint sweep). Dragging an occlusion box wrote four layout properties per 120Hz pointermove; writes now quantise to 0.1% and skip repeats. v3.10.209 遮擋拖曳繪製量化。 Four modes real-played; no console errors.

## [3.10.208] - 2026-12-30

v3.10.208 — Scroll-edge class toggle guarded (render paint sweep). Sheet/page scroll handlers toggled the head-scrolled class on every scroll event; they now write only when crossing the threshold. v3.10.208 捲動邊緣 class 寫入守衛。 Four modes real-played; no console errors.

## [3.10.207] - 2026-12-30

v3.10.207 — Exam bar tick writes guarded (render paint sweep). The 250ms exam tick rewrote the bar hidden flag and progress CSS variable every tick; both now write only on change. v3.10.207 考試條 tick 寫入守衛。 Four modes real-played; no console errors.

## [3.10.206] - 2026-12-30

v3.10.206 — Blocks/sprint tick writes guarded (render paint sweep). The 50-100ms game ticks rewrote submit/skip/restart labels, feedback text/class and block hidden flags every tick; they now write only on change. v3.10.206 方塊/衝刺 tick 寫入守衛。 Four modes real-played; no console errors.

## [3.10.205] - 2026-12-30

v3.10.205 — Quizlet/test sheet writes guarded (render paint sweep). Separator chips, test-kind buttons and sheet labels rewrote aria/text/disabled/hidden on every open/refresh; they now use the equality-guarded helpers. v3.10.205 Quizlet/考試表寫入守衛。 Four modes real-played; no console errors.

## [3.10.204] - 2026-12-30

v3.10.204 — Browser sheet aria/disabled writes guarded (render paint sweep). renderBrowser rewrote sort/mastery aria-pressed and control disabled flags on every render; they now go through the equality-guarded helpers. v3.10.204 瀏覽表 aria/disabled 寫入守衛。 Four modes real-played; no console errors.

## [3.10.203] - 2026-12-30

v3.10.203 — Haptics row aria write guarded (render paint sweep). refreshHapticsRow runs on every render and rewrote aria-checked each time; it now uses the equality-guarded setAttr. v3.10.203 觸覺列 aria 寫入守衛。 Four modes real-played; no console errors.

## [3.10.202] - 2026-12-30

v3.10.202 — Typed panel writes guarded (render paint sweep). renderTyped rebuilt the replay/slow button innerHTML and rewrote hidden/disabled/text/class on every render; all now write only on change. v3.10.202 輸入面板寫入守衛。 Four modes real-played; no console errors.

## [3.10.201] - 2026-12-30

v3.10.201 — MC panel hidden writes guarded (render paint sweep). renderMc runs on every render and rewrote the options/feedback hidden flags each time; they now go through the equality-guarded setHidden helper. v3.10.201 選擇題面板 hidden 寫入守衛。 Four modes real-played; no console errors.

## [3.10.200] - 2026-12-30

v3.10.200 — Progress bar writes guarded (render paint sweep). The session progress fill transform and its aria-valuenow were rewritten on every render; both now write only on change. v3.10.200 進度條寫入守衛。 Four modes real-played; no console errors.

## [3.10.199] - 2026-12-30

v3.10.199 — Mode tile aria writes guarded (render paint sweep). Every render rewrote aria-pressed/aria-current on all mode tiles and re-hid the MC bar; they now go through the equality-guarded setAttr/setHidden helpers. v3.10.199 模式磚 aria 寫入守衛。 Four modes real-played; no console errors.

## [3.10.198] - 2026-12-30

v3.10.198 — Main render hidden/disabled writes guarded (render paint sweep). The per-render card chrome rewrote hidden/disabled on the done/card/grades/reveal/hint/next/speak controls every frame; they now go through equality-guarded setHidden/setDisabled helpers. v3.10.198 主畫面 hidden/disabled 寫入守衛。 Four modes real-played; no console errors.

## [3.10.197] - 2026-12-30

v3.10.197 — Placeholder writes guarded (render paint sweep). Sheet/input placeholders were rewritten on every open/render; they now go through an equality-guarded setPlaceholder helper like text and aria writes. v3.10.197 placeholder 寫入守衛。 Four modes real-played; no console errors.

## [3.10.196] - 2026-12-30

v3.10.196 — Badges count write guarded (render paint sweep). The badges summary count rewrote its text on every stats render; it now goes through the equality-guarded setText like the other dashboard labels. v3.10.196 成就計數寫入守衛。 Four modes real-played; no console errors.

## [3.10.195] - 2026-12-30

v3.10.195 — Backup merge reuses deck signature stringify (performance). planBackupDeckMerge serialised each incoming deck's cards twice — once to check duplicates, again after renaming. The appended deck has identical cards, so its signature now reuses the first stringify with the new name prefix. v3.10.195 備份合併重用牌組簽章。 Four modes real-played; no console errors.

## [3.10.194] - 2026-12-30

v3.10.194 — Cross-tab merge base heal memoised (performance). With a pending local write, every storage sync re-parsed and re-healed the whole last-saved state (~113ms at 20,000 cards) to build the three-way merge base. The healed base now memoises on its JSON string; mergePendingProgress only reads the base. v3.10.194 跨分頁合併 base 快取。 Four modes real-played; no console errors.

## [3.10.193] - 2026-12-30

v3.10.193 — Mode sheet opens on cached scope counts (performance). Opening the mode sheet re-scanned the whole deck for scope counts even when the aggregate frame had just computed them. It now reuses the cached counts (a pending aggregate refresh after a grade corrects them next frame; no cache yet falls back to a fresh scan). v3.10.193 模式表重用範圍計數快取。 Four modes real-played; no console errors.

## [3.10.192] - 2026-12-30

v3.10.192 — Language/theme switch reuses plan/today results (performance). Dashboard counts were already memoised on the chrome-only path, but plan forecast and today classification still re-scanned the whole deck on every language/theme switch. The last computed plan+today pair now caches by cards identity + day and is reused for relabelling. v3.10.192 切語言/主題重用計畫/今日結果。 Four modes real-played; no console errors.

## [3.10.191] - 2026-12-30

v3.10.191 — Storage sync builds the card-id map once (performance). The cross-tab handler walked the whole deck to check the queue still belongs, then immediately rebuilt the same id map to refresh queue card objects. queueBelongsToCards now fills a caller map during its walk and the handler reuses it. v3.10.191 跨分頁同步 id map 只建一次。 Four modes real-played; no console errors.

## [3.10.190] - 2026-12-30

v3.10.190 — Cross-tab merge compares structurally, not by stringify (performance). mergePendingProgress's sameJson JSON.stringify'd whole decks and every stats record several times per sync (~236ms of the ~522ms pending-merge at 20,000 cards). A structural deep-equal with early exit replaces it; key order is ignored, undefined reads as JSON does. Local merge measured ~89-93ms warm in Node (was ~236ms). v3.10.190 跨分頁合併改結構比對。 Four modes real-played; no console errors.

## [3.10.189] - 2026-12-30

v3.10.189 — Mobile backup no longer overwrites desktop folders/covers (parity fix, differential-fuzz found). Mobile folders/deck_covers key off deck ids, desktop keys them by file path; restoring a phone backup on desktop (even merge) replaced local folders and covers with dangling deck-1 references. parse_backup now flags deck-carrying (mobile) backups and desktop restore skips those two settings, mirroring mobile's existing guard for deck-less desktop backups. v3.10.189 手機備份不覆蓋桌面資料夾/封面。 Four modes real-played; no console errors.

## [3.10.188] - 2026-12-30

v3.10.188 — Anki #columns: with unknown names imports correctly (parity fix, differential-fuzz found). Real Anki exports list Deck/GUID/source columns; mobile required every #columns: name to be known, so the directive became a fake card and tags/hint shifted by one. Unknown names now map to skipped, mirroring desktop, and the header-row rule aligns too (>=3 mapped header cells, not just row length). v3.10.188 Anki 未知欄名正確匯入。 Four modes real-played; no console errors.

## [3.10.187] - 2026-12-30

v3.10.187 — Tags: line no longer swallows following content (parity fix, differential-fuzz found). The mobile parser set last="tags" on a Tags: line and then dropped every following plain/list line: a heading card with Tags: before its answer vanished entirely, and question continuations after Tags: were truncated. Desktop keeps content flowing; the Tags: line is now pure metadata and following lines keep their previous home. v3.10.187 Tags 行不再吞掉後續內容。 Four modes real-played; no console errors.

## [3.10.186] - 2026-12-30

v3.10.186 — Exam-lock rows sync only on change (render paint sweep). refreshExamLock runs on every render and syncAssessmentLockRows re-queried seven import labels and rewrote disabled/aria state each time. The sync now keys on lock + empty-card + language and returns early when unchanged. v3.10.186 考試鎖列只在變化時同步。 Four modes real-played; no console errors.

## [3.10.185] - 2026-12-30

v3.10.185 — Today shuffle keys cached per card (render performance sweep). smartShuffle re-hashed every due/fresh card on every aggregate frame, though its seeds are date-scoped and the keys cannot change within a day. Keys now cache per card in a WeakMap verified against the card's current id (edits re-hash), bounded to a few seeds. v3.10.185 今日洗牌 key 快取。 Four modes real-played; no console errors.

## [3.10.184] - 2026-12-30

v3.10.184 — Today classification rides the aggregate pass (render performance sweep). todayRecommendation re-scanned the whole deck on every aggregate frame to classify mistakes/due/fresh pools (~40ms at 20,000 cards), after aggregateCounts had just walked the same cards computing mistakeScore for the scope counts. The pools now collect in that pass and todayRecommendation accepts them precomputed; output fuzz-verified identical over 300 random decks. v3.10.184 今日推薦分類併入 aggregate 掃描。 Four modes real-played; no console errors.

## [3.10.183] - 2026-12-30

v3.10.183 — Main render text writes guarded (render paint sweep). render() rewrote done/test/typed bar text, the again label and the star aria-checked with identical values on every tap. All now go through setText/setAttr. v3.10.183 主畫面文字寫入守衛。 Four modes real-played; no console errors.

## [3.10.182] - 2026-12-30

v3.10.182 — Stats hero writes guarded (render paint sweep). renderStats rewrote the date/weekday/goal text, ring aria and dash styles with identical values on every aggregate frame while the stats page was open. All now go through setText/setAttr/equality guards. v3.10.182 統計 hero 寫入守衛。 Four modes real-played; no console errors.

## [3.10.181] - 2026-12-30

v3.10.181 — Today card writes guarded (render paint sweep). renderTodayCard runs on every aggregate frame and re-parsed the cover SVG, rewrote title/mix/start text and the aria-label with identical values between grades. Cover, text and aria writes now go through the same equality guards as the plan card. v3.10.181 今日卡寫入守衛。 Four modes real-played; no console errors.

## [3.10.180] - 2026-12-30

v3.10.180 — Plan card writes guarded (render paint sweep). renderPlanCard runs on every aggregate frame and rewrote the ring dash/offset styles and three text nodes with identical values between grades. Style and text writes now go through equality guards/setText like the rest of the dashboard. v3.10.180 計畫卡寫入守衛。 Four modes real-played; no console errors.

## [3.10.179] - 2026-12-30

v3.10.179 — Segmented capsule placement guarded (render paint sweep). syncSegIndicator runs on every render and aggregate frame, re-querying the indicator and rewriting its transform/opacity even when the capsule was already exactly in place. The indicator node is cached per nav and placement writes only on change; snap-on-open behaviour is unchanged. v3.10.179 分段指示器放置守衛。 Four modes real-played; no console errors.

## [3.10.178] - 2026-12-30

v3.10.178 — Mode-sheet aria writes guarded (render paint sweep). The aggregate frame rewrote starred/mistakes aria-pressed and removed aria-disabled from every scope chip on every grade, values unchanged. All three now write only on change via setAttr/hasAttribute. v3.10.178 模式清單 aria 寫入守衛。 Four modes real-played; no console errors.

## [3.10.177] - 2026-12-30

v3.10.177 — Deck header aria writes guarded (render paint sweep). renderDecks runs on every render tap and rewrote the deck-open aria-label and deck-star aria-pressed with identical values each time; both now go through the setAttr guard. v3.10.177 牌組標頭 aria 寫入守衛。 Four modes real-played; no console errors.

## [3.10.176] - 2026-12-30

v3.10.176 — Render attribute writes guarded (render paint sweep). Every render() tap rewrote document lang, the search placeholder and scope/shuffle/theme aria attributes with identical values, and re-queried the theme label node. A setAttr guard (same pattern as setText), placeholder/lang equality checks and a cached theme label make the common tap write nothing it does not change. v3.10.176 Render 屬性寫入守衛。 Four modes real-played; no console errors.

## [3.10.175] - 2026-12-30

v3.10.175 — Empty-state icons write once (render paint sweep). render() re-parsed the same empty-state SVG into #empty-icon on every tap, and renderStats did the same for its empty icon on every aggregate frame. A dataset-guarded setIcon (same pattern as the deck cover) writes only when the icon actually changes. v3.10.175 空狀態圖示只寫一次。 Four modes real-played; no console errors.

## [3.10.174] - 2026-12-30

v3.10.174 — Exam hint caches the available count (entry performance sweep). Typing in the exam count/minutes fields re-filtered the whole deck per keystroke just to refresh the hint line. The available count is now taken once when the sheet opens (cross-tab sync invalidates it; startExam still re-filters for real). v3.10.174 考試提示不再每次按鍵全篩牌組。 Four modes real-played; no console errors.

## [3.10.173] - 2026-12-30

v3.10.173 — Mode entry filters the scope once (entry performance sweep). Learn/Match/Typed/Test/Blocks/Sprint each ran practiceCards() twice to enter (empty check, then the queue builder) and MC ran it three times — each a full-deck filter with per-card id/stats lookups at 20,000 cards, paid on the tap that should feel instant. Each entry now filters once into a local. v3.10.173 模式入口只篩選一次範圍。 Four modes real-played; no console errors.

## [3.10.172] - 2026-12-30

v3.10.172 — Stacked sheets blur once (backdrop performance sweep). A confirm/cover/folder-edit sheet over a deck/folder sheet stacked two full-screen backdrop blurs, saturate compounding twice, for a result the top layer already produces alone. syncBodyScrollLock now marks lower open sheets .sheet-under (top = focus-stack top) and CSS drops their backdrop-filter; single-sheet appearance is untouched. v3.10.172 疊層 sheet 只模糊一層。 Four modes real-played; no console errors.

## [3.10.171] - 2026-12-30

v3.10.171 — Deck sheet reuses its built list on open (render performance sweep). Opening the deck sheet force-rebuilt every row and recomputed per-deck summaries over the whole library even when nothing had changed since the last open. The memo now tracks whether the DOM is actually built (vs the hidden-deferred state) and in which language; open reuses it only when signature and language are current, while the cross-tab force-rebind path still always rebuilds. v3.10.171 開啟牌組清單不再無條件重建。 Four modes real-played; no console errors.

## [3.10.170] - 2026-12-30

v3.10.170 — One aggregate pass for counts + study-plan forecast (render performance sweep). Every grade's deferred aggregate frame scanned the deck for dashboard/scope counts, then studyPlanForecast scanned it again for unseen/learning/mastered/due buckets. aggregateCounts now collects the forecast's raw inputs in the same pass (target date passed in) and the forecast accepts them precomputed; output fuzz-verified identical over 300 random decks/plans, scope output unchanged. v3.10.170 首頁計數與學習計畫預測合併一趟掃描。 Four modes real-played; no console errors.

## [3.10.169] - 2026-12-30

v3.10.169 — Cross-tab sync skips the re-serialise (sync performance sweep). Adopting another tab's save re-serialised the whole healed state just to mark it already-saved, and in the pending-write path that mark overwrote lastSavedJson with the unmerged remote state. With no pending write the received JSON itself is the mark (healing normalisation, if any, writes back once and both tabs converge); with a pending write the scheduled merged save owns the mark. v3.10.169 跨分頁同步不再重序列化全狀態。 Four modes real-played; no console errors.

## [3.10.168] - 2026-12-30

v3.10.168 — Sheet drag paint quantised (gesture smoothness sweep). paintSheetDrag wrote the card transform on every 120Hz pointermove and spring frame, including sub-pixel repeats, each write re-rastering the sheet over its full-screen blurred scrim; only the scrim factor was quantised. Transform writes now quantise to half-pixel steps like the card swipe (v3.10.165), release/spring behaviour untouched. v3.10.168 Sheet 拖曳繪製量化，減少無效 transform 寫入。 Four modes real-played; no console errors.

## [3.10.167] - 2026-12-30

v3.10.167 — Deck header due count follows suspend (memo-signature sweep). renderDecks' memo signature aggregated right/reps/favorite/wrong but not suspended, so suspending (or restoring) a card that already had a record changed no aggregate and the header kept a stale due count until the next grade. The same loop now counts suspended, favorite reads through cleanBool like everywhere else, and the deck-cover SVG/background writes are equality-guarded like setStarIcon instead of re-parsing on every render tap. v3.10.167 暫停卡後牌組到期數即時更新。 Four modes real-played; no console errors.

## [3.10.166] - 2026-12-30

v3.10.166 — Backup restore stops re-cleaning healed decks (restore performance sweep). parseBackup healed the decks, then mergeBackupData, the apply boundary and planBackupDeckMerge each cleanDecks'd the same array again — four extra full card copies at 20,000 cards. cleanDecks now identity-memoises arrays it produced itself (WeakSet); the deck-level shape check keeps healState's legacy rescue honest, where an id-less recovered deck is pushed onto a cleaned array and re-cleaned for its id. v3.10.166 備份還原不再重複清理已治癒牌組。 Four modes real-played; no console errors.

## [3.10.165] - 2026-12-30

v3.10.165 — Swipe paint writes quantised (gesture smoothness sweep). Card-swipe pointermove at up to 120Hz wrote three custom properties, two dataset fields and a class toggle on every event, including sub-pixel repeats the compositor cannot show. Paint now writes only when the half-pixel position, direction or armed state actually changes; the armed-threshold haptic edge is still evaluated on every event, and release behaviour is untouched. v3.10.165 滑動評分繪製量化，減少無效 style 寫入。 Four modes real-played; no console errors.

## [3.10.164] - 2026-12-30

v3.10.164 — Card speech keys normalise lazily (cold-start sweep). Building a card's speech-cache entry normalised both question and answer into comparison keys up front, but learnQueue only needs the speech text non-empty — cold Learn entry paid full-deck normalisation before showing the first card. qKey/aKey are now lazy getters computed on first access and cached in the entry; MC and dedupe paths that read keys pay exactly what they paid before, only when they ask. v3.10.164 卡片正規化改懶載入，Learn 冷啟動更快。 Four modes real-played; no console errors.

## [3.10.163] - 2026-12-30

v3.10.163 — Cross-tab sync skips the merge-base heal (performance sweep). The storage handler parsed and healed the entire last-saved state as the three-way merge base on every sync from another tab, even when no local write was pending and the merge never ran — at 20,000 cards that is a second full parse+heal per received save. The base is now built only when a pending local write actually needs merging; the merge path itself is unchanged. v3.10.163 跨分頁同步不再白做合併基準解析。 Four modes real-played; no console errors.

## [3.10.162] - 2026-12-30

v3.10.162 — One aggregate pass for dashboard + scope counts (render performance sweep). Every grade's deferred aggregate refresh ran the dashboard counting loop and the scopeCounts loop back to back over the whole deck. aggregateCounts now computes both in a single pass, preserving their different semantics exactly (dashboard due includes suspended and new cards, scope counts skip suspended entirely); scope output fuzz-verified against scopeCounts over 200 random decks. v3.10.162 首頁與模式計數合併一趟掃描。 Four modes real-played; no console errors.

## [3.10.161] - 2026-12-30

v3.10.161 — Achievement badges reuse the stats summary scan (render performance sweep). renderStats scanned every card for the summary, then achievementBadges scanned them all again just for right+wrong and the mastered count. The summary now reports masteredCards from its own pass and badges accept those inputs precomputed; badge output verified identical at 20,000 cards. With v3.10.160 the statistics page is down to one card scan per render. v3.10.161 成就徽章共用統計掃描，統計頁每幀只掃一次。 Four modes real-played; no console errors.

## [3.10.160] - 2026-12-30

v3.10.160 — Stats forecast buckets fill in the summary pass (render performance sweep). statsSummary scanned every card for totals, then dueForecast scanned them all again (~14ms at 20,000 cards) on every statistics render — and the stats page re-renders on each aggregate refresh while open. The 14-day forecast buckets now fill inside the summary's own pass; output verified identical to dueForecast at 20,000 cards, suspended handling unchanged. v3.10.160 統計預測併入同一趟掃描，統計頁不再重掃全牌組。 Four modes real-played; no console errors.

## [3.10.159] - 2026-12-30

v3.10.159 — Numeric healing shapes match desktop int() (merge-safety sweep). JS Number() accepted "1e3", "0x10" and [5] as real counts while desktop int() heals them to 0 — a junk backup count (right: "1e3") could outrank genuine progress and win a merge on the phone only. safeNum now accepts only numbers, booleans and plain integer strings; safeEase rejects arrays/objects; cleanStats/cleanDaily reject array shapes desktop discards; a junk due object heals to null instead of "[object Object]". v3.10.159 數字 healing 形狀與桌面一致，垃圾備份不能贏過真進度。 Four modes real-played; no console errors.

## [3.10.158] - 2026-12-30

v3.10.158 — Backup settings carry FSRS scale and match bests across devices. Desktop export dropped fsrs_scale, so an optimizer-tuned scale silently reset to 1.0 after a device change, and desktop restore ignored the phone's match_best object shape. Phone restore ignored desktop's flat match_best_<pairs> keys, and dropped fsrs_scale whenever the backup had no fsrs_retention beside it. Both shapes now restore on both ends, and desktop refreshes its live scale on restore. v3.10.158 備份設定跨端完整：FSRS scale 與配對最佳成績不再遺失。 Four modes real-played; no console errors.

## [3.10.157] - 2026-12-30

v3.10.157 — Import HTML/entity cleanup parity (content-corruption sweep). Phone import stripped the <b> out of "a<b>c" (math became "ac"), decoded only five entities so Anki exports kept &nbsp; / &eacute; / &#65; literal, and kept HTML comments in questions. stripImportHtml is now a port of desktop _strip_import_html — a bare tag flanked by alphanumerics with no closing counterpart is math and stays literal, real markup and comments strip — and entity decoding covers the Latin-1 set, common symbols and numeric references, in desktop's order (strip, formula-unescape, decode) so &#39; is never eaten as the CSV escape. Verified case-by-case against desktop. v3.10.157 匯入 HTML/entity 清理與桌面一致：數學式不被吃、Anki entity 正確解碼。 Four modes real-played; no console errors.

## [3.10.156] - 2026-12-30

v3.10.156 — Backup merge keeps orphan reconnect info (data-loss sweep). Phone merge re-keyed a record whose question was an empty string to an orphan id no card can ever match, then deleted question/answer from every merged entry — so an orphan record re-exported in a later backup had lost its q/a forever and could never reconnect when its deck returned. Re-keying now needs a real question+answer pair (desktop parity) and the q/a stay on the entry; makeBackup already refreshes matched card faces, so no stale-face risk. v3.10.156 備份合併保留孤兒紀錄重連資訊，不再永久遺失。 Four modes real-played; no console errors.

## [3.10.155] - 2026-12-30

v3.10.155 — Casefold completeness (search + answer parity). JS toLowerCase lacks the expansions Python casefold() performs on desktop: phone search missed "µ-law" when querying "μ-law", and answer normalisation never folded ß at all — multiple choice could offer straße and strasse as two different options, and duplicate detection missed the pair. A shared caseFoldExtra now feeds both searchFold and normalizeChoice with the full expansion set (ß, final sigma, ligatures, µ, long s, Greek symbol variants, ŉ, ǰ, ΐ/ΰ, և). v3.10.155 casefold 補完：搜尋與答案正規化與桌面一致。 Four modes real-played; no console errors.

## [3.10.154] - 2026-12-30

v3.10.154 — Suspended counts agree everywhere (parity sweep). Desktop deck_summaries and folder_summary still counted suspended cards as due while the dashboard excluded them — the deck list showed a due badge that could never be cleared, and disagreed with the phone. Mobile mistakeSummary counted suspended mistakes while scanMistakes and scopeCounts excluded them, so the mistake button gated into an empty queue with a "started 1 card" toast. All three now exclude suspended; lifetime totals and the card browser still see the cards. v3.10.154 暫停卡計數全端一致：桌面牌組/資料夾到期數、手機錯題摘要。 Four modes real-played; no console errors.

## [3.10.153] - 2026-12-30

v3.10.153 — Deck-write hash escaping is Unicode (parser sweep). deckFieldLines escaped inline #tags with [^\W_], which is ASCII-only in JS: a tagless question "蘋果 #水果" was written unescaped and desktop re-read it as question 蘋果 plus tag 水果 — questions drifted on every phone -> desktop save. The lookahead is now [\p{L}\p{N}], mirroring desktop _ESCAPE_HASH_RE; round-trip verified on both ends. v3.10.153 寫入 deck 的 # 跳脫改 Unicode：中文題目不再漂移成標籤。 Four modes real-played; no console errors.

## [3.10.152] - 2026-12-30

v3.10.152 — One study-plan forecast per aggregate pass (render performance sweep). dashboard() computed studyPlanForecast for the plan card, then todayRecommendation recomputed the identical forecast internally for the today card — same inputs, same frame, every grade. The forecast is now computed once and passed through; output verified identical at 20,000 cards (~5ms saved per grade frame there, more on slower phones). v3.10.152 學習計畫預測每幀只算一次。 Four modes real-played; no console errors.

## [3.10.151] - 2026-12-30

v3.10.151 — Import preview debounce (large-paste performance sweep). Split/Quizlet previews reparsed the whole textarea on every keystroke — measured ~97ms (split) and ~134ms (Quizlet) at 20,000 lines, so typing inside a large paste janked. Input events now coalesce through the same 120ms debouncer as search; opening the sheet, separator taps and confirm (which reparses itself) stay immediate. v3.10.151 匯入預覽 debounce：大段貼上打字不再卡。 Four modes real-played; no console errors.

## [3.10.150] - 2026-12-30

v3.10.150 — CSV formula-escape apostrophe parity (import/export sweep). Desktop escapes any run of leading apostrophes before a formula (''=SUM(A1) exports as '''=SUM(A1)) and unescapes exactly one level on import. Mobile only looked one apostrophe deep: ''=SUM exported bare from the phone, and desktop's export re-imported there with an extra apostrophe in the question. Mobile now mirrors desktop in both directions; round-trips verified for =SUM, '=SUM, ''=SUM, -5 and 'hello. v3.10.150 CSV 公式逃逸對齊：多個 apostrophe 開頭也正確 round-trip。 Four modes real-played; no console errors.

## [3.10.149] - 2026-12-30

v3.10.149 — Question-sort order parity (browser sweep). Desktop sorts normalized questions by codepoint; mobile used localeCompare, filing Ära/éclair under a/e while desktop puts them after z — the same deck browsed in a different order on each end. Mobile now compares codepoints with the same stable tie-break, verified against desktop on a mixed-script deck. v3.10.149 題目排序對齊：手機改 codepoint 順序與桌面一致。 Four modes real-played; no console errors.

## [3.10.148] - 2026-12-30

v3.10.148 — Current-deck ring without layout shift (micro-interaction sweep). Same defect as the match tile: .deck-item.current raised border-width to 2px, shrinking the row's content box and nudging every label 1px when switching decks. Inset shadow ring instead; forced-colors keeps a real Highlight border. v3.10.148 目前牌組環改 inset shadow：切換不再擠壓列內容。 Four modes real-played; no console errors.

## [3.10.147] - 2026-12-30

v3.10.147 — Match-tile selected ring without layout shift (micro-interaction sweep). Selecting a tile raised border-width 1px -> 2px, shrinking the content box and reflowing the tile text while it scaled — a tiny lurch on every pick. The ring is now an inset box-shadow (same read, moves nothing); forced-colors keeps a real 2px Highlight border. v3.10.147 配對選取環改 inset shadow：選取不再擠壓文字。 Four modes real-played; no console errors.

## [3.10.146] - 2026-12-30

v3.10.146 — Stats hero light sweep (design-resources sweep, Paper Shaders principle native). Liquid/flowing material, restrained to Apple standards: one soft sheen crosses the stats hero as it rises — a transform-only pseudo-element at 5% foreground tint, .9s, no WebGL/canvas, no loop, replaying when the page is shown again. Reduced motion and forced-colors remove it entirely. v3.10.146 統計 hero 光澤掃過：克制材質、無迴圈。 Four modes real-played; no console errors.

## [3.10.145] - 2026-12-30

v3.10.145 — Taste typography pass (design-resources sweep, native). Card Q/A already wrapped with text-wrap balance/pretty; the chrome around it did not — sheet/stats/match headings could orphan a last character and insight/empty-state prose wrapped ragged. Headings now balance, prose wraps pretty, matching the card text system. No layout, colour or content change. v3.10.145 標題排版平衡：介面文字與卡片同一套 wrap 系統。 Four modes real-played; no console errors.

## [3.10.144] - 2026-12-30

v3.10.144 — Hover feedback where hover exists (design-resources sweep, Emil principle native). The mobile CSS had essentially no :hover states, so the desktop PWA felt dead under a mouse — while naive :hover would stick after taps on touch. A (hover:hover) and (pointer:fine) block now gives pills, rows, tiles, options and grades a color-mix whisper tint (Chroma-style derivation from the existing tokens, both themes); answered MC options and disabled controls keep their state colours, touch is untouched. v3.10.144 桌面 hover 回饋：有滑鼠才有 hover，觸控不黏。 Four modes real-played; no console errors.

## [3.10.143] - 2026-12-30

v3.10.143 — Stats panels reveal on scroll (design-resources sweep, GSAP principle native). Learned from @halfxai's six design resources: scroll choreography. Stats panels below the fold played their list-rise on page open, unseen, and sat settled by the time you scrolled to them. IntersectionObserver now reveals each panel once as it enters (opacity/translate, .46s spring-ios); no IO or reduced motion leaves panels simply visible, and the hero/insight/metrics entrance is unchanged. Zero dependencies. v3.10.143 統計 panel 捲動進場：滑到才浮現，不再開頁就演完。 Four modes real-played; no console errors.

## [3.10.142] - 2026-12-30

v3.10.142 — Grade haptic at the tap (motion sweep). MC answers vibrate the instant you tap; a direct grade waited for the 200ms exit to commit before haptic() ran, detached from the press, and Learn self-grade never vibrated at all (its branch returned before the haptic line). grade() now fires at tap time and silences the commit; the Learn direct path fires too (MC-learn stays single, already vibrated at answer). v3.10.142 評分震動改點下即震：學習模式自評也不再靜音。 Four modes real-played; no console errors.

## [3.10.141] - 2026-12-30

v3.10.141 — Deck inline-tag parity (parser sweep). Desktop _extract_tags harvests Unicode tags (#生物) and leaves purely numeric #123 as question text; mobile parseDeck was ASCII-only with no numeric filter — Chinese tags stayed in the question, issue numbers were eaten as tags, and a deck round-tripping phone -> desktop changed its questions. Mobile now mirrors desktop exactly (Unicode classes, letter/underscore filter, span rebuild), verified case-by-case against desktop via node parseDeck. Gemini flash-lite checked for remaining mismatch classes. v3.10.141 Deck 內嵌標籤對齊：中文標籤收、#123 不再被吃。 Four modes real-played; no console errors.

## [3.10.140] - 2026-12-30

v3.10.140 — MC feedback grow-in (motion sweep). Answering unhid the feedback line in one frame, pushing everything below it down instantly; the feedback-rise keyframe only moved the text itself. answerMc now WAAPI-morphs the line's height from 0 to natural over 300ms with the sheet curve (overflow hidden during, restored on finish/cancel), so the column below glides instead of jumping during the feedback dwell. Reduced motion stays instant. v3.10.140 選擇題回饋行長入：下方內容不再瞬間被推下去。 Four modes real-played; no console errors.

## [3.10.139] - 2026-12-30

v3.10.139 — Reveal card-height morph (motion sweep). The answer rose in over 380ms but #card height and the grade row below it jumped in a single render() frame — eyes on the answer, peripheral vision catching the whole column lurch. Reveal now measures the card before/after and WAAPI-morphs height over 340ms with the sheet curve; #card is overflow:hidden, so the growing answer is uncovered by the morph itself. Reduced motion stays instant. v3.10.139 顯示答案時卡片高度 morph：整欄不再瞬間跳高。 Four modes real-played; no console errors.

## [3.10.138] - 2026-12-30

v3.10.138 — Toast size morph (motion sweep). #toast is width:max-content with no width transition, so re-toasting while visible — import progress does this repeatedly — snapped the pill's width and its centred position on every update; a style.css comment even claimed a toast width morph that was never implemented. toast() now measures before/after the text swap and WAAPI-morphs width/height over 240ms with the sheet curve when already showing; first appearance and reduced motion are unchanged. v3.10.138 Toast 換字寬高 morph：匯入進度不再每步跳寬。 Four modes real-played; no console errors.

## [3.10.137] - 2026-12-30

v3.10.137 — Rolling digits roll from the previous value (motion sweep). rollNumber rebuilt every digit strip at translateY(0), so a due count dropping 42 -> 7 still spun upward through every intermediate digit — motion direction opposite the change, on the dashboard numbers users watch most. Strips now start at the previous digits (right-aligned, new leading positions from 0), so decreases roll down and small changes move one step; will-change is released after the .55s settle instead of holding a compositor layer per number forever. v3.10.137 數字滾動方向修復：減少時向下滾，不再永遠從 0 往上。 Four modes real-played; no console errors.

## [3.10.136] - 2026-12-30

v3.10.136 — Theme-switch colour-only crossfade (motion sweep). html.theme-switching * transitioned box-shadow on every element (a full-DOM paint storm on list screens) and transform with !important, which hijacked in-flight springs — sheet rise, seg capsule, press rebound — into a .34s press curve if the theme flipped mid-animation. The temporary class now crossfades colours and opacity only; shadows snap with the surfaces they sit on. Gemini flash-lite concurred on intent; its mid-flight snap concern does not apply (WAAPI animations are not transitions). v3.10.136 主題切換只 crossfade 顏色：不再劫持進行中的彈簧動畫。 Four modes real-played; no console errors.

## [3.10.135] - 2026-12-30

v3.10.135 — Skip/undo card travel (iOS coherence sweep). Grading exits 200ms and springs the next card in over 420ms, but skip ("next") hard-cut via render() and undoGrade hard-cut back — one study flow, three feels. Skip now runs the same transitionAdvance with grade()'s busy/token/remote-lock guards re-checked at commit; undo enters from the left (animateNextCardIn(-1)), travelling back the way the grade went. Gemini flash-lite flagged a stuck gradeAdvanceBusy on the exam-finish path; verified locally false (the reset is the callback's first statement, before every branch). v3.10.135 跳過/復原換卡連貫：跳過走同一套 advance、復原從左邊回來。 Four modes real-played; no console errors.

## [3.10.134] - 2026-12-30

v3.10.134 — FSRS optimizer log-entry parity (scheduling sweep). Desktop fsrs_optimize unpacks exactly 3 fields and truncates grade with int(). Mobile accepted entries of any length >= 3 and kept fractional grades: 60 samples of [10, 1.5, 20] adopted scale 0.5 on desktop (grade truncates to 1, lapse) but scale 2.0 on the phone (1.5 counts as recall) — opposite scheduling from the same review log. Mobile now requires exactly 3 fields and truncates grade. Gemini flash-lite concurred. v3.10.134 FSRS optimizer 日誌解析對齊：小數 grade 不再反轉 scale。 ui_audit gains an fsrs-optimize guard. Four modes real-played; no console errors.

## [3.10.133] - 2026-12-30

v3.10.133 — Import # line precedence + inline tags (import/export round-trip sweep). Desktop: "# comment" followed by TSV rows imported ZERO cards — the leading comment stopped the directive scan and poisoned separator detection (comma picked, tab rows skipped). Mobile: "#hashtag question\tanswer" as the first line was silently dropped as a header, a mid-file "# comment" warned empty-answer, and inline #tags were harvested anywhere in the question ("apple #fruit red" lost #fruit, "#tag question" lost #tag, purely numeric #123 became a tag, Chinese tags never harvested) even when a tags column was present. Both sides now use directive/data/comment precedence (real Anki directive = header, # line with a delimiter = card, other # lines = comments excluded from separator detection), and mobile mirrors desktop _import_question (trailing first-line tags only; tags column makes the question literal). Gemini flash-lite concurred. v3.10.133 匯入 # 行修復：註解不再毒化分隔符偵測、# 開頭卡不再被丟。 ui_audit gains an import-hash guard. Four modes real-played; no console errors.

## [3.10.132] - 2026-12-30

v3.10.132 — Reminder/goal settings healing parity (study-plan sweep). Desktop study-plan reminder is bool(raw.get("reminder", True)): missing defaults on, explicit 0/null/"" means off. Mobile used reminder !== false, healing every explicit off (stored as 0/null by another client, hand edit or backup merge) back to ON — the phone notified while desktop stayed off. Daily goal: desktop clean(True)=1, mobile parseInt(true)=NaN fell back to the default 20. Mobile now checks key presence for reminder and heals bool goals like desktop; string "false" stays truthy on both. Gemini flash-lite concurred. v3.10.132 提醒開關 healing 對齊：明確關閉不再被 heal 回開啟。 ui_audit gains a reminder-goal guard. Four modes real-played; no console errors.

## [3.10.131] - 2026-12-30

v3.10.131 — Retention/scale null healing parity (FSRS settings sweep). Desktop clean_retention/clean_fsrs_scale return the default (0.90 / 1.0) for null, empty/blank string, list or dict. Mobile used Number(value): Number(null)=0 and Number("")=0 clamped retention to the 0.80 floor (longest intervals) and scale to the 0.5 floor (intervals halved), and Number([0.9]) leaked through for scale — the same null-healing class as the v3.10.126 ease fix. Mobile now returns the default for null/blank/array before Number(); all measured shapes match desktop. Gemini flash-lite concurred. v3.10.131 retention/scale null healing 對齊：不再被 clamp 到地板值。 ui_audit gains a retention-scale guard. Four modes real-played; no console errors.

## [3.10.130] - 2026-12-30

v3.10.130 — Count-cap healing parity (stored-data healing sweep). Desktop count healing clamps every count (right/wrong/reps/interval, daily reviewed/correct) to MAX_SAFE_COUNT = 1,000,000,000. Mobile safeNum floored at 0 with no upper cap: a stored right=1e20 healed to 1e9 on desktop but stayed 1e20 on the phone, dominating badge totals, accuracy, mastery and merge-strength comparisons, and round-tripping through backup (desktop caps it, mobile re-inflates from its own copy). All other shapes (negative, fractional, string, bool, null, array, object) already matched. safeNum now caps at 1e9; every call site is count-like. Gemini flash-lite concurred. v3.10.130 計數上限對齊：損壞的巨大計數在手機也 heal 到 10 億。 ui_audit gains a count-cap guard. Four modes real-played; no console errors.

## [3.10.129] - 2026-12-30

v3.10.129 — editDistance band asymmetry parity (typed-answer judging sweep). Desktop edit_distance trims common prefix/suffix, puts the shorter string across the row, and uses a full band without a limit; its comment records the old band=lb cut off the optimal path when a was much longer than b. Mobile never mirrored it: editDistance("a"*10, "aa") returned 13 while the swapped call returned the true 8, and raw distance mismatched desktop in 164/1,673 typed-answer fuzz pairs (verdicts were unaffected — judging callers pass a near-threshold limit, where the band is correct). Mobile now mirrors desktop, which also turns the long near-identical case into a scan plus tiny DP. Differential fuzz over 3,000 random string pairs x limits in both directions re-runs at 0 differences. Gemini flash-lite concurred (genuine defect, low judging risk). v3.10.129 編輯距離不對稱修復：原始距離與桌面一致、雙向對稱。 ui_audit gains an edit-distance guard. Four modes real-played; no console errors.

## [3.10.128] - 2026-12-30

v3.10.128 — Scheduling day-shape parity (scheduling differential sweep). v3.10.125 aligned due-count day parsing, but mobile scheduling still compared raw strings / strict ISO: SM-2 same-day freeze used last_reviewed === todayKey, FSRS elapsed used a strict-ISO last day or 0, the same-day due freeze checked strict ISO, and study-plan target cleaning dropped non-YYYY-MM-DD targets. Measured (today 2026-12-30): reps2/interval6/last "20261230" graded Good froze on desktop but inflated to reps3/interval15 on the phone; FSRS stability15/last "20261215" grew to 49.6 (interval 50) on desktop but froze at 15 on the phone because elapsed was lost; plan target "20270110" was kept on desktop and dropped on the phone. All four paths now parse through the tolerant parseDayValue. Differential fuzz over 800 random records x day shapes x SM-2/FSRS re-runs at 0 differences. Gemini flash-lite concurred. v3.10.128 排程日期解析對齊：同日凍結與 FSRS elapsed 不再因日期形狀遺失。 ui_audit gains a scheduling-day guard. Four modes real-played; no console errors.

## [3.10.127] - 2026-12-30

v3.10.127 — Import/duplicate dedup cache fix (large-deck performance sweep). Mobile already caches each card's normalized-question key (WeakMap, verified against current q/a so edits never serve stale text) for browser sort, but duplicate detection and import/Quizlet dedup against existing cards called the uncached normalizeQuestion for every existing card on every call: measured on 20,000 cards, a 2-row import preview cost ~110ms every time and never got faster, a duplicate scan ~120-160ms. Desktop import dedup uses its cached key. The three mobile scans now use the cached key (warm import preview 7-9ms; the first cold build is ~256ms once, shared with sort/search), and the key is null-safe — the duplicate scan used to crash on a junk entry where desktop filters junk cards. Edit invalidation verified. Gemini flash-lite concurred. v3.10.127 匯入去重快取修復：20,000 卡匯入預覽暖快取 110ms 降到 7ms。 ui_audit gains a cached-key guard. Four modes real-played; no console errors.

## [3.10.126] - 2026-12-30

v3.10.126 — Stored-boolean / ease healing parity (data-integrity differential sweep). Desktop heals stored booleans strictly (only true/1/yes/y/on strings, nonzero finite numbers and True count — the string "false" is not true) and ease null/empty/non-numeric to the 2.5 default. Mobile used JS truthiness and clamp(Number(value)): favorite:"false" starred the card on the phone only, suspended:"false" made it vanish from all practice on the phone only, and ease:null clamped to the hardest 1.3 instead of 2.5. Mobile cleanBool now mirrors desktop in record healing and in every suspended/favorite check in the pure logic, and safeEase heals null/empty/non-numeric to 2.5 (numeric strings and clamping unchanged). Gemini flash-lite concurred; no legitimate schema stores these shapes meaning the opposite. v3.10.126 布林/ease 修復對齊："false" 字串不再星標或暫停卡片。 ui_audit gains a bool-healing guard. Four modes real-played; no console errors.

## [3.10.125] - 2026-12-30

v3.10.125 — Stored-day parser parity (data-integrity differential sweep). Desktop accepts the ISO day shapes other ends / hand edits produce — "20270109", datetimes with the calendar day as written ("2027-01-09T00:30+08:00"), surrounding whitespace, ISO week dates ("2027-W01-5") — and normalizes daily-history keys in those shapes keeping the stronger counts. Mobile only accepted strict YYYY-MM-DD: everything else healed to due-now and daily keys in other shapes were dropped, so the same synced deck showed different due counts per end (measured: due "20270109" not-due on desktop, due-now on the phone). Mobile parseDayValue now mirrors the desktop parser exactly (civil-ordinal math, week-53 validity, impossible days still junk), cleanDaily normalizes keys keeping stronger counts, and due sort uses the parsed day instead of the raw spelling. Differential fuzz over 1,034 day strings re-runs at 0 mismatches. Gemini (3.1-flash-lite) concurred this was a split-brain parity defect; its strict-consumer recommendation was not adopted, since hand-edited/backup data reaches the phone first. v3.10.125 日期解析對齊：手機接受基本格式/datetime/週日期，到期計數與桌面一致。 ui_audit gains a day-parser guard. Four modes real-played; no console errors.

## [3.10.124] - 2026-12-30

v3.10.124 — Score/percent rounding parity (judging differential sweep). Desktop exam/test scores, daily-goal percent, blocks-game points, mastery percent and the FSRS retention entry still used Python round() (banker's rounding) while mobile uses Math.round (half-up): exam 1/8 read 12 on desktop and 13 on the phone, 5/8 read 62 vs 63, 1/40 read 2 vs 3. All user-visible score/percent sites now use half-up, like scheduling intervals (v3.10.121) and plan percent (v3.10.123); internal float rounding (ease/stability storage) is unchanged. Score parity fuzzed over every correct/total up to 200 at 0/20,300 mismatches; Gemini flash-lite concurred (all sites non-negative, so floor(x+0.5) matches Math.round exactly). v3.10.124 分數四捨五入對齊：考試 1/8 桌面手機同為 13 分。 ui_audit gains a score-rounding guard. Four modes real-played; no console errors.

## [3.10.123] - 2026-12-30

v3.10.123 — Study-plan projection parity (statistics differential fuzz). Mobile projected finish used ceil(load / quota) arithmetic ignoring due-date distribution, and status "done" whenever nothing was unseen or due today; desktop simulates day by day (reviews cleared at daily_review/day but never before their due date, backlog carries, idle stretches push the finish out). Measured: 10 cards due 2027-01-09, target 2027-01-10, daily_review 30 — phone said finish 2026-12-30, slack 11, done, while 10 reviews were still coming due before the target; desktop said finish 2027-01-09, slack 1, on_track. Mobile now ports the desktop simulation (O(buckets), idle days jumped) and its done condition (all-learned-but-not-yet-due is resting, not finished, when a review falls before the target) exactly. A 400-case random-plan differential fuzz over finish/slack/status/quotas/forecast re-runs at 0 differences; the same fuzz caught desktop today_percent on banker's rounding (112.5% -> 112 vs phone 113), now half-up like v3.10.121. Gemini flash-lite concurred this was a genuine defect. Same sweep, no defect found: backup merge (300 cases), sort/filter/scope/forecast/badges/learn/mistakes with clean due dates. v3.10.123 學習計畫投影對齊：手機改逐日模擬，不再提早宣稱完成，slack 不再灌水。 ui_audit gains a plan-projection guard. Four modes real-played; no console errors.

## [3.10.122] - 2026-12-30

v3.10.122 — MC entry freeze fix (large-deck performance sweep). Entering multiple-choice mode called mcBuildableCards, which ran makeMultipleChoice per card and rescanned the whole pool every time: measured 92ms at 500 cards, 701ms at 2,000, 2,858ms at 4,000 — quadratic, so a 20,000-card deck froze ~70s on the tap. Buildability is exactly "some pool entry has a different card id, a non-empty cleaned answer and a non-empty answer key different from the card's own", so one counting pass over the pool (total / per-id / per-key / per-(id,key)) now answers each card in O(1): 4,000 cards 28ms, 20,000 cards 171ms. Equivalence with the old filter fuzzed over 20,000 random decks (duplicate ids, empty/punct-only answers, pool subsets) at 0 differences; Gemini flash-lite concurred with the counting condition, its empty-own-answer caveat measured wrong locally (a blank answer still builds, unchanged). Same sweep, no defect found: typed-answer verdicts (1,673 cases), mastery/mistake/accuracy/leech/due/streak/goal (3,000 records + 500 dailies), CSV export (BOM aside), import/Quizlet/share-code parity, and 20,000-card dashboard/stats/forecast/badges/sort/search on both ends. v3.10.122 選擇題進入凍結修復：可建題檢查改線性計數，20,000 卡由約 70 秒降到 171ms。 ui_audit gains an mc-buildable guard. Four modes real-played; no console errors.

## [3.10.121] - 2026-12-30

v3.10.121 — Interval rounding parity fix (scheduling-boundary sweep, differential fuzz). Fuzzing desktop vs mobile SM-2/FSRS updates over 2,000 random records found 47 mismatches, every one an interval off by one at an exact .5 product: Python round() is banker's rounding (interval 1 x ease 2.5 -> 2 days, 365 x 1.3 -> 474) while JS Math.round is half-up (-> 3, 475), so the same synced deck graded on the phone vs the desktop landed different due dates. Desktop SM-2 and FSRS interval rounding is now half-up (floor(x+0.5), Gemini flash-lite concurred); the same fuzz re-runs at 0/2000 mismatches. v3.10.121 間隔四捨五入對齊：桌面改 half-up，手機桌面到期日一致。 ui_audit gains a half-up guard. Four modes real-played; no console errors.

## [3.10.120] - 2026-12-30

v3.10.120 — Mobile deck escape/unescape parity (data-integrity sweep). The desktop deck writer backslash-escapes continuation lines that look like structure (blank line as a lone backslash, ---, Q:/Hint: marker lines, leading backslash doubled, question-first-line #tags) and its parser unescapes only those forms, so a written card re-parses as exactly the same card; mobile formatDeck/parseDeck had neither half. Measured on v3.10.119: a mobile export whose answer contained a blank line and a --- line reimported truncated at the blank line, and a desktop-written deck imported on the phone kept literal backslashes with the blank line turned into a "\" content line. Mobile now mirrors escape, unescape and first-line # escaping exactly (Gemini flash-lite concurred), cross-checked both directions: mobile export parses identically on desktop and vice versa. v3.10.120 手機牌組跳脫對齊桌面：多行答案含空行/標記行匯出再匯入不再截斷，桌面寫的牌組在手機不再顯示反斜線。 ui_audit gains a deck-escape guard. Four modes real-played; no console errors.

## [3.10.119] - 2026-12-30

v3.10.119 — Mobile match-board cross-ambiguity fix (mode-correctness sweep). Desktop match_board has excluded cross-ambiguity since v3.7.2 — a card whose question equals an earlier card's answer (or vice versa) sits out so every tile has exactly one partner — but mobile matchBoard only deduped questions among questions and answers among answers. Measured on v3.10.118: the deck apple->fruit, fruit->食物, banana->yellow dealt a 3-pair mobile board with two "fruit" tiles carrying different partners, and tapping apple plus the fruit question tile counted as a mistake even though the text matched; desktop dealt 2 unambiguous pairs. Mobile now mirrors the cross check (Gemini flash-lite concurred; chained decks deal slightly smaller boards instead of ambiguous ones). v3.10.119 配對盤面修正：手機不再出現同字不同夥伴的磚，點對文字不再算錯。 ui_audit gains a match-cross guard. Four modes real-played; no console errors.

## [3.10.118] - 2026-12-30

v3.10.118 — Suspended-card leak fix (data-integrity sweep, desktop + mobile). Suspend promises "it will not appear" and mobile practice has excluded suspended cards from every mode since v3.10.58, but measured on v3.10.117 the desktop due/mistakes/leeches scopes still served suspended cards, and the counts that drive practice included them on both ends: dashboard due, scope-chip counts, deck/folder header due, stats-page due, the 14-day due forecast, study-plan unseen/due quotas (and plan total) and the today-recommendation pools. Suspending three of five due cards left home saying "5 due" over a queue of 2 — a badge that could never clear, and quotas asking for cards that cannot appear. Suspended cards now exclude from every practice scope and active count on both ends (Gemini flash-lite concurred); lifetime totals (total cards, right/wrong history, mastery distribution) and search/card-browser still see them, so restore keeps working. v3.10.118 暫停卡洩漏修正：暫停的卡不再出現在任何練習範圍與到期計數，徽章不再卡住。 ui_audit gains a suspended-counts guard. Four modes real-played; no console errors.

## [3.10.117] - 2026-12-30

v3.10.117 — Search folding fix (search-correctness sweep, desktop + mobile). Measured on v3.10.116: a full-width query (ａｐｐｌｅ — an IME left in full-width mode) and a decomposed-accent query (cafe + combining acute, as pasted from some apps, against a composed café card) found nothing on either end, and mobile toLowerCase missed strasse vs straße and Greek final-sigma variants that desktop casefold matched, so the same deck and query returned different results on phone and desktop. Query tokens and haystacks now fold the same way on both ends: NFC composition, full-width ASCII to half-width, then casefold (mobile adds the ß->ss, ς->σ and ligature expansions toLowerCase lacks); the command palette folds too. Deliberately not NFKC — Gemini (flash-lite) flagged its false positives and local measurement confirmed them (searching "1" would match ①, "m2" would match ㎡); its NFC-folds-full-width claim was measured wrong, hence the explicit width fold. Warm 20,000-card search stays ~7ms/query. v3.10.117 搜尋折疊修正：全形查詢、分解式重音、ß/ss 在桌面與手機都查得到，結果一致。 ui_audit gains a search-fold guard. Four modes real-played; no console errors.

## [3.10.116] - 2026-12-30

v3.10.116 — FSRS difficulty fix (scheduling-boundary sweep, desktop + mobile). The FSRS-4.5 weights were paired with the wrong initial-difficulty formula: D0(G) read w4-(G-1)*w5 instead of w4-(G-3)*w5, so every new card started 2.46 difficulty points too easy (first Good 2.70 instead of 5.1618) and the difficulty update mean-reverted to D0(4) (the FSRS-5 target) instead of D0(3)=w4. Measured Good-only intervals ran 4/20/83/302/971 days; the correct FSRS-4.5 sequence is 4/15/49/146/393 — intervals were stretching ~2.5x too long by the fifth review, quietly under-reviewing every FSRS card. Both ends now use the published 4.5 formulas; stored difficulties are left untouched (they cannot be told apart from ease-seeded migrations) and converge through normal grading. Same sweep, no defect found: SM-2/FSRS same-day freeze, 365-day overdue, algorithm switching, due/forecast boundaries, backup merge idempotence and no-regress, share/CSV/Anki/deck round-trips, and 20,000-card search/dashboard/forecast all measured clean (search warm ~6ms, dashboard ~29ms). v3.10.116 FSRS 難度修正：新卡不再系統性太容易、間隔不再拉長約 2.5 倍。 ui_audit gains an in-page FSRS schedule guard. Four modes real-played; no console errors.

## [3.10.115] - 2026-12-30

v3.10.115 — iOS scroll/edge (measured v114, 390x844 headless). Sheet grabber + title and the stats back header scrolled away inside their scrollers (more-sheet content 1631px: grabber at y=-474 after scrolling 600, so drag-dismiss and title were gone; stats back at y=-480), and full pages had no edge-swipe-back at all. Grabber and sheet head now stick at the top of the sheet card, stats/match/blocks/sprint heads stick on their pages, and heads gain a solid material bar only once content actually scrolls under them (iOS scroll-edge effect; solid panel, no backdrop blur, so scrolling never repaints a blur layer — Gemini flash-lite flagged that cost). Full pages pop with a left-edge drag: 24px zone at the page's own left edge (centred column on tablets), slop-subtracted follow with shadow and rounded leading corners, release closes past ~35% width or on a rightward flick and springs back otherwise, re-grab catches a springing page in flight, starting on a control or scrolling vertically never drags, and the close runs each page's own cleanup. In a browser tab Safari may claim the edge first; that lands on the same overlay-history close. v3.10.115 捲動／邊緣：sheet 與全頁標題固定、捲動材質、左緣滑動返回。 ui_audit gains a scroll/edge guard. Partner checklist verified locally and merged: Learn was hostage to MC options (single-card / same-answer decks could not start — reproduced; now a one-option self-check like desktop since v3.7.2), Learn/MC had no end button (now mode bars with End pills + Esc, like the exam), MC silently degraded to flip+grade under a Multiple-choice label on unbuildable cards (now refuses when none are buildable and skips+reports the rest), and suspend/restore toasted success before the write landed (now flush-checked like other saves; FSRS optimize status likewise). Remote-lock residue was not reproduced: foreign lock removal and expiry both unlock, own lock clears on mode exit/finish. Four modes real-played; no console errors.

## [3.10.114] - 2026-12-30

v3.10.114 — iOS gesture follow (measured v113, 390x844 headless + real drags). The swipe card jumped 0 -> 8px the frame the drag locked (dead zone landed at once) and 8 -> 0 -> -8 back through centre, so it never truly followed the finger; the dead zone is now subtracted from the visual offset (armed/progress still keyed to raw travel, grade bar unchanged) and the past-bar rubber band is asymptotic with a continuous derivative instead of a 1 -> 0.35 kink. Sheet drags jumped ~7px at intent; they now anchor at the intent point and lag by the slop, re-grab of a settling sheet included. Hold-then-flick never graded (350ms total-press cap) and release velocity averaged 100ms, diluting acceleration; measured recent velocity now grades regardless of hold time, sampled over an anchored 40-90ms window where a held-still pause reads 0. Long-press selected text / raised the callout on every button, row and header (only the card suppressed it); interactive chrome is now non-selectable with no callout, text fields stay selectable, tappable rows get touch-action:manipulation. Gemini (flash-lite) flagged velocity-window jitter and sticky-header blur cost; the anchored span and (next version) solid sticky material answer both. v3.10.114 手勢跟手：滑動/拖曳去跳動、橡皮筋平滑、按住再 flick 可評分、長按不選字。 ui_audit gains a gesture guard. Four modes real-played; no console errors.

## [3.10.113] - 2026-12-30

v3.10.113 — iOS theme/stats rhythm (measured v112, 390x844 headless). Theme toggle crossfaded body/pills (250-300ms) while card/dashboard/today/sheet/toast snapped instantly, so the mid-frame was grey body + dark cards + light pills; a temporary .theme-switching class (380ms, reflow before the flip, timer resets on rapid re-toggle, skipped under reduced motion) now puts every surface on one 320ms colour crossfade. The stats page rose as one block — hero/metrics/panels/badge cells had no entrance, badge progress bars never grew (inline scaleX set at creation), week bars settled at 820ms and the heatmap at ~900ms; sections now rise with a capped stagger (40/80/120ms), badge cells stagger 30ms capped at 240ms with bars growing to their value, and chart delays tighten (week 30ms, forecast 25ms, heat 4ms capped 240ms) so everything settles around 650ms. Drop-to-import overlay fades in with the card rising instead of popping, typed/blocks error shake aligns to the match shake (320ms spring). No in-app font-size setting exists to align (system text scaling only). Transform/opacity only (toast width morph measured and rejected — the no-layout-transition guard stands); reduced motion instant. Gemini (flash-lite) flagged rapid re-toggle and reflow pitfalls, both guarded. v3.10.113 主題／統計節奏：主題整面交叉淡化、統計與徽章進場、drop 淡入、錯誤震動統一。 ui_audit gains a theme/stats guard. Four modes real-played; no console errors.

## [3.10.112] - 2026-12-30

v3.10.112 — iOS keyboard/search rhythm (measured v111, 390x844 headless + screenshot). With the iOS keyboard up (visual viewport shrinks to ~500px, layout viewport stays 844px) sheet height was capped by --vvh but the card bottom stayed at 844, so only 156px of the card showed above the keyboard and the list/actions sat under it. Shown sheets now translate up by --kb (keyboard overlap = innerHeight - visualViewport.height, 80px floor for URL-bar resizes, capped at 60% height) on a 320ms sheet curve while the keyboard moves, return trip included; where the layout viewport resizes itself (Android Chrome) kb stays ~0 so nothing double-shifts, and drag inline transforms still win. Card-browser rows replayed their 340ms list-rise on every debounced keystroke (opacity 0.67 mid-typing); the entrance now plays only on open and filter/sort/bulk re-renders are still. Main search swapped visible results for 3 skeleton rows on every keystroke (height collapse, then pop); refining a query now keeps current results until the debounced run replaces them, skeleton only for the first search. Browser/search/palette empty states rise in instead of popping. Transform/opacity only, reduced motion instant. Gemini (flash-lite) confirmed the kb math and no-double-shift; its offsetTop concern is covered by the floor/cap. v3.10.112 鍵盤／搜尋節奏：sheet 升到鍵盤上方、過濾不閃爍不跳動、空狀態進場。 ui_audit gains a kb/search guard. Four modes real-played; no console errors.

## [3.10.111] - 2026-12-30

v3.10.111 — iOS micro-rhythm (second half of the sheet/page alignment). Measured v110: press scales ranged .88-.98 by control type with a 220ms release, the seg capsule ran 320ms ease-out against the switch knob's spring, toast enter and exit were both 340ms, deck/browser lists popped with no entrance while other lists staggered, match tiles entered 500ms at scale .92 with a 1.045 selected pop and 380ms shake, the answer text popped at full opacity, and a direct grade hard-cut to the next card. Now: one press language (80ms down, 340ms spring release; .965 buttons/tiles/chips, .98 rows, .92 icons, .96 match tiles), seg capsule and switch knob share a 380ms spring, toast springs in 420ms and leaves in 240ms, deck list staggers 40ms capped at 240ms and browser/folder/quizlet/review lists rise in, match tiles enter 460ms at scale .96 with 35ms stagger, selected 1.03, shake 320ms, exam bar and progress fills ease on the shared curves, the answer and hint rise in 380/340ms, and a direct grade (button/keyboard/learn self-grade) exits 200ms before committing like MC (MC/swipe commits unchanged, no double exit; mode switch or remote lock during the exit cancels the grade; double-tap slot lock checked before the exit). Transform/opacity only, reduced motion instant. Gemini (flash-lite) confirmed unified press scale and list stagger; its symmetric-toast suggestion was not adopted. v3.10.111 微節奏對齊：按壓統一、seg/開關同彈簧、toast 不對稱、列表進場、配對/考試/評分退場。 ui_audit gains a micro guard. Four modes real-played; no console errors.

## [3.10.110] - 2026-12-30

v3.10.110 — iOS sheet/page rhythm (real-device feedback: overall not iOS-fluid, disjointed). Headless measurement of v109: every sheet card rose only 28px and settled in ~200ms, with three rhythms by sheet (250/340/420ms), and closing sank 14px while fading in 220ms before a hard hide; the stats and sprint pages had no enter/exit motion at all and match/blocks exited as a hard cut. All 22 sheets now travel their full height (translateY(100%) to 0) in 460ms on the iOS sheet curve cubic-bezier(.32,.72,0,1) with the scrim fading 380ms alongside, and slide back down in 280ms ease-in; the tap-blocking closing window covers the whole exit (hide delay 220 -> 300ms), drag transforms still win and mid-rise grabs catch the card where it is. Stats/match/blocks/sprint pages rise 48px + fade in 460ms and exit with a 280ms down-fade before hiding (reopen mid-exit springs back; timers/session cleanup still run at close start). Mode/scope slide aligns with the card-advance entrance (300ms ease-out -> 420ms spring). Transform/opacity only, reduced motion instant. Gemini (flash-lite) confirmed full-travel sheets and asymmetric exit; its pointer-events:none-on-close suggestion was rejected (closing layer must keep blocking fall-through taps). v3.10.110 iOS 節奏對齊：sheet 全程滑入 460ms／滑出 280ms，統計等全頁進退場，模式切換對齊換卡。 ui_audit gains a motion guard. Four modes real-played; no console errors.

## [3.10.109] - 2026-12-30

v3.10.109 — MC rhythm + iOS push transition (real-device feedback: next question came too fast, felt disjointed; overall not iOS-fluid). The fixed 950ms feedback pause with a hard cut is now asymmetric dwell — 900ms when correct, 1200ms when wrong so the correct answer can be read — followed by a 200ms exit slide (left, fade, .995 scale) and a 420ms spring entrance (from right 28px, fade, cubic-bezier(.22,1.15,.36,1)); transform/opacity only, interruptible, reduced-motion plan is 0/0 (instant advance, dwell unchanged). Learn self-grade and normal grade advances get the same entrance; MC option state colors cross-fade over 350ms and feedback text rises in. Session-token/mode/card guards re-checked after the exit slide, remote-lock check still runs before any motion. v3.10.109 選擇題回饋停留（答對 900ms／答錯 1200ms）＋下一題絲滑推入，學習評分同步。 ui_audit gains an advance-rhythm guard. Timing measured in real play (click to next question).

## [3.10.108] - 2026-12-30

v3.10.108 — Learned UI principles from seven design resources (HorizonX, Affect, Arc UI, BoardUI, Bencho, Grainient, Transitions.dev), native reimplementation, zero dependencies: Transitions.dev asymmetric motion (fade-only sheets enter 250ms soft, every closing sheet exits 160ms with the card settling 14px at .995 scale; drag transforms and the 220ms tap-block window unchanged), Grainient whisper grain (static SVG feTurbulence noise at 3.5% light / 5% night on the flashcard, today card and stats hero only, pointer-events none, hidden in forced-colors), and Affect/BoardUI tray-and-card layering (one inset top highlight over the existing elevation scale in both themes). HorizonX monochrome chrome and Arc semantic tokens already match the existing system; Bencho sounds/playful drag blocks skipped (no new interaction model, sound stays off). v3.10.108 學習套用：不對稱進退場、極淡顆粒質感、卡片層次高光。 ui_audit gains a learned-ui guard (open>close duration, grain opacity/pointer-events, inset shadow, forced-colors grain off). Four modes real-played; no console errors.

## [3.10.107] - 2026-12-30

v3.10.107 — Forced-colors (Windows High Contrast) fix (390x844, headless forced-colors emulation, real open + screenshot): the app had no forced-colors rules, so author backgrounds were stripped and borderless pills, the selected scope chip and grade buttons all computed to canvas background + canvas text + 0px border — primary vs secondary and selected vs unselected were indistinguishable; the segmented indicator, progress-bar fills and every heatmap level computed to the canvas color (invisible), and multiple-choice right/wrong options matched neutral ones. A forced-colors block now restores boundaries and state with system colors (ButtonFace/ButtonText borders, Highlight/HighlightText for primary/selected/seg/progress, GrayText disabled, LinkText links, Highlight focus outline, switch track/knob, dashed-vs-solid borders for wrong vs right/matched), while data-encoding greens (heatmap, week bars) and literal cover swatches keep their colors via forced-color-adjust:none plus a canvas-text border. Normal rendering untouched. v3.10.107 高對比模式修復：按鈕邊界、選中狀態、進度與熱力圖在 forced-colors 下恢復可見。 ui_audit gains a forced-colors viewport and guard. Gemini (flash-lite) confirmed the approach and flagged switch knob, swatches and focus outline. Four modes real-played; no console errors.

## [3.10.106] - 2026-12-30

v3.10.106 — Foldable filter-chip rows (280x653, en, light, real open + screenshot): the card browser's eight mastery/sort pills wrapped to five rows at 280px (44px touch floor kept), eating the sheet before the card list starts. Very narrow screens (<=300px) put each group on one horizontally scrolling row (two rows total, pills keep size and padding, the cut-off pill peeks as the scroll cue); wider screens keep wrapping. v3.10.106 摺疊屏修復：篩選 chips 改單列橫捲，不再佔五列。 ui_audit chip guard now covers 280px and the clipping scan treats horizontal-scroll content as reachable. Gemini (flash-lite) recommended the single-row scroll over tighter padding. Four modes real-played; no console errors.

## [3.10.105] - 2026-12-30

v3.10.105 — Foldable match-tile reclaim (280x653, en, light, real play + screenshot): the two-column match grid left the tile text column 83px at 280px, below the 90px floor guarded at >=320px, so long words broke mid-word. Very narrow screens (<=300px) reclaim inline space: match page padding 16 -> 12px, grid gap 12 -> 8px, tile inline padding 12 -> 8px (tile height and touch size unchanged); wider screens unchanged. v3.10.105 摺疊屏修復：配對磚文字欄回到 90px 以上。 ui_audit match-tile guard now covers 280px. Gemini (flash-lite) confirmed the reclaim fix. Four modes real-played; no console errors.

## [3.10.104] - 2026-12-30

v3.10.104 — Foldable stats/sheet reclaim (280x653, en/zh, light + night 21px, long content, screenshot): stats-hero date/goal column was 96px beside the 80px ring (goal text orphaned a character), the 12-week heatmap scrolled horizontally (205 > 168, today cell offscreen), badge cells were 78px, grade labels overflowed their pills by 4px, and the longest sheet title ellipsized (158 > 130) beside the Back pill. Very narrow screens (<=300px) tighten hero/panel padding, step the decorative ring to 56px, heatmap cells to 12px/2px, body inline padding to 10px with a 6px grade gap (11px type floor and 56px pill height stay), and stack sheet heads (Back pill above a full-width title) instead of shrinking the title below body size; measured date column 96 -> 130px, heatmap fits (184 = 184), badge cell 86px, grade overflow 0, title full 158px. Wider screens unchanged. v3.10.104 摺疊屏修復：統計 hero/熱力圖/評分/標題列在 280px 全部回到下限。 ui_audit stats-hero/badges/heatmap/grade/sheet-head guards now cover 280px. Gemini (flash-lite) confirmed the fixes and suggested stacking the sheet head. Four modes real-played; no console errors.

## [3.10.103] - 2026-12-30

v3.10.103 — Foldable text-column reclaim (280x653, en/zh, light + night 21px, long content, screenshot): the >=320px text floors still failed at 280px — deck-name column 87px, plan-card text 117px (subtitle four lines), banner text 124px. Very narrow screens (<=300px) hide the decorative aria-hidden chevron in tappable rows (~20px + gap), tighten padding/gaps, and step the deck cover to 26px and plan ring to 44px; measured deck name 87 -> 123px, plan text 117 -> 153px, banner text 124 -> 156px, all back over their floors. 320px and up keep chevrons and spacing. v3.10.103 摺疊屏修復：藏裝飾箭頭，牌組名/計畫/橫幅文字欄回到下限以上。 ui_audit deck-row/plan-card/banner guards now cover 280px. Gemini (flash-lite) confirmed hiding aria-hidden chevrons is safe.

## [3.10.102] - 2026-12-30

v3.10.102 — Foldable icon-row touch-floor fix (280x653, zh-TW, light + night 21px, screenshot): the five card-action icon buttons share one nowrap row, so at 280px each measures 35px wide, below the 44px touch floor every other control keeps. Very narrow screens (<=300px) wrap the row 3+2 with a 30% basis (each >=44px, capped at the usual 56px; measured 56px); 320px and up keep the single row. v3.10.102 摺疊屏修復：圖示鈕換行保 44px 觸控。 ui_audit gains a 280x653 viewport and an icon-button width guard (geometry floors calibrated at >=320px are scoped as such). Gemini (flash-lite) confirmed the defect and the wrap fix.

## [3.10.101] - 2026-12-30

v3.10.101 — Tablet body-width cap fix (768x1024, zh-TW, light, screenshot): the v3.5.2 responsive block set html,body max-width:100%, which silently defeated the body's 560px cap, so on tablets the whole app stretched edge to edge (720px dashboard, giant header pills) while sheets stayed 560px. The cap is restored and the app centers like its sheets; short landscape keeps full width (v3.10.97-99 use the width deliberately). v3.10.101 平板修復：內容回到 560px 置中，不再拉滿。 ui_audit gains a 768x1024 viewport and a body-width guard. Gemini (flash-lite) confirmed the defect and the fix.

## [3.10.100] - 2026-12-30

v3.10.100 — Desktop dashboard overlap fix (Tkinter, Xvfb screenshot at 1040x1000): the dashboard canvas packs to 240px tall, below the 256px compact threshold, so compact spacing (48px metric rows, 20pt values, goal text at y=104) overlapped the row-2 label with row-1 value glyphs and the goal text with row-2 values, while ~60px sat blank below the today row. A compact canvas with room (>=220px) now spreads the rows (54px step, goal y=124, bar y=138, today row y=154); truly short canvases keep the tight layout with an 18pt value size; non-compact unchanged. Minimum-size window still hides the dashboard by design. v3.10.100 桌面儀表板修復：compact 間距放寬，文字不再重疊。 Gemini (flash-lite) confirmed the defect and the roomy/tight split. Four modes real-played on mobile; no console errors.

## [3.10.99] - 2026-12-30

v3.10.99 — Landscape sheet fix (844x390, English, night, real open + screenshot): sheets kept the portrait 560px cap in short landscape, so the mode sheet scrolled 753px through a 343px window with the four mode tiles below two full-width banners, and the more sheet scrolled 1631px. Short landscape screens now widen sheets to 760px, put the four mode tiles in one row and the more groups in two columns (mode scroll 753 -> 629px, more 1631 -> 1037px); portrait unchanged. v3.10.99 橫屏 sheet 修復：放寬到 760px、模式磚一列、更多雙欄。 ui_audit landscape guard now also asserts sheet width and mode/more column counts. Four modes real-played; no console errors.

## [3.10.98] - 2026-12-30

v3.10.98 — Landscape match/stats fix (844x390, zh-TW, light, real play): the match page kept the portrait three-column grid in landscape, so 12 tiles scrolled 647px in a 390px viewport and the bottom row was never visible while pairing; stats metrics likewise stayed 2x2. Short landscape screens now use four columns for both (match tile text ~170px, wider than the portrait two-column layout; tile min-height 84px; stats numbers 32px), portrait unchanged. v3.10.98 橫屏配對/統計修復：四欄排版，配對不再捲兩屏。 ui_audit landscape guard now also asserts match/stats column counts. Gemini (flash-lite) approved four columns with a tile-width floor; measured tile width stays well above it. Four modes real-played; no console errors.

## [3.10.97] - 2026-12-30

v3.10.97 — Landscape home fix (844x390, zh-TW, light, real open + screenshot): the portrait 2x2 dashboard is 191px tall, half the 390px landscape viewport, and the today card's full-width start row (a narrow-portrait fix) makes it 154px, so the study card started at y=862px, over two viewport heights down, with grades at y=1253px. Short landscape screens (orientation landscape, height <=500px, width >=600px) now use the width: dashboard four columns with 28px numbers, today start pill inline; portrait and tall screens unchanged. v3.10.97 橫屏主頁修復：儀表板四欄、開始鈕同列，卡片不再沉到兩屏以下。 ui_audit gains a landscape viewport (844x390) and a landscape-home guard. Gemini (flash-lite) confirmed the defect; its touch-target worry does not apply (dashboard is not tappable) and English squeeze is guarded by minmax(0,1fr) columns. Four modes real-played; no console errors.

## [3.10.96] - 2026-12-30

v3.10.96 — Edit-textarea half-line fix (320px, English, night, 21px font, long card, real open + screenshot): edit fields are 16px with 1.55 line-height and 12px block padding, and the old heights (5.4em Q/A, 3.6em hint/tags/folder-edit) are fractional line counts, so a fourth/third line peeked with descenders clipped at the bottom border. Heights are now exact lines (3 x 1.55em Q/A = 92px, 2 x 1.55em hint/tags/folder = 68px) plus 12px top / 4px bottom padding and borders — the old 12px bottom padding let the next line peek through the scrollport even at exact heights, verified by screenshot; internal scroll unchanged. v3.10.96 編輯欄修復：精確三行/兩行，不再露半行。 ui_audit gains a textarea geometry guard. Gemini (flash-lite) confirmed the defect and the exact-line fix. Four modes real-played; no console errors.

## [3.10.95] - 2026-12-30

v3.10.95 — Stats-hero very-narrow squeeze fix (320px, English, night, 21px font, long content, real open + screenshot): the v3.10.77 narrow rule (92px ring, 20px padding, 12px gap) still left the date/goal column 112px at 320px, below the 120px floor guarded at audit sizes (360px gives 152px), so "5 / 20 cards today" wrapped to two lines and the goal sub to three inside a 296px hero. Very narrow screens (<=340px) reclaim ~24px: padding 16px, gap 8px, ring 80px, percent 20px (the ring is decorative, not a touch target); measured column 112 -> 136px, wider screens unchanged. v3.10.95 統計 hero 修復：320px 文字欄回到 136px。 ui_audit stats-hero guard floor raised to 130px. Gemini (flash-lite) confirmed the defect and the reclaim fix. Four modes real-played; no console errors.

## [3.10.94] - 2026-12-30

v3.10.94 — Mode-sheet banner squeeze fix (320px, English, night, 21px font, long content, real open + screenshot): the Starred only / Mistake book banners are 250px wide, and 20px inline padding, 12px gaps, the 26px icon and the chevron crushed the text column to 140px, so the Mistake book subtitle wrapped to three lines inside a 113px tall banner. Very narrow screens (<=360px) reclaim ~20px: padding-inline 14px, gap 8px, icon 22px; wider screens unchanged. v3.10.94 橫幅修復：320px 橫幅文字欄回到 155px 以上。 ui_audit gains a banner guard injecting the long English labels. Gemini (flash-lite) rated this optional polish and approved the fix; its chevron-shrink worry was refuted locally (.deck-chevron is already flex:0 0 auto). Four modes real-played; no console errors.

## [3.10.93] - 2026-12-30

v3.10.93 — Study-plan card squeeze fix (320px, English, night, 21px font, long content, real open + screenshot): the home plan card is 265px wide, and 16px inline padding, a 16px gap, the 56px progress ring and the chevron crushed the text column to 125px, so the subtitle ("No study plan yet — tap to set a target date and daily quotas") wrapped to four lines (125x72px) inside a 123px tall card. Very narrow screens (<=360px) reclaim ~28px: padding-inline 12px, gap 8px, ring 48px (the percent label is an HTML overlay and still fits); wider screens unchanged. v3.10.93 計畫卡修復：320px 文字欄回到 150px 以上。 ui_audit gains a plan-card guard injecting the long English subtitle. Gemini (flash-lite) confirmed the defect and the reclaim fix; its chevron-shrink worry was refuted locally (.deck-chevron is already flex:0 0 auto). Four modes real-played; no console errors.

## [3.10.92] - 2026-12-30

v3.10.92 — Sheet-title ellipsis fix (320px, English, night, 21px font, real open + screenshot): the v3.10.86 narrow header (18px nowrap title, Back pill padding-inline 14px) stopped the longest title "Keyboard shortcuts" wrapping to two lines, but at 320px it still ellipsized (clientWidth 160px vs scrollWidth 164px, "Keyboard shortc..."); all other sheet titles fit. Very narrow screens (<=340px) step the title to 17px and the Back pill to 12px inline padding on every sheet header alike, wider screens unchanged. v3.10.92 標題列修復：320px 最長標題完整顯示不再省略。 ui_audit sheet-head guard now also asserts title scrollWidth <= clientWidth. Gemini (flash-lite) confirmed the defect and the very-narrow fix. Four modes real-played; no console errors.

## [3.10.91] - 2026-12-30

v3.10.91 — Home deck-row squeeze fix (320px, English, night, 21px font, long deck name, real open + screenshot): the 265px row left the deck pill 205px after the 48px star and 12px gap, and inside it 16px padding, the 30px cover plus 8px margin, gaps and the chevron crushed the name column to 99px, below the 120px floor guarded at >=360px (390px gives 165px); very narrow screens reclaim ~24px (row gap 8px, pill padding-inline 12px, gap 6px, cover margin 0, star at the 44px touch floor), wider screens unchanged. Historical CSS/audit comment version labels mis-bumped by earlier global version replaces are restored (sheet header v3.10.86, heatmap v3.10.87, chip v3.10.88, toast v3.10.89). v3.10.91 牌組列修復：320px 長牌組名欄回到 120px 以上。 ui_audit gains a deck-row guard with a long injected name. Gemini (flash-lite) confirmed the defect and the reclaim fix. Four modes real-played; no console errors.

## [3.10.90] - 2026-12-30

v3.10.90 — Split-sheet placeholder fix (320px, English, night, 21px font, real open + screenshot): the Paste-text auto-split sheet's name input and notes textarea had no placeholder and no visible label (both aria-labels duplicated the sheet title), so the two blank fields gave no hint which was which, unlike the sibling Quizlet import sheet; both now get localized placeholders on open (New deck name / Paste your notes…; 新牌組名稱／貼上筆記…) and distinct aria labels. v3.10.90 切卡欄位修復：名稱與筆記欄加上提示文字。 ui_audit gains a split-placeholder guard. Gemini (flash-lite) confirmed the defect and the Quizlet-mirroring fix. Four modes real-played; no console errors.

## [3.10.89] - 2026-12-30

v3.10.89 — Toast width fix (320px, English, night, 21px font, real toast + screenshot): the toast is fixed at left:50% with auto width, so shrink-to-fit only had the right half of the viewport — a 49-char message measured 153x111px over four lines at 320px despite max-width:min(92vw,560px), covering the card-action row; width:max-content lets it use the full max-width while short messages stay compact pills, with anywhere-wrap for unbroken strings. v3.10.89 提示條修復：長訊息用滿寬度不再擠成窄高條。 ui_audit gains a toast geometry guard. Gemini (flash-lite) confirmed the defect; its width:100% alternative was not adopted (short messages would become full-width pills). Four modes real-played; no console errors.

## [3.10.88] - 2026-12-30

v3.10.88 — Filter chip row fix (320px, English, night, 21px font, real open + screenshot): the card browser's eight mastery/sort pills (48px tall, 16px inline padding) wrapped to four rows and ate half the sheet before the card list, and the Quizlet separator chips shared the same sizing; narrow screens use the 44px touch-target floor with 12px inline padding and 6px gaps, so three mastery chips share the first row (254px of 256px) and the four chip rows lose 16px of height. v3.10.88 篩選列修復：窄屏 chip 44px、掌握度一列排完。 ui_audit gains a chip geometry guard. Gemini (flash-lite) confirmed the defect and the fix. Four modes real-played; no console errors.

## [3.10.87] - 2026-12-30

v3.10.87 — Stats heatmap + achievements header fix (320px, English, night, 21px font, real open + screenshot): the 12-week heatmap grid (12 columns of 17px cells + 4px gaps = 252px) was wider than the ~240px panel inner width at 320px, so it scrolled horizontally and the most recent weeks, including the outlined today cell, started offscreen; narrow screens step cells to 14px with 3px gaps (205px, fits the 208px panel), wider screens unchanged. The achievements count ("7 of 12 unlocked") also wrapped to two lines beside the title and now stays on one line. v3.10.87 熱力圖修復：窄屏 12 週完整顯示、今天格可見，成就計數單行。 ui_audit gains a heatmap geometry guard. Gemini (flash-lite) confirmed both defects and the fix. Four modes real-played; no console errors.

## [3.10.86] - 2026-12-30

v3.10.86 — Sheet header + exam exit fix (320px, English, night, 21px font, screenshot): the longest sheet title Keyboard shortcuts (185px at 20px) wrapped to two lines (160x60) because the Back pill takes ~86px of the 256px content width; narrow screens now use an 18px nowrap title (ellipsis safety net) and a tighter Back pill on every sheet header alike, and the exam exit pill rises from 40px to the 44px touch target. v3.10.86 標題列修復：窄屏標題單行、考試結束鈕達 44px。 ui_audit gains a sheet-head geometry guard. Gemini (flash-lite) confirmed both defects and the fix. Four modes real-played; no console errors.

## [3.10.85] - 2026-12-30

v3.10.85 — Grade label overflow fix (320px, Chinese, night, real play + screenshot): four grade pills are 57px wide at 320px but the longest label needs ~67px at the fixed 13px grade font, so the text overflowed the pill's left edge (360px slightly too); grade font now scales with viewport width (11px floor, 13px cap, wide screens unchanged) and the row gap tightens on narrow screens. v3.10.85 評分標籤溢出修復：字級隨寬度縮放，標籤不再超出藥丸。 ui_audit gains a grade geometry guard. Gemini (flash-lite) confirmed the defect; label copy and number shortcut hints kept. Four modes real-played; no console errors.

## [3.10.84] - 2026-12-30

v3.10.84 — Folder action-row fix (320/390px, English, night, 21px font, real open + screenshot): flex:1 1 auto wrapped inconsistently — at 320px Practice whole folder took a full row with Edit/Delete sharing the second, but at 390px Practice (189px) shared row one with a cramped Edit (69px) and Delete took a full 266px row; the primary now always takes the full first row and Edit/Delete share the second as equal halves at every width. v3.10.84 資料夾動作列修復：主按鈕整列、編輯刪除同列。 ui_audit gains a folder-actions geometry guard. Gemini (flash-lite) confirmed the defect and the fix. Four modes real-played; no console errors.

## [3.10.83] - 2026-12-30

v3.10.83 — Sheet action-row squeeze fix (320px, English, night, 21px font, screenshot): three-button rows (cover Reset to default / Cancel / Done, plan Cancel / Clear plan / Save plan) shared flex:1 1 0, so each pill was 75px and labels broke mid-word ("defaul/t") in a 121px tall capsule; the 110px flex floor now applies to every sheet action row, wrapping three buttons two-plus-one on narrow screens while two-button rows and wide screens are unchanged. v3.10.83 動作列擠壓修復：三鈕窄屏兩加一換行，標籤不再斷詞。 ui_audit gains a cover-actions geometry guard (each pill >=100px). Gemini (flash-lite) confirmed the defect and the flex-floor fix. Four modes real-played; no console errors.

## [3.10.82] - 2026-12-30

v3.10.82 — Browser batch-action squeeze fix (320px, English, night, 21px font, screenshot): the three batch pills (Star selected / Add tags / Delete selected) shared one row at flex:1 1 0, so each was ~80px and labels wrapped to three lines breaking mid-word ("select/ed"); a 110px flex floor wraps them two-plus-one on narrow screens, wider screens keep three in a row, scoped to the browser sheet only. v3.10.82 瀏覽器批次按鈕擠壓修復：窄屏兩加一換行，標籤不再斷詞。 ui_audit gains a browser-actions geometry guard (each pill >=100px with long English labels). Gemini (flash-lite) confirmed the defect and the flex-floor fix. Four modes real-played; no console errors.

## [3.10.81] - 2026-12-30

v3.10.81 — Match tile squeeze fix (320px, English, night, 21px font, long Q/A, real play + screenshot): three columns left the tile text column 52px wide, so long words broke mid-word ("adenosi/ne", "triphos/phat...") and tiles were unreadable; narrow screens (<=430px) now use two columns (text ~114px at 320px), page scrolls, wider screens keep three. v3.10.81 配對磚擠壓修復：窄屏改兩欄，長單字不再斷詞。 ui_audit gains a match-tile geometry guard (text column >=90px). Gemini (flash-lite) confirmed the defect and the two-column fix. Four modes real-played; no console errors.

## [3.10.80] - 2026-12-30

v3.10.80 — Mode tile squeeze fix (320px, English, night, 21px font, real open): two columns left the subtitle column 85px wide, so "Pair questions & answers" wrapped to three lines; very narrow screens (<=360px) now stack the four mode tiles in one column. v3.10.80 模式磚擠壓修復：極窄屏改單欄，副標題不再擠成三行。 ui_audit gains a mode-tile geometry guard. Gemini (flash-lite) confirmed the defect; one-column stacking chosen over shrinking text below readable size. Four modes real-played; no console errors.

## [3.10.79] - 2026-12-30

v3.10.79 — Badges grid squeeze fix (320px, English, night, 21px font, real open + screenshot): three columns left each badge cell 61px wide with a 43px detail column, so names/details wrapped to 3-5 lines and cells became tall capsules; narrow screens (<=430px) now use two columns. v3.10.79 徽章格擠壓修復：窄屏改兩欄，名稱與說明不再擠成多行。 ui_audit gains a badges geometry guard (cell >=80px). Gemini (flash-lite) confirmed the defect and the two-column fix. Four modes real-played (learn reveal/grade, MC answer, exam start/answer/exit, match 12 tiles); no console errors.

## [3.10.78] - 2026-12-30

v3.10.78 — Modes/deck row squeeze fixes (320px, English, night, 21px font, real open): the "Practice modes" label wrapped to two lines because the nowrap "Now: Multiple choice" status took the width; the label now stays on one line and the status ellipsizes instead, and narrow screens tighten row padding/gap so the deck name gets more room. v3.10.78 模式/牌組列擠壓修復：「Practice modes」標籤不再被擠成兩行，右側目前模式改省略號截斷；窄屏列內距收窄，牌組名欄更寬。牌組封面＋今日推薦。 ui_audit gains a modes-open geometry guard (long English label stays one line, button inside viewport). Gemini (flash-lite) confirmed the defect; overflow risk it flagged is covered by the status ellipsis (min-width:0). Four modes real-played with long content (learn reveal, MC answer, exam start/answer/exit, match correctly refuses long Q/A pairs with a clear toast); no console errors.

## [3.10.77] - 2026-12-30

v3.10.77 — Stats-hero squeeze fixes (320px, English, night, 21px font, real open): the stats date/goal column was crushed to ~110px beside the 104px ring (goal text one phrase per line); on narrow screens the ring steps down to 92px and hero padding/gap tighten, returning ~24px to the text. English search placeholders and the share-pack title are shorter so they no longer clip mid-word or wrap. v3.10.77 統計主卡擠壓修復：窄屏圓環縮小、日期/目標欄不再被擠到約 110px；英文搜尋提示與分享標題縮短，不再切半截或換行。牌組封面＋今日推薦。 ui_audit gains a stats-hero geometry guard (date column >=120px). Gemini (flash-lite) confirmed all three defects; its stack-the-hero alternative was not adopted (hero would grow too tall, measured column recovery is enough).

## [3.10.76] - 2026-12-30

v3.10.76 — Stats/home long-content fixes (320px, English, night, html 21px, 84 days of daily data + long deck/folder names seeded, real open + screenshots): due-forecast weekday labels no longer overlap — 14 English labels ("Tue"…) in the ~208px card rendered as an unreadable strip, alternate labels now hide at ≤430px (bars, counts and per-day title tooltips unchanged; zh single-char labels unaffected in practice); home deck name wraps to a two-line clamp instead of single-line ellipsis in a 95px column (~5 chars visible at 320px/21px, name height 27px→49px, twice the name readable); folder-edit name is a two-line textarea (416px of name in a 216px single-line input; save normalises whitespace so Enter is harmless). ui_audit gains forecast-overlap and home-deck-wrap guards. Match/badge 3-column grids at 320px were measured (tiles 78×150px, badge cells ~200px tall, no clipping) and deliberately left alone — 2 columns would only add scroll. v3.10.76 統計/主頁長內容修復：預測圖英文星期標籤不再重疊（窄屏隔欄顯示）、主頁牌組名改兩行 clamp（原 95px 欄只看得到約 5 字）、資料夾編輯名稱改兩行 textarea；配對/徽章三欄量測無裁切、刻意不改。

## [3.10.75] - 2026-12-30

v3.10.75 — Long-content squeeze fixes (320px, English, night, html 21px, long deck/folder names, long Q/A/tags seeded, real open + screenshot/geometry audit across main/mode/deck/more/stats/browser/palette/split/share/goal/plan/folders/add/shortcuts/edit, 320/360/390px + landscape): deck-list name/meta column keeps a 150px floor — cover+star+check crushed it to 96px (row 245px, meta one segment per line), star/check now wrap to a second row and the column measures 174px with the full name visible; palette label gets the same floor (hint nowrap left it 99px, now 207px, hint wraps below only when squeezed); browser meta (due/tags) clamps to two lines (one long tag: meta 59px→40px, row 181px→161px); edit-sheet tags field is a two-line textarea like hint (1194px of tag text in a 216px single-line input; parser already splits on any whitespace). ui_audit gains deck-list/palette-label geometry guards. MC options with very long answers stay unclamped on purpose (clamping would hide the distinguishing text; page scrolls, no clipping). v3.10.75 長內容擠壓修復：牌組清單名稱欄保底 150px（原被擠到 96px）、命令面板標籤保底（99px→207px）、瀏覽器 meta 兩行 clamp、編輯標籤改兩行 textarea；選擇題長答案不 clamp，避免藏掉區別文字。

## [3.10.74] - 2026-12-30

v3.10.74 — Removed-mode shortcuts purged: the ? sheet still listed W/S/D/T/B/V for write/spell/dictation/test/blocks/sprint (deleted in v3.10.57) — mobile keys did nothing, desktop keys still launched the deleted modes. The six actions leave the shared KEYBOARD_SHORTCUTS list, both plain-key maps and the desktop dispatch; hint/slow-replay labels drop the Dictation mention. Core mode logic and old records stay for data compatibility; the four working modes keep L/C/X/G. v3.10.74 已刪模式快捷鍵清除：? 一覽不再列書寫/拼字/聽寫/測驗/方塊/競速，桌面按鍵不再復活已刪模式，提示/慢速重播文案移除聽寫字樣。

## [3.10.73] - 2026-12-30

v3.10.73 — Screenshot-audit squeeze fixes (320px, English, real open): the FSRS optimize pill wraps its long English label instead of overflowing both sides of the pill (global .pill nowrap pushed ~310px of text through a ~272px button; ui_audit fsrs-geometry guard), and command-palette hints stay on one line instead of wrapping at 38% max-width and doubling row height (label clamp absorbs the squeeze; palette-hint guard). v3.10.73 截圖實測擠壓修復：FSRS 優化鈕英文長標籤改換行、不再溢出按鈕兩側；命令面板提示保持一行、列高不再被撐成兩倍。

## [3.10.72] - 2026-12-30

v3.10.72 — Card edit fields are textareas: long questions/answers in single-line inputs were mostly invisible while editing (horizontal scroll only; measured 2303px of text in a 216px field at 320px). Question/answer now show three lines, hint two, with internal scroll past that; same sheet surface, 16px field rule already covers textarea so no iOS focus zoom; tags stay single-line. Desktop edit dialog still single-line (known limit). v3.10.72 編輯卡改多行輸入：長題目/答案三行、提示兩行，編輯時看得到全文，不再只能橫向捲動。

## [3.10.71] - 2026-12-30

v3.10.71 — Screenshot-audit squeeze fixes (320/360px, long deck name, real open): the plan reminder switch label no longer slides under the switch track (centered nowrap pill text overflowed symmetrically over it at 320px; label now starts after the track and may wrap, ui_audit plan-switch guard), deck-list rows slim cover/check/gaps on narrow screens and names clamp to three lines instead of truncating after two short lines in a ~135px column, palette hints may wrap instead of crushing the label, folder names clamp to three lines. v3.10.71 截圖實測擠壓修復：計畫提醒開關標籤不再被軌道蓋住、牌組清單窄屏名稱三行不再兩行截斷、命令面板提示可換行、資料夾名稱三行。

## [3.10.70] - 2026-12-30

v3.10.70 — Plan subtitle no longer clamps (English at 320px still needed a fourth line; the instruction now always shows in full); match tiles clamp long text to five lines inside a span (tiles were 174px tall with long answers, aria-label keeps the full text). v3.10.70 計畫副標取消行數限制，英文窄屏說明完整顯示；配對磚長文字 clamp 五行，磚面不再被撐到 174px。

## [3.10.69] - 2026-12-30

v3.10.69 — Screenshot-audit squeeze fixes (320/360px, long deck name, English): the five card-action icon buttons share the row evenly instead of fixed 56px each (328px total cut the hint button off at 320px since suspend became the fifth button); today title and plan subtitle clamp to three lines so long deck names and the plan instruction are not truncated mid-sentence. v3.10.69 截圖實測擠壓修復：卡片五顆圖示鈕均分整列，320px 不再切掉提示鈕；今日推薦標題與計畫副標改三行，長牌組名與說明不再被截斷。

## [3.10.68] - 2026-12-30

v3.10.68 — Deck/folder meta lines wrap only at their " · " separators: each segment stays whole instead of breaking mid-phrase ("目前/牌組", "已/掌握") when cover + star + check squeeze the deck column; verified by screenshot audit across home/mode/learn/MC/exam/match/stats/more/browser/settings in zh/en, light/night, big font, long content. v3.10.68 牌組/資料夾 meta 只在「·」處換行，段落不再被拆詞（「目前牌組」「已掌握」保持完整）。

## [3.10.67] - 2026-12-30

v3.10.67 — Big-font/long-content screenshot audit: stats week-chart columns may shrink below min-content (the seventh column was pushed offscreen at 360px with html 21px; ui_audit week-geometry guard), browser rows clamp long Q/A to four lines with due/accuracy/tags on a meta line the clamp cannot eat (rows were ~270px). v3.10.67 大字體/長內容截圖實測：統計週圖欄可縮小、360px 大字體下第七欄不再被推出畫面；瀏覽器長卡列四行 clamp、到期/正確率/標籤獨立 meta 行不被切。

## [3.10.66] - 2026-12-30

v3.10.66 — English/night/big-font screenshot audit: NumberFlow now groups each non-digit run into one span, so metric units like "0 days" no longer render as spaced letters ("d a y s") inside the flex-gap metric tiles; zh units unchanged. v3.10.66 英文單位字距修復：非數字段合併成一段，「0 days」不再被拆成字母間隔。

## [3.10.65] - 2026-12-30

v3.10.65 — Screenshot-audit squeeze fixes (long deck name, real open, four modes played): home deck name no longer crushed to 70px by the meta label at 390px (meta hides up to 430px, ui_audit deck-geometry guard), deck-list/palette names wrap to two lines, toast stays at the bottom on match/stats full pages instead of covering the match title, plan switch keeps a floor width, stale Blocks/Sprint lock copy removed. v3.10.65 截圖實測擠壓修復：牌組名不再被 meta 擠到 70px、清單名稱兩行、toast 不再蓋配對標題、開關保底寬、移除方塊/競速過時文案。

## [3.10.64] - 2026-12-30

v3.10.64 — P2 verification hardening: batch delete removes the exact selected objects (same-id duplicates differing in tags/hint no longer delete the wrong copy; id-count fallback kept), IME Enter guards verified on every Enter handler, sheet-closing tap fallthrough now guarded by a hit-test in the UI audit. v3.10.64 P2 核對硬化：批次刪除改刪選取的確切卡片（同 id 重複卡標籤不同不再刪錯張）；IME Enter 守衛逐 handler 驗證；sheet 關閉穿透加入 ui_audit hit-test 守門。

## [3.10.63] - 2026-12-30

v3.10.63 — Screenshot-audit UI fixes: today card start pill wraps full-width (text column was squeezed to 62px), deck name no longer truncates, exam bar text left-aligns, browser checkbox back to a square (sheet input min-height stretched it). v3.10.63 截圖實測修復：今日推薦開始鈕改整列、文字不再被擠成 62px；牌組名不截斷；考試列左對齊；瀏覽器勾選框恢復正方形。

## [3.10.62] - 2026-12-30

v3.10.62 — Desktop dashboard metrics sync with mobile: 2x2 label-on-top big numbers; goal/plan/today rows shift down, hit rects follow. v3.10.62 桌面統計同步行動端 2x2 大數字；目標/計畫/今日列下移、點擊區跟隨。

## [3.10.61] - 2026-12-30

v3.10.61 — P1 fixes: IME composition Enter no longer submits typed/blocks/sprint; batch delete removes exactly the selected occurrences (duplicates sharing an id no longer all vanish); palette and split sheets get real overlay positioning so taps cannot fall through. v3.10.61 P1 修復：IME 組字 Enter 不再誤送；批次刪除只刪選取的張數、重複卡不再全滅；命令面板與切卡 sheet 補上覆蓋定位、不再穿透。

## [3.10.60] - 2026-12-29

v3.10.60 — Metric digits truly big: scoped label selectors so NumberFlow digits inherit the large size; today title wraps instead of truncating. v3.10.60 大數字修正：標籤 selector 限直接子層，數字不再被縮小；今日推薦標題可換行。

## [3.10.59] - 2026-12-29

v3.10.59 — Statistics 2x2 big numbers: home dashboard and stats metrics become label-on-top large tabular number tiles. v3.10.59 統計列改 2x2 大數字：首頁與統計頁標籤在上、數字放大。

## [3.10.58] - 2026-12-29

v3.10.58 — Suspend card (Anki-style, small & precise): park a card out of every practice scope, restore all in More; data-compatible suspended flag. v3.10.58 暫停這張：不想練的卡先擱置、更多裡一鍵還原。牌組封面＋今日推薦。

## [3.10.57] - 2026-12-29

v3.10.57 — Four working modes only: removed write/spell/dictation/test/blocks/sprint entries (TTS-dependent or typing-long-answer modes unusable on device; test sheet crashed via .test-kind selector collision, fixed); larger mode tiles with subtitles. v3.10.57 只留四個能用的模式：學習/選擇題/計時考試/配對，移除書寫/拼字/聽寫/測驗/方塊/打字競速入口，模式格加大加說明。

## [3.10.56] - 2026-12-29

Stats chart entrance (Anime.js principle, native): staggered bar growth + heatmap fade, hover highlight with tooltips; ECharts not bundled (too heavy), reduced-motion direct.
統計圖表入場動畫：長條 stagger 生長、熱力圖依序淡入、hover 高亮。

## [3.10.55] - 2026-12-29

Theme toggle sun/moon morph (react-toggle-dark-mode principle, native): persistent stacked SVG icons crossfade/rotate on aria-pressed, reduced-motion instant.
主題切換太陽/月亮 morph 動畫，克制旋轉淡入淡出。

## [3.10.54] - 2026-12-29

Drop-to-import (Dropzone principle, native): drag files over window, restrained glass overlay, drop routes md/csv/json/image into existing import flows with same guards.
拖放匯入：拖檔案到視窗顯示覆蓋層，放開依格式走既有匯入流程。

## [3.10.53] - 2026-12-29

Learn is flip + self-grade (no options panel; MC keeps four options); exam always exitable (end button, Esc, back) with timer stopped and unanswered unscored; game pages safe-area top + back closes mode.
學習模式改翻卡自評、選擇題四選一明確不同；考試隨時可結束（按鈕/Esc/返回）；方塊等遊戲返回可退出。

## [3.10.52] - 2026-12-29

Command palette (cmdk principle, native): Ctrl/Cmd+K or More entry, search decks/modes/features, arrow keys + Enter, Esc closes, Radix-style dialog/listbox/option with aria-activedescendant and focus return.
命令面板：Ctrl/Cmd+K 或更多入口，搜尋跳轉牌組/模式/功能，鍵盤上下+Enter、Esc 關閉，無障礙語意完整。

## [3.10.51] - 2026-12-29

Segmented capsule exact placement: scope labels owned by refreshModeSheet (no mid-render reset/re-wrap), capsule from target offsetLeft/Top/Width/Height, snap on open/resize/font, accent fallback when unmeasurable; UI audit fails if capsule rect differs from active chip by >2px.
範圍選擇白色 indicator 精確對齊：標籤不再被重置重排、依按鈕實際位置大小定位多列、開啟即定位不飛 pill、量不到改按鈕底色。

## [3.10.50] - 2026-12-29

Sheet clipping structural hardening: explicit
flex:0 0 auto + min-height:min-content on sheet
children, scope row sized to wrapped content, toast
moves to top while a sheet is open. UI audit adds
360x640 and fails if the scope row compresses.
裁切結構性修復：sheet 子元素明確不壓縮、範圍列
依內容高度、sheet 開啟時 toast 移到頂部不蓋磚塊。

## [3.10.49] - 2026-12-29

Motion system wrap-up check: every new animation
(rolling digits, FLIP, title, switch) verified to have
a reduced-motion fallback.
動效收尾檢查：所有新動畫皆有 reduced-motion fallback。

## [3.10.48] - 2026-12-29

Switch knob spring rebound tuned; masthead title/kicker
restrained entrance. Reduced-motion disables both.
開關彈簧回彈微調；標題克制入場。

## [3.10.47] - 2026-12-29

Liquid Glass edge specular: restrained inset highlights
on sheets/glass surfaces, reduced-transparency removes.
液態玻璃邊緣高光：sheet/玻璃面克制內高光。

## [3.10.46] - 2026-12-29

Motion-style FLIP layout animation: starring a deck now
slides neighbouring rows smoothly instead of jumping;
easing tokens unified (--ease-fluid/spring/out).
收藏牌組時相鄰列平滑讓位（FLIP），緩動 token 統一。

## [3.10.45] - 2026-12-29

NumberFlow-style rolling digits on dashboard/Statistics
(due, total, accuracy, streak, goal percent): per-digit
transform strips, tabular-nums, reduced-motion instant.
儀表板/統計數字逐位滾動（到期、總數、正確率、連續
天數、目標百分比），reduced-motion 直接顯示。

## [3.10.44] - 2026-12-29

Built-in per-interface UI audit. tests/ui_audit.mjs drives
headless Chrome over every sheet plus main and Statistics
at three viewports, with a tall-content stress pass, and
fails on any clipping/overflow — the check that caught
the v3.10.39 scope-row bug, now runnable every release.
內建逐介面 UI 檢查。tests/ui_audit.mjs 以 headless
Chrome 量測所有 sheet、主畫面與統計頁（三種視窗尺寸
＋長內容壓力測試），裁切/溢出即失敗——就是抓到
v3.10.39 範圍列 bug 的那套檢查，現在每版都能跑。

## [3.10.43] - 2026-12-29

Anki .apkg import (desktop CLI). `--import deck.apkg`
reads the package's SQLite collection with the standard
library only: first two fields become Q/A, tags carry over,
Anki cloze {{c1::x}} becomes {{x}}, duplicates skipped.
Media files are not extracted (warned). Mobile import of
.apkg is not included yet.
Anki .apkg 匯入（桌面 CLI）。`--import deck.apkg` 只用
標準函式庫讀套件內的 SQLite：前兩欄位為問答、標籤保留、
Anki 填空 {{c1::x}} 轉 {{x}}、重複跳過。媒體檔不解出
（會警告）。行動版 .apkg 匯入尚未包含。

## [3.10.42] - 2026-12-29

Desktop FSRS optimizer. The daily-goal dialog gains the
same "Optimize FSRS from my review history" button as
mobile, with the same 50-review minimum and adopt-only-
when-better rule; the fitted scale persists in settings.
桌面 FSRS 優化器。每日目標對話框新增與行動版相同的
「依我的複習紀錄優化 FSRS」按鈕，50 筆門檻與優於預設
才採用規則一致；倍率存入設定。

## [3.10.41] - 2026-12-29

Occlusion editor. In the add-card sheet, drag on the photo
to box the area to hide; CardMark appends the {{occ:...}}
syntax (labelled with the answer when filled) — no
hand-typing. Covers still reveal exactly as before.
遮擋編輯器。新增卡片時在圖片上拖曳框選要遮住的區域，
自動加入 {{occ:...}} 語法（答案已填時自動標籤），不用
手打。揭曉行為不變。

## [3.10.40] - 2026-12-29

FSRS optimizer. FSRS reviews now log (elapsed, grade,
stability) per card (capped); the goal sheet gains
"Optimize FSRS from my review history", which grid-searches
a personal interval scale (0.5-2.0) minimising recall log
loss. Needs 50+ logged reviews and adopts only when it
beats the published defaults. Desktop applies the same
scale from settings/backup.
FSRS 優化器。FSRS 複習開始記錄（間隔天數、評分、穩定度，
有上限）；每日目標 sheet 新增「依我的複習紀錄優化
FSRS」，以 grid search 擬合個人間隔倍率（0.5–2.0）最小化
回憶 log loss。需 50+ 筆紀錄且優於預設才採用。桌面版
由設定/備份套用同一倍率。

## [3.10.39] - 2026-12-29

Sheet clipping fix (real-device report). The practice-mode
sheet's scope-chip row was compressed to 2px and sliced off:
sheet cards are height-capped flex columns and flex items
shrink by default, while .modes' legacy overflow-y:hidden
zeroed its automatic minimum size. No direct sheet child
shrinks now (generalising the v3.10.6 More-menu fix); the
sheet scrolls instead. Every sheet re-measured headlessly
at three viewports, plus a tall-content stress pass.
裁切修復（真機回報）。練習模式 sheet 的範圍選擇列被壓成
2px 切掉：sheet 是限高 flex column、子元素預設可壓縮，
而 .modes 舊的 overflow-y:hidden 讓自動最小高度歸零。
現在 sheet 直接子元素一律不壓縮（v3.10.6 More 修法
一般化），改由 sheet 捲動。所有 sheet 以三種視窗尺寸
headless 逐一量測，並做長內容壓力測試。

## [3.10.38] - 2026-12-29

Audit pass. The due forecast is computed only for the
Statistics page, not on every dashboard refresh (one less
full-deck pass at 20,000 cards); workflow YAML, icon,
contrast and reduced-motion checks re-verified. No feature
or data change.
全面檢查。到期預測只在統計頁計算，不再每次 dashboard
刷新都跑（20,000 張牌組少一趟全掃描）；workflow YAML、
圖示、對比與 reduced-motion 檢查重新驗證。無功能或
資料變更。

## [3.10.37] - 2026-12-29

Due forecast. The Statistics page gains a next-14-days due
chart (mobile + desktop): overdue folds into today, new and
junk-due cards excluded; works under SM-2 and FSRS alike.
到期預測。統計頁新增未來 14 天到期圖（行動版＋桌面版）：
逾期併入今天，新卡與異常到期日不計；SM-2 與 FSRS 皆適用。

## [3.10.36] - 2026-12-29

Desktop image occlusion. The {{occ:...}} covers now paint
opaquely onto the question image on desktop too (panel fill,
accent outline, same as mobile), hidden until reveal and
removed on the revealed re-render; without Pillow, Tk
PhotoImage.put still fills the rectangle. The occlusion
syntax/label no longer renders as prompt text on desktop.
桌面圖片遮擋。{{occ:...}} 覆蓋層在桌面版也會不透明地
畫在題目圖片上（panel 填色、accent 外框，與行動版一致），
揭曉前遮住、揭曉重繪時移除；無 Pillow 時以 Tk
PhotoImage.put 填滿矩形。遮擋語法／標籤不再以題面文字
顯示於桌面版。

## [3.10.35] - 2026-12-29

Paste-text auto-split. Paste notes and CardMark splits
them into cards locally (term - definition lines, Q:/A:
blocks, **bold** cloze), preview first, import as a new
deck (mobile More sheet; CLI --split-text). No network,
no API.
貼上文字切卡。貼上筆記本地自動切卡（詞彙 - 定義行、
Q:/A: 區塊、**粗體** 填空），先預覽再匯入新牌組
（行動版「更多」sheet；CLI --split-text）。不連網、
不用 API。

## [3.10.34] - 2026-12-29

Image occlusion. {{occ:x,y,w,h:label}} percent rectangles
over a question image stay covered until reveal (mobile);
labels become the answer when no A: line exists; syntax
round-trips in decks/backups/share packs and is excluded
from cloze. Desktop strips the syntax from display (no
overlay yet).
圖片遮擋。{{occ:x,y,w,h:標籤}} 百分比矩形在揭曉前遮住
題目圖片（行動版）；無 A: 時標籤即答案；語法在牌組／
備份／分享包完整保留且不算 cloze。桌面顯示時移除語法
（尚無覆蓋層）。

## [3.10.33] - 2026-12-29

FSRS scheduler. Optional FSRS-4.5 scheduling (published
default weights, desired retention 80-97%, default 90%)
alongside SM-2 on desktop, mobile and CLI
(--scheduler/--retention); switch in the daily-goal
sheet/dialog. Old records seed stability/difficulty from
their SM-2 interval/ease; interval/ease/reps/due stay
maintained under FSRS, so switching back loses nothing.
SM-2 remains the default; backups carry the setting.
FSRS 排程。新增可選 FSRS-4.5 排程（公開預設權重、目標
保留率 80–97%、預設 90%），桌面、行動與 CLI
（--scheduler/--retention）皆支援，在每日目標
sheet／對話框切換。舊紀錄由 SM-2 interval/ease 推估
stability/difficulty；FSRS 下 interval/ease/reps/due
持續維護，切回 SM-2 不遺失進度。預設仍為 SM-2；
備份會帶著設定。

## [3.10.32] - 2026-12-29

AA test blind spot fixed; no screen colour change, no
feature or data change. The v3.10.31 contrast test only
parsed the first :root block, but a later override layer
(style.css:1465/1471) sets the effective values (light
--faint #66676d, --orange #8a6535; night --faint
#a7a7b0), so the test measured shadowed values and the
desktop tokens matched those instead of the effective
ones. The AA test now applies every :root layer in
source order, includes --red-ink/--green-ink/
--orange-ink/--teal-ink, and the desktop faint aligns with the mobile effective
value (desktop orange stays its desaturated #84673e
variant, saturation < 0.55, stated in the test); the
shadowed first-layer values are updated to match, so
nothing on screen changes. Effective values clear
4.5:1 on bg/panel/badge in both themes (minimum
4.58:1). User real-device check still pending.
AA 測試盲點修正版，畫面顏色不變、功能與資料零改動。
v3.10.31 對比測試只解析第一個 :root，但後段覆寫層
（style.css:1465/1471）才是有效值（淺色 --faint
#66676d、--orange #8a6535；夜間 --faint #a7a7b0），
測試測的是被覆寫的值，桌面 token 也對齊錯對象。
現在 AA 測試依序套用全部 :root 層取有效值，納入
--red-ink/--green-ink/--orange-ink/--teal-ink，桌面 faint 與行動有效值對齊（桌面 orange 保留低飽和
#84673e 變體、飽和度 <0.55，測試明說差異），被覆寫的第一層值
一併更新一致，畫面無任何變化。有效值兩主題在
bg/panel/badge 皆達 4.5:1（最低 4.58:1）。真機抽查
仍待使用者。

## [3.10.31] - 2026-12-29

Light-theme contrast; presentation tokens only, no
feature or data change. Light --orange (#a9824f) was
3.27:1 on the panel and light --faint (#76777c) was
4.47:1 on white / 4.17:1 on panel / 3.89:1 on badge,
both below WCAG AA 4.5:1 for normal text. --faint is
deepened to #6b6c71 (still lighter than --muted) and
the four grade colours are deepened in-hue (red
#a15651, orange #84673e, green #4b755b, teal #5d6d81)
so every text token clears 4.5:1 on bg, panel and
badge in both themes; desktop theme tokens synced.
Regression test asserts fg/muted/faint and all four
grade colours on bg/panel/badge in both themes.
User real-device check still pending.
淺色主題對比版，只動表現層 token、功能與資料零改動。
淺色 --orange（#a9824f）在 panel 上僅 3.27:1，淺色
--faint（#76777c）白底 4.47:1、panel 4.17:1、badge
3.89:1，皆未達 WCAG AA 一般文字 4.5:1。--faint 加深
為 #6b6c71（仍淺於 --muted），四評分色同色相加深
（red #a15651、orange #84673e、green #4b755b、teal
#5d6d81），兩主題全部文字 token 在 bg/panel/badge
皆達 4.5:1；桌面主題 token 同步。回歸測試逐一斷言
兩主題 fg/muted/faint 與四評分色在 bg/panel/badge
的對比。真機抽查仍待使用者。

## [3.10.30] - 2026-12-29

Reduced-motion animation coverage; presentation layer
only, no feature or data change. .blocks-block.pop and
.match-tile.wrong set animation at higher specificity
than the .blocks-block / .match-tile animation:none
rules, so the pop and shake still ran under
prefers-reduced-motion. Both are now covered at matching
specificity, with a regression test asserting every
animation selector in style.css is covered by a
reduced-motion animation:none rule of at least equal
specificity. User real-device check still pending.
減少動態動畫覆蓋版，只動表現層、功能與資料零改動。
.blocks-block.pop 與 .match-tile.wrong 的 animation
特異性高於 .blocks-block / .match-tile 的
animation:none 規則，導致 prefers-reduced-motion 下
pop 與 shake 仍會播放。現在兩者都以相同特異性覆蓋，
回歸測試逐一斷言 style.css 每個 animation 選擇器都
有特異性不低於它的 reduced-motion animation:none
規則覆蓋。真機抽查仍待使用者。

## [3.10.29] - 2026-12-29

Glass fallback alignment; presentation layer only, no
feature or data change. The v3.10.28 @supports
backdrop-filter fallback missed .confirm-card,
.shortcuts-card, .plan-card-sheet, .share-card-sheet
and .cover-card-sheet (all background:var(--glass)),
and prefers-reduced-transparency only solidified
.sheet-card. Every var(--glass) surface now falls back
to the solid panel in both cases, with a regression
test asserting each glass selector appears in both
lists. User real-device check still pending.
玻璃 fallback 對齊版，只動表現層、功能與資料零改動。
v3.10.28 的 @supports backdrop-filter fallback 漏了
.confirm-card、.shortcuts-card、.plan-card-sheet、
.share-card-sheet 與 .cover-card-sheet（皆為
background:var(--glass)），prefers-reduced-transparency
也只固化 .sheet-card。現在全部 var(--glass) 表面在
兩種情況下都改實色 panel，回歸測試逐一斷言每個
glass 選擇器都在兩份清單內。真機抽查仍待使用者。

## [3.10.28] - 2026-12-29

iOS fluid-spec audit pass; presentation layer only, no
feature or data change. Sheet/modal entry-exit, segmented
indicator, switch spring, button press scale, glass
blur(24px) saturate(160%), safe-area and the unified SVG
icon set were re-checked at spec. Two real gaps fixed:
engines without backdrop-filter now fall back to the
solid panel surface instead of translucent glass with no
blur separation, and the stats ring plus learn pips no
longer animate under prefers-reduced-motion (the plan
ring already did not). User real-device check still
pending.
iOS 絲滑規格全域檢查版，只動表現層、功能與資料零改動。
Sheet/modal 進退場、segmented 指示器、switch 彈簧、
按鈕按壓 scale、glass blur(24px) saturate(160%)、
safe-area 與統一 SVG 圖示逐一檢查皆在規格內。修兩個
真缺口：不支援 backdrop-filter 的引擎改用實色 panel
表面，不再是無模糊分離的半透明玻璃；stats 進度環與
learn pips 在 prefers-reduced-motion 下不再動畫
（plan 環原本已覆蓋）。真機抽查仍待使用者。

## [3.10.27] - 2026-12-29

Workflow maintenance only; no app behaviour change.
GitHub Actions upgraded off the deprecated Node 20
action runtime: checkout v7, setup-node v7, setup-java
v6, upload-artifact v7, setup-python v7 and
action-gh-release v3 (latest stable majors, verified
against each action's releases). AAB dispatch evidence
landed (Build Play Store AAB run #1 succeeded), so the
stale "AAB still owed" release-notes wording is retired.
EXE size verified unchanged: 23,759,610 bytes
(23.76 MB / 22.66 MiB) for v3.10.26, identical across
v3.10.19-v3.10.26 — packaging contents did not change.
User real-device check still pending.
Workflow 維護版，應用行為零改動。GitHub Actions 升級
離開已棄用的 Node 20 action runtime：checkout v7、
setup-node v7、setup-java v6、upload-artifact v7、
setup-python v7、action-gh-release v3（皆查證為最新
穩定 major）。AAB dispatch 證據已落地（Build Play
Store AAB run #1 成功），移除過時的「AAB 仍欠」
release notes 字句。EXE 體積查證未變：v3.10.26 為
23,759,610 bytes（23.76 MB／22.66 MiB），
v3.10.19–v3.10.26 皆相同，打包內容無改。
真機抽查仍待使用者。

## [3.10.26] - 2026-12-29

Text-glyph icons retired. Theme sun/moon, favourite star
(filled when on, outline when off), next arrow, deck/mode
chevrons, back/more/add, haptics tick and the starred /
mistakes banners are unified inline SVG (viewBox 24,
stroke 1.9, round caps, currentColor) instead of
font-dependent glyphs that rendered at inconsistent
sizes and baselines. Copy-layer emoji and toast prefixes
are unchanged. Only the Show-answer button reveals;
tapping the card does nothing and does not wobble.
文字字形圖示退場。主題太陽/月亮、收藏星號（開啟填滿、
關閉描邊）、下一題箭頭、牌組/模式 chevron、返回/更多/
新增、觸感勾選與收藏/錯題 banner 全改統一 inline SVG
（viewBox 24、stroke 1.9、round、currentColor），不再
依賴各字體大小與基線不一的字形。文案層 emoji 與 toast
前綴不動。只有「顯示答案」按鈕顯示答案，點字卡本身
不顯示、不搖晃。

## [3.10.25] - 2026-12-29

Shuffle switch visible again, safe-area completed, and the
elementFromPoint hit-test real-browser proof landed. The
shuffle toggle is a switch, not a scope chip: the sliding
segmented indicator only tracks .mode.scope, so .mode.on's
transparent background left shuffle-on text accent-fg on
transparent (white by day, black at night — invisible).
Non-scope .on now keeps the solid accent pill. Body
safe-area covers top/left/right (viewport-fit=cover), the
toast clears the home indicator, dashboard/stats/meta
numbers are tabular, the sheet card no longer stacks a
second backdrop blur over the scrim's, and
prefers-reduced-transparency falls back to a solid
surface. tests/hit_test.mjs drives headless Chrome over
CDP: during the closing fade elementFromPoint hits the
closing deck-sheet itself (taps intercepted), after the
exit it hits the header behind it (released) — proof:
{"opened":true,"closing":true,"duringId":"deck-sheet",
"afterId":"header-actions","hiddenAfter":true}. Still
owed: AAB dispatch evidence and the user's real-device
check. Only the Show-answer button reveals; tapping the
card does nothing and does not wobble.
洗牌開關恢復可見、safe-area 補齊、elementFromPoint
hit-test 真瀏覽器證據落地。洗牌是開關不是 scope chip：
滑動指示器只追 .mode.scope，.mode.on 透明底讓洗牌開啟
文字變成透明底上的 accent-fg（白天白字、夜間黑字，
看不見）；非 scope 的 .on 改保留實色 accent 膠囊。
body safe-area 補上/左/右（viewport-fit=cover）、toast
避開 home indicator、dashboard/stats/meta 等寬數字、
sheet 卡不再疊第二層毛玻璃、prefers-reduced-transparency
實色回退。tests/hit_test.mjs 以 CDP 驅動 headless Chrome：
closing 淡出期間 elementFromPoint 命中 closing 中的
deck-sheet 本身（點擊被攔截），離場後命中後方 header
（放行）。仍欠：AAB dispatch 證據、使用者真機抽查。
只有「顯示答案」按鈕顯示答案，點字卡本身不顯示、
不晃動。

## [3.10.24] - 2026-12-29

Real-device report fix: the Show-answer white pill had
a grey gradient band across its top edge at night.
Root cause: the flashcard is position:relative (swipe
transform) with the elev-3 shadow (0 16px 34px,
rgba(0,0,0,.55) at night), so the card and its shadow
paint above the unpositioned button below it and the
shadow fell across the button's top edge. The reveal /
grades / MC / typed rows below the card are now
position:relative with z-index:1, painting above the
card shadow; the pill is clean solid white top to
bottom. The practice-mode row and the Add-card pill
were pixel-checked on the same screenshot and had no
such band (no positioned shadowed surface above them).
Night palette unchanged. Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence,
and the user's real-device check. Only the Show-answer
button reveals; tapping the card does nothing and does
not wobble.
真機回報修正：夜間「顯示答案」白按鈕上緣有一層灰色
漸層。根源是字卡為 position:relative（滑動 transform）
且帶 elev-3 陰影（0 16px 34px，夜間 rgba(0,0,0,.55)），
卡片與其陰影繪製在下方未定位按鈕之上，陰影落在按鈕
上緣。卡片下方的顯示答案／評分／選擇題／打字列改為
position:relative 加 z-index:1，繪製在卡片陰影之上；
按鈕上下緣一致、純白乾淨。同一張截圖像素檢查練習
模式列與「新增卡」按鈕無此漸層（上方無定位陰影面）。
夜間色票未改。仍欠：elementFromPoint hit-test 真
瀏覽器證據、AAB dispatch 證據、使用者真機抽查。
只有「顯示答案」按鈕顯示答案，點字卡本身不顯示、
不晃動。

## [3.10.23] - 2026-12-29

Night sweep, final round (reminder/toast prefixes,
import rollback, per-tab assessment lock, duplicate
delete, partial-damage disclosure, deck-delete merge,
share-pack truncation, desktop settings honesty).
Mobile: desktop study-plan reminders and the colourful
mobile toast prefixes (locked/goal/shuffle) are plain
text like the rest of the UI; an import or backup
overwrite whose write fails rolls the in-memory state
back instead of leaving the overwrite to land on the
next save; the cross-tab assessment lock is per-tab,
so one tab finishing cannot unlock another tab's exam;
deleting one of several identical cards removes exactly
one copy; partial damage found while healing saved data
is counted, the original is quarantined, and the loss is
disclosed instead of silently overwritten; a locally
deleted deck no longer resurrects through a cross-tab
merge, and stale folder/cover references are pruned;
share packs disclose cards dropped over the limit (and
invalid entries) on export and import. Desktop:
settings save failures no longer flash success for
plan/goal/cover/folder/backup/bests and stay dirty for
retry; the settings merge base is the value actually
written; a CSV import writes the previewed snapshot,
not a re-read file. Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence, and
the user's real-device check. Only the Show-answer
button reveals; tapping the card does nothing and does
not wobble.
夜間續掃最後一輪（提醒／toast 前綴、匯入回滾、
per-tab 評量鎖、重複卡刪除、部分損壞揭露、刪牌組
合併、分享包截斷、桌面 settings 誠實回報）。
Mobile：桌面學習計畫提醒與 mobile 彩色 toast 前綴
（鎖定／目標／洗牌）改為純文字，與整體 UI 一致；
匯入或備份覆寫寫入失敗時回滾記憶體狀態，不再讓
覆寫在下一次存檔偷偷落盤；跨分頁評量鎖改為
per-tab，一個分頁結束不會解鎖另一分頁的考試；
刪除多張相同卡中的一張只刪恰好一筆；heal 存檔
發現部分損壞時計數、隔離原文並揭露遺失，不再
無聲覆寫；本地刪除的牌組不再經跨分頁合併復活，
殘留的資料夾／封面參照一併修剪；分享包在匯出與
匯入時揭露超過上限被截斷（及無效）的卡片。
桌面：學習計畫／每日目標／封面／資料夾／備份／
最佳成績的 settings 存檔失敗不再閃成功訊息，並
保持 dirty 待重試；settings 合併 base 改為實際
寫入的值；CSV 匯入寫入預覽快照，不再重讀檔案。
仍欠：elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」
按鈕顯示答案，點字卡本身不顯示、不晃動。

## [3.10.22] - 2026-12-29

Night sweep continued (cross-tab merge alias, remote
lock answer paths, offline shell takeover, desktop
assessment entries, backup parity, icons checked one
by one). Mobile: a cross-tab merge rebinds the card
list to the merged active deck so a later save can no
longer overwrite that deck with another deck's cards
or resurrect a stale edit; multiple-choice, typed and
written-test answering (and their feedback commits)
respect a remote assessment lock instead of revealing
answers during another tab's exam, and the MC lock
now spans the whole session including the feedback
pause; a service-worker update whose shell is
incomplete fails installation so the previous complete
shell keeps serving offline; a custom hint that
contains the answer is no longer shown verbatim in
MC/exam, and favourite toggles flush before their
success toast. Desktop: folder practice, mode/start/
shuffle/star/mistake/today/MC/Learn/typed/Test/exam
entries and Quizlet import respect the assessment
lock instead of silently abandoning a round (pending
MC feedback is settled first); tag/hint hiding ignores
punctuation so "#paris" cannot leak "Paris." (CLI drill
included); external stats merges keep local deletions
deleted; backup overwrite keeps the half (stats or
daily) the backup does not carry; an empty CLI export
refuses instead of overwriting the output file; cloze
cards keep their {{...}} form through share-pack
import; check dialog, backup bests and BOM settings
are guarded. Still owed: elementFromPoint hit-test
real-browser proof, AAB dispatch evidence, and the
user's real-device check. Only the Show-answer button
reveals; tapping the card does nothing and does not
wobble.
夜間續掃（跨分頁合併別名、遠端鎖作答路徑、離線
shell 接管、桌面考試入口、備份對齊、圖示逐一
核對）。Mobile：跨分頁合併後卡片清單重綁到合併後
的 active deck，之後的存檔不再把別的牌組卡片覆寫
進來或復活 stale 編輯；選擇題、打字與測驗書寫
作答（及其 feedback commit）遵守遠端考試鎖，不再
在另一分頁考試時顯示答案，MC 鎖定涵蓋整個 session
含 feedback 暫停；service worker 更新若 shell 不
完整就安裝失敗，由舊的完整 shell 繼續離線服務；
含答案的自訂 hint 不再於 MC／考試原文顯示，收藏
切換先 flush 才顯示成功 toast。桌面：資料夾練習、
模式／開始／shuffle／星號／錯題／今日／MC／Learn／
打字／Test／考試入口與 Quizlet 匯入遵守考試鎖，
不再無聲中止回合（pending MC feedback 先結算）；
tag／hint 隱藏忽略標點，「#paris」不再洩漏
「Paris.」（含 CLI drill）；外部 stats 合併保留本機
刪除；備份 overwrite 保留備份未攜帶的那一半
（stats 或 daily）；空的 CLI 匯出直接拒絕、不覆寫
輸出檔；cloze 卡經分享包匯入保留 {{...}} 形式；
check 對話框、備份最佳成績與 BOM settings 一併
守衛。仍欠：elementFromPoint hit-test 真瀏覽器
證據、AAB dispatch 證據、使用者真機抽查。只有
「顯示答案」按鈕顯示答案，點字卡本身不顯示、不晃動。

## [3.10.21] - 2026-12-29

Night sweep continued (reminder copy prefixes,
save-failure honesty, offline shell atomicity, icons
checked one by one). Mobile: study-plan reminder copy
no longer carries emoji prefixes in either language
(the plan card, toast and notification now read as
plain text like the rest of the UI); adding, editing
or deleting a card (sheet save, single delete and
browser bulk delete/tag/favourite), the daily goal,
deck cover, study plan and folder save/delete now
flush synchronously and report a storage failure
instead of a false success toast, keeping the change
in memory with a retry scheduled; the service worker
precache is atomic — a failed asset is filled from
the previous cache when possible, otherwise the new
worker does not take over, activation only deletes
the old shell once the whole new shell is present,
and fetches are served from this version's cache
only, so a partial precache can never mix shell
files from two versions. Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence,
and the user's real-device check. Only the
Show-answer button reveals; tapping the card does
nothing and does not wobble.
夜間續掃（提醒文案前綴、存檔失敗誠實回報、離線
shell 原子性、圖示逐一核對）。Mobile：學習計畫
提醒文案中英都不再帶 Emoji 前綴（計畫卡、toast
與通知改為與其他 UI 一致的純文字）；新增、編輯、
刪除卡（sheet 儲存、單張刪除、瀏覽器批次刪除／
標籤／星號）、每日目標、牌組封面、學習計畫與
資料夾儲存／刪除現在同步 flush，儲存失敗時回報
失敗而非假裝成功，變更保留在記憶體並排程重試；
service worker precache 改為原子性——失敗的 asset
先從舊 cache 補齊，補不齊新 worker 就不接管，
activate 只有在新 shell 完整時才刪舊 shell，
fetch 只從本版 cache 供應，部分 precache 不再把
兩個版本的 shell 檔案混在一起。仍欠：
elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」
按鈕顯示答案，點字卡本身不顯示、不晃動。

## [3.10.20] - 2026-12-29

Night sweep continued (remote-lock answer purge,
pending-merge deletions, desktop progress safety,
import header guard, icons checked one by one).
Mobile: a remote assessment lock now also purges the
finished-exam missed list, the test report and answered
multiple-choice feedback instead of leaving answers on
screen for another tab's exam; start-today, keyboard
scope cycling, again and the sample deck respect the
remote lock; pending cross-tab merges keep local folder
deletions, un-stars and undo reductions instead of
resurrecting them, and a card edited on both sides
(answer here, hint there) merges into one card.
Desktop: a failed stats flush during reload no longer
poisons the merge base with local progress (the next
save could roll it back), edit-card progress migration
compares real right+wrong strength, backups always
carry the current question/answer for re-keying,
scope/tag/photo entry points respect the assessment
lock instead of silently ending an exam, and a first
import row that is really a q/a card is no longer
eaten as a header. Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence,
and the user's real-device check. Only the
Show-answer button reveals; tapping the card does
nothing and does not wobble.
夜間續掃（遠端鎖定答案清除、pending 合併刪除、
桌面進度安全、匯入表頭守衛、圖示逐一核對）。
Mobile：遠端測驗鎖定現在也會清除考試完成錯題
清單、測驗報告與已答選擇題 feedback，不再把答案
留在畫面上給另一分頁考試看；今日開始、鍵盤切
scope、再來一次與範例牌組遵守遠端鎖定；pending
跨分頁合併保留本地資料夾刪除、取消星號與 undo
減少，不再復活，兩邊同改一張卡（這邊改答案、
那邊改 hint）合併成一張。桌面：reload 時 stats
flush 失敗不再把合併 base 污染成本地進度（下次
存檔可能回滾），編輯卡進度遷移以真實 right+wrong
強度比較，備份一律帶現行 question/answer 供
re-key，scope/tag/照片入口遵守測驗鎖定、不再靜默
中止考試，首列真的是 q/a 卡時不再被當表頭吃掉。
仍欠：elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」
按鈕顯示答案，點字卡本身不顯示、不晃動。

## [3.10.19] - 2026-12-29

Night sweep continued (desktop edit-form stale fields,
photo batch retry duplicates, icons checked one by
one). Desktop: the edit-card form now saves against a
base snapshot — fields the user did not touch (hint and
tags included) keep whatever another instance or a sync
folder changed in the deck file while the form was
open, instead of the stale form overwriting them; if
the card itself was changed or deleted underneath, the
save stops with an error and the form stays open.
Photo batches are all-or-nothing: every image is copied
first and the cards land in the deck in one write, so a
failure mid-batch leaves no partial cards and retrying
cannot duplicate the earlier ones (copied assets are
cleaned up on failure). Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence, and
the user's real-device check. Only the Show-answer
button reveals; tapping the card does nothing.
夜間續掃（桌面編輯表單 stale 欄位、照片批次重試
重複、圖示逐一核對）。桌面：編輯卡表單改以 base
快照儲存——使用者沒碰的欄位（含 hint 與 tags）保留
表單開啟期間另一實例或同步資料夾改過的牌組內容，
不再被 stale 表單覆寫；卡片本身已被改掉或刪除時
儲存中止並報錯、表單保持開啟。照片批次改為全有
全無：先複製全部圖片、卡片一次寫入牌組，中途
失敗不留部分卡片、重試不會重複前幾張（失敗時
已複製的 asset 會清理）。仍欠：elementFromPoint
hit-test 真瀏覽器證據、AAB dispatch 證據、使用者
真機抽查。只有「顯示答案」按鈕顯示答案，點字卡
本身不顯示、不晃動。

## [3.10.18] - 2026-12-29

Night sweep continued (delete wording completed,
scope/shuffle remote-lock guards, lock-expiry refresh,
desktop close-save failure keeps the window, bulk
rewrite re-checks files before writing, icons checked
one by one). Delete confirmations (mobile + desktop,
English + Chinese) now say exactly what happens: the
card leaves its deck and cannot be undone, while its
learning-progress record is kept, so re-adding the same
card restores its schedule; folder deletion already
kept decks and progress and still says so. Mobile:
scope chips, starred/mistakes practice and shuffle now
respect a remote assessment lock instead of restarting
the queue mid-exam in another tab, and a remote lock
schedules its own expiry refresh so rows re-enable when
the TTL lapses without needing a tap. Desktop: closing
with a failed final save keeps the window open with the
save-failed notice instead of destroying unsaved
progress, and bulk delete/tag re-reads each deck file
right before writing it, aborting as a partial change
if another instance edited it in between. Still owed:
elementFromPoint hit-test real-browser proof, AAB
dispatch evidence, and the user's real-device check.
Only the Show-answer button reveals; tapping the card
does nothing.
夜間續掃（刪除措辭補齊、scope/shuffle remote lock
guard、lock 到期自動刷新、桌面關閉存檔失敗留窗、
批次改寫寫入前重查檔案、圖示逐一核對）。刪除確認
（mobile＋桌面、中英）現在明說實際結果：卡片離開
牌組且無法復原，學習進度紀錄保留，重新加入同一張
卡可恢復排程；刪除資料夾原本就保留牌組與進度，
措辭維持明說。Mobile：scope chips、星號/錯題練習
與 shuffle 現在遵守 remote assessment lock，不再在
另一分頁考試中重啟 queue；remote lock 會排自己的
到期刷新，TTL 到期時不用點按就重新啟用。桌面：
關閉時最後存檔失敗會留窗並顯示存檔失敗提示，不再
銷毀未存進度；批次刪除/標籤在寫入每個牌組檔前
重讀核對，期間被另一實例改過就以 partial 中止。
仍欠：elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」
按鈕顯示答案，點字卡本身不顯示、不晃動。

## [3.10.17] - 2026-12-29

Night sweep continued (Learn/MC assessment lock,
folder/cover/study-plan per-field three-way merge,
desktop external-change conflicts, GBK import warning,
export symlink fail-closed, icons checked one by one;
older changelog entries re-aligned between English and
Chinese). Mobile: Learn and MC rounds now join the
assessment lock locally and across tabs, so search, the
card browser, edit, export, backup, share, print and
Quizlet preview cannot leak answers mid-round; a remote
lock purges revealed answers and closes games/edit
sheets; folder, cover and study-plan forms apply only
fields the user changed, and cross-tab sync merges
folders/covers/plan per id and per field instead of
whole objects; pending local deck edits survive a
cross-tab sync; destructive confirmations re-check the
lock and resolve by card id. Desktop: stats/settings
writes detect external changes (another instance or a
sync folder) and merge instead of silently overwriting,
closing no longer force-saves stale state, GBK-encoded
imports are recognised with a preview warning instead
of landing as Big5 mojibake, CSV import shows a preview
before writing, and export protection fails closed when
a path cannot be resolved (symlink loops included).
Still owed: elementFromPoint hit-test real-browser
proof, AAB dispatch evidence, and the user's
real-device check. Only the Show-answer button
reveals; tapping the card does nothing.
夜間續掃（Learn/MC assessment lock、folder/cover/
學習計畫逐欄三方合併、桌面外部變更衝突、GBK 匯入
警告、匯出 symlink fail-closed、圖示逐一核對；舊版
更新日誌中英範圍對齊）。Mobile：Learn 與 MC 回合
納入 assessment lock（本分頁與跨分頁），搜尋、卡片
瀏覽、編輯、匯出、備份、分享、列印、Quizlet 預覽
不能在回合中洩答；遠端 lock 會清除已顯示答案並關閉
遊戲/編輯表單；資料夾、封面、學習計畫表單只套用
使用者改過的欄位，跨分頁 sync 以 id 與逐欄合併
folders/covers/計畫而非整包；pending 的本機牌組
編輯在跨分頁 sync 後保留；破壞性確認會重查 lock 並
以 card id 解析。桌面：stats/settings 寫入偵測外部
變更（另一實例或同步資料夾）並合併，不再靜默覆寫；
關閉不再強制存 stale 狀態；GBK 編碼匯入會辨識並在
預覽警告，不再以 Big5 亂碼落地；CSV 匯入寫入前先
預覽；匯出保護在路徑無法解析（包含 symlink loop）
時 fail-closed。仍欠：elementFromPoint hit-test
真瀏覽器證據、AAB dispatch 證據、使用者真機抽查。
只有「顯示答案」按鈕顯示答案，點字卡本身不顯示、
不晃動。

## [3.10.16] - 2026-12-29

Night sweep continued (stale-form conflicts, backup
missing-field semantics, cross-tab settings three-way
merge, desktop Big5 write-back migration, icons checked
one by one). Mobile: a backup missing stats/daily no
longer erases local progress on overwrite (present-but-
empty still clears), junk settings fields are dropped
instead of coerced over local values, and replacing
decks without folders/covers clears the old ones instead
of re-attaching them to reused deck ids. Cross-tab sync
now three-way merges settings/folders/covers/study plan/
active deck against the last-saved base, a deck deleted
in the other tab is not resurrected by a pending write,
and pending detection also covers quota-failed writes.
Stale forms: editing a card applies only fields the user
changed (the other tab's hint/tags survive), a vanished
target keeps the form open instead of discarding input,
add-card writes to the deck it was opened from, delete
confirmations resolve by card id and report the real
count, and goal/plan/folder/cover sheets no longer
revert remote changes they never touched. Tags or hints
containing the expected answer are hidden before reveal
(reverse-aware), matching desktop. Desktop: import
decoding recognises BOM-less UTF-16/32 instead of
importing NUL mojibake, a Big5/UTF-16 example copy is no
longer mistaken for a writable UTF-8 deck, CSV export
carries a UTF-8 BOM for Taiwan Excel, atomic writes keep
the file's newline style and fsync the directory, and
the assessment lock now also covers export/print/share/
backup/import/load/games/mode/new-card entry points.
Still owed: elementFromPoint hit-test real-browser
proof, AAB dispatch evidence, and the user's
real-device check. Only the Show-answer button
reveals; tapping the card does nothing.
夜間續掃（stale 表單衝突、備份缺欄位語意、跨分頁
settings 三方合併、桌面 Big5 寫回遷移、圖示逐一
核對）。Mobile：備份缺 stats/daily 時 overwrite 不再
清空本機進度（欄位存在但為空仍清空）；settings 損壞
子欄改為丟棄而非 coerce 覆蓋本機值；取代牌組但備份
缺 folders/covers 時清空舊的，不再誤掛到重用 id 的
新牌組。跨分頁 sync 以 last-saved 為 base 三方合併
settings/folders/covers/學習計畫/active deck；另一
分頁刪除的牌組不被 pending write 復活；pending 偵測
涵蓋 quota 失敗的寫入。Stale 表單：編輯卡只套用
使用者改過的欄位（另一分頁的 hint/tags 保留）；目標
消失時表單保持開啟不丟輸入；新增卡寫入開啟時的
牌組；刪除確認以 card id 解析並回報實際張數；目標/
計畫/資料夾/封面表單不再 revert 沒碰過的遠端變更。
含預期答案的 tag/hint 在顯示答案前隱藏（反向感知），
與桌面一致。桌面：匯入解碼辨識無 BOM 的 UTF-16/32，
不再匯入 NUL 亂碼；Big5/UTF-16 範例副本不再被誤認
為可寫的 UTF-8 牌組；CSV 匯出加 UTF-8 BOM 供台灣
Excel；atomic 寫入保留換行風格並 fsync 目錄；
assessment lock 涵蓋匯出/列印/分享/備份/匯入/載入/
遊戲/模式/新增卡入口。仍欠：elementFromPoint
hit-test 真瀏覽器證據、AAB dispatch 證據、使用者
真機抽查。只有「顯示答案」按鈕顯示答案，點字卡
本身不顯示、不晃動。

## [3.10.15] - 2026-12-29

Night sweep continued (iOS/PWA gaps, desktop + mobile
re-scan, icons checked one by one). iOS: 180px
apple-touch-icon, apple-mobile-web-app capable/title/
status-bar meta, and a padded maskable manifest icon
(the full-bleed icon would crop the cat/cards).
Desktop: assessment lock now covers search, browser,
edit and delete (answers were readable mid-exam and a
jump silently aborted it); reverse direction locks once
a round starts or after reveal; an empty-shell backup
can no longer overwrite progress; corrupt settings are
backed up before any overwrite; a pending MC feedback
commit is flushed on theme rebuild, exam expiry and
close instead of dropped/unlocked; materializing a
built-in example keeps the other examples and never
hijacks a same-named user deck; browser selection is
kept by card id and bulk actions flush the search
debounce; exports cannot overwrite a loaded deck,
settings or stats, and empty exports are refused;
photo batches pre-validate every source; import,
backup, share and Quizlet files decode Big5/UTF-16;
a 2-column question,answer first row is a card, not a
header; long filenames truncate by UTF-8 bytes.
Mobile: empty-backup overwrite blocked; backup
mode/shuffle/blocks/match bests export and restore;
assessment-lock TTL survives background timer
throttling; pending cross-tab sync keeps local-only
decks and bests; CSV/Markdown/Quizlet/share-pack import and backup restore flush
persistence and report failure instead of false success.
Still owed: elementFromPoint hit-test real-browser
proof, AAB dispatch evidence, and the user's
real-device check. Only the Show-answer button
reveals; tapping the card does nothing.
夜間續掃（iOS/PWA 缺口、桌面＋mobile 續掃、圖示逐一
核對）。iOS：180px apple-touch-icon、apple-mobile-web-app
capable/title/status-bar meta、留邊 maskable manifest
圖示（full-bleed 圖示會裁掉貓與卡片）。桌面：
assessment lock 涵蓋搜尋、瀏覽、編輯、刪除（原本
考試中可查答案、跳卡還會無聲中止考試）；反向在
回合開始或顯示答案後鎖定；空殼備份不能覆蓋進度；
損壞 settings 覆寫前先備份；MC 回饋 pending 結算在
換主題、考試到期、關閉前 flush，不再遺失或解鎖
重答；範例 materialize 保留其他範例、不冒用同名
使用者牌組；瀏覽選取依 card id、批次操作先 flush
搜尋 debounce；匯出不能覆寫已載入牌組、settings
或 stats，空匯出拒絕；照片批次先驗證全部來源；
匯入、備份、分享、Quizlet 檔案支援 Big5/UTF-16
解碼；2 欄 question,answer 第一列是卡片不是標題；
長檔名依 UTF-8 byte 截斷。Mobile：空備份覆蓋擋下；
備份 mode/shuffle/blocks/match 最佳成績匯出與還原；
assessment lock TTL 抗背景計時節流；pending 跨分頁
sync 保留本機獨有牌組與最佳成績；CSV／Markdown／
Quizlet／分享包匯入與備份還原都會 flush 持久化，
失敗會回報而非假成功。仍欠：
elementFromPoint hit-test 真瀏覽器證據、AAB dispatch
證據、使用者真機抽查。只有「顯示答案」按鈕顯示
答案，點字卡本身不顯示、不晃動。

## [3.10.14] - 2026-12-29

Night sweep continued (release-notes de-duplication,
import / backup / cross-tab / exam re-scan, icons checked
one by one). Release notes no longer duplicate: each
workflow section carries a per-version marker, and a
re-run (intermediate push + manual dispatch) that finds
its marker already in the release body appends nothing;
a stale intermediate run whose notes do not yet name the
tag version also appends nothing, so the APK/EXE section
appears exactly once with the current version's notes.
Mobile: a remote (other-tab) assessment lock now blocks
this tab's reveal/next/hint, mode entry, deck switching
and edit save; exam feedback pause cannot be skipped with
Next and a pending exam answer never carries into another
session or inflates its score; identical exam cards are
de-duplicated and exam reveal/self-grading is impossible;
new-deck Quizlet/CSV imports de-dupe within the file only
and get unique deck names; CSV cleaning keeps math
inequalities and quoted multi-line fields, entity decoding
is single-pass; share-pack names are display-safe.
Desktop: Shift+R slow-read before reveal reads the
question, never the hidden answer, and every speak-answer
caller is guarded by the revealed state; editing a card
migrates its SM-2/favorite progress to the new id; exam
selection de-dupes and verifies every card can build MC
options; answer-containing tags stay hidden before
reveal; an empty CLI import no longer overwrites output.
Still owed: elementFromPoint hit-test real-browser proof,
AAB dispatch evidence, and the user's real-device check.
Only the Show-answer button reveals; tapping the card does
nothing.
夜間續掃（release notes 防重複、匯入／備份／跨分頁／
考試續掃、圖示逐一核對）。Release notes 不再重複：
每個 workflow 段落帶版本 marker，重跑（中間 push＋
手動 dispatch）發現 marker 已在 release body 就不再
附加；notes 尚未寫到該 tag 版本的 stale 中間 run 也
不附加，APK／EXE 段落只出現一次且為當版內容。
Mobile：另一分頁的 assessment lock 現在也擋本分頁的
顯示答案／下一張／提示、模式入口、切牌組與編輯儲存；
考試 feedback 停頓不能用下一張跳過，待結算答案不會
帶到下一場灌分；相同考試卡去重，考試不能顯示答案
自評；新牌組 Quizlet／CSV 匯入只做檔案內去重並給
唯一牌組名；CSV 清理保留數學不等式與引號多行欄位，
entity 單次解碼；分享包名稱 display-safe。
桌面：未顯示答案時 Shift+R 慢讀題目、永不朗讀隱藏
答案，所有朗讀答案入口都以 revealed 狀態把關；編輯
卡片遷移 SM-2／星號進度到新 id；考試選題去重並逐卡
驗證可出 MC 選項；含答案的 tag 顯示答案前隱藏；
CLI 空匯入不再覆寫 output。
仍欠 elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據與使用者真機抽查。只有按「顯示答案」
才顯示答案，點字卡不顯示也不晃動。

## [3.10.13] - 2026-12-29

Night sweep continued (import / backup / cross-tab / exam,
icons checked one by one, workflow notes trimmed).
Desktop: bulk delete/tag preflights every deck file before
writing, and a mid-write failure reloads and reports how
many cards actually changed instead of claiming nothing
changed; corrupt-stats backups are written exclusively and
atomically (a dangling symlink at the backup name is never
followed), and rebuilding over a corrupt stats file stops
if the backup cannot be written; text-to-speech no longer
overlaps itself (a new reading stops the previous one) and
engine failures surface as unavailable instead of silence.
Mobile: backup merge remaps folders/covers onto renamed
decks; async import re-checks the assessment lock before
applying; cross-tab sync refreshes stale sheet content and
another tab cannot open answer-revealing modes during an
assessment; healState rescues legacy shapes; partial
backup summaries say what was dropped; session resume
window and cover radiogroup keyboard support fixed.
Still owed: elementFromPoint hit-test real-browser proof,
AAB dispatch evidence, and the user's real-device check.
Only the Show-answer button reveals; tapping the card does
nothing.
夜間續掃（匯入／備份／跨分頁／考試，圖示逐一核對，
workflow notes 清理）。桌面：批次刪除／標籤先預檢全部
牌組檔才寫入，寫入中途失敗會重載並回報實際改了幾張，
不再宣稱沒有改動；損壞 stats 備份改 exclusive 原子寫入
（備份名被 dangling symlink 佔用時不跟隨），備份寫不
進去時停止覆寫損壞原檔；朗讀不再重疊（新朗讀先停舊
的），引擎失敗會顯示無法朗讀不再靜默。Mobile：備份
合併把 folders/covers remap 到改名後牌組；async 匯入
套用前重查 assessment lock；跨分頁 sync 刷新 stale
sheet，考試期間另一分頁不能開看答案的模式；healState
救援 legacy 形狀；partial 備份摘要明說丟了什麼；
session resume 窗口與封面 radiogroup 鍵盤修復。
仍欠：elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」按鈕
顯示答案，點字卡本身不顯示、不晃動。

## [3.10.12] - 2026-12-28

Night error sweep (data / answer-bypass / interaction /
desktop / mobile, icons checked one by one). Desktop:
reloading decks inside the stats debounce window no longer
discards just-graded progress; the desktop stats flush now
goes through the core writer, so a corrupt/future-version
stats file is backed up before rebuild and in-memory records
are cleaned instead of failing every flush; backup restore
applies daily_goal and only the settings keys actually in
the backup (an old/mobile backup no longer resets theme,
language or reduce-motion); importing a file with zero
cards writes no empty deck; an import target occupied by a
dangling symlink is treated as taken instead of writing
outside the imported folder; desktop achievement badges
draw vector icons instead of colour emoji; the leading-
emoji stripper knows BMP symbols and no longer eats astral
CJK; unknown icon names fall back instead of crashing the
paint; junk Animator durations settle instead of spinning
forever; the printable hint marker is a plain label.
Mobile: cross-tab sync inside the save-coalescing window
merges pending progress instead of cancelling the local
write and losing a just-graded card; Esc closes the sheet
actually on top (focus-stack order) instead of a fixed
priority; the haptics switch toggles in place without
closing the More menu; long English sheet-action labels
wrap instead of overflowing the sheet; Ctrl+Z undo is
blocked inside MC/exam/learn/typed/test (it revealed the
answer and let an exam miss be re-answered) and while
typing; exam time-up inside the MC feedback pause commits
the answered question; backup merge drops stale
question/answer so edited cards keep their progress; share
packs clean bidi/control like other imports; empty states
use SVG icons; light deck covers get glyph contrast.
Still owed:
elementFromPoint hit-test real-browser proof,
AAB dispatch evidence, and the user's real-device check.
Only the Show-answer button reveals; tapping the card does
nothing.
夜間錯誤續掃（資料／答案繞過／互動／桌面／mobile，
圖示逐一核對）。桌面：stats debounce 期間 reload 牌組
不再丟失剛評分的進度；桌面 stats flush 改走 core
writer，損壞／未來版本 stats 檔重建前先備份、in-memory
紀錄先清理不再每 flush 失敗；備份還原套用 daily_goal，
且只套用備份中實際存在的設定鍵（舊／mobile 備份不再
重置主題、語言、減少動態）；匯入零卡檔案不再寫空牌組；
匯入目標被 dangling symlink 佔用時視為已佔用，不再寫到
imported 資料夾外；桌面成就徽章改向量圖示不再彩色
Emoji；leading-emoji 剝除認得 BMP 符號且不再誤刪 astral
漢字；未知圖示名 fallback 不再讓繪製崩潰；junk Animator
duration 會 settle 不再永遠轉；列印版提示標記改純文字。
Mobile：跨分頁 sync 在存檔 coalescing 窗口內合併待寫
進度，不再取消本地寫入丟失剛評分的卡；Esc 關實際最上層
sheet（focus stack 順序）不再固定優先序；觸感開關原地
切換不關 More 選單；英文 sheet-action 長標籤換行不再
橫向溢出；Ctrl+Z undo 在 MC/exam/learn/typed/test 內
封鎖（原本會顯示答案讓考試錯題重答）、打字時也不觸發；
考試時間到落在 MC feedback 停頓內會先結算已答題；備份
合併清除舊 question/answer，編輯卡後進度不脫鉤；分享包
與其他匯入一樣清 bidi/control；empty state 改 SVG 圖示；
淺色牌組封面圖示對比加強。還欠：elementFromPoint hit-test 真瀏覽器證據、AAB
dispatch 證據、使用者真機抽查。只有「顯示答案」按鈕
顯示答案，點字卡不反應。

## [3.10.11] - 2026-12-28

Residual colour-emoji icon prefixes removed: the write /
spell / dictation typed chips (mobile now leads with a
unified SVG pencil / speaker / headphones icon, desktop
keeps the plain label), the desktop folder title and
folder-started message, and the desktop image-only card
list fallback (now a plain "(image)" marker). Animator
comments corrected: the omega 11/T and Spring sub-step
changes landed in v3.10.9, not v3.10.10 as two comments
claimed. Toast/message decoration stays. Still owed:
elementFromPoint hit-test real-browser proof, AAB dispatch
evidence, and the user's real-device check. Only the
Show-answer button reveals; tapping the card does nothing.
殘留彩色 Emoji 圖示前綴清除：write／spell／dictation
typed chip（mobile 改統一 SVG 鉛筆／喇叭／耳機圖示領頭，
桌面保留純文字標籤）、桌面資料夾標題與資料夾開始訊息、
桌面純圖片卡列表 fallback（改純文字「(image)」標記）。
Animator 註解更正：omega 11/T 與 Spring sub-step 是
v3.10.9 的變更，不是兩處註解誤寫的 v3.10.10。訊息裝飾
Emoji 保留。還欠：elementFromPoint hit-test 真瀏覽器
證據、AAB dispatch 證據、使用者真機抽查。只有
「顯示答案」按鈕顯示答案，點字卡不反應。

## [3.10.10] - 2026-12-28

Colour-emoji icons replaced with unified SVG (viewBox 24,
stroke 1.9, round caps, currentColor): speaker / slow /
hint buttons, the eight deck-cover icons, all twelve
achievement badges (streak flame/star/crown included), and
the folder marker. Semantics and aria labels are unchanged
(the SVGs are aria-hidden; buttons keep their labels, badge
cells keep their spoken name/detail, cover radios keep
their names). Toast/message copy that merely decorates text
is not an icon and stays. Still owed: elementFromPoint
hit-test real-browser proof, AAB dispatch evidence, and the
user's real-device check. Only the Show-answer button
reveals; tapping the card does nothing.
彩色 Emoji 圖示改統一 SVG（viewBox 24、stroke 1.9、
round cap、currentColor）：喇叭／慢速／提示按鈕、八個
牌組封面圖示、十二個成就徽章（含 streak 火焰／星／
皇冠）、資料夾標記。語意與 aria 標籤不變（SVG
aria-hidden；按鈕保留標籤、徽章保留朗讀名稱／詳細資訊、
封面 radio 保留名稱）。只是裝飾訊息文字的 Emoji 不是
圖示，保留。還欠：elementFromPoint hit-test 真瀏覽器
證據、AAB dispatch 證據、使用者真機抽查。只有
「顯示答案」按鈕顯示答案，點字卡不反應。

## [3.10.9] - 2026-12-28

Animator short-duration measurement, done at the real
120 Hz frame step instead of 1 ms steps: an interrupted
80 ms press actually settled in 125 ms (1.56x) and 40 ms
in 108 ms, because omega 9.2/T ignores the velocity settle
criterion and the 4 ms spring sub-step is too coarse at
high omega. Omega is now 11/T capped at 180 and Spring
sub-steps at h <= 0.1/omega; measured after: 80 ms ->
92 ms (1.15x), 120 ms -> 133 ms, 220 ms -> 217 ms, and
40 ms -> 75 ms (the cap floor, stated plainly). iOS type
floor: kicker 10px and label 10.5px raised to the 11px
caption floor, no text below 11px. blocks-pop animates
transform instead of the separate scale property, and the
skeleton shimmer sweeps with transform instead of
background-position paint. Checked already at spec, not
fake-fixed: AA contrast tokens, 48px controls, safe-area,
reduced motion, focus rings, empty states. Still owed:
elementFromPoint hit-test real-browser proof, AAB dispatch
evidence, and the user's real-device check. Only the
Show-answer button reveals; tapping the card does nothing.
Animator 短 duration 實測，用真實 120Hz frame 步進而非
1ms 步進：被打斷的 80ms 按壓實際 125ms 才 settle
（1.56 倍）、40ms 要 108ms，因為 omega 9.2/T 沒算
velocity settle 條件，且 4ms spring sub-step 在高 omega
太粗。Omega 改 11/T、上限 180，Spring sub-step 改
h <= 0.1/omega；修後實測：80ms -> 92ms（1.15 倍）、
120ms -> 133ms、220ms -> 217ms、40ms -> 75ms
（上限地板，明說）。iOS 字級地板：kicker 10px、label
10.5px 提高到 11px caption 地板，全站無 11px 以下文字。
blocks-pop 改 transform 而非獨立 scale 屬性，骨架
shimmer 改 transform 掃過而非 background-position 重繪。
核實已達標不假修：AA 對比 token、48px 控制項、
safe-area、reduced motion、focus ring、空狀態。還欠：
elementFromPoint hit-test 真瀏覽器證據、AAB dispatch
證據、使用者真機抽查。只有「顯示答案」按鈕顯示答案，
點字卡不反應。

## [3.10.8] - 2026-12-28

iOS material follow-up, gap-checked against the checker:
v3.10.7 claimed frosted glass everywhere, but the source
declarations for the folder/quizlet/mode/more cards still
said blur(14px) (only the late .sheet-card override saved
the computed value) and #blocks-page still said
blur(22px) saturate(1.5). Every backdrop-filter declaration
now uses the one --glass-blur token blur(24px)
saturate(1.6) at the source, and the sheet-drag scrim
scales from the same 24px/160% instead of 14px/140%.
visualViewport tracking is now passive and
requestAnimationFrame-throttled with height dedupe, so
keyboard/scroll bursts cannot thrash --vvh layout. The
19 More-menu glyphs were re-audited (coverage/viewBox/
stroke/safe margin unchanged). Checked and already at
spec, not fake-fixed: 48px control floor (>=44pt), type
and 4px spacing tokens, AA contrast tokens, empty states,
loading skeleton, sheet gestures. Still owed, stated
plainly: elementFromPoint hit-test real-browser proof,
AAB dispatch evidence, Animator short-duration
measurement, and the user's real-device check. Only the
Show-answer button reveals; tapping the card does nothing.
iOS 材質續修，照核對落差逐項修：v3.10.7 宣稱毛玻璃
全面統一，但 folder/quizlet/mode/more 卡片來源宣告仍寫
blur(14px)（只靠後段 .sheet-card 覆寫救回計算值），
#blocks-page 仍是 blur(22px) saturate(1.5)。現在每個
backdrop-filter 宣告來源就用同一個 --glass-blur token
blur(24px) saturate(1.6)，sheet 拖曳 scrim 也從同樣的
24px/160% 縮放，不再是 14px/140%。visualViewport 追蹤
改 passive＋requestAnimationFrame 節流＋高度去重，鍵盤/
捲動連發不再抖動 --vvh 版面。19 個「更多」圖示續查
（覆蓋/viewBox/筆觸/安全邊距不變）。核實已達標、不假修：
48px 控制項下限（≥44pt）、字級與 4px 間距 token、AA
對比 token、空狀態、載入骨架、sheet 手勢。還欠明說：
elementFromPoint hit-test 真瀏覽器證據、AAB dispatch
證據、Animator 短 duration 實測、使用者真機抽查。只有
「顯示答案」按鈕顯示答案，點字卡不反應。

## [3.10.7] - 2026-12-28

iOS system-grade material pass, gap-checked item by item:
every frosted surface now uses blur(24px) saturate(160%)
(was blur 14/22px saturate 140-150%), concentric radii
tokens (sheet 28 / group 22 / chip 11 = outer minus inset),
iOS system colours for switch green and chip hues, and all
19 More-menu SVG glyphs audited one by one (coverage,
viewBox, stroke, safe margin, no-repeat/center/contain —
no wrong, missing, deformed or clipped glyph found; app
icons verified 192/512 square). Keyboard handling now
tracks visualViewport: --vvh follows the visible height so
sheets cap below the software keyboard instead of sliding
under it. Interactive transitions are transform/opacity
only. Still owed, stated plainly: elementFromPoint
hit-test real-browser proof and AAB dispatch evidence.
Only the Show-answer button reveals; tapping the card
does nothing.
iOS 系統級材質版，逐項核實落差：所有毛玻璃改
blur(24px) saturate(160%)（原 blur 14/22px、saturate
140–150%）；同心圓角 token（sheet 28／分組 22／圖示
11＝外框減內距）；Switch 綠與圖示色票對齊 iOS 系統色；
19 個「更多」SVG 圖示逐一檢查（覆蓋、viewBox、筆觸、
安全邊距、no-repeat/置中/contain——無錯圖、缺圖、
變形或裁切；App 圖示 192/512 正方形驗證）。鍵盤改追
visualViewport：--vvh 跟隨可見高度，sheet 上限避開
軟體鍵盤不再滑到鍵盤下。互動 transition 只用
transform/opacity。還欠明說：elementFromPoint
hit-test 真瀏覽器證據、AAB dispatch 證據。只有
「顯示答案」按鈕顯示答案，點字卡不反應。

## [3.10.6] - 2026-12-28

More-menu icon clipping fix (real-device screenshot): the
More/Image sheet card is a flex column capped at 88dvh, so
its group cards were flex-shrunk below their content height
and overflow:hidden sliced the last row's coloured icon chip
flat at the group edge. Groups and rows are now flex:none —
the card scrolls instead of compressing, every chip stays
whole inside its rounded group. Sheet closing no longer
snaps card opacity to 1 (mid-entrance/drag jump): hideSheet
snapshots the card's computed opacity and holds it while
only the container fades. Closing-blocked tradeoff, stated
plainly: for the 220 ms exit the closing layer deliberately
blocks ALL taps, including legitimate taps on the UI beneath
— that is the price of never letting a tap fall through to
reveal/grade, and it ends the moment the sheet hides or
another sheet opens. Desktop menu chip text reserve and
chevron now scale with UI_SCALE instead of fixed 30/18 px.
Correction: v3.10.5 notes claimed elementFromPoint hit-tests
were "verified" — they were not; the harness exists but no
real-browser run has proven it yet (Lightpanda ignores
position:fixed layout, so its result is not evidence), and
the wording below is corrected. Only the Show-answer button
reveals; tapping the card does nothing.
修復「更多」選單圖示裁切（真機截圖）：More/Image sheet
卡片是上限 88dvh 的 flex column，分組卡被 flex 壓縮到
低於內容高度，overflow:hidden 把分組最後一列的彩色圖示
下緣切平。分組與列改 flex:none——卡片改用捲動、不再
壓縮，每個圖示完整留在圓角分組內。Sheet 關閉不再把
卡片 opacity 硬跳到 1（進場中／拖曳中跳變）：hideSheet
先快照卡片 computed opacity 並保持，只讓容器淡出。
closing blocked 取捨明說：220ms 離場期間 closing 層
刻意擋下所有點擊，包含對下方 UI 的正常點擊——這是
「點擊永不穿透到顯示答案／評分」的代價，sheet 隱藏或
開啟另一張 sheet 時立即結束。桌面選單 chip 文字保留寬
與 chevron 改隨 UI_SCALE 縮放，不再固定 30/18px。
更正：v3.10.5 說明宣稱 elementFromPoint hit-test「已
驗證」並不屬實——harness 已備但尚無真瀏覽器跑出證據
（Lightpanda 不做 position:fixed layout，其結果不算
證據），下方措辭已更正。只有「顯示答案」按鈕顯示
答案，點字卡不反應。

## [3.10.5] - 2026-12-28

Sheet-closing and workflow hardening: a fading sheet now
actually intercepts taps for its 220 ms exit (the closing
layer was pointer-events:none, so taps fell through to
reveal/grade behind it — hit-test harness prepared,
real-browser proof still pending, see 3.10.6 correction), while opening another sheet finishes any
closing sheet instantly so a higher-tier exit can never
block the sheet beneath it. Dragging/settling cards no
longer inherit the container opacity (double fade), backup
merge now toasts decks skipped as identical duplicates,
photo picks validate naturalWidth/naturalHeight and a
pixel cap before canvas decode, and the desktop Animator
honours short interrupt durations instead of capping omega
at 60. Workflows: the APK build fails loudly without the
signing secret instead of silently publishing a debug APK,
and the EXE workflow appends release notes instead of
overwriting the APK section. Only the Show-answer button
reveals; tapping the card does nothing.
強化版：淡出的 sheet 現在真的會在 220ms 離場期間攔截
點擊（closing 層原本 pointer-events:none，點擊會穿透到
後面的顯示答案／評分——hit-test harness 已備、
真瀏覽器證據待補，見 3.10.6 更正）；開啟另一張 sheet 時會立即結束淡出中的 sheet，
高 tier 離場不再擋住下方 sheet。拖曳／回彈中的卡片不再
inherit 容器 opacity（雙重淡出）；備份合併會 toast 提示
因完全相同而跳過的牌組；選圖在 canvas 解碼前驗證
naturalWidth/naturalHeight 與像素上限；桌面 Animator
尊重短 duration 中斷，不再把 omega 上限壓在 60。
Workflow：APK 建置缺簽章 secret 時直接失敗，不再默默
發布 debug APK；EXE workflow 改 append release notes，
不覆寫 APK 段落。只有「顯示答案」按鈕顯示答案，
點字卡不反應。

## [3.10.4] - 2026-12-28

Hardening pass: Markdown deck parsing (mobile parseDeck,
desktop parse_text) and backup restore (mobile parseBackup,
desktop parse_backup) now clean display-unsafe control /
bidi-override characters the same way imported fields
already did — question, answer, hint, tags, deck and folder
names, and backup metadata can no longer smuggle invisible
direction overrides into rendered cards. Tab and newline
stay. The release workflows no longer inline the whole
release-notes history in the workflow body (which crossed
GitHub's 21,000-character expression limit and broke the
APK publish step): notes are generated into a file at build
time and passed with body_path, keeping the bilingual
history without the limit.
Only the Show-answer button reveals.
強化版：Markdown 牌組解析（手機 parseDeck、桌面
parse_text）與備份還原（手機 parseBackup、桌面
parse_backup）現在和匯入欄位一樣清掉不安全的控制／
bidi override 字元——題目、答案、提示、標籤、牌組與
資料夾名稱、備份 metadata 都不能再把看不見的方向覆寫
字元偷渡進顯示的卡片。tab 與換行保留。發布 workflow
不再把整段 release notes 歷史內嵌在 workflow body
（已超過 GitHub 21,000 字元 expression 上限、弄壞 APK
發布步驟）：改為建置時產生 notes 檔案並以 body_path
傳入，保留中英雙語歷史且不受上限影響。
只有「顯示答案」按鈕顯示答案。

## [3.10.3] - 2026-12-28

Windows fix: atomic writes now detect a symlink loop by
walking the link chain themselves instead of relying on
the platform raising ELOOP — on Windows stat() of a loop
did not raise, so the link was silently replaced with a
regular file and the Windows build's tests failed. A loop
(self or mutual) is refused with ELOOP and every link is
kept; a dangling symlink still creates its target, and a
normal link still writes through to its target.
Only the Show-answer button reveals.
Windows 修復：原子寫入改為自己走連結鏈偵測 symlink
loop，不再依賴平台拋出 ELOOP——Windows 上對 loop 做
stat() 不會拋錯，連結被靜默換成一般檔案，Windows
build 的測試也因此失敗。loop（自己指自己或互相指）
會以 ELOOP 拒絕並保留所有連結；懸空 symlink 仍建立
target，一般連結仍寫穿到 target。
只有「顯示答案」按鈕顯示答案。

## [3.10.2] - 2026-12-28

Hardening pass: a stale-queue cross-tab sync now closes
the game pages (Match / Blocks / Sprint) immediately —
so nobody keeps playing deleted or edited cards with old
answers — while only the queue restart and synced toast
wait for open sheets to close. Atomic writes refuse a
symlink loop (ELOOP) and keep the link instead of silently
replacing it with a regular file. Imported fields have
display-unsafe control / bidi-override characters cleaned
on both desktop and mobile, cross-tab sync refreshes the
Learn session's cards and pool like typed/test, and mobile
speechText strips the same controls the desktop already
did, so a control-only card speaks nothing.
Only the Show-answer button reveals.
強化版：跨分頁同步讓 queue 過期時，遊戲頁（配對／方塊／
競速）立即關閉——不再玩到已刪或已改的卡與舊答案——
只有 queue 重啟與同步 toast 等 sheet 關閉。原子寫入遇到
symlink loop（ELOOP）會拒絕並保留連結，不再靜默換成
一般檔案。匯入欄位在桌面與手機都會清掉不安全的控制／
bidi override 字元，跨分頁同步像 typed/test 一樣刷新
Learn session 的卡與 pool，手機 speechText 也清掉桌面
早已清的控制字元，純控制字元的卡不會唸出東西。
只有「顯示答案」按鈕顯示答案。

## [3.10.1] - 2026-12-28

Hardening pass: a cross-tab sync that makes the queue
stale no longer rebuilds underneath an open sheet — closing
the game pages, restarting the queue and the synced toast
wait until no sheet is open, and a newer sync or mode
switch supersedes the deferred rebuild instead of letting
it restart over the newer session. Photo asset names treat
existing files case-insensitively, so a same-second upload
beside an upper-case twin picks the next counter instead of
retrying a name a case-insensitive filesystem already has.
Legacy migration checks with lexists: a destination that is
a dangling symlink is kept untouched (never overwritten or
removed), the user is told once — recorded so later launches
stay silent — and fixing or removing the link lets the next
launch migrate.
Only the Show-answer button reveals.
強化版：跨分頁同步讓 queue 過期時，不再在開著的 sheet
底下重建——關遊戲頁、重啟 queue 與同步 toast 都等到沒有
sheet 開著才執行，更新的同步或模式切換會取代延後的
重建，不讓它蓋掉較新的 session。照片資產檔名以不分
大小寫方式看待既有檔案，同秒上傳遇到大寫同名檔會改用
次一 counter，不再重試不分大小寫檔案系統上已存在的
名字。legacy 遷移改用 lexists 檢查：目的地是懸空
symlink 時保留不動（不覆寫、不刪除），只提示使用者
一次並記錄，之後啟動保持靜默；修好或移除連結後，
下次啟動即可遷移。
只有「顯示答案」按鈕顯示答案。

## [3.10.0] - 2026-12-28

Hardening pass: desktop text-to-speech can no longer be
turned into command-line flags by card text — a card
starting with "-" (espeak "-w file", macOS say "-o file")
is spoken, never parsed as an option that writes a file.
Legacy migration metadata copy masks special permission
bits (setuid/setgid/sticky never travel), stale temp
cleanup re-verifies inode and age right before deleting
and skips symlinks so a user's own look-alike file is
not removed, and a failed no-hardlink fallback removes
its empty placeholder instead of stranding the
destination forever. Mobile: the overlay check fails
open on junk input instead of throwing, cross-tab sync
refreshes the typed/test session cards themselves (not
just the queue) so prompts, expected answers and speech
use the other tab's edits, and settling processes every
busy flag in one pass — typed and test busy together no
longer leave the input disabled forever.
Only the Show-answer button reveals.
強化版：桌面朗讀不再被字卡文字變成命令列旗標——以「-」
開頭的卡（espeak「-w 檔案」、macOS say「-o 檔案」）只會
被唸出來，不會被解析成寫檔選項。legacy 遷移的 metadata
複製遮罩特殊權限位（setuid/setgid/sticky 不跟著搬）、
過期暫存清理在刪除前重新核對 inode 與年齡並跳過
symlink，不誤刪使用者同名檔案、無 hardlink fallback
失敗時清掉自己的空 placeholder，不讓目的地永遠卡死。
手機：overlay 檢查遇到壞輸入 fail-open 不 throw、跨分頁
同步刷新 typed/test session 本身的卡（不只 queue），
題目、預期答案與語音都用另一分頁的編輯、結算一次
處理全部 busy 旗標——typed 與 test 同時 busy 不再讓
輸入框永遠 disabled。
只有「顯示答案」按鈕顯示答案。

## [3.9.9] - 2026-12-28

Hardening pass: the dead `#browser-page` selector is gone
(the card browser is `#browser-sheet`, already covered),
and scenario-4 dismissal is now pinned against the real
Esc order, backdrop handlers, and overlay selector
coverage. The feedback-pause commit runs exactly once —
a duplicate timer fire cannot double-grade, a throwing
overlay check fails open instead of losing the commit,
and a throwing commit is never retried. Cross-tab sync
settling (reset / advance / finish, render, toast) now
defers while an overlay is open instead of focusing,
speaking, or opening the test report underneath it, and
a sync-advanced Write / Spell / Dictation question
refreshes focus and speech like a normal advance.
Desktop: legacy migration no longer copies atomic-copy
temp leftovers, stale temp files beside a migration
target are cleaned up, a source that changes mid-copy
is refused instead of landing torn, and the no-hardlink
fallback can no longer overwrite a file that appeared
meanwhile. Photo cards saved concurrently in the same
second retry with the next counter name instead of
failing, and clipboard grabs claim their file
exclusively the same way.
Only the Show-answer button reveals.
強化版：移除死 selector `#browser-page`（卡片瀏覽器是
`#browser-sheet`，本已被涵蓋），情境 4 關閉路徑改以真實
Esc 順序、backdrop handler 與 overlay selector 覆蓋
釘住測試。回饋停頓的 commit 恰好執行一次——timer 重複
觸發不會重複評分、overlay 檢查 throw 時 fail-open 不丟
commit、commit throw 不重試。跨分頁同步結算（重置／
推進／完成、render、toast）在 overlay 開著時延後，
不再在底下搶焦點、朗讀或開測驗報告；同步推進的
Write／Spell／Dictation 題目比照正常推進刷新焦點與
語音。桌面：legacy 遷移不再複製原子複製的暫存殘留、
清理遷移目標旁過期暫存檔、複製途中來源變更直接拒絕
不落地撕裂內容、無 hardlink 的 fallback 不再覆寫中途
出現的檔案。同秒並發儲存的照片卡改以次一 counter
檔名重試而非失敗，剪貼簿擷取同樣以獨佔方式取得檔案。
只有「顯示答案」按鈕顯示答案。

## [3.9.8] - 2026-12-28

Cross-tab deadlock fix: if another tab saves during the
feedback pause after answering, adopting its state used to
cancel the pending commit while leaving the question marked
answered (MC / Learn / Test choice) or the input busy
(Write / Spell / Dictation / Test written) — the screen
could never advance. The sync now resets an uncommitted
choice so it can be answered again, and settles a written
answer (already consumed by its session) by advancing to
the next item; all three pending commits (MC, typed, test
written) also carry the session-token guard. Desktop file
safety, finished: legacy-data migration and photo assets
copy through a temp file that is linked into place, so a
crash never leaves a half-copied file and an existing file
is never overwritten; the atomic writers refuse to replace
a read-only file instead of silently overriding it, never
carry setuid/setgid/sticky bits onto the replacement, and
new export / CLI output files are created shareable
(0o644) instead of private (0o600). Replacing a hardlinked
deck still breaks the link (the other name keeps the old
content) — that is inherent to atomic replace and now
documented and tested.
Only the Show-answer button reveals.
跨分頁卡死修復：作答後的回饋停頓期間若另一分頁存檔，
採用其狀態會取消 pending commit，卻留下「已作答」標記
（選擇題／Learn／Test 選擇）或 busy 輸入（Write／
Spell／Dictation／Test 書寫），畫面再也無法推進。同步
現在會重置未結算的選擇讓它可重答，書寫答案（已被
session 消耗）則結算推進到下一題；三條 pending commit
（MC、typed、test written）都加上 session-token 守衛。
桌面檔案安全收尾：legacy 資料遷移與照片 asset 改經
暫存檔 link 就位，崩潰不留半成品、既有檔案不被覆寫；
原子寫入拒絕取代唯讀檔案（不再默默覆寫）、不把
setuid/setgid/sticky 特殊位帶到新檔，新匯出／CLI
輸出檔以可分享的 0o644 建立（不再是私有的 0o600）。
取代 hardlink 牌組仍會斷開連結（另一名稱保留舊內容）
——這是原子取代的本質，現已文件化並有測試。
只有「顯示答案」按鈕顯示答案。

## [3.9.7] - 2026-12-28

Data-safety pass: every desktop deck write (add / edit /
delete / bulk-tag / import / share-pack / photo card) and
every export now goes through the atomic writer instead of
truncating the file in place, so a crash or full disk can
no longer leave a half-written deck behind. The desktop
atomic writer also matches the core one: an existing file
keeps its permission bits and a symlinked deck stays a
symlink (its target is replaced). A photo card whose deck
write fails no longer leaves an orphan asset file behind.
Only the Show-answer button reveals.
資料安全版：桌面所有牌組寫入（新增／編輯／刪除／批次
標籤／匯入／分享包／照片卡）與匯出都改走原子寫入，不再
原地截斷檔案，崩潰或磁碟滿不會留下寫一半的牌組。桌面
原子寫入也與核心一致：既有檔案保留權限位、symlink 牌組
維持 symlink（替換其目標）。照片卡若牌組寫入失敗，不再
留下孤兒 asset 檔。
只有「顯示答案」按鈕顯示答案。

## [3.9.6] - 2026-12-28

Hardening pass: the pending-commit deferral now has
dedicated tests for stacked overlays (closing one of two
still defers) and Esc / backdrop dismissal, the desktop
Animator omega survives absurd durations (huge integers no
longer raise OverflowError), and release notes in both
workflows are asserted in sync with the current version so
they cannot silently stall behind again.
Only the Show-answer button reveals.
強化版：pending commit 延後補上專屬測試（雙 overlay 只關
一個仍延後、Esc／backdrop 關閉情境）；桌面 Animator
omega 面對荒謬 duration 不再爆 OverflowError（超大整數
也安全）；兩個 workflow 的 release notes 加上與目前版號
同步的斷言，不再默默停在舊版。
只有「顯示答案」按鈕顯示答案。

## [3.9.5] - 2026-12-28

Pending-commit deferral, truly: when a non-game overlay
(mode sheet, statistics, shortcuts…) is open during the
feedback pause after answering, the commit now waits until
the overlay closes instead of advancing, focusing, or
speaking underneath it — switching mode while deferred
still cancels the stale commit. The damaged-data recovery
banner can be reopened from More after dismissal (export /
reset stay reachable all session), and a successful
quarantine retry dismisses the banner by itself. Desktop:
CJK punctuation (U+3000–303F) uses the rounded font while
halfwidth katakana no longer forces it, interrupted tweens
settle in about their requested duration (omega = 9.2 / T,
measured), popover hover repaints only the two rows that
changed, inactive selection keeps the soft badge colour,
and dead selection-styling code is removed.
Only the Show-answer button reveals.
Pending commit 延後真修：作答後的回饋停頓期間若非遊戲
overlay（模式表、統計、快捷鍵…）開著，結算會等 overlay
關閉才進行，不再在底下推進、搶焦點或朗讀；延後期間切換
模式仍會取消過期結算。損壞資料救援 banner 關閉後可從
「更多」重新開啟（匯出／重置整段 session 都找得到），
隔離重試成功時 banner 自動消失。桌面：CJK 標點
（U+3000–303F）改用粉圓字體、半形片假名不再強制粉圓；
動畫中斷後約在指定 duration 內 settle（omega = 9.2 / T，
實測校準）；popover hover 只重繪變動的兩列；非作用中
選取維持柔和 badge 色；移除無人呼叫的選取樣式死碼。
只有「顯示答案」按鈕顯示答案。

## [3.9.4] - 2026-12-28

P2 D–G polish: a sheet still pending its entrance frame
no longer intercepts taps as an invisible overlay (hit-
testing waits for .show; closing shells still catch taps),
every pressable control now shares the 220ms spring
rebound on release (press stays 80ms), sheet dragging no
longer forces the card opaque — opacity follows the
entrance/closing fade instead of popping to full — and
photo picks over 25 MB are rejected before decoding with
a bilingual notice. Also: the recovery banner rises in
and runtime notices auto-dismiss (corrupt/storage stay),
backups whose stats/daily clean away to nothing are
rejected instead of erasing progress, exact duplicate
decks are skipped on merge, the desktop Animator omega
is finite and capped, More-menu chip coordinates scale
with DPI, and folder pills share the 220ms rebound.
Only the Show-answer button reveals.
P2 D–G 精修：sheet 進場幀尚 pending 時不再以隱形 overlay
攔截點擊（hit-test 等 .show；關閉中外殼仍接住點擊）；
所有可按控制放開統一 220ms 彈簧回彈（按下維持 80ms）；
sheet 拖曳不再強制 card 不透明，opacity 跟隨進場／關閉
淡出、不再跳滿；照片超過 25 MB 在解碼前拒絕並雙語提示。
另：recovery banner 流體進場、runtime 通知自動消失
（損壞／儲存警告保留）；stats/daily 全部清洗成空的備份
直接拒絕、不再抹掉進度；合併時完全重複的牌組跳過；
桌面 Animator omega 有限且封頂；更多選單 chip 座標隨
DPI 縮放；folder pill 同步 220ms 回彈。
只有「顯示答案」按鈕顯示答案。

## [3.9.3] - 2026-12-28

Sheet closing hit-test, truly fixed: hideSheet no longer
inerts the sheet container itself (an inert subtree is not
hit-testable, so taps fell through the fading shell despite
pointer-events:auto). Only the .sheet-card goes inert while
the container keeps catching taps until it hides; showSheet
clears inert from both, and the focus/drag guards follow the
card. Only the Show-answer button reveals.
Sheet 關閉穿透真修：hideSheet 不再 inert sheet container
本身（inert 子樹不可 hit-test，pointer-events:auto 也救
不回，點擊會穿過淡出中的外殼）。改為只 inert .sheet-card，
container 繼續攔截點擊直到隱藏；showSheet 清除兩者 inert，
焦點與拖曳守衛同步跟 card。只有「顯示答案」按鈕顯示答案。

## [3.9.2] - 2026-12-28

Desktop polish round 3: Bopomofo and fullwidth text now use
the rounded CJK font instead of falling back to Latin.
Interrupted tweens honour their requested duration while
continuing from the live value, the More-menu icon chip scales
with display DPI, popover hover ignores closed/no-change
motion instead of redrawing, and text-entry/list selection
colours are unified on the soft badge palette. Closing
sheets truly intercept hit-testing (children dead, shell
catches taps), every damaged key is held in a collection
instead of overwriting the previous held original, and
backup parsing cleans stats/daily/settings/metadata before
restore. Only the Show-answer button reveals.
桌面精修第三輪：注音與全形文字改用粉圓 CJK 字體，不再
誤判為拉丁字。動畫中斷後尊重指定 duration 並從目前值
接續；更多選單圖示 chip 隨顯示 DPI 縮放；popover hover
忽略已關閉與無變化移動、不再重繪；輸入框與清單選取色
統一為柔和 badge 色盤。關閉中的 sheet 真正攔截 hit-test
（子元素失效、外殼接住點擊）；每個損壞 key 都保留在集合
中，不再覆寫前一份原文；備份解析先清洗 stats/daily/
settings/中繼資料再還原。只有「顯示答案」按鈕顯示答案。

## [3.9.1] - 2026-12-28

Data-safety and answer-rule audit fixes (round 1): damaged
local data whose quarantine copy cannot be written is held
in memory — normal saves stay blocked instead of overwriting
the original, and the recovery banner offers exporting the
damaged data before an explicit reset. State whose decks or
cards all clean away to nothing is quarantined instead of
silently replaced by the sample deck. Backup restore renames
same-named decks instead of dropping them, rejects backups
with damaged decks/stats/daily fields, and the confirm sheet
shows deck/card/progress counts. Match/Blocks/Sprint can no
longer be opened mid-assessment or mid-Learn/MC (no peeking
at answers, no stuck pending commit), slow-replay speech
shares the prompt-only rule (Learn reverse questions never
speak the correct option), typed modes truly disable
hint/next/speak-answer, and a closing sheet intercepts taps
instead of letting them fall through. Polish: reveal/grade
slot input lock, sheet entrance scoped to the sheets that
only faded plus scrim fades, button transition properties
restored, sheet drag catches the entrance transform,
reduced-motion scale leftovers, service-worker precache
bypasses the HTTP cache, import file-size limits, impossible
due dates heal to due, and vh fallbacks before dvh. Smoothness:
quantized sheet-drag scrim, sheets reopen scrolled to top,
height-morph guard for scrollable sheets, no keyboard-stealing
autofocus, and rounded-font preload. Only the
Show-answer button reveals.
資料安全與答案規則全面檢查修復（第一輪）：本機資料損壞且隔離
副本寫不進去時，原文保留在記憶體、一般存檔封鎖不再覆寫，
恢復橫幅提供先匯出損壞資料、再明確重置。牌組或卡片全部
清洗成空的狀態改走隔離，不再被範例牌組靜默取代。備份還原
同名牌組自動改名保留、不再整副丟棄；decks/stats/daily
欄位損壞的備份直接拒絕，確認畫面顯示牌組/卡片/進度筆數。
測驗、打字、Learn、選擇題進行中不能再開配對/方塊/競速
偷看答案，也不會卡住待結算的作答；慢速重播與朗讀共用
「只唸題目」規則，Learn 反向題不唸出正確選項；打字模式
真正 disable 提示/下一題/唸答案；sheet 關閉淡出期間攔截
點擊不再穿透。精修：顯示答案/評分共用槽位輸入鎖、sheet
進場只套原本只有淡入者並補 scrim 淡入、按鈕 transition
屬性補回、sheet 拖曳接住進場位移、減少動態漏網縮放、
SW 預快取繞過 HTTP 快取、匯入檔案大小上限、不存在的
到期日視為到期、dvh 前補 vh fallback。順暢度：sheet 拖曳
scrim 量化、sheet 重開捲回頂部、可捲動 sheet 不做高度 morph、
不搶鍵盤焦點、粉圓字體 preload。只有「顯示答案」
按鈕顯示答案。

## [3.9.0] - 2026-12-27

iOS Fluid Interfaces pass （蘋果流體介面精修）: every sheet
now rises with the same 28px fluid entrance (backup, browser,
exam and goal sheets previously just faded), button release
rebounds on the spring curve at 220ms like desktop, the
segmented capsule fades instead of popping, toast springs in,
card images fade in, and text rendering is smoothed.
Transform/opacity only, reduced-motion safe. Only the
Show-answer button reveals.
每個 sheet 統一 28px 流體升起進場（備份、瀏覽、考試、目標
sheet 之前只有淡入），按鈕放開以彈簧曲線 220ms 回彈（與桌面
一致），分段膠囊改淡入不跳出，toast 彈簧進場，卡片圖片淡入，
文字渲染平滑。只用 transform/opacity，尊重減少動態。只有
「顯示答案」按鈕顯示答案。

## [3.8.9] - 2026-12-27

Audit fix: README version range updated, release-note bold
markers unescaped, stale overflow-x:hidden removed (clip rule
kept). Only the Show-answer button reveals.
全面檢查修復：README 版號範圍更新、release notes 粗體標記
修正、移除舊 overflow-x:hidden（保留 clip）。只有「顯示
答案」按鈕顯示答案。

## [3.8.8] - 2026-12-27

More-menu icon clipping fix （更多選單圖示裁切修復）: the
coloured icon chips in the More menu no longer touch or get
clipped by the row/group edges — taller rows, smaller chips,
clear breathing room on mobile and desktop. Only the
Show-answer button reveals.
更多選單的彩色圖示不再貼邊或被列高裁切——列高增加、圖示
縮小，手機與桌面都有清楚留白。只有「顯示答案」按鈕顯示答案。

## [3.8.7] - 2026-12-27

Scroll repair （捲動修復）: main screen could stop scrolling on
Android — horizontal clipping no longer creates a scroll
container, and a stale sheet/stats scroll lock self-heals on
the next touch. Only the Show-answer button reveals.
主畫面在 Android 上可能滑不動——水平裁切不再建立捲動容器，
殘留的 sheet/統計捲動鎖會在下一次觸碰時自動解除。只有
「顯示答案」按鈕顯示答案。

## [3.8.6] - 2026-12-27

Evening finale （晚間收尾）: visual consistency sweep, copy
polish, regression hardening across every screen. Only the
Show-answer button reveals.
視覺一致性總掃描、文案打磨、全畫面回歸強化。只有「顯示答案」
按鈕顯示答案。

## [3.8.5] - 2026-12-27

Speed & scale （速度與規模）: large decks stay fluid — startup,
search, lists, grading and stats at 20,000 cards, frame-budget
rendering. Only the Show-answer button reveals.
大牌組依然流暢：20,000 張卡下啟動、搜尋、列表、評分、統計與
幀預算渲染。只有「顯示答案」按鈕顯示答案。

## [3.8.4] - 2026-12-27

Accessibility & motion completeness （無障礙與動效完整性）:
reduced-motion audit, touch targets, contrast, screen-reader
labels, high-DPI clarity. Only the Show-answer button reveals.
減少動態審計、觸控目標、對比、螢幕閱讀器標籤、高 DPI 清晰度。
只有「顯示答案」按鈕顯示答案。

## [3.8.3] - 2026-12-27

Interaction parity & micro-polish （互動一致與微精修）: one
keyboard rulebook across core/mobile/desktop, sheet drag physics,
focus/hover states, scroll chaining. Only the Show-answer button
reveals.
核心/行動/桌面共用同一套鍵盤規則、sheet 拖曳物理、焦點/懸停
狀態、捲動鏈。只有「顯示答案」按鈕顯示答案。

## [3.8.2] - 2026-12-27

Refinement （再精修）: card typography, long-content handling,
gesture/keyboard parity. Only the Show-answer button reveals.
卡片排版、長內容處理、手勢/鍵盤一致。只有「顯示答案」按鈕
顯示答案。

## [3.8.1] - 2026-12-27

Polish pass （精修）: stats/mode screens, import flow feedback,
error recovery UX. Only the Show-answer button reveals.
統計/模式畫面、匯入流程回饋、錯誤恢復體驗。只有「顯示答案」
按鈕顯示答案。

## [3.8.0] - 2026-12-27

Evening milestone （晚間里程碑）: whole-UI consistency audit,
screenshot-verified layouts light/night, final smoothness pass.
Only the Show-answer button reveals.
整體介面一致性審計、純白/夜晚版面驗證、最終順暢度打磨。
只有「顯示答案」按鈕顯示答案。

## [3.7.9] - 2026-12-27

Experience refinement （體驗精修）: haptic-style feedback,
skeleton/empty states, search speed, keyboard flow, startup
speed. Only the Show-answer button reveals.
觸感回饋、骨架/空狀態、搜尋速度、鍵盤流程、啟動速度。
只有「顯示答案」按鈕顯示答案。

## [3.7.8] - 2026-12-27

Motion + visual polish （動效＋視覺打磨）: directional mode
transitions, smooth sheet height morphing, consistent shadows/
hairlines, dark-theme contrast pass, render memoization for
120Hz. Only the Show-answer button reveals.
方向性模式切換、sheet 平滑高度、陰影/髮絲線一致、夜晚對比
打磨、render 記憶化跑滿 120Hz。只有「顯示答案」按鈕顯示答案。

## [3.7.7] - 2026-12-27

Flow smoothness （操作順暢度）: fewer taps to start studying,
instant feedback everywhere, cross-tab queue rebuild, service
worker never bricks offline, empty-state More rows explain
themselves, parser keeps question lines after Tags. Only the
Show-answer button reveals.
少點擊開始學習、回饋即時、跨分頁佇列重建、離線快取不變磚、
空狀態選單有說明、Tags 後題目行不遺失。只有「顯示答案」
按鈕顯示答案。

## [3.7.6] - 2026-12-27

UI consistency + smoothness （介面一致性＋順暢度）: unified
spacing/type/radius tokens, MC feedback survives language/theme
switch, animator interrupts continue from current value, reveal
keeps the question visible, grade row no longer shifts layout,
typed answers keep math symbols, same-day reviews no longer
inflate SM-2 intervals. Only the Show-answer button reveals.
統一間距/字級/圓角、MC 對錯回饋切語言主題不消失、動畫中斷
接續目前值、顯示答案題目仍可見、評分列不跳版、打字答案保留
數學符號、同日複習不灌水間隔。只有「顯示答案」按鈕顯示答案。

## [3.7.5] - 2026-12-27

UI smoothness + regression fixes （介面順暢度＋回歸修復）:
desktop More menu rows actually render (scrollable sheet, modal,
Esc closes top sheet); mobile closing sheets no longer eat taps,
menu stagger order fixed, assessment lock covers answer-revealing
More rows; corrupt stats are backed up instead of silently
cleared; Markdown inline rendering is linear-time. Formats
backwards compatible; only the Show-answer button reveals.
桌面「更多」選單列正確顯示（可捲動、modal、Esc 關最上層）；
手機關閉中的 sheet 不再吃點擊、選單進場順序修正、考試鎖定
涵蓋更多選單揭露答案的列；損壞統計先備份不靜默清空；
Markdown 行內渲染改線性時間。格式向後相容，只有「顯示答案」
按鈕顯示答案。

## [3.7.4] - 2026-12-27

Minimal interface （介面極簡化）: the crowded 16-button footer is
gone. Mobile keeps only two actions — More and ＋ Add card — with
import/image and everything else grouped in a frosted-glass More
sheet; scope chips move into the mode sheet behind one Modes
button; hint/speak/next become a small icon row; grades appear
only after the answer is shown. Desktop likewise trims to
Add / More. No feature removed; formats backwards compatible;
only the Show-answer button reveals. More is a real grouped menu
(icon chip + label + chevron rows) with iOS Fluid motion:
sliding segmented capsule, spring switch, press rebound,
reduced-motion fallback.
手機下方只剩「⋯ 更多」與「＋ 新增卡」兩顆，匯入/圖片與其餘
功能收進分組毛玻璃「更多」sheet；範圍選擇收進模式 sheet，
主畫面只留單一「練習模式」按鈕；提示/朗讀/下一題改小圖示列；
評分 1–4 只在顯示答案後出現。桌面同步極簡。功能全保留、
格式向後相容，只有「顯示答案」按鈕顯示答案。「更多」為正式
分組選單（圖示＋名稱＋右箭頭），套用 iOS Fluid 動效：滑動
膠囊、彈性開關、按壓回彈、減少動態降級。

## [3.7.3] - 2026-12-27

Final polish round （最終打磨輪）: session resume, accessibility
focus trap, exam lock, atomic CLI stats and 20k-card performance.
Formats backwards compatible （格式向後相容）; only the
Show-answer button reveals （只有「顯示答案」按鈕顯示答案）.

### Added

- **Session resume （進度恢復）**: reload/restart resumes mode +
  queue + position (mobile normal/MC within 24h, desktop normal
  within 7 days). Card ids only — never answer text, never the
  revealed state; exams are never resumed. Corrupt/expired/
  missing-card records are silently discarded.
- **Focus trap （焦點管理）**: sheets take focus on open, Tab cycles
  inside, Esc closes and focus returns to the opener (mobile).
- **Exam lock （考試鎖定）**: during a timed exam, search and the
  card browser show a lock notice instead of answers; handing in
  unlocks automatically (mobile).

### Fixed

- **Atomic CLI stats**: `save_stats` writes via temp file +
  `os.replace`; a crash never leaves a half-written stats file.
- **20k-card performance**: typed queue 841→~100ms, test-kind
  counts 3.9s→126ms warm, deck summaries 156→58ms, dashboard
  86→44ms (20,000-card synthetic deck, behaviour equivalent).

## [3.7.2] - 2026-12-27

Deep QA + polish round: a full-mode bug sweep (empty/1-card/
long text/emoji/rapid taps/language+theme switching/corrupt
data) with every fix locked by tests. 深度 QA＋打磨輪：全模式
bug 掃描（空／1 卡／長文字／emoji／快速連點／切語言主題／
損壞資料），修復皆以 tests 鎖定。Formats unchanged and
backwards compatible. 格式不變、向後相容。

### Fixed

- **Data safety （資料安全）**: deleting/editing/tagging a card no
  longer swallows the next card in Question:/題目：/list/--- formats
  or prose between cards; CSV/Anki/deck-text round-trips keep
  `#`-leading and multi-line fields; mobile same-name imports keep
  both decks instead of silently overwriting; corrupt state is
  quarantined and healed instead of white-screening; multi-tab
  edits sync via storage events. 刪除／編輯／加標籤不再吞下一張
  卡或中間文字；匯入匯出 round-trip 不遺失；同名匯入保留兩份；
  損壞資料隔離修復不白屏；多分頁同步不互覆。
- **Layout & motion （版面與動畫）**: desktop card area no longer
  collapses to 1px at default/minimum window sizes or with the
  adjust panel open (overlay + responsive dashboard); card
  flip/slide races can't freeze the card; mobile `[hidden]`
  controls actually hide; goal sheet and toasts layer above
  everything; native message boxes replaced with in-app sheets.
  桌面卡片區不再被壓成 1px；轉場競態不卡死；mobile 隱藏控制
  真的隱藏；彈層與 toast 不被蓋住；原生訊息框全改自製 sheet。
- **Mode correctness （模式正確性）**: MC feedback/timers, undo,
  exam finish, typed answers, flash messages and match restore
  are session-guarded; cloze multi-blank answers required in
  Test/Blocks/Sprint; Learn 1-card and Exam duplicate cards
  complete; study-plan/today logic fixed. 各模式計時器與 undo
  綁 session；克漏字多格必全答；邊界場次可完成。
- **Performance （效能）**: test-kind counting is linear
  (2000 cards 15s → <0.5s); pathological regex inputs
  (20k cloze braces, 50k brackets) no longer freeze the UI.
  測驗題型計數改線性；病理輸入不再凍結。

## [3.7.1] - 2026-12-27

Closing quality round: deck covers + today's picks + performance
+ a full regression sweep. 收尾品質輪：牌組封面＋今日推薦＋效能
優化＋全面回歸掃描。Deck/stats/backup formats are unchanged;
covers live in settings/state only (additive — older versions
and backups ignore them). 牌組／進度／備份格式不變；封面只存
設定（附加欄位，舊版與舊備份直接忽略）。

### Added

- **Deck covers （牌組封面）** (desktop + mobile): every deck gets
  a cover colour (8) + icon (8), picked in a custom in-app sheet
  with a live preview and reset-to-default; uncustomised decks
  get a stable derived cover so the library reads at a glance.
  Covers show on the dashboard and in the deck selector, sync
  through backups, and never touch deck files. 牌組封面：8 色＋
  8 圖示自製 sheet 選取（即時預覽、可恢復預設），未自訂的牌組
  有穩定預設封面；儀表板與牌組選擇器顯示，隨備份同步，不動
  牌組檔。
- **Today's picks （今日推薦）** (desktop + mobile + CLI
  `--today`, shortcut `Y`): one dashboard main button composes
  today's session from the mistake book (weakest first, capped
  at half the review quota) + due reviews + new cards under the
  study-plan quotas (40 review / 10 new without a plan),
  smart-shuffled — buckets interleave and the order is a stable
  per-day shuffle, so the count and the session always agree.
  An empty day says so instead of silently drilling the whole
  deck. 今日推薦：儀表板主按鈕一鍵組今日場次（錯題本最弱先練
  ＋到期＋新卡，依計畫配額；無計畫時複習 40／新卡 10），智慧
  洗牌交錯出題且同日順序穩定；空日明說休息，不偷用全牌組。

### Performance

- **5000-card hot spots cached** (desktop + mobile): card ids
  and search haystacks are cached per card (verified against
  current text, so edits never serve stale values), the
  dashboard is a single pass, due checks compare ISO days as
  strings, and markdown stripping skips plain cards. Measured
  on a 5000-card deck: dashboard ~66ms → ~20ms, search
  ~11ms → ~2.5ms, Learn queue ~93ms → ~29ms, mastery
  ~25ms → ~7ms. 5000 卡熱點快取：卡片 id／搜尋索引快取（以
  現行文字驗證）、儀表板單次掃描、到期日字串比較、純文字卡
  跳過 Markdown 處理；實測儀表板約 66→20ms、搜尋 11→2.5ms。

### Fixed

- **Full regression sweep** (every mode — Flashcards / Learn /
  Match / Write / Spell / Test / Blocks / Dictation / Sprint /
  mistake book / starred / folders / plan / share — on empty
  decks, 1-card decks, long text, language/theme switches,
  rapid repeated taps and corrupt data): a CSV/TSV field past
  the csv module's 128 KiB limit crashed the import (now parses,
  or warns cleanly); junk folder deck lists given as a string
  split into one-letter deck keys (now heal to empty); junk
  backup `settings`/`daily` reached the restore UI and could
  crash it (now heal to `{}`); junk exam minutes crashed or
  expired instantly (now heal to 10 minutes); junk mobile due
  dates now heal to due like desktop. 全面回歸掃描（全模式×
  空 deck／1 卡／長文字／切語言主題／快速連點／損壞資料）：
  超大 CSV 欄位不再 crash 匯入、損壞資料夾清單不再拆成單字
  key、損壞備份 settings/daily 自動修復、損壞考試分鐘修復為
  10 分鐘、手機損壞到期日與桌面一致修復為到期。

## [3.7.0] - 2026-12-27

Major update: study plan scheduling + share packs + typing
sprint, plus a v3.6.2 regression sweep. 大更新：學習計畫排程＋
分享包＋打字競速，另含 v3.6.2 回歸檢查修復。Deck and stats
formats are unchanged; the plan and sprint best live in
settings/state only (additive — older versions and backups
ignore them), and share packs are a new standalone file.
牌組與進度格式不變；計畫與競速最佳成績只存設定（附加欄位，
舊版與舊備份直接忽略），分享包是新的獨立檔案。

### Added

- **Study plan scheduling （學習計畫排程）** (desktop + mobile):
  set a target date (e.g. exam day) and daily new-card / review
  quotas. CardMark spreads the unseen cards and the SM-2 due
  distribution over the remaining study days, derives today's
  quota (never less than finishing on time requires), projects
  the finish date at your pace, and calls the plan ahead / on
  track / behind. The dashboard gains a today-plan card with a
  completion ring; a once-a-day local reminder speaks up when
  the streak is at risk or the plan slips (mobile Notification
  permission is requested only from the plan sheet button, and
  the in-app toast is the fallback). 學習計畫排程：目標日期＋
  每日新卡／複習配額，依 SM-2 到期分布算今日配額與完成預測，
  儀表板今日計畫卡＋完成率環，超前／落後提示與連續天數提醒；
  手機通知權限只在使用者點按鈕時請求，無權限降級 App 內提示。
- **Share packs （分享包）** (desktop + mobile): export the
  current deck as one `.cardmark.json` file carrying cards
  (question/answer/tags/hint/cloze) plus an explicit list of
  Markdown image references with a note that image files are
  not embedded. Import previews name, card count, image count
  and samples in a custom sheet before anything is added.
  Share text with import instructions and a copyable `CM1.`
  share code (base64url UTF-8 JSON, zero dependencies — no QR
  encoder, CDN or package) travel by clipboard / system share;
  the same pack and code work on both ends. 分享包：牌組匯出
  單一 .cardmark.json（附圖片引用清單與未內嵌說明），匯入先
  預覽名稱／張數／圖片數確認；分享文字＋CM1. 分享碼複製，
  零依賴，桌面手機互通。
- **Typing sprint （打字競速）** (desktop + mobile, shortcut
  `V`): 60 seconds of timed typed answers — correct scores
  with a combo bonus, near misses score partly and halve the
  combo, wrong/skipped break it; best score kept locally.
  Pure game like Match/Blocks: SM-2 and daily counts are
  untouched. 打字競速：60 秒限時打答案計分，連擊加成、差一點
  部分分、最佳成績本地保存，純遊戲不影響 SM-2。

### Fixed

- **Mobile day keys are local, not UTC**: the daily goal,
  streak, due dates and recorded review days used
  `toISOString()` (UTC), so in Taiwan (UTC+8) "today" rolled
  over at 08:00 instead of midnight. All calendar-day keys now
  use local date components. 手機日期鍵改本地日期：每日目標／
  連續天數／到期日不再以 UTC 計算，台灣時間凌晨不再算成昨天。
- **Statistics totals ignore junk dates** (desktop + mobile):
  invalid daily keys (e.g. `2026-13-99`) or string counts could
  still inflate — or string-concatenate — the lifetime review
  total after badges stopped counting them. 統計總複習數忽略
  損壞日期與字串計數。
- **Multi-blank cloze needs every part** (desktop + mobile):
  a two-blank answer ("France; Germany") went through the
  alternatives splitter, so typing just "France" counted as
  correct in Write/Dictation. Cloze parts are now all required,
  in order, with any separator. 多格克漏字需全部打對，只打一格
  不再算答對。
- Legacy `Spacebar` key name resolves to reveal; older mobile
  sheets gained dialog roles for screen readers. 舊鍵名
  Spacebar 可顯示答案；舊 sheet 補 dialog aria。

## [3.6.2] - 2026-12-27

Dictation mode + keyboard shortcuts/accessibility, plus a v3.6.1
regression sweep. 聽寫模式＋鍵盤快捷鍵／無障礙，另含 v3.6.1
回歸檢查修復。Deck, stats and backup formats are unchanged and
stay backward compatible; no new persisted fields. 牌組、進度與
備份格式不變、向後相容，不新增持久化欄位。

### Added

- **Dictation （聽寫模式）** (desktop + mobile): text-to-speech
  reads the answer and you type what you hear, with the same
  tolerant bounded checking as Write. Cloze cards read the full
  sentence and expect the missing part; when the answer is too
  long the question is read instead and the answer is the clue.
  Replay and slow replay (TTS rate where the platform supports
  it), a first-letter hint, near-miss feedback, and a graceful
  clue-only fallback when the device has no speech. SM-2 is
  recorded once per finished card (clean first try = Good, hint /
  near / one miss = Hard, copying = Again). 聽寫模式：語音朗讀
  答案、打字聽寫，容錯比對同書寫模式；克漏字朗讀完整句、只打
  缺字，答案太長改朗讀題目；可重播、慢速重播、首字提示，無
  語音裝置可看線索繼續；每卡完成記一次 SM-2。
- **Keyboard shortcuts + accessibility** (desktop + mobile
  external keyboards): one shared mapping — `?` opens an in-app
  shortcut sheet; Space reveals (button-equivalent only), 1–4
  grades, A–D picks options, N/→ next, H hint, F star, R /
  Shift+R read aloud / slow, [ ] scope, K mistake book, * starred,
  L/W/S/D/C/T/X/G/B modes, I statistics, / search, Shift+T theme,
  Shift+L language, Ctrl+Z undo, Ctrl+N new card, Esc closes.
  Single keys pause while typing. Mobile gains aria labels/roles
  on the main controls, a progressbar, live regions and
  keyboard-reachable file pickers; focus is visible everywhere
  and reduced-motion is respected. 鍵盤快捷鍵＋無障礙：桌面與
  手機外接鍵盤共用一張對照表，`?` 開自製一覽 sheet，打字時
  單鍵不觸發；手機補 aria、進度條與即時播報，focus 可見，
  尊重 reduced-motion。

### Fixed

- **Legacy mistake-book cards demote before graduating**: cards
  that entered the book from pre-v3.6.1 progress used to leave it
  after a single correct answer; now one correct demotes and two
  in a row graduate, as documented. 舊錯題答對一次先降權、
  連對兩次才畢業。
- **Junk data cannot unlock badges**: invalid daily date keys,
  NaN/Infinity recent results and boolean Match best times no
  longer count toward achievements, and junk `last_wrong` dates
  sort last in the mistake book. 損壞日期／數值不再解鎖徽章。
- **Statistics page follows language/theme** (desktop): switching
  language redraws it, switching theme keeps it open, and it now
  scrolls with PageUp/PageDown/arrows. 統計頁跟隨語言／主題
  切換並支援鍵盤捲動。
- **Rapid sheet open/close** (mobile): a close timer can no
  longer hide a sheet that was reopened in the meantime.
  快速開關 sheet 不再被舊計時器藏掉。

## [3.6.1] - 2026-12-27

Mistake book + achievement badges, plus a boundary bug sweep.
錯題本＋成就徽章，另含邊界 bug 掃描修復。Deck format unchanged;
stats/backup gain one additive field (`recent_results`) and stay
backward compatible — older versions ignore it. 牌組格式不變；
進度／備份新增一個附加欄位（`recent_results`），向後相容，
舊版會直接忽略。

### Added

- **Mistake book （錯題本）** (desktop + mobile + CLI): cards
  answered wrong auto-collect into a new practice scope beside
  starred-only, weakest first, with a one-tap entry next to the
  starred one. One correct answer demotes a card; two correct in
  a row graduate it out of the book. Every mode (Learn / Match /
  Write / Spell / Test / Blocks / MC / exam) can drill just the
  book, and existing progress counts — cards missed before this
  version are already in it. CLI: `--mistakes-only`. 錯題本：
  答錯的卡自動收集成新範圍，與星號專練並列、最弱先練，桌面＋
  手機一鍵入口；答對一次降權、連對兩次畢業；所有模式都能只練
  錯題本；舊進度也算，以前答錯的卡已在書中。
- **Achievement badges （成就徽章）** (desktop + mobile): the
  Statistics page gains 12 badges — cumulative answers
  (10 / 100 / 500 / 1,000), longest study streak (3 / 7 / 30
  days, never re-locks), mastered cards (10 / 50 / 100) and Match
  best time (under 1:00 / 0:30). Unlocked badges show in colour;
  locked ones are dimmed with a progress bar. Badges derive from
  existing progress, so they unlock retroactively. 成就徽章：
  統計頁新增 12 枚 — 累計答題、最長連續學習（不重新上鎖）、
  掌握卡數、Match 最佳成績；已解鎖彩色、未解鎖淡化附進度條；
  依既有進度追溯解鎖。

### Fixed

- **Huge pastes no longer freeze Write/Spell** (desktop +
  mobile): typed-answer checking ran a full quadratic edit
  distance twice per variant, so pasting a very long text hung
  the app for seconds. Checking is now a single bounded pass
  that stops once the answer is known to be more than a near
  miss. 超長貼上不再卡死書寫／拼字：打字核對改為單次有界
  計算，確定不是「差一點」就停。
- **Duplicate cards no longer double-count totals**: the same
  card arriving twice (two decks in a folder, a deck loaded
  twice) inflated dashboard/statistics totals and answer counts;
  they now count once, matching starred/mastery summaries.
  重複卡不再重複計數：儀表板／統計總數與答題數只算一次。
- **Damaged backups fail cleanly**: a junk `backup_version`
  (list/text/null) crashed restore with a raw type error on
  desktop and was silently accepted on mobile; both now report
  a damaged backup. Junk daily date keys from backups/local
  storage are dropped instead of polluting streak/heatmap.
  損壞備份乾淨報錯；備份裡的無效日期不再污染連續天數／熱力圖。
- Starred quick entry now respects the tag filter on desktop
  (it counted the whole deck, then could start an empty session
  under a tag with no starred cards). 桌面星號專練入口現在
  尊重標籤篩選，不再開到空場次。
- Mobile missed-scope filter no longer string-compares junk
  counters; heatmap week count is capped at a year on both ends.

## [3.6.0] - 2026-12-27

Major update / 大更新： the complete study suite gathered into one
release, with a final regression sweep, performance work and a
fully rewritten bilingual README. 完整學習套件收官版：最終全面
回歸、效能優化、中英雙版 README 全面更新。Deck, stats and
backup formats are unchanged and backward compatible. 牌組、
進度與備份格式不變、向後相容。

### Added

- **Mode overview in the README** (English + 繁體中文， kept in
  sync): adaptive Learn, Match, Write, Spell, Test generator,
  Blocks, multiple choice, timed exam, starred-only practice,
  folders, mastery overview, Quizlet-format import and offline
  PWA — what each mode does, whether it records SM-2, and how the
  scope selector （全部 / 到期 / 錯題 / ★收藏 / 困難卡） drives them
  all. Feature tables cover every mode without broken rows.
  README 新增模式總覽（中英對等）：學習/配對/書寫/拼字/測驗/
  方塊/選擇題/計時考試/星號專練/資料夾/掌握度/匯入 Quizlet
  格式/離線，含各模式是否記錄 SM-2 與範圍選擇的關係。
- **In-app delete-confirm sheet** (mobile): deleting a card (or a
  bulk selection in the card browser) now asks in a frosted-glass
  bottom sheet with a danger pill — the last native `confirm()`
  dialog is gone, so every popup matches the app UI. 手機刪除
  確認改自製毛玻璃 sheet，不再用原生對話框。

### Fixed

- **Corrupt stats/daily data heals instead of crashing**
  (desktop core + mobile): non-object records, string/NaN/inf
  numbers and junk daily entries in stats files, backups or
  localStorage no longer crash the dashboard, mastery, Learn /
  Write / Spell queues, statistics page, streak or backup merge,
  and no longer poison totals with NaN or string concatenation.
  Records are healed at load/restore boundaries; unknown extra
  fields are preserved. 損壞的 stats/每日紀錄（非物件紀錄、
  字串/NaN/Inf 數字）自動修復，不再讓儀表板/掌握度/各模式/
  統計頁/備份合併 crash 或出現 NaN。
- **SM-2 values clamped**: ease is kept finite within
  [1.3, 10], counters never go negative, intervals cap at
  36500 days so a corrupt huge interval cannot overflow the due
  date, and unknown grades heal to Good (desktop + mobile).
- Progress bar can no longer overflow its width when done >
  total or totals are junk; `load_daily` / v1 stats migration
  tolerate non-numeric counts.

### Performance

- Mobile: `save()` serializes state once (was twice) and skips
  the localStorage write when nothing changed — render() saves on
  every interaction, so photo decks no longer re-write megabytes
  per tap. Dashboard is a single pass (card id hashed once per
  card, was three), and static `[data-i18n]` / scope-chip / grade
  node lists are cached instead of re-queried per render.
  手機效能：存檔只序列化一次、無變更不寫 localStorage、
  儀表板單趟計算、靜態節點清單快取。行為不變。

### Notes

- Same rules as always: only the Show-answer button reveals
  (tapping the card does nothing, no wobble), no native menus,
  pure-white + night themes, rounded Chinese font, icons
  unchanged, original wording throughout. 只有顯示答案按鈕
  顯示答案、點卡不反應不晃動；不用原生選單；純白＋夜晚；
  圓潤字體；圖示不動。

## [3.5.9] - 2026-12-27

### Added

- **Starred-only practice everywhere** (desktop + mobile): the
  scope selector （全部 / 到期 / 錯題 / ★收藏 / 困難卡） now drives
  *every* practice mode — Learn, Match, Write, Spell, Test,
  Blocks, multiple choice and the timed exam all draw from the
  current scope (distractor pools still use the whole deck, so
  even one starred card can start Learn/MC/Test). A one-tap
  星號專練 / Starred-only quick entry (mobile mode sheet banner
  with the starred count, desktop practice row) jumps straight
  into starred cards; with no starred cards it explains how to
  star some instead of opening an empty session. 星號專練：
  範圍選擇套用到所有模式（學習/配對/書寫/拼字/測驗/方塊/
  選擇題/計時考試都只出範圍內的卡，干擾選項仍用全牌組），
  一鍵入口附星號張數，沒有星號卡時給提示不開空場。
- **Mobile mode sheet**: the 14-pill scrolling mode bar is now
  scope chips + one 練習模式 button opening a frosted-glass
  bottom sheet (grabber, starred banner, 2-column equal mode
  tiles, spring press rebound). 手機模式入口整理成毛玻璃
  sheet，範圍 chips 留在首頁，按鈕尺寸/間距一致。
- **Offline / PWA hardening** (mobile): the service worker
  precaches the complete shell (HTML/CSS/JS, manifest, both
  icons + icon.svg, the rounded font and its licence), one
  missing asset no longer sinks the whole precache, only
  same-origin OK responses are cached, and the offline
  fallback serves index.html for navigations only. The app
  shows an offline banner, a back-online toast, an
  offline-ready toast on first install, and an update toast
  when a new version takes over. 離線/PWA 強化：完整快取
  清單（字體/圖示/全部靜態資源）、離線提示、更新提示 toast。

### Fixed

- Mobile: practice-mode buttons shared the scope chips' class,
  so tapping Learn/Match/… reset the scope to an invalid value
  and lit up every action button at once. Scope is now healed
  on load and only scope chips change it.
- Empty scopes no longer fall back to the whole deck in the
  timed exam / test generator (desktop + mobile): picking
  ★收藏 with no starred cards used to silently examine
  everything. Modes now say the scope is empty.
- Mobile: finishing Learn/Write/Spell/exam left a stale
  "again" handler that could hijack the next normal session
  after switching modes mid-flow; every session start resets it.
- Corrupt/junk stats values (strings, nulls) no longer crash
  the dashboard, statistics report, leech/accuracy checks or
  scope filtering (desktop core + AppState).
- Same Apple language throughout (spring easing, press
  rebound, continuous large radii, frosted-glass sheets,
  pure-white/night, rounded Chinese font, reduced-motion
  respected). The flashcard still never reacts to taps; only
  the Show-answer button reveals. Deck/backup formats are
  unchanged and backward compatible.

## [3.5.8] - 2026-12-27

### Added

- **Folders (local, desktop + mobile)**: group several decks
  into a folder, see the folder overview (deck count, card
  count, due, mastery progress bar), and practise the whole
  folder in one tap — cards from every deck merge into one
  session (duplicates practised once) and SM-2 progress writes
  back to each deck through the shared stats. Membership lives
  only in local settings/state; deck files and the deck format
  are untouched, and old backups without folders restore as
  before. 資料夾：把多個牌組歸入資料夾、總覽牌組/卡片/到期/
  掌握度、一鍵合併整個資料夾練習，進度回寫各牌組；資料只存
  本地設定，不動牌組檔案格式，舊備份可正常還原。
- **Mastery overview** (desktop + mobile): every deck (and
  folder) shows 未學 / 學習中 / 已掌握 (unseen / learning /
  mastered) counts with a segmented progress bar, and the card
  browser can filter by mastery bucket. 掌握度總覽：每牌組
  顯示未學/學習中/已掌握分級統計與進度條，卡片瀏覽器可依
  掌握度篩選。
- **Quizlet-format import** (desktop + mobile): paste or pick a
  Quizlet export, choose the term/definition separator (tab —
  the default export — comma, or custom) and the card separator
  (newline or custom), preview the first cards, then import as
  a new deck. Success and failure both give feedback (toast /
  summary line), duplicates and blanks are skipped with
  warnings. 匯入 Quizlet 格式：貼上或選檔、自製 sheet 選
  分隔方式（Tab/逗號/自訂、換行/自訂）、預覽前幾張再確認
  匯入，成功失敗都有回饋。
- Same Apple language throughout (spring easing, press rebound,
  continuous large radii, frosted-glass sheets on mobile,
  pure-white/night, rounded Chinese font, reduced-motion
  respected). The flashcard still never reacts to taps; only
  the Show-answer button reveals.

## [3.5.7] - 2026-12-27

### Added

- **Test generator** (desktop + mobile): pick the question count
  and any mix of multiple choice / true-false / matching /
  written, and CardMark builds one mixed paper (kinds cycled
  evenly, each card falling back to a kind it can serve — photo
  or very long cards sit out). It reuses the existing
  multiple-choice and tolerant typed-answer checking, and is the
  untimed sibling of the timed exam: SM-2 + the daily count are
  recorded exactly once per answered item (Good/Again). The
  report card shows the score, a per-kind breakdown, every
  question with your answer and the correct answer, and one-tap
  review of just the missed cards. 測驗產生器：自訂題數與題型
  組合（選擇/是非/配對/書寫混合出卷），成績單含分數、題型
  分項、每題回顧，錯題一鍵複習。
- **Blocks falling-word game** (desktop + mobile): a question
  block falls toward the ground — type its answer (tolerant
  checking; a near-miss spelling keeps your streak) to clear it
  before it lands. Clearing higher and on a streak pays more,
  every 5 clears raise the level and the fall speed, landing
  costs one of 3 lives, and the best score is kept locally.
  Pure game like Match: it never touches SM-2 stats or daily
  counts. 方塊遊戲：方塊落地前打出答案消除，速度漸增、生命值
  與計分、最佳成績本地保存，不影響複習進度。
- Both follow the same Apple language (spring easing with a
  gentle overshoot, press scale with rebound, continuous large
  radii, frosted-glass sheets on mobile, pure-white/night,
  `prefers-reduced-motion` respected on mobile). The flashcard
  itself still never reacts to taps; only the Show-answer
  button reveals, and reveal/grade/hint/skip stay disabled
  while a test item is being answered.

## [3.5.6] - 2026-12-27

### Added

- **Write mode** (desktop + mobile): see the question, type the
  answer. Checking is tolerant — case, punctuation, whitespace and
  full/half width are normalized, parenthetical notes and `/`
  alternatives are accepted, and a near-miss spelling says
  "almost, try again" without showing the answer. A plain wrong
  answer is shown and must be typed correctly once before the
  card counts as done. 書寫模式：看題目打字作答，容錯比對
  （大小寫/標點/空白/全半形正規化），拼字差一點會提示再試，
  答錯顯示正確答案並要求打對一次。
- **Spell mode** (desktop + mobile): TTS reads the answer aloud
  (question shown as the meaning clue), you type its spelling.
  A miss replays the audio and reveals one more letter of the
  masked answer; only when every letter is showing does it turn
  into the copy step. 拼字模式：語音朗讀答案、聽音拼寫，
  答錯重播並逐字提示。
- Both rounds take the 20 weakest typeable cards (long or
  photo-only answers sit out) and record SM-2 + the daily count
  exactly once per finished card — clean first try is Good,
  near-miss only is Hard, needing the copy step is Again — so
  retries never inflate intervals. The typed panel follows the
  same Apple language (spring press rebound, continuous large
  radii, frosted glass on mobile, pure-white/night); the
  flashcard itself still never reacts to taps, and reveal/grade/
  hint/skip are disabled while typing is the answer path.
  兩種模式都取最弱的 20 張可打字卡，SM-2 只在完成時記一次。

### Fixed

- **UTF-8 BOM no longer breaks the first card**: a BOM at the
  start of a deck (`\ufeffQ:` / `\ufeff## heading`, which used
  to parse as zero cards) or a CSV/TSV/Anki import (header row,
  first row, `#separator:` line, quoted first field) is stripped
  on desktop and mobile; BOM backups restore too.
  修 BOM bug：BOM 開頭的牌組/CSV 第一張卡不再解析壞掉，
  桌面與手機匯入都修。

## [3.5.5] - 2026-12-27

### Added

- **Adaptive Learn mode** (desktop + mobile): a round of the 20
  weakest cards (unseen/learning first, then due, then lowest
  accuracy). Each card needs two correct answers to be mastered —
  the second is asked reversed (answer → pick the question); a
  wrong answer drops the card back to level 0 and re-queues it
  soon, a correct-but-unmastered card returns later. SM-2 and the
  daily count are recorded exactly once per card, when it is
  mastered (Good if never missed this round, Hard otherwise), so
  rounds never inflate intervals. Mastery pips + a mastered/total
  progress bar track the round; the report lists anything still
  learning. 適應性學習模式：弱卡優先、答對升級反向出題、答錯
  重來，掌握時才記一次 SM-2。
- **Timed Match game** (desktop + mobile): pair 6 question tiles
  with their answer tiles against the clock (long/duplicate text
  sits out so every tile has exactly one partner). Mistakes are
  counted, the best time per board size is kept locally, and the
  game never touches SM-2 stats or daily counts. 計時配對遊戲：
  題目與答案配對、失誤計數、最佳成績紀錄，不影響複習進度。
- **Apple-style motion for the new modes**: spring easing with a
  gentle overshoot, press scale with rebound, staggered tile
  entrance, matched-tile pop, wrong-tile shake, and frosted-glass
  sheets (`backdrop-filter`) over continuous large radii — in
  both pure-white and night themes, with `prefers-reduced-motion`
  respected on mobile. The flashcard itself still never reacts
  to taps; only the Show-answer button reveals.

### Fixed

- **Desktop options panel no longer squeezes the card away**:
  in multiple-choice / exam / Learn the disabled Show-answer and
  grade rows hide while options are shown, so the question card
  keeps a readable height at the default window size (it had
  collapsed to ~11 px). 桌面選擇題/考試/學習模式時隱藏停用的
  顯示答案與評分列，題目卡不再被擠扁。

## [3.5.4] - 2026-12-26

### Changed

- **Mobile typography & spacing**: the question serif is slightly
  smaller with taller line-height, UI text drops the fake-bold
  (Huninn has one weight, so 600/700 rendered thick and cramped)
  in favour of 400/500, card padding and button-row gaps grow,
  and the reveal pill's letter-spacing tightens. Light/night and
  EN/ZH share the same sizes.
- **Multiple-choice options stack full-width** (mobile + desktop):
  long answers no longer squeeze into a 2x2 pill grid — each option
  is a full-width rounded card, left-aligned at 15px/1.6 with a
  circular A/B/C/D badge; short options stack too for consistency,
  and right/wrong colours are unchanged. Desktop options wrap
  instead of truncating.

## [3.5.3] - 2026-12-26

### Fixed

- **Mobile import never fails silently**: importing a `.md` file
  that parses to zero cards (or fails to read) now shows a toast
  naming the file and listing the supported formats, instead of
  doing nothing. CSV/TSV import read/parse errors, backup restore
  errors and unreadable photos likewise always toast; a successful
  import switches to the new deck and toasts how many cards landed
  in it. Long toasts stay up longer and wrap readably.

### Added

- **More deck formats** (desktop + mobile parsers in lockstep):
  `Question:`/`Answer:`, `題目：`/`答案：` (plus `Front:`/`Back:`,
  `正面：`/`背面：`), bold `**Q**`/`**A**` markers, `## Heading`
  question cards with the following content as the answer,
  front/back blocks separated by a `---` rule, and bullet-list
  Q&A (`- question` with indented `- answer` or plain answer, and
  `- front: back` pairs). `Hint:`/`提示：`, `Tags:`/`標籤：`,
  inline `#tags`, cloze and fenced code keep working in every
  format; the classic `Q:`/`A:` format is unchanged.

## [3.5.2] - 2026-12-26

### Fixed

- **Mobile responsive layout**: Statistics now sits as a pill
  to the right of the CARDMARK masthead on the same row (fluid
  `clamp()` masthead size, never squeezed or overlapped), with
  Night / language as two equal-width pills on the row below,
  so buttons never wrap into tall ovals or change size between
  English and 繁體中文. Global
  `overflow-x: hidden` plus `min-width: 0` on every row stops
  the page shifting sideways; the mode pill row scrolls inside
  the page. All buttons share one min-height/padding/font size
  with `white-space: nowrap` (360–430 px widths verified by
  CSS contract tests).

## [3.5.1] - 2026-12-26

### Changed

- **Dedicated Statistics page** (desktop + mobile): the 12-week
  heatmap moved off the home dashboard (which now shows only
  concise numbers) onto its own page — big today's date
  (month/day/weekday), daily-goal completion percent ring
  (today reviewed / goal), streak, total reviews, accuracy, due
  count, the heatmap with a legend (darker = more reviews that
  day, outlined cell = today), and last-7-days bars. Entry:
  toolbar / top "Statistics" button, with a Back button.
- **Custom deck picker on mobile**: the native `<select>` popup
  is gone; tapping the deck name opens an in-app bottom sheet
  (pure-white/night, rounded, slide-in) listing decks with card
  count, due count, star favorite and a check on the current
  deck; tap to switch, tap outside / Back to close. Desktop deck
  picking was already a custom dialog and stays consistent.
- **No clipped control text**: mobile controls get
  `line-height: 1.5` and taller min-heights so the rounded
  jf open 粉圓 glyphs are never cut off top/bottom (deck button,
  inputs, pills).

## [3.5.0] - 2026-12-25

### Added

- **Complete card library** (desktop + mobile): edit the current
  card's Q/A/Hint/Tags in place (written back to the deck file,
  photo syntax preserved; built-in examples are copied to personal
  decks first) and delete with confirmation.
- **CSV / TSV / Anki import**: `#separator`/`#columns` headers,
  Front/Back or 題目/答案 column mapping, quoted fields,
  `<br>`/HTML cleanup, duplicate questions skipped with warnings.
  CLI `--import FILE [--output deck.md]`.
- **Study heatmap + daily goal**: 12-week (84-day) heatmap and a
  daily goal (default 20, adjustable, persisted) with progress
  bar and reached celebration on both dashboards.
- **Leech cards**: wrong ≥ 4 or ease ≤ 1.6 auto-flagged with a
  card badge and a dedicated Leeches mode (`--leeches-only`).
- **Card browser**: searchable list sorted by due / accuracy /
  newest / question, multi-select bulk star / delete / add-tags.
- **Markdown formatting** on cards: **bold**, *italic*, `code`,
  links, lists, fenced code; raw HTML escaped, unsafe link
  schemes stay plain text (XSS-safe on mobile).
- **Duplicate detection**: `--check` and import flag normalized
  duplicate questions.
- **Printable HTML export**: standalone bilingual Q/A table with
  print CSS (`--export print`; desktop save dialog, mobile
  download) for browser print / PDF.

## [3.4.5] - 2026-12-25

### Fixed

- **App icon white edge line removed**: cropped the outer 128px
  ring (the original artwork's faint outline stroke) from the
  2048 master and scaled back up, regenerated every icon size
  (exe ICO, Android adaptive foreground/background, PWA and
  store icons); the outer ring is now pure black with no
  near-white pixels, so launcher masks show no white border.

## [3.4.4] - 2026-12-25

### Fixed

- **APK fixed signing + versionCode bump**: the Android workflow
  now signs the release APK with a fixed key — the
  password-protected keystore lives in the repo at
  `signing/cardmark-release.keystore` (alias `cardmark`, key
  password = store password) and only its password is kept in
  the `ANDROID_KEYSTORE_PASSWORD` GitHub Secret (shared with the
  Play AAB workflow) — and bumps `versionCode` from
  `github.run_number` (`versionName` = app version), so newer
  APKs install **over** older ones keeping app data. Previously
  every CI run produced a debug APK with a fresh ephemeral debug
  key and a static versionCode, so Android refused overwrite
  installs ("app not installed"). Without the password secret
  the workflow falls back to a debug APK and warns in the log
  that it cannot overwrite-update.
  First migration only: uninstall the old debug-signed build once
  (export a progress backup first), then future updates are
  in-place.

## [3.4.3] - 2026-12-25

### Fixed

- **Reverted tap-to-flip**: only the **Show answer** button
  reveals the answer now (desktop Space is its keyboard
  equivalent). Tapping/clicking the card body — photo cards
  included — does nothing: no reveal, no hide, and no
  press-scale/flip (rotateX) animation, fixing the card wobble
  seen in v3.4.2. Mobile swipe-to-grade is kept but only grades
  after the answer is showing; swiping before revealing no
  longer reveals it. Multiple-choice/exam rules unchanged.
  Footer hint now reads 按「顯示答案」看答案 · 顯示後左右滑評分.

## [3.4.2] - 2026-12-25

### Fixed

- **Tap/click the card to flip** (desktop + mobile): tapping the
  card body — photo cards included — now reveals the answer, and
  tapping again hides it; the Show-answer button stays. Mobile
  gestures moved to Pointer Events with tap/swipe/scroll
  classification (swipe right = Good, left = Again once revealed),
  press feedback and a flip animation that respects
  `prefers-reduced-motion`. While multiple-choice options are
  showing (MC mode, or an exam question with options) taps and
  swipes can never reveal or bypass the answer. Also fixed the
  mobile footer hint, which shared a string key with the Hint
  button and rendered as its label.

## [3.4.1] - 2026-12-25

### Fixed

- **App icon white frame removed**: the cat-and-cards icon is now
  full-bleed black to all four corners (no white border under
  Android adaptive-icon masks), regenerated at higher resolution —
  2048×2048 master (`assets/icon.png`) with matching exe `.ico`,
  mobile, adaptive-icon and store icons.

## [3.4.0] - 2026-12-25

### Added

- **Text-to-speech** (desktop + mobile): Read question / Read answer
  buttons with automatic language detection (zh-TW / en-US / ja-JP /
  ko-KR). Desktop uses only built-in OS voices — Windows SAPI via
  PowerShell (card text passed through an environment variable,
  never interpolated into the script), macOS `say`, Linux
  `spd-say`/`espeak-ng`/`espeak` — so the exe gains no dependency;
  with no voice available it shows a gentle hint instead of
  crashing. Mobile uses the Web Speech API (`speechSynthesis`).
- **Multiple-choice mode** (desktop + mobile): three distractors
  auto-built from other cards' answers (same-tag first, then
  similar length), options shuffled, tap to answer with right/wrong
  colour feedback; correct grades **Good**, wrong grades **Again**.
  Small decks degrade to fewer options, and a deck with no usable
  distractor falls back to normal reveal/grade.
- **Timed exam mode** (desktop + mobile): configurable question
  count and minutes (default 20 / 10), live countdown, automatic
  hand-in when time expires, and a report card (score, accuracy,
  elapsed time, missed list) with one-tap retry-missed. Exam
  answers also feed SM-2 and the daily counts.
- **Deck library**: desktop **Decks** panel lists current, starred
  and recent decks with per-deck card and due counts, one-tap
  switching and star-to-pin (persisted in settings). Mobile keeps
  several imported `.md` decks at once — import multiple files,
  switch from the dropdown, star favourites, counts shown; the
  old single-deck state migrates automatically.
- **Progress backup / restore** (desktop + mobile): export a
  versioned, timestamped JSON backup (stats, favourites, daily
  records, settings; mobile also carries its decks) and restore
  after confirmation as **merge** (per card the record with more
  reviews wins, stars are OR-ed, daily counts take the max — an
  older backup never erases newer study) or **overwrite**. The
  format is shared: every record carries its question/answer, so
  desktop and mobile re-key progress with their own card-id
  functions and the same file works both ways.

## [3.3.0] - 2026-12-25

### Changed

- **Rounded Chinese type**: bundled **jf open 粉圓 2.1** (justfont
  open huninn, SIL OFL 1.1) — every Chinese UI label
  （開啟／拍照圖片／搜尋／新增卡…) and Chinese card content now
  renders in the rounded face on desktop (privately registered TTF)
  and mobile (`@font-face` woff2 in `mobile/fonts/`, full glyph
  coverage). Latin keeps Playfair Display + Inter; system
  Traditional-Chinese fonts remain the fallback.

### Fixed

- Windows: legacy-data migration now reports copied files with
  posix separators (`decks/a.md`, not `decks\a.md`), fixing the
  v3.2.0 EXE workflow test failure on Windows.

## [3.2.0] - 2026-12-25

### Changed

- **Renamed to CardMark** (formerly MD-FLASHDRILL): display name
  CardMark / masthead CARDMARK, technical name `cardmark`, repo
  `Iuuuroot/cardmark`, downloads `cardmark.exe` /
  `cardmark-v<version>.apk`. Tagline: *Your Markdown notes are
  already flashcards.* / 你的 Markdown 筆記就是字卡。
- **New cat app icon** (professional black-and-white card + cat):
  Android adaptive icon, Windows exe icon, PWA icons and the Play
  store icon all use it.
- **Android package id** is now `com.iuuuroot.cardmark`, so phones
  treat CardMark as a new app: reinstall required and old mobile
  data does not migrate automatically. Desktop progress migrates
  automatically from `%APPDATA%\md-flashdrill\` to
  `%APPDATA%\cardmark\` (old folder kept); the mobile PWA copies
  its legacy `localStorage` key to the new one.
- CLI: new `cardmark` command; legacy `flashdrill` still works.

### Added

- **Google Play listing kit** (`store/`): bilingual store copy,
  privacy policy page, content-rating answers, closed-testing
  (12 testers × 14 days) steps, screenshot specs, and signing
  setup. New manual `build-aab.yml` workflow builds a signed
  Play Store AAB from GitHub Secrets (fails loudly without them).

## [3.1.0] - 2026-12-25

### Changed

- **Pure-white light theme**: the cool-mist field is retired — the
  light background is now pure white (`#ffffff`) on desktop and
  mobile, with whisper-grey (`#f7f7f8`) cards/panels, 1px hairlines
  and soft shadows keeping the layers readable on white.

### Added

- **Hint button** under Show answer (desktop + mobile, `H` key on
  desktop): shows the deck's optional `Hint:` line — new in the
  deck format, multi-line, before or after `A:` — or an auto hint
  (first character + length + tags) that never contains the full
  answer. The answer stays hidden.
- **Next card （下一題）**: skip without grading — no stats, daily
  count or streak change. Desktop button + `→` / `N` keys
  (Ctrl+N still creates a card); mobile button beside Hint.
- **Camera / Album split** (mobile): separate **拍照** (camera,
  `capture`) and **選圖** (album, no `capture` so the Android
  WebView opens the gallery picker) entries.
- **Night theme** (desktop + mobile): deep-black field (`#0b0b0f`),
  dark-grey cards, white labels and an inverted white pill with
  black text. Every surface follows — dashboard, search, popovers,
  summary sheet, switches, progress, grades and icons. Toggle with
  the ☀/☾ button in the header; the choice persists
  (`settings.json` on desktop, `localStorage` on mobile) and
  applies instantly without restarting.

## [3.0.0] - 2026-12-25

### Added

- **Study dashboard**: a white rounded strip above the card shows
  due today, total cards, lifetime accuracy, the consecutive-day
  study streak, today's review count, and a canvas last-7-days bar
  chart. Daily review counts are recorded in the stats file
  (format v3, fully backward compatible: v1/v2 files load and
  migrate, and older callers saving stats never erase daily data).
- **Card search & browse** (toolbar / Ctrl+F): live search across
  question, answer and `#tags`; click a result to jump to that
  card. Empty results show a friendly hint.
- **New text card** (toolbar / Ctrl+N): add Q/A/tags in-app,
  appended to the open deck — or `decks/my-cards.md` in the
  app-data folder when only the built-in examples are open — then
  drill it immediately, mirroring the photo-card flow.
- **Star favourites**: star the current card (persisted in the
  stats record); a new **Starred / 收藏** mode drills only starred
  cards. CLI gains `--favorites-only` and `--search TEXT`.
- **Undo last grade**: Undo button, Ctrl+Z or U restores the card,
  its SM-2 record, session counters and daily counts.
- **Session summary sheet**: finishing a round shows accuracy,
  time, reviewed count and the Again/Hard/Good/Easy distribution
  as bars, with **Practice again** and **Missed only** actions
  (replacing the old summary popup).
- **Mobile PWA** (`mobile/`): installable, offline-capable single
  page app in the same cool-mist design — sample deck, `.md`
  import, tags/cloze/image rendering, tap/swipe flip and grading,
  SM-2 in `localStorage`, due/all/missed/starred modes, shuffle,
  search, favourites, text + photo cards (downscaled, storage
  hint), deck `.md` export, 繁中/English.
- **Android APK**: Capacitor config (`com.iuuuroot.mdflashdrill`,
  `webDir: mobile`) plus `.github/workflows/build-apk.yml`
  (Node 20 + Java 17, `cap add android` when missing, `cap sync`,
  `gradlew assembleDebug`) publishing
  `md-flashdrill-v<version>.apk` to the same GitHub Release as the
  Windows EXE, with appended notes and a shared concurrency group.

## [2.9.1] - 2026-12-25

### Fixed

- **拍照上傳 is back, first in the menu**: the toolbar button reads
  **拍照/圖片 (Photo / Image)** with the camera glyph, and its menu
  leads with **拍照上傳 (Take / upload photo)** — the v2.8.0 phone-photo
  flow — followed by 上傳圖片 / 多張上傳 / 貼上圖片 (Ctrl+V). All four
  actions, both languages, one tap away.
- **Apple-round everywhere**: the square native Tk menu is replaced by
  a canvas-drawn squircle popover (continuous-curvature radius 20,
  frosted white shell, soft stacked shadow, hairline edge, icon-badge
  rows, concentric rounded hover highlight, spring scale/fade
  entrance, outside-click/Esc dismissal, Up/Down + Enter). The tag
  picker drops the square native combobox listbox for the same
  rounded popover, text fields sit in squircle containers with a
  focus ring, and the adjust panel, statistics sheet and preview
  sheet are rounded panels with soft shadows. Corner radii step up
  across the board (card 28 → 34, panel 20 → 26, control 14 → 18,
  grade buttons fully capsule) and every rounded rect is now drawn
  as a superellipse arc, so curvature eases into the straight edges
  the way Apple's continuous corners do.

## [2.9.0] - 2026-12-25

### Added

- **Image upload （上傳圖片）**: the toolbar **Photo / 照片** button
  becomes **Image / 圖片** (new `image` glyph, 35 icons total) with
  a small menu — **Upload image**, **Upload multiple**, and
  **Paste image**. Multi-select walks the batch one preview sheet
  at a time （第 n / 共 m 張） with skip-this-one, cancel-all, and a
  **Use filenames as answers** quick path; saving lands on the
  first new card with an added-count summary.
- **Clipboard paste**: Ctrl+V anywhere outside a text field (or the
  menu item) pastes a copied picture straight into the preview
  sheet via Pillow `ImageGrab` — bundled in the exe; an empty
  clipboard or missing Pillow shows a quiet hint, never a crash.
  Text paste inside entries is untouched.
- **Image placement**: the preview sheet gains an **Image in
  Question / Answer** segmented control. Answer-side images write
  the prompt as the question and the Markdown image under `A:`
  (optional answer text below it); required-field wording follows
  the placement. Formats, EXIF orientation, timestamped `assets/`
  names and missing-image placeholders carry over from v2.8.0.
- Drag-and-drop is intentionally not bundled: `tkinterdnd2` ships
  native tkdnd binaries whose PyInstaller packaging could not be
  verified on Windows here, so multi-select + paste cover the flow
  without risking the exe build.

## [2.8.0] - 2026-12-25

### Added

- **Photo cards （拍照上傳）**: the desktop GUI toolbar gains a
  **Photo / 照片** button (new `camera` glyph, 32 icons total).
  Pick a phone photo (JPG/PNG/WebP/GIF/BMP), preview it in a white
  sheet in the same design language, add an optional question, the
  answer and tags, and save. The photo is copied into an `assets/`
  folder beside the deck with a timestamped filename (never
  overwritten), the card is appended to the deck as plain Markdown
  (`Q: ![photo](assets/...)`), and the drill jumps straight to the
  new card. With only the built-in examples open, photo cards are
  saved to a personal `decks/my-photos.md` in the app-data folder.
- **Photo rendering in cards**: Markdown images in a question or
  answer render inline — aspect preserved, rounded corners, height
  capped, refitted on window resize, EXIF orientation honoured, text
  and photo interleaved. A missing photo shows a graceful
  placeholder; CLI `--check` warns about missing image files without
  failing, and typed-answer checking ignores the image markup.
- **Pillow as the one optional dependency**: bundled into the
  Windows exe by both the GitHub Actions workflow and
  `BUILD_WINDOWS_EXE.bat`; from source it is the `gui` extra
  (`pip install ".[gui]"`). Without Pillow the app still runs —
  PNG/GIF photos render through Tk itself and other formats show a
  placeholder. The CLI remains zero-dependency.

## [2.7.1] - 2026-12-25

### Changed

- **All-caps wordmark**: the desktop GUI masthead now reads
  **MD-FLASHDRILL** in Playfair Display SemiBold with subtle
  letterspacing, stepping down 38 → 35 pt because all-caps runs
  wider, so it keeps clear air before the arch motif and language
  switch. The window title (English and 繁體中文) and the README
  main headings match. Technical names — repository, commands,
  paths, `md-flashdrill.exe` — stay lowercase `md-flashdrill`.
  Layout, palette, icons, motion and features are unchanged.

## [2.7.0] - 2026-12-25

### Changed

- **Fashion editorial typography** for the desktop GUI: the plain
  system sans is replaced by two bundled OFL families so the exe
  looks designed on every Windows machine. **Playfair Display
  SemiBold** (high-contrast display serif) sets the magazine-masthead
  wordmark — tracked `FLASHCARDS · SM-2` folio line above — and the
  card question; **Inter** Regular / Medium / SemiBold sets buttons,
  labels, answers and numbers. Section labels (Question / Mode /
  More, 題目／模式／更多) become letterspaced micro-labels, tags
  become uppercase folio marks, the reveal pill is tracked out, and
  the type scale (masthead 38 / question 27 / answer 20 / body 12 /
  micro-label 10) carries the hierarchy. Layout, cool-mist palette,
  icons and fluid motion from 2.6.0 are unchanged.
- **Bundled fonts, privately registered**: static TTF instances
  (variable fonts render unreliably through Tk/GDI) ship in `fonts/`
  (~1.2 MB total) with their SIL OFL 1.1 licence texts, embedded by
  both the GitHub Actions workflow and `BUILD_WINDOWS_EXE.bat`
  (`--add-data "fonts;fonts"`). At startup they are registered for
  this process only (`AddFontResourceExW` / `FR_PRIVATE` on Windows,
  fontconfig app fonts on Linux, CoreText process scope on macOS);
  any failure falls back to system font stacks without crashing.
  Chinese UI text routes to the platform Traditional-Chinese font
  (Microsoft JhengHei UI / PingFang TC / Noto Sans CJK TC) instead
  of relying on glyph substitution; card content falls back per
  glyph. Pure numbers keep a fixed-width face so counting values
  never jitter.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. New
  `tests/test_typography.py` guards the font files, licences,
  embedding budget, registration fallback, type scale and
  letterspacing/CJK routing.

## [2.6.0] - 2026-12-25

### Changed

- **Cleaner, clearer main screen** for the desktop GUI: the six
  stacked control rows are gone. The main screen is now header, one
  slim Open / Adjust / Start toolbar, a one-line summary of the
  current mode, tag and active options, the card, the black
  Show-answer pill, grades and progress — the card is the single
  focal point.
- **Collapsible Adjust panel**: mode, tag, shuffle / reverse /
  typed-answer / reduce-motion switches, plus folder, examples,
  statistics, CSV / Anki export and deck check, move into a white
  Apple-Settings-style panel that height-morphs open and closed
  (default collapsed). The bottom button row is removed; the
  summary line keeps the collapsed state fully legible.
- **De-yellowed background**: the field shifts from yellow-leaning
  sage (`#C7D0C8`) to a cool blue-grey mist (`#C9D2D0`, blue
  channel at or above red), with void / shadow / track / hairline /
  badge tokens cooled to match. White cards and the black pill
  accent are unchanged; design tests now assert the field and its
  neighbours never read yellow (B >= R, hue in the cool sector)
  alongside the existing contrast contract.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All icons
  and fluid motion (spring pill, switch stretch, press rebound,
  card flip, height morphing, reduce motion) are preserved; every
  previous control remains reachable in the Adjust panel.

## [2.5.0] - 2026-12-25

### Changed

- **Sage-mist light redesign** of the desktop GUI, following the
  reference artwork: soft sage-grey-green field (`#C7D0C8`), content
  floating on pure-white large-radius cards with soft sage shadows,
  and a white / light-grey / grey / black palette. Black replaces
  Apple blue as the single accent — the primary action is a black
  pill with white text, switches turn black when on, and progress
  is a fine black line. Segmented controls sit on a light-grey
  track with a white gliding pill; grade buttons are white cards
  with desaturated semantic glyphs.
- **Motif and material details**: a quiet arch outline with a
  four-point sparkle in the header echoes the reference; hairline
  dividers, concentric corner radii, generous whitespace, tabular
  numbers and the 30-glyph SF Symbols-grade icon system (now dark
  line work in light-grey icon badges) are preserved. Statistics
  sheet, typed-answer entry, tag combobox, dropdown and scrollbars
  are fully light — no dark components remain.
- Design-token tests rewritten for the light contract
  (`tests/test_design.py`): sage field, white cards, black accent,
  neutral surfaces, desaturated semantics and WCAG-style contrast
  ratios for text on white and on sage.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All v2.4.0
  icons and v2.2.0 fluid motion are preserved.

## [2.4.0] - 2026-12-25

### Added

- **SF Symbols-grade icon system** for the desktop GUI: 30 vector
  glyphs (doc, folder, book, stack, clock, tag, shuffle, keyboard,
  eye/eye-slash, chart, shield, globe, flame, target, …) defined as
  data on one 24x24 design grid, drawn with a single stroke weight
  (1.875), round caps/joins and at most two tonal layers — no emoji,
  no mixed styles. Controls reference glyphs through one registry
  (`CONTROL_ICONS`), rendered on a fixed 16/18/20 px ladder and
  optically centred beside their labels.
- **Icon-first, fewer words**: toolbar, bottom actions and switches
  pair glyphs with short labels; mode segments carry glyphs; switch
  rows sit in Apple-Settings-style concentric icon badges that
  brighten toward the accent and breathe with the press-stretch;
  card Question/Answer labels, progress, streak and accuracy are
  glyph-led; the reveal button crossfades eye -> eye-slash.
- **Material refinement**: layered obsidian ladder
  (`#000000` -> `#0A0A0E` -> `#141418`), specular top-edge highlight
  on the card, buttons and badges (metal-chamfer light), hairline
  borders and diffuse shadows unchanged in spirit.
- Headless icon-contract tests (`tests/test_icons.py`): registry
  completeness, coordinates on-grid, single stroke/round terminals,
  size ladder, concentric badge radius, centred scaling.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All v2.3.0
  restraint and v2.2.0 fluid motion are preserved.

## [2.3.0] - 2026-12-25

### Changed

- **Apple-grade restrained redesign** of the desktop GUI — less, but
  more expensive: obsidian/graphite surfaces (`#0B0B0F` / `#16161A`),
  a single accent (Apple blue `#0A84FF`) for the primary action,
  progress and switch-on state, and desaturated semantic colours
  reduced to small grade dots and feedback text. No gradients, no
  neon, no badges.
- **Breathing room**: 40 px page margins, a quiet wordmark header,
  secondary actions demoted to a calm toolbar, and the card left as
  the single focal point floating on the dark field with a hairline
  highlight border and an extremely diffuse shadow.
- **Continuous geometry**: concentric corner radii throughout
  (card 28, panel 20, controls 14, segmented pill = track − padding),
  pill-shaped secondary buttons, hairline outlines instead of fills.
- **Typography**: system sans stack (SF / Segoe UI / Microsoft
  JhengHei UI / PingFang TC), large tight title, muted secondary
  labels, tabular figures for progress and streak numbers.
- All v2.2.0 fluid motion is preserved (spring segmented pill,
  `UISwitch` press-stretch, press/rebound buttons, card flip,
  directional transitions, height morphing, reduce motion), plus a
  restrained fade-and-rise entrance.
- Headless design-token tests (`tests/test_design.py`) pin the
  restraint contract: neutral surfaces, exactly one saturated
  accent, concentric radii, spacing scale and font-stack order.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number.

## [2.2.0] - 2026-12-25

### Added

- **iOS fluid-interface motion** for the desktop GUI — the whole
  interface now moves like a native SwiftUI app instead of snapping:
  - Segmented controls (language 繁體中文/English, mode
    all/due/missed) with a white pill that glides on a damped spring
    (~320 ms), label colours crossfading as it passes.
  - Native `UISwitch`-style toggles (shuffle / reverse / typed answer
    / reduce motion): spring thumb with slight overshoot, press-and-
    hold thumb stretch, drag-to-toggle, track colour crossfade.
  - Tactile button feedback everywhere: press shrinks to scale 0.965
    with a brightness lift (80 ms), release rebounds on the iOS
    damping curve (220 ms).
  - Card flip on reveal, directional slide + fade between cards,
    modes and languages, smooth height morphing for the typed-answer
    row and the statistics panel (the bottom bar never jumps or
    clips), an animated progress bar, and streak/accuracy numbers
    that count to their new values.
  - Every animation is interruptible: re-tapping mid-flight redirects
    motion from its current value and velocity instead of queueing.
- **Reduce motion** toggle (remembered in settings) collapses all
  travel to instant cuts/fades.
- Headless unit tests for the motion engine (`tests/test_animation.py`):
  easing curves, spring convergence/overshoot, interrupt retargeting,
  colour/geometry helpers and reduced-motion behaviour.

### Changed

- GUI visual refresh: deeper iOS-style dark theme, rounded shadowed
  card, colour-coded grade buttons, refined spacing and type scale.
- Mode/language/tag changes now restart the session immediately with
  a directional transition (no separate Start press needed, though
  the Start button remains).
- Statistics open as an inline expanding panel instead of a dialog.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number.

## [2.1.0] - 2026-12-25

### Added

- **Desktop GUI** (`flashdrill_app.py`) — a zero-dependency tkinter app
  sharing the exact same core logic as the CLI: open deck files or
  folders, load the built-in examples, big-card display with scrollable
  multi-line/code answers, Again/Hard/Good/Easy grading (keys `1`–`4`,
  Space to reveal), progress bar, streaks and a session summary.
- **GUI modes and panels** — all / due / missed review, tag dropdown
  filter, shuffle, reverse, typed-answer checking, a statistics panel,
  deck checking with an issue list, and CSV / Anki TSV export dialogs.
- **Bilingual UI** — English / 繁體中文 switcher (Traditional Chinese by
  default), remembered between launches.
- **Standalone Windows executable** — `BUILD_WINDOWS_EXE.bat` builds
  `md-flashdrill.exe` locally with PyInstaller (sample deck and examples
  embedded); `.github/workflows/build-exe.yml` builds it on
  `windows-latest` and publishes it to the matching GitHub Release.
- **Per-user persistence for the app** — progress lives in
  `%APPDATA%\md-flashdrill\stats.json` on Windows
  (`~/.local/share/md-flashdrill/` on Linux, Application Support on
  macOS), and recently opened decks reopen automatically at startup.
  `FLASHDRILL_HOME` / `FLASHDRILL_STATS_FILE` override the locations.
- Headless unit tests for the GUI session controller, app state and
  path logic (`tests/test_flashdrill_app.py`); `md-flashdrill` console
  script added to `pyproject.toml`.

### Compatibility

- CLI behaviour is unchanged; the GUI reads and writes the same
  version-2 stats format as the CLI.

## [2.0.0] - 2026-12-25

### Added

- **SM-2 spaced repetition** — grade each card Again / Hard / Good / Easy
  (`y`/`n` still work); ease, interval, reps, due date and last-reviewed
  date are stored per card. `--due-only` reviews only cards that are due.
- **Multi-line questions and answers**, including fenced code blocks
  (blank lines inside a fence no longer split a card).
- **Tags** — inline `#tag` in the question or a `Tags:` line;
  filter with repeatable `--tag`, inspect with `--list-tags`.
- **Cloze deletions** — `{{answer}}` in a question becomes the answer
  when no `A:` line is given, and is shown as `[...]`.
- **Reverse mode** (`--reverse`) and **typed-answer mode** (`--type`)
  with forgiving answer normalization.
- **Multiple decks and directories** — pass several files, or a directory
  to load every `*.md` deck recursively.
- **`--limit N`** and **`--seed`** for reproducible shuffled sessions.
- **`--check`** — validate decks (missing answers, duplicate cards,
  unclosed code fences) with `file:line` diagnostics.
- **`--stats`** — statistics report (reviewed, due, mastered, accuracy, tags).
- **`--export csv|anki`** with `--output` — CSV, or Anki-importable TSV.
- Terminal polish: progress bar, ANSI colors (`--no-color` / `NO_COLOR`
  honored, auto-disabled when not a TTY), streaks, and a session summary
  with accuracy, best streak and elapsed time.
- `pyproject.toml` — installable with pip, provides the `flashdrill`
  console script.
- Example decks in `examples/`, a unittest suite in `tests/`, and a
  complete English + Traditional Chinese README.

### Changed

- Stats are now stored in a versioned format keyed by a stable
  question+answer hash. **v1 stats files are migrated automatically.**
- Exit codes: `2` for missing files / usage errors, `1` for empty decks
  and `--check` problems, `0` otherwise.
- Progress is saved even when a session is interrupted (Ctrl+C).

### Compatibility

- The original usage still works unchanged:
  `python flashdrill.py sample_deck.md [--shuffle] [--missed-only]`

## [1.0.0]

### Added

- Initial release: parse Markdown `Q:`/`A:` cards, `--shuffle`,
  `--missed-only`, and JSON right/wrong statistics.
