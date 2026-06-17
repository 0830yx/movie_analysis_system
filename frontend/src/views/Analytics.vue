<script setup>
import { nextTick, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { analytics } from '../api'

const summary = ref(null)
const chartRefs = ref({})
const charts = ['genres', 'vote_distribution', 'year_trend', 'language', 'genre_scores', 'directors']
const error = ref('')

const chartTheme = {
  backgroundColor: 'transparent',
  textStyle: { color: '#64748b' },
}

const C = {
  ink: '#1e3a8a',
  muted: '#64748b',
  border: '#e2e8f0',
  grid: '#f1f5f9',
  primary: '#1e40af',
  secondary: '#3b82f6',
  cta: '#f59e0b',
  palette: ['#1e40af', '#3b82f6', '#f59e0b', '#059669', '#6366f1'],
}

function setChartRef(name, el) {
  if (el) chartRefs.value[name] = el
}

async function renderChart(name, option) {
  await nextTick()
  const el = chartRefs.value[name]
  if (!el) return
  const chart = echarts.init(el, chartTheme)
  chart.setOption(option)
  window.addEventListener('resize', () => chart.resize())
}

async function loadCharts() {
  try {
    const { data: s } = await analytics.summary()
    summary.value = s

    const genreData = (await analytics.chart('genres')).data
    await renderChart('genres', {
      title: { text: '体裁分布', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: ['42%', '68%'],
        data: genreData.slice(0, 10).map((d) => ({ name: d.name, value: d.count })),
        label: { color: C.muted },
        itemStyle: { borderColor: '#fff', borderWidth: 2 },
        color: C.palette,
      }],
    })

    const voteData = (await analytics.chart('vote_distribution')).data
    await renderChart('vote_distribution', {
      title: { text: '评分分布', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 48, right: 16, bottom: 32, top: 48 },
      xAxis: { type: 'category', data: voteData.map((d) => d.range), axisLabel: { color: C.muted }, axisLine: { lineStyle: { color: C.border } } },
      yAxis: { type: 'value', axisLabel: { color: C.muted }, splitLine: { lineStyle: { color: C.grid } } },
      series: [{ type: 'bar', data: voteData.map((d) => d.count), itemStyle: { color: C.primary, borderRadius: [4, 4, 0, 0] } }],
    })

    const yearData = (await analytics.chart('year_trend')).data.slice(-30)
    await renderChart('year_trend', {
      title: { text: '年份趋势', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 48, right: 16, bottom: 48, top: 48 },
      xAxis: { type: 'category', data: yearData.map((d) => d.year), axisLabel: { color: C.muted, rotate: 45 }, axisLine: { lineStyle: { color: C.border } } },
      yAxis: { type: 'value', axisLabel: { color: C.muted }, splitLine: { lineStyle: { color: C.grid } } },
      series: [{ type: 'line', data: yearData.map((d) => d.count), smooth: true, lineStyle: { color: C.secondary, width: 2 }, areaStyle: { color: 'rgba(59, 130, 246, 0.12)' }, symbol: 'none' }],
    })

    const langData = (await analytics.chart('language')).data
    await renderChart('language', {
      title: { text: '语言分布', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 48, right: 16, bottom: 32, top: 48 },
      xAxis: { type: 'category', data: langData.map((d) => d.language), axisLabel: { color: C.muted } },
      yAxis: { type: 'value', axisLabel: { color: C.muted }, splitLine: { lineStyle: { color: C.grid } } },
      series: [{ type: 'bar', data: langData.map((d) => d.count), itemStyle: { color: C.cta, borderRadius: [4, 4, 0, 0] } }],
    })

    const genreScore = (await analytics.chart('genre_scores')).data
    await renderChart('genre_scores', {
      title: { text: '体裁平均评分', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      radar: {
        indicator: genreScore.map((d) => ({ name: d.genre, max: 10 })),
        axisName: { color: C.muted },
        splitArea: { areaStyle: { color: ['#f8fafc', '#f1f5f9'] } },
        axisLine: { lineStyle: { color: C.border } },
      },
      series: [{ type: 'radar', data: [{ value: genreScore.map((d) => d.avg_score), name: '评分', areaStyle: { color: 'rgba(30, 64, 175, 0.2)' }, lineStyle: { color: C.primary } }] }],
    })

    const directorData = (await analytics.chart('directors')).data
    await renderChart('directors', {
      title: { text: '导演作品数 Top15', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 120, right: 24, bottom: 24, top: 48 },
      xAxis: { type: 'value', axisLabel: { color: C.muted }, splitLine: { lineStyle: { color: C.grid } } },
      yAxis: { type: 'category', data: directorData.map((d) => d.director).reverse(), axisLabel: { color: C.muted, width: 100, overflow: 'truncate' } },
      series: [{ type: 'bar', data: directorData.map((d) => d.count).reverse(), itemStyle: { color: C.secondary, borderRadius: [0, 4, 4, 0] } }],
    })
  } catch {
    error.value = '分析数据未生成，请确认已运行 analyst.py 且后端已启动'
  }
}

onMounted(loadCharts)
</script>

<template>
  <div class="page analytics-page">
    <header class="page-head" v-reveal>
      <p class="eyebrow">Insights</p>
      <h1 class="page-title">数据洞察</h1>
      <p class="page-desc">基于 TMDB 自建库的 5000 部电影，从体裁、评分、年份等维度进行可视化分析。</p>
    </header>

    <div v-if="summary" class="summary" v-reveal-stagger="{ step: 60 }">
      <div class="stat-tile"><span class="value">{{ summary.total_movies?.toLocaleString() }}</span><span class="label">电影总数</span></div>
      <div class="stat-tile"><span class="value">{{ summary.avg_rating }}</span><span class="label">平均评分</span></div>
      <div class="stat-tile"><span class="value">{{ Math.round(summary.avg_runtime) }}</span><span class="label">平均时长(分)</span></div>
      <div class="stat-tile"><span class="value">{{ summary.genre_count }}</span><span class="label">体裁种类</span></div>
    </div>

    <p v-if="error" class="message-error" role="alert">{{ error }}</p>

    <div class="charts" v-reveal-stagger="{ delay: 80, step: 70 }">
      <div
        v-for="name in charts"
        :key="name"
        :ref="(el) => setChartRef(name, el)"
        class="chart surface-card chart-card-hover"
      />
    </div>
  </div>
</template>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: var(--space-md);
  margin-bottom: var(--space-xl);
}
.charts {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
  gap: var(--space-md);
}
.chart {
  height: 340px;
  padding: var(--space-md);
}
.page-head { margin-bottom: var(--space-md); }
</style>
