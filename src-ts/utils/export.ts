/**
 * Export utilities for CSV and JSON export
 * 漏传清单导出工具
 */

import * as fs from 'fs';
import * as path from 'path';
import { Escalation } from '../data/types';

export type ExportFormat = 'csv' | 'json';

/**
 * Escape CSV field value
 */
function escapeCSVField(value: string): string {
  if (value === null || value === undefined) {
    return '';
  }
  const str = String(value);
  if (str.includes(',') || str.includes('"') || str.includes('\n') || str.includes('\r')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

/**
 * Convert escalations to CSV format
 */
export function toCSV(escalations: Escalation[]): string {
  const headers = [
    '报告ID',
    '患者ID',
    '患者姓名',
    '报告时间',
    '危急类型',
    '风险等级',
    '科室',
    '超时分钟数',
    '处理时间',
    '报告内容'
  ];

  const rows = escalations.map(e => [
    escapeCSVField(e.report_id),
    escapeCSVField(e.patient_id),
    escapeCSVField(e.patient_name),
    escapeCSVField(e.report_time),
    escapeCSVField(e.critical_type),
    escapeCSVField(e.risk_level),
    escapeCSVField(e.department),
    e.time_diff_minutes !== null ? String(e.time_diff_minutes.toFixed(0)) : '',
    escapeCSVField(e.processing_time || ''),
    escapeCSVField(e.findings)
  ].join(','));

  return [headers.join(','), ...rows].join('\n');
}

/**
 * Export escalations to file
 */
export function exportToFile(
  escalations: Escalation[],
  filePath: string,
  format: ExportFormat
): { success: boolean; rowCount: number; filePath: string } {
  try {
    let content: string;
    const absolutePath = path.resolve(filePath);

    if (format === 'csv') {
      content = toCSV(escalations);
    } else {
      content = JSON.stringify(escalations, null, 2);
    }

    fs.writeFileSync(absolutePath, 'utf-8');
    // Fix: properly write content
    const fd = fs.openSync(absolutePath, 'w');
    fs.writeSync(fd, content, 0, 'utf-8');
    fs.closeSync(fd);

    return {
      success: true,
      rowCount: escalations.length,
      filePath: absolutePath
    };
  } catch (error) {
    throw new Error(`导出失败: ${(error as Error).message}`);
  }
}