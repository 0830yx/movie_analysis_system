---
name: CineInsight
description: 影视数据策展工具 — 克制深色界面，橄榄金强调色
colors:
  bg: "oklch(0.09 0.005 110)"
  surface: "oklch(0.14 0.012 110)"
  surface-raised: "oklch(0.18 0.014 110)"
  ink: "oklch(0.93 0.008 110)"
  muted: "oklch(0.62 0.018 110)"
  primary: "oklch(0.72 0.11 110)"
  primary-deep: "oklch(0.58 0.12 110)"
  accent: "oklch(0.68 0.14 55)"
  border: "oklch(0.22 0.012 110)"
  success: "oklch(0.72 0.12 145)"
  error: "oklch(0.62 0.18 25)"
typography:
  display:
    fontFamily: "'DM Sans', system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.03em"
  title:
    fontFamily: "'DM Sans', system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.3
  body:
    fontFamily: "'DM Sans', system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "'DM Sans', system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.4
rounded:
  sm: "6px"
  md: "10px"
  lg: "14px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  xxl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary-deep}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "10px 18px"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    padding: "8px 14px"
---

## Overview

CineInsight 是 **product** 注册的工具型界面：用户在晚间室内、专注选片或分析数据的场景下使用。视觉策略为 **Restrained** — 近黑背景、橄榄金 primary、琥珀 accent 仅用于评分与 CTA。锚点参考：Letterboxd 的信息密度、Linear 的顶栏清晰度、TMDB 的海报网格。

## Colors

- **bg** `oklch(0.09 0.005 110)` — 主背景，纯功能面
- **surface** / **surface-raised** — 卡片与面板分层
- **primary** — 品牌橄榄金，按钮与品牌标识
- **accent** — 评分徽章、数据高亮
- **ink** / **muted** — 正文与次要文字，muted 仅用于元数据标签

## Typography

单一无衬线 DM Sans，固定 rem 比例：display 2rem → title 1.125rem → body 0.9375rem → label 0.8125rem。标题 letter-spacing ≥ -0.03em，正文 max-width 65ch。

## Elevation

扁平分层，无 heavy shadow。卡片用 1px border + surface 色差区分，hover 时 border 趋向 primary。

## Components

- **NavBar**：sticky 顶栏，56px，surface 背景
- **MovieCard**：2:3 海报，accent 评分角标，hover translateY(-2px)
- **StatTile**：Dashboard 数字块
- **Button**：primary 填色 + ghost 边框
- **Input/Select**：surface-raised 背景，focus ring primary

## Do's and Don'ts

**Do**：全站使用 CSS 变量；骨架屏代替裸 loading 文字；空态给出下一步链接。

**Don't**：卡片嵌套卡片；gray-on-color 正文；bounce 动画；超过 3 种字体。
