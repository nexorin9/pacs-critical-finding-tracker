/**
 * Summary command - 摘要统计命令
 */

import * as path from 'path';
import { loadEscalations, computeStats } from '../../data/loader';
import { getLocale, locales } from '../i18n';

function getI18n() {
  if ((global as any).__CLI_I18N__) {
    return (global as any).__CLI_I18N__;
  }
  const lang = getLocale('zh');
  return locales[lang];
}

/**
 * 生成简单ASCII柱状图
 */
function generateBarChart(count: number, maxCount: number, maxWidth: number = 20): string {
  const barWidth = Math.round((count / maxCount) * maxWidth);
  return '█'.repeat(barWidth);
}

export const summaryCommand = async (opts: { file: string }) => {
  const i18n = getI18n();
  const locale = (global as any).__CLI_LOCALE__ || 'zh';

  try {
    const filePath = path.resolve(opts.file);
    const data = loadEscalations(filePath);
    const stats = computeStats(data);

    console.log('\n========================================');
    console.log(`   ${i18n.messages.statsTitle}`);
    console.log('========================================\n');

    console.log(`📊 ${i18n.messages.dataOverview}`);
    console.log(`   ${i18n.messages.totalReports}: ${data.total_reports}`);
    console.log(`   ${i18n.messages.criticalReports}: ${data.critical_reports}`);
    console.log(`   ${i18n.messages.escalationCount}: ${stats.total}`);
    console.log('');

    console.log(`🚨 ${i18n.messages.riskDistribution}`);
    console.log(`   ${i18n.badges.high} ${i18n.messages.highRisk}: ${stats.high_risk} ${i18n.messages.example}`);
    console.log(`   ${i18n.badges.medium} ${i18n.messages.mediumRisk}: ${stats.medium_risk} ${i18n.messages.example}`);
    console.log(`   ${i18n.badges.low} ${i18n.messages.lowRisk}: ${stats.low_risk} ${i18n.messages.example}`);
    console.log('');

    console.log(`📍 ${i18n.messages.departmentDistribution}`);
    const deptHighRiskEntries = Object.entries(stats.by_department_high_risk)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10);
    if (deptHighRiskEntries.length > 0) {
      const maxHighRisk = Math.max(...deptHighRiskEntries.map(([, c]) => c));
      for (const [dept, count] of deptHighRiskEntries) {
        const bar = generateBarChart(count, maxHighRisk);
        console.log(`   ${i18n.badges.high} ${dept}: ${count} ${i18n.messages.example} ${bar}`);
      }
    } else {
      // Fallback to total if no high_risk breakdown
      const deptEntries = Object.entries(stats.by_department).sort((a, b) => b[1] - a[1]);
      for (const [dept, count] of deptEntries.slice(0, 10)) {
        console.log(`   ${dept}: ${count} ${i18n.messages.example}`);
      }
    }
    console.log('');

    console.log(`🔬 ${i18n.messages.criticalTypeDistribution}`);
    const typeEntries = Object.entries(stats.by_critical_type).sort((a, b) => b[1] - a[1]);
    const maxTypeCount = Math.max(...typeEntries.map(([, c]) => c), 1);
    for (const [type, count] of typeEntries.slice(0, 10)) {
      const bar = generateBarChart(count, maxTypeCount);
      console.log(`   ${type}: ${count} ${i18n.messages.example} ${bar}`);
    }
    console.log('');

    console.log(`📅 ${i18n.messages.timeDistribution}`);
    const timeEntries = Object.entries(stats.time_distribution).sort((a, b) => a[0].localeCompare(b[0]));
    const recentEntries = timeEntries.slice(-10);
    if (recentEntries.length > 0) {
      const maxTimeCount = Math.max(...recentEntries.map(([, c]) => c), 1);
      for (const [date, count] of recentEntries) {
        const bar = generateBarChart(count, maxTimeCount);
        console.log(`   ${date}: ${count} ${i18n.messages.example} ${bar}`);
      }

      // 计算趋势
      if (recentEntries.length >= 2) {
        const firstHalf = recentEntries.slice(0, Math.floor(recentEntries.length / 2));
        const secondHalf = recentEntries.slice(Math.floor(recentEntries.length / 2));
        const firstAvg = firstHalf.reduce((sum, [, c]) => sum + c, 0) / firstHalf.length;
        const secondAvg = secondHalf.reduce((sum, [, c]) => sum + c, 0) / secondHalf.length;
        const trend = secondAvg - firstAvg;
        const trendIcon = trend > 0 ? '📈' : trend < 0 ? '📉' : '➡️';
        let trendText = i18n.messages.stable;
        if (trend > 0) trendText = i18n.messages.rising;
        if (trend < 0) trendText = i18n.messages.falling;
        const trendLabel = locale === 'zh' ? trendText : trendText.toLowerCase();
        console.log(`   ${trendIcon} ${i18n.messages.trend}: ${trendLabel} (${i18n.messages.perDay} ${secondAvg.toFixed(1)} ${i18n.messages.vs} ${firstAvg.toFixed(1)})`);
      }
    } else {
      console.log(`   ${i18n.messages.noData}`);
    }

    console.log('\n========================================\n');

  } catch (error) {
    console.error(`${i18n.errors.failed} ${i18n.messages.statsFailed}:`, (error as Error).message);
    process.exit(1);
  }
};