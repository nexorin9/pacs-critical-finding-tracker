import { loadEscalations, computeStats } from '../../data/loader';
import { Escalation, EscalationOutput, Stats as LoaderStats } from '../../data/types';

export interface Stats {
  total_reports: number;
  critical_reports: number;
  total_escalations: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
  by_critical_type: Record<string, number>;
  by_department: Record<string, number>;
}

export interface DepartmentStats {
  department: string;
  count: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
}

export class EscalationController {
  private data: EscalationOutput;

  constructor() {
    this.data = loadEscalations();
  }

  getEscalations(query: Record<string, unknown>): {
    escalations: Escalation[];
    total: number;
    page: number;
    limit: number;
    total_pages: number;
  } {
    let filtered = [...this.data.escalations];

    // Filter by department
    if (query.dept && typeof query.dept === 'string') {
      filtered = filtered.filter(e => e.department === query.dept);
    }

    // Filter by risk level
    if (query.risk && typeof query.risk === 'string') {
      filtered = filtered.filter(e => e.risk_level === query.risk);
    }

    // Filter by critical type
    if (query.critical_type && typeof query.critical_type === 'string') {
      filtered = filtered.filter(e => e.critical_type === query.critical_type);
    }

    // Pagination support
    const page = query.page ? Math.max(1, parseInt(query.page as string, 10) || 1) : 1;
    const limit = query.limit ? Math.max(1, Math.min(100, parseInt(query.limit as string, 10) || 20)) : 20;
    const offset = (page - 1) * limit;
    const total = filtered.length;
    const total_pages = Math.ceil(total / limit);
    const paginatedEscalations = filtered.slice(offset, offset + limit);

    return {
      escalations: paginatedEscalations,
      total,
      page,
      limit,
      total_pages
    };
  }

  getStats(): Stats {
    const stats: Stats = {
      total_reports: this.data.total_reports,
      critical_reports: this.data.critical_reports,
      total_escalations: this.data.escalations.length,
      high_risk: 0,
      medium_risk: 0,
      low_risk: 0,
      by_critical_type: {},
      by_department: {}
    };

    for (const e of this.data.escalations) {
      // Count by risk level
      if (e.risk_level === 'high') {
        stats.high_risk++;
      } else if (e.risk_level === 'medium') {
        stats.medium_risk++;
      } else if (e.risk_level === 'low') {
        stats.low_risk++;
      }

      // Count by critical type
      if (!stats.by_critical_type[e.critical_type]) {
        stats.by_critical_type[e.critical_type] = 0;
      }
      stats.by_critical_type[e.critical_type]++;

      // Count by department
      const dept = e.department || '未知科室';
      if (!stats.by_department[dept]) {
        stats.by_department[dept] = 0;
      }
      stats.by_department[dept]++;
    }

    return stats;
  }

  getByDepartment(): DepartmentStats[] {
    const deptMap: Record<string, DepartmentStats> = {};

    for (const e of this.data.escalations) {
      const dept = e.department || '未知科室';
      if (!deptMap[dept]) {
        deptMap[dept] = {
          department: dept,
          count: 0,
          high_risk: 0,
          medium_risk: 0,
          low_risk: 0
        };
      }
      deptMap[dept].count++;
      if (e.risk_level === 'high') {
        deptMap[dept].high_risk++;
      } else if (e.risk_level === 'medium') {
        deptMap[dept].medium_risk++;
      } else if (e.risk_level === 'low') {
        deptMap[dept].low_risk++;
      }
    }

    return Object.values(deptMap).sort((a, b) => b.count - a.count);
  }
}