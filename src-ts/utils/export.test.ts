/**
 * Unit tests for export utilities (CSV/JSON export)
 */

import * as fs from 'fs';
import * as path from 'path';
import { toCSV, exportToFile } from './export';
import { Escalation } from '../data/types';

const mockEscalations: Escalation[] = [
  {
    report_id: 'RPT001',
    patient_id: 'PT001',
    patient_name: '张三',
    report_time: '2026-03-23T14:44:12',
    critical_type: '肺栓塞',
    critical_description: '',
    processing_time: '2026-03-23T16:37:12',
    time_diff_minutes: 113.0,
    risk_level: 'high',
    department: '放射科',
    findings: '【危急值】肺栓塞'
  },
  {
    report_id: 'RPT002',
    patient_id: 'PT002',
    patient_name: '李四',
    report_time: '2026-03-24T10:30:00',
    critical_type: '主动脉夹层',
    critical_description: '',
    processing_time: '2026-03-24T10:45:00',
    time_diff_minutes: 15.0,
    risk_level: 'medium',
    department: '心内科',
    findings: '主动脉夹层待排除'
  }
];

describe('toCSV', () => {
  it('should convert escalations to CSV format with headers', () => {
    const csv = toCSV(mockEscalations);
    const lines = csv.split('\n');

    expect(lines[0]).toBe('报告ID,患者ID,患者姓名,报告时间,危急类型,风险等级,科室,超时分钟数,处理时间,报告内容');
    expect(lines.length).toBe(3); // header + 2 data rows
  });

  it('should correctly format each escalation row', () => {
    const csv = toCSV(mockEscalations);
    const lines = csv.split('\n');

    expect(lines[1]).toContain('RPT001');
    expect(lines[1]).toContain('PT001');
    expect(lines[1]).toContain('张三');
    expect(lines[1]).toContain('肺栓塞');
    expect(lines[1]).toContain('high');
    expect(lines[1]).toContain('放射科');
  });

  it('should handle empty array', () => {
    const csv = toCSV([]);
    const lines = csv.split('\n');
    expect(lines.length).toBe(1); // header only
    expect(lines[0]).toBe('报告ID,患者ID,患者姓名,报告时间,危急类型,风险等级,科室,超时分钟数,处理时间,报告内容');
  });

  it('should handle null time_diff_minutes', () => {
    const escalationsWithNull: Escalation[] = [
      {
        ...mockEscalations[0],
        time_diff_minutes: null as unknown as number
      }
    ];
    const csv = toCSV(escalationsWithNull);
    const lines = csv.split('\n');
    expect(lines[1]).toContain(',,'); // empty field for null minutes
  });

  it('should handle special characters in CSV fields', () => {
    const specialEscalations: Escalation[] = [
      {
        report_id: 'RPT003',
        patient_id: 'PT003',
        patient_name: '王,五', // comma in name
        report_time: '2026-03-25T08:00:00',
        critical_type: '气胸',
        critical_description: '',
        processing_time: '2026-03-25T08:05:00',
        time_diff_minutes: 5.0,
        risk_level: 'low',
        department: '胸外科',
        findings: '右侧气胸'
      }
    ];
    const csv = toCSV(specialEscalations);
    const lines = csv.split('\n');
    expect(lines[1]).toContain('"王,五"'); // quoted
  });

  it('should handle Chinese characters correctly', () => {
    const csv = toCSV(mockEscalations);
    expect(csv).toContain('张三');
    expect(csv).toContain('李四');
    expect(csv).toContain('放射科');
    expect(csv).toContain('心内科');
  });
});

describe('exportToFile', () => {
  const testOutputDir = path.join(__dirname, 'test-output');
  const testCsvPath = path.join(testOutputDir, 'test-export.csv');
  const testJsonPath = path.join(testOutputDir, 'test-export.json');

  beforeAll(() => {
    if (!fs.existsSync(testOutputDir)) {
      fs.mkdirSync(testOutputDir, { recursive: true });
    }
  });

  afterAll(() => {
    // Clean up test output files
    if (fs.existsSync(testCsvPath)) fs.unlinkSync(testCsvPath);
    if (fs.existsSync(testJsonPath)) fs.unlinkSync(testJsonPath);
    if (fs.existsSync(testOutputDir)) fs.rmdirSync(testOutputDir);
  });

  it('should export escalations to CSV file', () => {
    const result = exportToFile(mockEscalations, testCsvPath, 'csv');

    expect(result.success).toBe(true);
    expect(result.rowCount).toBe(2);
    expect(result.filePath).toBe(testCsvPath);
    expect(fs.existsSync(testCsvPath)).toBe(true);
  });

  it('should export escalations to JSON file', () => {
    const result = exportToFile(mockEscalations, testJsonPath, 'json');

    expect(result.success).toBe(true);
    expect(result.rowCount).toBe(2);
    expect(fs.existsSync(testJsonPath)).toBe(true);

    const content = JSON.parse(fs.readFileSync(testJsonPath, 'utf-8'));
    expect(content.length).toBe(2);
    expect(content[0].report_id).toBe('RPT001');
  });

  it('should write correct CSV content to file', () => {
    exportToFile(mockEscalations, testCsvPath, 'csv');
    const content = fs.readFileSync(testCsvPath, 'utf-8');
    expect(content).toContain('RPT001');
    expect(content).toContain('肺栓塞');
    expect(content).toContain('high');
  });

  it('should write correct JSON content to file', () => {
    exportToFile(mockEscalations, testJsonPath, 'json');
    const content = JSON.parse(fs.readFileSync(testJsonPath, 'utf-8'));
    expect(content[0].risk_level).toBe('high');
    expect(content[1].risk_level).toBe('medium');
  });

  it('should overwrite existing file', () => {
    // First write
    const result1 = exportToFile(mockEscalations, testCsvPath, 'csv');
    expect(result1.success).toBe(true);

    // Second write (overwrite)
    const singleEscalation = [mockEscalations[0]];
    const result2 = exportToFile(singleEscalation, testCsvPath, 'csv');
    expect(result2.success).toBe(true);
    expect(result2.rowCount).toBe(1);

    const content = fs.readFileSync(testCsvPath, 'utf-8');
    const lines = content.split('\n');
    expect(lines.length).toBe(2); // header + 1 data row
  });

  it('should throw error for invalid directory', () => {
    const invalidPath = '/non/existent/directory/file.csv';
    expect(() => exportToFile(mockEscalations, invalidPath, 'csv')).toThrow('导出失败');
  });
});
