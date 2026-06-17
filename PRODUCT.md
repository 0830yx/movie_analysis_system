# Product

## Register

product

## Users

电影爱好者与数据分析学习者，在桌面端浏览片库、查看图表、获取推荐。典型场景：课后答辩演示、选片前快速查评分与趋势、登录后积累收藏与评分以获得个性化推荐。

## Product Purpose

CineInsight 是基于 TMDB API 自建数据的影视推荐与分析平台。用户在一个工具型界面中完成：检索电影、查看数据洞察、与 AI 助手对话、获取个性化推荐。成功标准是任务路径短、数据可信、界面像成熟产品而非课程 demo。

## Brand Personality

专注、清晰、可信赖。像一位熟悉片库的数据策展人，而不是营销 landing page。三词：精确、克制、有品味。

## Anti-references

- 紫蓝渐变 hero、Inter + 卡片套卡片的标准 AI SaaS 模板
- 纯装饰性动效、bounce 缓动、全站 emoji 装饰
- 灰色正文压在彩色背景上导致难以阅读
- 信息架构混乱：首页堆满无优先级的大卡片

## Design Principles

1. **任务优先**：每个页面有且只有一个主要动作（浏览、分析、提问、推荐）。
2. **数据即界面**：5000 部电影的统计应出现在首页与 Dashboard，而非藏在深层菜单。
3. **熟悉的产品形态**：顶栏导航 + 内容区，组件词汇全站一致。
4. **状态完整**：加载、空、错误态必须可感知，不能留白或 spinner 孤岛。
5. **可访问的对比度**：正文与背景 ≥4.5:1，交互元素有 focus-visible。

## Accessibility & Inclusion

WCAG 2.1 AA。支持键盘导航与 `prefers-reduced-motion`。图表附带文字摘要；海报图提供 alt 文本。
