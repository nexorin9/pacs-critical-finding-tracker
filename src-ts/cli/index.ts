/**
 * CLI entry point
 * Commander.js based CLI for escalation reporting
 */

import { program } from 'commander';
import { reportCommand } from './commands/report';
import { summaryCommand } from './commands/summary';
import { getLocale, locales } from './i18n';

// Get locale from command line args or default to Chinese
const langArg = process.argv.find(arg => arg.startsWith('--lang='));
const langValue = langArg ? langArg.split('=')[1] : 'zh';
const locale = getLocale(langValue);
const i18n = locales[locale];

// Set up global i18n for commands to access
(global as any).__CLI_I18N__ = i18n;
(global as any).__CLI_LOCALE__ = locale;

program
  .name(i18n.cli.name)
  .description(i18n.cli.description)
  .version(i18n.cli.version)
  .option('-l, --lang <lang>', 'Language / 语言 (zh/en)', langValue);

program
  .command('report')
  .description('生成彩色漏传清单报告')
  .option('-f, --file <path>', '漏传清单JSON文件路径', 'data/escalation_output.json')
  .option('-d, --dept <name>', '按科室筛选')
  .option('-r, --risk <level>', '按风险等级筛选 (high/medium/low)')
  .option('--format <type>', '导出格式 (csv/json)')
  .option('-o, --output <path>', '导出文件路径')
  .action(reportCommand);

program
  .command('stats')
  .description('输出摘要统计数据')
  .option('-f, --file <path>', '漏传清单JSON文件路径', 'data/escalation_output.json')
  .action(summaryCommand);

program.parse(process.argv);