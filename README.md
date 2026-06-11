# 算法与数据结构（Python）2026 春 - 大作业
## 急诊重症多学科会诊智能调度系统

### 小组信息
- **组长**：史佳雯
- **成员**：王心瑶、郭芷宁

---

### 项目概述
本项目旨在解决急诊重症患者救治过程中的三个核心调度问题：
1. **模块一（分诊排序）**：基于最大堆实现的动态优先级队列，处理患者到达与状态变化，确保最紧急患者优先。
2. **模块二（会诊流程调度）**：基于邻接表的有向无环图（DAG），通过拓扑排序与关键路径法（CPM）计算最短完成时间。
3. **模块三（治疗方案优化）**：基于动态规划（DP）的分组背包算法，在时间预算内最大化治疗收益。

---

### 环境依赖
- **编程语言**：Python 3.13
- **标准库**：`json`, `sys`,`copy`,`collections.deque`

---
### 运行方式
请确保主程序与对应JSON测试文件在**同一目录**下，打开终端执行以下命令：
- **运行【分诊排序】模块：** `python main.py triage test_triage.json`
- **运行【会诊流程调度】模块：**`python main.py dag    test_dag.json`
- **运行【治疗方案优化】模块：**`python main.py dp     test_dp.json`
- **运行【所有模块】：**`python main.py all    test_triage.json test_dag.json test_dp.json`

---

### 项目结构
```
.
├── README.md                 # 项目说明文档
├── main.py                   # 主程序入口
├── models.py                 # 数据结构定义
├── test_triage.json          # 模块一测试数据
├── test_dag.json             # 模块二测试数据
├── test_dp.json              # 模块三测试数据
└── injury_templates.json     # 伤情模板
```
