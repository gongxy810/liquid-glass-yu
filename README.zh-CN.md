[English](README.md) | **简体中文**

# Liquid Glass Yu

一套面向 **PyQt6 桌面应用**的扁平通透**玻璃主题**，为 Windows 11 打造：一个可直接导入、不含任何业务逻辑的模块（`theme_liquid_glass.py`），外加一份设计规范（[design_system/liquid_glass_yu.md](design_system/liquid_glass_yu.md)）。

它从一个桌面悬浮监控工具中抽离而来，适合常驻置顶的小工具：监控面板、悬浮提醒、侧边栏和设置对话框。

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![PyQt6](https://img.shields.io/badge/PyQt6-6.5%2B-41CD52) ![Windows 11](https://img.shields.io/badge/Windows-11-0078D4)

## 界面展示

> 截图由 `examples/demo.py` 根据虚构的示例数据渲染：虚构服务器（*Northwind Options*）、频道、成员（Alex、Maya、Sam、Jordan）和示例合约，不含任何真实账号或交易。玻璃后面的渐变代替桌面壁纸。

**深色 · blurple 强调色**

<img src="assets/liquid_glass_yu_dark.webp" alt="Liquid Glass Yu 深色模式，blurple 强调色" width="860">

**浅色 · aurora 强调色**（高亮边框、内发光以及 ENTRY / ALERT 徽章都跟随强调色）

<img src="assets/liquid_glass_yu_light.webp" alt="Liquid Glass Yu 浅色模式，aurora 强调色" width="860">

**深色 · emerald 强调色**

<img src="assets/liquid_glass_yu_dark_emerald.webp" alt="Liquid Glass Yu 深色模式，emerald 强调色" width="860">

- **面板（左）**：窗口玻璃、搜索框与胶囊按钮，以及各状态的卡片。**ENTRY** 卡片带强调色高亮；**TRIM** 是琥珀色玻璃，**STOP OUT** 是玫红色玻璃；普通卡片是一层淡淡的薄纱；**CLOSED** 灰化变暗。
- **悬浮提示（右）**：最上方是高亮的 **ALERT** 弹窗，其下是已平仓（灰色）和普通信息弹窗，间隔 8 px、互不重叠；最下面是全部 6 种状态徽章。

## 设计理念

- **一种玻璃，两种模式**：浅色与深色结构相同，只换色阶。
- **景深交给系统合成器，绘制保持扁平**：模糊由系统原生亚克力完成；绘制层只是半透明填充加 1 px 细描边，不用渐变、光泽或外投影。
- **高亮跟随主题色**：开仓 / 强提醒的高亮（边框、内发光、左侧光条、着色玻璃、徽章）取自当前强调色；语义色保持固定：TRIM 琥珀、STOP OUT 玫红、CLOSED 灰。
- **状态从不只靠颜色区分**：每种状态都配有文字徽章。

## 色板与状态（摘要）

| | 深色 | 浅色 |
| --- | --- | --- |
| 正文 / 次要 / 弱化 | `#F1F5F9` / `#CBD5E1` / `#94A3B8` | `#0B1220` / `#334155` / `#475569` |
| 窗口玻璃（有模糊 / 无模糊） | `#10141E` @ 0.16 / 0.94 | `#F8FAFC` @ 0.45 / 0.94 |
| 卡片薄纱 / 描边 | 白 @ 0.047 / 0.078 | 白 @ 0.55，墨色 @ 0.08 |
| 着色卡片填充 / 描边 | 色 @ 0.14 / 0.42 | 色 @ 0.10 / 0.40 |

| 状态 | 颜色 | 高亮 |
| --- | --- | --- |
| `entry`、`strong` | 当前强调色（`blurple`、`aurora`、`emerald`、`twilight`、`rose`、`amber` 或任意十六进制色） | 有（2 px 边框 + 内发光） |
| `trim` | `#F59E0B` | 无 |
| `stop` | `#F43F5E` | 无 |
| `info` | `#06B6D4` | 无 |
| `closed` | `#64748B`，变暗 | 无 |

圆角：窗口 12（原生模糊时为 8）、卡片 12、行 9、控件 10、徽章 6。间距：窗口 12、卡片 10、卡片间 8、行间 6。完整规范（含 Web / CSS 映射）见 [design_system/liquid_glass_yu.md](design_system/liquid_glass_yu.md)。

## 安装

把 `theme_liquid_glass.py` 复制到你的项目里（只依赖 PyQt6）：

```bash
pip install PyQt6
```

## 使用示例

```python
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget
import theme_liquid_glass as lg

app = QApplication([])
app.setFont(lg.ui_font())

window = QWidget()
lg.prepare_glass_window(window)              # 无边框、透明背景、无外投影
root = QVBoxLayout(window)

panel = lg.GlassFrame(theme="dark", fills_window=True)
layout = QVBoxLayout(panel)
layout.addWidget(lg.GlassFrame(theme="dark", status="entry", accent="aurora"))  # 强调色高亮
layout.addWidget(lg.GlassFrame(theme="dark", status="trim"))                    # 琥珀色玻璃
layout.addWidget(lg.StatusBadge("closed"))
root.addWidget(panel)

window.resize(420, 300)
window.show()
lg.apply_native_blur(window, "dark")         # 在 show() 之后调用：需要原生窗口句柄
app.exec()
```

其他工具函数：

- `paint_glass(painter, rect, radius, theme, tint=None, blurred=False, surface="window"|"card")`
- `paint_highlight(painter, rect, radius, lg.highlight_color(accent))`
- `paint_light_bar`、`paint_status_badge`、`dimmed(color, theme)`
- `status_style(kind, accent)`：返回解析好强调色后的状态色和文字色。
- `button_qss(theme, accent)`、`input_qss(theme, accent)`
- `css_variables(theme, accent)`：把同一套参数输出为 `--lg-*` CSS 变量，供 Web 前端使用。

运行演示：

```bash
python examples/demo.py --theme dark --accent emerald
python examples/demo.py --theme light --accent aurora --save preview.png
```

## Windows 原生模糊注意事项

- `apply_native_blur` 使用系统合成器的 accent policy（亚克力背景模糊）和 Windows 11 圆角，这是对无边框透明（分层）Qt 窗口真正有效的方式。**Mica**（`apply_mica`）只对普通带边框的窗口生效。
- **不要外投影**：系统阴影或在窗口外画一圈透明边距，都会让矩形模糊露到圆角玻璃外面。`prepare_glass_window` 会设置 `NoDropShadowWindowHint`；发光请画在形状**内部**（`paint_highlight` 就是这样做的）。
- 模糊生效时，外圆角改用系统的 8 px（`outer_radius`），绘制的玻璃与模糊区域才能对齐。
- 拖动窗口时调用 `set_moving(window, True)`（切换为普通模糊，更流畅），结束后再传 `False`。
- 在其他系统、远程桌面、`QT_QPA_PLATFORM=offscreen` 或关闭了透明效果时，所有模糊调用都返回 `False`，玻璃退回 0.94 的实色底，不会出错。
- `SetWindowCompositionAttribute` 是未公开的 Windows API，多年来一直稳定，但未来的 Windows 版本可能会改变。

## 测试

```bash
python -m unittest discover -s tests -v
```

测试全部离屏运行，覆盖：

- 参数，以及高亮跟随强调色、语义状态色保持不变；
- 绘制、控件，以及模糊调用在不支持时安全地什么也不做；
- 演示场景，以及 README 引用的每张图片都真实存在。

## 风险与隐私声明

- 本项目只是 UI 主题，不收集、不发送、不存储任何数据，也不发起任何网络请求。
- 原生模糊调用只改变你自己窗口的绘制方式，用到的 Windows API（`dwmapi`、`user32`）中有一个未公开，请在目标 Windows 版本上自行测试。
- 所有截图和演示文字均为虚构。在自己的项目中使用本主题时，不要提交带有真实账号、Token、服务器 / 频道 / 用户 ID 或交易记录的截图。
- 按现状提供，不作任何担保（见 [LICENSE](LICENSE)）。

## 许可证

[MIT](LICENSE) © 2026 gongxy810。可自由使用、复制、修改和再分发（包括商业与闭源项目），只需保留版权与许可声明。
