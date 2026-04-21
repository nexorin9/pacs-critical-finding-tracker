/**
 * Report command - 彩色漏传清单报告
 */

import { Command } from 'commander';
import * as path from 'path';
import { loadEscalations, computeStats, filterByRiskLevel, filterByDepartment } from '../../data/loader';
import { Escalation } from '../../data/types';
import { exportToFile, ExportFormat } from '../../utils/export';
import { getLocale, locales } from '../i18n';

function getI18n() {
  if ((global as any).__CLI_I18N__) {
    return (global as any).__CLI_I18N__;
  }
  const lang = getLocale('zh');
  return locales[lang];
}

export const reportCommand = async (opts: { file: string; dept?: string; risk?: string; format?: string; output?: string; lang?: string }) => {
  const i18n = getI18n();
  const locale = (global as any).__CLI_LOCALE__ || 'zh';

  try {
    const filePath = path.resolve(opts.file);
    console.log('\n========================================');
    console.log(`   ${i18n.messages.statsTitle}`);
    console.log('========================================\n');

    const data = loadEscalations(filePath);
    const stats = computeStats(data);

    console.log(`📊 ${i18n.messages.dataOverview}`);
    console.log(`   ${i18n.messages.totalReports}: ${data.total_reports}`);
    console.log(`   ${i18n.messages.criticalReports}: ${data.critical_reports}`);
    console.log(`   ${i18n.messages.escalationCount}: ${data.escalations.length}`);
    console.log('');

    console.log(`🚨 ${i18n.messages.riskDistribution}`);
    console.log(`   ${i18n.badges.high} ${i18n.messages.highRisk}: ${stats.high_risk} ${i18n.messages.example}`);
    console.log(`   ${i18n.badges.medium} ${i18n.messages.mediumRisk}: ${stats.medium_risk} ${i18n.messages.example}`);
    console.log(`   ${i18n.badges.low} ${i18n.messages.lowRisk}: ${stats.low_risk} ${i18n.messages.example}`);
    console.log('');

    // Filter by dept and risk if specified
    let escalations = data.escalations;
    if (opts.dept) {
      escalations = filterByDepartment(escalations, opts.dept);
      console.log(`📍 ${i18n.messages.departmentFilter}: ${opts.dept} (${escalations.length} 条)`);
    }
    if (opts.risk) {
      const riskLevel = opts.risk as 'high' | 'medium' | 'low';
      escalations = filterByRiskLevel(escalations, riskLevel);
      console.log(`${i18n.errors.warn} ${i18n.messages.riskFilter}: ${opts.risk} (${escalations.length} 条)`);
    }

    if (escalations.length === 0) {
      console.log(i18n.messages.noRecords);
      return;
    }

    // Sort by risk level and time diff
    const riskOrder: Record<string, number> = { high: 3, medium: 2, low: 1 };
    escalations.sort((a: Escalation, b: Escalation) => {
      const riskDiff = (riskOrder[b.risk_level] || 0) - (riskOrder[a.risk_level] || 0);
      if (riskDiff !== 0) return riskDiff;
      return (b.time_diff_minutes || 0) - (a.time_diff_minutes || 0);
    });

    console.log(`\n📋 ${i18n.messages.escalationList}`);
    console.log('----------------------------------------');

    for (const esc of escalations.slice(0, 50)) {
      const badge = esc.risk_level === 'high' ? i18n.badges.high : esc.risk_level === 'medium' ? i18n.badges.medium : i18n.badges.low;
      const timeDiff = esc.time_diff_minutes !== null ? `${esc.time_diff_minutes.toFixed(0)}${locale === 'zh' ? '分钟' : 'min'}` : (locale === 'zh' ? '未处理' : 'Not processed');
      console.log(`${badge} [${esc.risk_level.toUpperCase()}] ${esc.critical_type} - ${esc.patient_name}`);
      console.log(`   ${i18n.messages.reportId}: ${esc.report_id} | ${i18n.messages.patient}: ${esc.patient_id}`);
      console.log(`   ${i18n.messages.reportTime}: ${esc.report_time} | ${i18n.messages.timeout}: ${timeDiff}`);
      console.log(`   ${i18n.messages.reportContent}: ${esc.findings.substring(0, 60)}...`);
      console.log('');
    }

    if (escalations.length > 50) {
      console.log(i18n.messages.moreRecords.replace('{count}', String(escalations.length - 50)));
    }

    console.log('========================================\n');

    // Export if format and output are specified
    if (opts.format && opts.output) {
      const format = opts.format as ExportFormat;
      if (format !== 'csv' && format !== 'json') {
        console.warn(`${i18n.errors.warn} ${i18n.messages.invalidFormat}`);
      } else {
        const result = exportToFile(escalations, opts.output, format);
        console.log(`\n✅ ${i18n.messages.exportSuccess}`);
        console.log(`   ${i18n.messages.exportFormat}: ${format.toUpperCase()}`);
        console.log(`   ${i18n.messages.exportRecords}: ${result.rowCount}`);
        console.log(`   ${i18n.messages.exportPath}: ${result.filePath}`);
      }
    } else if (opts.format && !opts.output) {
      console.warn(`${i18n.errors.warn} ${i18n.messages.formatWithoutOutput}`);
    }

  } catch (error) {
    console.error(`${i18n.errors.failed} ${i18n.messages.reportFailed}:`, (error as Error).message);
    process.exit(1);
  }
};