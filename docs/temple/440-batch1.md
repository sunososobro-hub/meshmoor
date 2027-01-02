# #440 第一批 — 素材候選驗收

範圍：正殿六種可組裝零件（台基三階、紅磚牆、門面、圓石柱、斗拱、燕尾瓦頂）、觀音、籤筒、筊杯一對；每種近中遠三份 GLB。組裝示意見 [440-hall-assembly.json](440-hall-assembly.json)，不屬於遊戲專用配置。室內示意使用既有 altar_table、lotus_throne，展示桌僅為渲染輔助，不是本批新資產。線香、跪墊與後續家具不在本批。

- glTF 公尺、Y-up、+Z 正面。正殿組裝實測 X/Y/Z 11.041/8.066/8.618 m，觀音高 1.600 m、底平；未放大配合蓮座。籤筒含籤高 0.397 m；單片筊杯約 0.09 m。
- 貼圖由庫內既有 CC0 色圖及法線衍生；觀音頭部和手部依既有 CC0 guest_2、hands_human 網格調整，無第三方新素材。參考圖僅用於審查對照，未作為貼圖。
- 本地逐一驗證新增 27 GLB 的 budget、UV、法線、PBR、LOD 及尺寸；[數據明細](440-batch1-validation.json) 中 PASS_STRUCTURAL 只代表結構性檢查，不代表美術驗收。
- 真實 GLB 以 Blender Cycles CPU 渲染： [正面](../shots/refine/440-compare-front.jpg)、[側面](../shots/refine/440-compare-side.jpg)、[室內](../shots/refine/440-compare-interior.jpg)、[觀音](../shots/refine/440-compare-statue.jpg)、[供品](../shots/refine/440-compare-props.jpg)。
- 美術未達定案圖的細節密度：屋脊雕花與灰色裝飾尚簡化、磚縫偏細；觀音臉、冠、衣褶及舊貼金仍為簡化表現；筊杯及籤筒磨損亦為近似。提交候選供人工檢視，不視為美術通過。
- 開門可見室內，但未驗證遊戲角色碰撞、WebGPU/WebGL2 或手機 FPS。無完整 Git clone，未重跑 catalog 更新及全庫 CI；索引僅加入本批項目。未修改遊戲。

重建（完整 repo、Blender 4.x；從 repo 根執行）：
```sh
blender -b -t 8 -P tools/temple/batch440.py -- --build-only
# 對本批 27 個 GLB 個別執行 python tools/bake.py <path>
python tools/check.py --budget
blender -b -t 8 -P tools/temple/batch440.py -- --render-only
```
