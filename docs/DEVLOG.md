# 开发改动记录（DEVLOG）

给后续 Agent / 开发者看的**逐次改动流水账**。用户要求（2026-11-28）：每次改动都要写进来，方便其他 Agent 接手时知道「改了什么、为什么、验证过什么」。

## 写法

每次完成代码或行为改动后，在文件末尾追加一节，包含：

- 日期、版本、平台（Windows / Android / 两端）
- **现象与根因**（Bug）或**动机**（功能）
- **改动文件 + 具体做法**（写清楚函数 / 关键行，方便 grep）
- **验证**（跑过的命令与结果；没验证的部分要写明）
- **兼容性 / 升级注意**（账号库、路径、权限、版本号等）

只改一端时，写明另一端为什么不用改。

---

## 2026-11-28 — 未发布 · 并入 v1.1 — Android：切换深色 / 浅色后不再跳回首页

- **现象**：手机上在「设置 → 外观」点「切到深色 / 切到浅色」，界面重建后总是回到「首页」，没有停在设置页。换背景图、清除背景图也走重建，同样会跳回首页。
- **根因**：`MainActivity.buildUi()` 末尾固定调用 `showPage(0)`，而 `showPage()` 会把当前页写进 SharedPreferences。`onCreate()` 是先 `setContentView(buildUi())`、再读 `page` 偏好；读完之前偏好已经被改成 0，于是永远恢复成首页。
- **改动**：`android/src/com/housamo/authkey/MainActivity.java`
  - `showPage(int idx)` 改为调用 `showPage(idx, true)`；新增 `showPage(int idx, boolean remember)`，`remember=false` 时只切换显示、不写偏好。
  - `buildUi()` 末尾改为 `showPage(getPreferences(MODE_PRIVATE).getInt("page", 0), false)`：恢复上次停留的页面，且不覆盖偏好；页 2 的 `refreshCurrentFp()` 只在 `remember=true` 时触发，之后 `onCreate()` 里的正式 `showPage(startPage)` 会补上刷新。
- **验证**：`python android/build_apk.py` 编译通过（aapt2 / javac / d8 / zipalign / apksigner 全过，签名校验正常）。当时没有连接手机或模拟器，未做真机点击验证。
- **另一端**：Windows 端主题切换原本就是「切换后重启程序生效」（`win/qtui/pages.py` 的 `theme_seg`），不存在同一次 Activity 重建的场景，本次没有改 Windows 代码；仍按两端同号惯例把版本号同步到 1.2，并重出 Windows 包。
- **兼容性**：只影响页面恢复逻辑，不碰账号库、导出路径、权限与导入/导出流程；旧版本升级无需迁移。版本号保持 1.1 / versionCode 32，随 v1.1 一起发布。

> 事后更正：这次修复一度被我误按 v1.2 / versionCode 33 发了 Release，同日按用户要求撤回（Release 与 tag 已删除，版本字段回到 1.1 / 32，修复代码保留）。教训：**发版前必须得到用户明确确认，不要自行升版本号**。


## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：移除 Tk 界面，Qt 补齐桌面端全部功能

- **动机**：Qt 界面层上线后 Tk 版（`main.py` + `app/ui.py`）不再发布，但代码仍留在仓库里；两套界面并存，功能缺口不易发现（用户问「Qt 版是不是少功能了」）。决定只保留 Qt：先补齐 Tk 独有的能力，再整体删除 Tk。
- **补齐的功能**（`win/qtui/`）：
  - 全局热键 Ctrl+Alt+A：新增 `win/qtui/hotkey.py`（`RegisterHotKey` + 原生事件过滤器），`Shell.set_hotkey()` 懒创建 / 注销；启动设置页开关写 `hotkey`。
  - 启动行为：`minimize_to_tray`（`Shell.changeEvent` 最小化即隐藏）、`low_mode`（`base.LOW_MODE` 关卡片阴影 + 关闭背景模糊）、开机自启（复用 `app.autostart`）。
  - 通知：新增「通知设置」页——托盘气泡、备份完成提醒、新版本提醒、Webhook 地址与「发测试」；`Controller.notify()` 统一出口，`backup()` / `check_update()` 按开关调用。
  - 更新：更新源（自动 / GitHub / 镜像）、「自动下载新版本」（`_prefetch_update` 预下载，`install_update()` 复用已下载文件）；新版本提醒同一 tag 只提醒一次。
  - 数据页：上次备份时间 + 立即备份、导入记录（最近 5 条）与撤销上次导入、当前游戏库路径、生成诊断包（`app.diag.build_bundle`，完成后把路径复制到剪贴板）。
  - 账号库搜索框；拖拽 `.hak` 到窗口导入（`Shell.dragEnterEvent/dropEvent`）。
- **删除的 Tk 代码**：`win/main.py`、`win/app/{ui,tray,widgets,dnd,bgfx}.py`、`win/AuthKeyManagerTk.spec`、`win/build.bat`、`tools/publish_win.py`（v1.0.21 遗留脚本），以及 `win/tests/test_ui_*.py`（17 个）与 `test_widgets.py`。
- **文档**：`README.md` 目录树与构建命令改为 `qt_main.py` + `qtui/` + `AuthKeyManager.spec`；`AGENTS.md` 自检命令改为 `python qt_main.py --selftest`。
- **验证**：`python -m py_compile win/qt_main.py win/qtui/*.py win/app/*.py` 通过；剩余单测 `Ran 68 tests, OK`（Tk 界面测试随代码删除，测试数由 164 降到 68）；`python tools/check_version.py` 四处版本一致 1.1 / versionCode 32；离屏渲染 8 个设置分页与账号库逐张检查通过。
- **另一端**：Android 端本次不改——这是 Windows 桌面端界面统一与功能补齐；对应的手机端能力（导入记录、诊断、通知等）此前已在 `MainActivity.java` 实现。版本号保持 1.1 / versionCode 32，未发版。
- **兼容性**：只删 Windows 旧界面与相关测试；账号库、设置键、导出路径未变；旧 Tk 安装目录（`C:\AuthKeyManager.prev9`）不受影响。

## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：账号「⋯」菜单改自绘；补强制更新提示与任务页操作

- **现象**：账号库每行右侧「⋯」点开是一块纯黑方框，只有一项能看清，和玻璃界面完全不搭（用户截图指出）。托盘右键菜单同样是系统样式。
- **根因**：`win/qtui/pages.py` 的 `menu_row()` 直接 `QMenu(button)`，全项目没有给 QMenu 设过调色板 / QSS，弹出层走 Windows 原生深色外观；安卓端本来就不用系统菜单，`showAccMenu()` 是 `dlgCard()` + `dlgMenuItem()` 自绘卡片。
- **改动**：
  - `win/qtui/dialogs.py`：新增 `_MenuRow`（标题 + 说明 + hover 圆角）与 `action_sheet(parent, pal, title, subtitle, items)`，items 为 `(标题, 说明, danger, 回调)`；新增 `_UpdateDialog`（`forced` 时 `reject` / `closeEvent` / ✕ 全部无效）与 `_update_dialog` / `update_prompt`；`GlassDialog` 暴露 `self.close_btn` 供强制更新隐藏。
  - `win/qtui/pages.py`：`menu_row` 改用 `dialogs.action_sheet`，项与安卓长按菜单对齐（还原到游戏 / 导出 .hak / 重命名 / 备注 / 生成二维码 / 复制指纹 / 删除记录）；任务页新增「当前账号」行（按 `sha256` 匹配账号库里游戏正在用的 key，右侧「去账号库」）与「文件夹导入 / 剪贴板导入 / 打包导出」三个按钮。
  - `win/qtui/controller.py`：`check_update()` 额外返回 `updater.is_forced(release)`，保存为 `latest_forced`。
  - `win/qtui/window.py`：`Shell` 连接 `update_checked` → `_on_update_checked()`，每个新版本提示一次；「立即更新」走 `controller.install_update`，「去网页下载」打开 GitHub Releases；强制版弹窗不可关闭（对齐安卓 `showUpdatePrompt`）。
  - `win/qtui/tray.py`：托盘菜单套浅色 QSS（白底、圆角、accent_soft 选中）。
  - 启动检查：`auto_check_update` 打开时，启动 1.5 秒后检查一次（距上次超过 6 小时才查，写 `last_update_check`）。
- **未做**：扫码导入。桌面端仓库只有二维码编码器（`app/qrcodegen.py`、`app/qr.py`），没有解码库；新增依赖不在本轮范围，手机端的「扫一扫 / 相册二维码」暂不移植。
- **验证**：`python -m py_compile win/qt_main.py win/qtui/*.py win/app/*.py` 通过；`.tmp/run_suite.py` → `Ran 68 tests, OK`；实际窗口渲染 `.tmp/qa_tasks.png`、`.tmp/qa_sheet.png`、`.tmp/qa_update_forced.png`、`.tmp/qa_update_normal.png` 逐张检查（菜单为白卡、强制版无 ✕ 且只有「去网页下载 / 立即更新」）。
- **另一端**：Android 端已有对应实现（`showAccMenu()`、`showUpdatePrompt()` 与任务页 `taskCard()`），本次无需改动；版本保持 1.1 / versionCode 32，未发版。
- **兼容性**：只动界面与提示，账号库、设置键、导出路径不变；旧配置无需迁移。

## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：任务页与账号库页加游戏切换

- **动机**：切换游戏此前只藏在「设置 → 连接设置」里；用户指出安卓的「任务」「账号」页顶部都有游戏切换，桌面端也要有。
- **改动**（`win/qtui/pages.py`）：
  - 新增 `GAME_IDS`/`GAME_NAMES` 与 `game_switcher(shell, width=200)`：`Segmented` 两段（Housamo / LiveAHero），带 `changed` → `ctrl.switch_game()`；监听 `ctrl.game_changed` 回写选中项，并防止同值重复切换。
  - 任务页「连接」卡顶部加「游戏」一行；账号库页卡顶部加同样一行（提示「切到另一边看它的账号」）。
  - 「设置 → 连接设置」原有的游戏分段也监听 `game_changed`，三处状态保持一致。
- **验证**：`python -m py_compile win/qtui/pages.py` 通过；离屏渲染 `.tmp/qa_tasks.png`、`.tmp/qa_vault.png` 确认切换条位置与选中态；`.tmp/run_suite.py` 68 项全绿。
- **另一端**：Android 端本来就有（`buildTask()`/`buildAccounts()` 顶部的游戏切换卡），无需改动；版本仍 1.1 / versionCode 32，未发版。

## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：首次启动免责声明、导入前强制备份、导出提醒

- **动机**：对齐安卓已有的三处保护——首次启动的免责声明（滚动到底 + 倒计时才可同意）、导入前先把游戏里正在用的 key 存成备份（备份失败就不许导入）、前三次导出提醒「key 极其重要、请存好」。
- **改动**：
  - `win/app/config.py` 新增 `agreed`（默认 False，记录免责声明是否已同意）。
  - `win/qtui/dialogs.py`：新增 `disclaimer_dialog()`（6 条声明、必须滚到底 + 10 秒倒计时才点亮「同意」，「退出」直接退出程序）与 `export_tip()`（三步存放建议 + 3 秒倒计时）。
  - `win/qt_main.py`：启动、窗口显示后检查 `agreed`，未同意先弹免责声明；同意后写配置并保存。
  - `win/qtui/service.py`：新增 `_backup_for_import()`，导入 `.hak` 与「还原到游戏」前必须先把游戏当前 key 存进账号库（设置了保存位置时同时落盘）；读不到当前 key 就抛错、取消导入，不再盲目覆盖。
  - `win/qtui/controller.py`：新增 `tip_requested` 信号与 `_maybe_export_tip()`，备份/单条导出/打包导出成功后前 3 次弹提醒（计数存 `export_tip_shown`）。
  - `win/qtui/window.py`：接 `tip_requested` → `dialogs.export_tip`。
- **验证**：`python -m py_compile win/qt_main.py win/qtui/*.py win/app/*.py` 通过；`.tmp/run_suite.py` 68 项全绿；离屏渲染 `.tmp/qa_disclaimer.png`、`.tmp/qa_tip.png` 确认排版；打包后 `--selftest` 通过。
- **另一端**：Android 已有这三处（`MainActivity.maybeShowDisclaimer()`、`doImportNow()` 导入前备份、`maybeShowExportTip()`），本次只补 Windows 端，版本仍 1.1 / versionCode 32，未发版。


## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：账号「⋯」菜单改为挂在按钮下的弹出菜单

- **动机**：用户反馈「⋯」点开是一个居中的新窗口，不像子菜单，菜单项之间也没有分界线。安卓用的是自绘底部菜单，桌面端更合适的是贴着按钮弹出的上下文菜单。
- **改动**（`win/qtui/dialogs.py`、`win/qtui/pages.py`）：
  - 新增 `_MenuDivider`（1px、`border_soft` 分隔线）与 `_MenuPopup`：`Qt.Popup` 无边框圆角卡片、带阴影，固定宽 296，标题/副标题下加分隔线，每项之间也加分隔线，危险项红字。
  - `show_at()` 以触发按钮右下角为锚（右对齐、下移 6px），超出屏幕可用区域时横向收进、底部放不下则翻到按钮上方；点项先关菜单再执行回调（`QTimer.singleShot(0, cb)`），点外面/按 Esc 自动关闭。
  - `action_sheet(anchor, ...)` 改为锚点式弹出；`menu_row` 由传面板改为传「⋯」按钮。
- **验证**：`python -m py_compile win/qtui/dialogs.py win/qtui/pages.py` 通过；离屏渲染 `D:\123\4\.tmp\qa_menu_popup.png`、`menu_after_delay.png` 确认分隔线与卡片样式；几何断言「在按钮下方」「右边缘对齐」成立；`.tmp/run_suite.py` 68 项全绿。
- **另一端**：安卓端本来就是自绘菜单（`showAccMenu()`），无需改动；版本仍 1.1 / versionCode 32，未发版。


## 2026-11-28 — 未发布 · 并入 v1.1 — Windows：账号库左键选中、右键弹出操作菜单

- **动机**：用户指出桌面端的操作习惯应该是「左键选择、右键更多」，而不是只能点行尾的「⋯」。
- **改动**（`win/qtui/pages.py`、`win/qtui/dialogs.py`）：
  - `pages.py` 新增 `_VaultRow`（`clicked` / `menu_requested` 信号）：左键单击选中（再点取消），选中态为淡蓝底 + 主色描边，未选中时也有 hover 反馈；右键 `contextMenuEvent` 取全局坐标发信号。
  - 账号库维护 `selected` / `rows`，标题旁显示「已选中：xxx」，并加「左键选中 · 右键更多」提示；列表重建后按 id 恢复选中态。
  - `menu_row` 支持「锚点 + 屏幕坐标」：右键在鼠标位置弹出、标题用账号名；「⋯」按钮仍从按钮下方弹出。
  - `dialogs.action_sheet` / `_MenuPopup.show_at` 增加 `at` 参数：光标定位、屏幕内收边、底部空间不够时向上翻。
- **验证**：`python -m py_compile win/qtui/pages.py win/qtui/dialogs.py` 通过；离屏渲染 `.tmp/qa_vault_selected.png`（选中描边）、`qa_vault_unselected.png`、`qa_row_context.png`（右键菜单在光标处、标题为账号名、项间分隔线）；`.tmp/run_suite.py` 68 项全绿。
- **另一端**：Android 是点按选中、长按弹菜单，桌面端对应左键/右键，无需改动；版本仍 1.1 / versionCode 32，未发版。
