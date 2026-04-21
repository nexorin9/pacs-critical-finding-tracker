# 贡献指南

感谢您对本项目的兴趣！我们欢迎任何形式的贡献，包括但不限于代码优化、功能扩展、文档完善和问题反馈。

## 行为准则

- 保持代码风格一致，遵循本项目现有的代码规范
- 提交信息应清晰描述所做的更改
- 尊重所有参与者的意见，保持友好讨论

## 开发环境

### 环境要求

- Python 3.10+
- Node.js 18+
- npm 9+

### 安装依赖

```bash
# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
npm install
```

### 运行测试

```bash
# Python 单元测试
pytest

# TypeScript 单元测试
npm test
```

## 代码规范

### Python

- 遵循 PEP 8 代码规范
- 使用 `ruff` 进行代码检查和格式化
- 所有新增函数和类必须包含 docstring
- 单元测试覆盖率不低于 80%

```bash
# 运行 ruff 检查
ruff check .

# 自动修复格式问题
ruff format .
```

### TypeScript

- 遵循 ESLint 规则
- 使用 TypeScript 严格模式
- 所有接口和类型定义必须明确
- 单元测试覆盖率不低于 80%

```bash
# 运行 TypeScript 类型检查
npx tsc --noEmit

# 运行 ESLint 检查
npm run lint
```

## 分支管理

- `main`: 主分支，保持稳定可发布状态
- `develop`: 开发分支，所有功能合并到此分支
- `feature/xxx`: 功能分支，用于开发新功能
- `fix/xxx`: 修复分支，用于修复问题

## 提交规范

### 提交信息格式

```
<类型>: <简短描述>

[可选的详细说明]
```

### 类型

- `feat`: 新功能
- `fix`: 修复问题
- `docs`: 文档更新
- `style`: 代码格式调整（不影响功能）
- `refactor`: 重构（不影响功能）
- `test`: 测试相关
- `chore`: 构建/工具相关

### 示例

```
feat: 增加 Web API 筛选支持

- 支持按科室筛选漏传清单
- 支持按风险等级筛选
- 修复分页边界问题
```

## Pull Request 流程

1. **Fork 仓库** 到您的账户
2. **创建功能分支** `git checkout -b feature/your-feature-name`
3. **进行开发** 并编写测试
4. **确保所有测试通过**
   ```bash
   pytest
   npm test
   npm run build
   ```
5. **提交更改** 并撰写清晰的提交信息
6. **创建 Pull Request** 到 `develop` 分支
7. **等待代码审查** 并根据反馈进行修改

## 测试要求

### 测试覆盖率

- Python 核心模块（`src/nlp/`, `src/rules/`, `src/adapters/`）覆盖率 ≥ 80%
- TypeScript 核心模块（`src-ts/data/`, `src-ts/cli/`）覆盖率 ≥ 80%

### 测试文件命名

- Python: `tests/test_<模块名>.py`
- TypeScript: `tests/<模块名>.test.ts`

### 测试编写规范

```python
# Python 测试示例
import pytest
from src.nlp.critical_finder import CriticalFinder

class TestCriticalFinder:
    def test_detect_pulmonary_embolism(self):
        """测试肺栓塞检测"""
        finder = CriticalFinder()
        result = finder.analyze("CTPA示：双肺多发肺栓塞")
        assert result.is_critical is True
        assert result.critical_type == "肺栓塞"

    def test_no_false_positive(self):
        """测试无危急表述时不误报"""
        finder = CriticalFinder()
        result = finder.analyze("胸部X线未见明显异常")
        assert result.is_critical is False
```

```typescript
// TypeScript 测试示例
import { loadEscalations } from '../src-ts/data/loader';
import { Escalation } from '../src-ts/data/types';

describe('DataLoader', () => {
  it('should load escalation data correctly', async () => {
    const data = await loadEscalations('./data/escalation_output.json');
    expect(data).toBeInstanceOf(Array);
    expect(data.length).toBeGreaterThan(0);
  });

  it('should filter by department', async () => {
    const data = await loadEscalations('./data/escalation_output.json');
    const filtered = data.filter(e => e.department === '心内科');
    expect(filtered.every(e => e.department === '心内科')).toBe(true);
  });
});
```

## 问题反馈

请通过 GitHub Issues 反馈问题，包含以下信息：

- 问题描述（清晰、具体）
- 复现步骤
- 预期行为 vs 实际行为
- 环境信息（Python 版本、Node.js 版本、操作系统）
- 相关日志或截图

## 功能请求

欢迎提交功能请求，请说明：

- 功能用途和价值
- 可能的实现方案
- 对现有功能的影响

## 许可证

贡献的代码将遵循本项目相同的许可证。
