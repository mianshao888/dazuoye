"""
数据结构与算法 · 课程大作业
急诊重症多学科会诊智能调度系统 — 主程序模板

用法:
    python main.py triage test_triage.json
    python main.py dag    test_dag.json
    python main.py dp     test_dp.json
    python main.py all    test_triage.json test_dag.json test_dp.json

学生需要完成标注为 TODO 的部分。
"""

import json
import sys
import copy
from collections import deque
from models import Patient, VitalSigns, compute_triage_score


def load_json(filepath: str) -> dict:
    """读取 JSON 文件并返回字典"""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


# ==============================
# 手写最大堆
# ==============================
class MaxHeap:
    def __init__(self):
        self.heap = []
        self.idx_map = {}  # 患者ID -> 堆下标

    def _parent(self, i): return (i-1)//2
    def _left(self, i): return 2*i+1
    def _right(self, i): return 2*i+2

    def _swap(self, i, j):
        a, b = self.heap[i], self.heap[j]
        self.heap[i], self.heap[j] = b, a
        self.idx_map[a.patient_id] = j
        self.idx_map[b.patient_id] = i

    def _sift_up(self, i):
        while i > 0:
            p = self._parent(i)
            if self.heap[i].triage_score > self.heap[p].triage_score:
                self._swap(i, p)
                i = p
            else:
                break

    def _sift_down(self, i):
        n = len(self.heap)
        while True:
            l, r = self._left(i), self._right(i)
            max_i = i
            if l < n and self.heap[l].triage_score > self.heap[max_i].triage_score:
                max_i = l
            if r < n and self.heap[r].triage_score > self.heap[max_i].triage_score:
                max_i = r
            if max_i != i:
                self._swap(i, max_i)
                i = max_i
            else:
                break

    # ==============================
    # 核心接口
    # ==============================
    def insert(self, p):
        self.heap.append(p)
        idx = len(self.heap)-1
        self.idx_map[p.patient_id] = idx
        self._sift_up(idx)

    def peek(self):
        """查看堆顶（最高分患者）"""
        return self.heap[0] if self.heap else None

    def extract_max(self):
        if not self.heap:
            return None
        top = self.heap[0]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            self.idx_map[last.patient_id] = 0
            self._sift_down(0)
        del self.idx_map[top.patient_id]
        return top

    def update_priority(self, pid, new_score):
        """修复：不再外部提前修改分数，完全由堆内部处理"""
        if pid not in self.idx_map:
            return
        i = self.idx_map[pid]
        old = self.heap[i].triage_score
        # 堆内部统一更新分数
        self.heap[i].triage_score = new_score
        if new_score > old:
            self._sift_up(i)
        else:
            self._sift_down(i)

    def remove(self, pid):
        """扩展加分：移除指定患者（O(logn)）"""
        if pid not in self.idx_map:
            return
        i = self.idx_map[pid]
        last = self.heap.pop()
        if i != len(self.heap):
            self.heap[i] = last
            self.idx_map[last.patient_id] = i
            self._sift_up(i)
            self._sift_down(i)
        del self.idx_map[pid]

    # ==============================
    # 真实队列展示
    # ==============================
    def get_real_queue(self):
        """深拷贝模拟出队，保证显示=真实出队顺序"""
        temp_heap = copy.deepcopy(self)
        res = []
        while not temp_heap.is_empty():
            p = temp_heap.extract_max()
            res.append((p.patient_id, p.triage_score))
        return res

    # ==============================
    # 堆合法性自检
    # ==============================
    def is_valid_heap(self):
        n = len(self.heap)
        for i in range(n):
            l = self._left(i)
            r = self._right(i)
            if l < n and self.heap[i].triage_score < self.heap[l].triage_score:
                return False
            if r < n and self.heap[i].triage_score < self.heap[r].triage_score:
                return False
        return True

    def is_empty(self):
        return len(self.heap) == 0

# ═══════════════════════════════════════════════════════════════
# 模块一：分诊排序
# ═══════════════════════════════════════════════════════════════

def run_triage(data: dict):
    """
    模块一：分诊排序

    TODO: 学生须在此函数中实现以下内容:
        1. 自行实现最大堆类（不得使用 heapq）
        2. 在最大堆基础上实现 update_priority 操作
        3. 按时间顺序处理所有事件
        4. 每处理完一个事件后输出当前队列排序状态
        5. 最终输出所有患者的出队顺序
    """
    events = data["events"]
    patients = {}
    heap = MaxHeap()

    print("=" * 60)
    print("模块一：分诊排序")
    print("=" * 60)

    for event in events:
        timestamp = event["timestamp"]
        etype = event["type"]
        pid = event["patient_id"]

        # 动态刷新所有患者的评分（随时间变化）
        for p in patients.values():
            new_score = compute_triage_score(p, timestamp)
            heap.update_priority(p.patient_id, new_score)

        if etype == "arrival":
            vitals_data = event.get("vitals")
            vitals = VitalSigns(**vitals_data) if vitals_data else None
            patient = Patient(
                patient_id=pid,
                arrival_time=timestamp,
                injuries=event.get("injuries", []),
                severity=event.get("severity", "moderate"),
                vitals=vitals,
            )
            patient.triage_score = compute_triage_score(patient, timestamp)
            patients[pid] = patient

            print(f"\n[T={timestamp:5.1f}] 患者到达: {pid}")
            print(f"  伤情: {patient.injuries}")
            print(f"  严重程度: {patient.severity}")
            print(f"  初始评分: {patient.triage_score}")

            # 将患者插入最大堆优先队列
            heap.insert(patient)

        elif etype == "status_change":
            patient = patients.get(pid)
            if not patient:
                print(f"\n[T={timestamp:5.1f}] 警告: 未知患者 {pid}")
                continue
            # 保存变化前信息
            old_severity = patient.severity
            old_vitals = patient.vitals

            # 更新信息
            if "vitals" in event:
                patient.vitals = VitalSigns(**event["vitals"])
            if "severity" in event:
                patient.severity = event["severity"]

            old_score = patient.triage_score
            new_score = compute_triage_score(patient, timestamp)
            heap.update_priority(pid, new_score)

            print(f"\n[T={timestamp:5.1f}] 状态变化: {pid}")
            print(f"  伤情: {patient.injuries}")
            print(f"  严重程度: {old_severity} → {patient.severity}")
            print(f"  评分: {old_score} -> {new_score}")

            

            

        # 堆合法性自检
        if not heap.is_valid_heap():
            print(f"[错误] 堆结构失效！")

        # 输出当前队列中所有患者按优先级从高到低的排序
        queue = heap.get_real_queue()
        print(f"  当前队列（优先级从高到低）：")
        for idx, (p_id, score) in enumerate(queue, 1):
            print(f"    {idx}. {p_id} ({score:.1f})")

    print("\n" + "-" * 60)
    print("最终出队顺序:")
    print("-" * 60)
    # 依次调用 extract_max() 输出所有患者的出队顺序
    res = []
    while not heap.is_empty():
        p = heap.extract_max()
        res.append(f"{p.patient_id}({p.triage_score:.1f})")
    print(" → ".join(res))

def validate_dag_schedule(tasks, adjacency, topo_sort, es, ef, ls, lf, slack, project_duration):
    """
    模块二增强功能：调度结果合法性自动验证

    检查内容：
        1. 拓扑排序是否包含所有任务，且不重复
        2. 每条依赖边 dep -> task 是否满足 dep 出现在 task 前面
        3. ES / EF 是否满足关键路径正向计算规则
        4. LS / LF 是否满足关键路径反向计算规则
        5. slack 是否等于 LS - ES，且不为负
        6. 最短总完成时间是否等于所有 EF 的最大值
    """
    task_map = {t['task_id']: t for t in tasks}
    task_ids = set(task_map.keys())
    errors = []

    # 1. 拓扑排序完整性检查
    if len(topo_sort) != len(tasks):
        errors.append('拓扑排序长度与任务数量不一致，可能存在环或遗漏节点')
    if len(set(topo_sort)) != len(topo_sort):
        errors.append('拓扑排序中存在重复节点')
    if set(topo_sort) != task_ids:
        errors.append('拓扑排序中的任务集合与原始任务集合不一致')

    # 后续检查依赖 topo_sort 的位置表；若 topo_sort 缺节点，避免 KeyError
    position = {tid: i for i, tid in enumerate(topo_sort)}

    # 2. 依赖关系检查：所有前驱必须排在后继之前
    for task in tasks:
        tid = task['task_id']
        for dep in task['dependencies']:
            if dep not in task_ids:
                errors.append(f'任务 {tid} 的依赖 {dep} 不存在')
            elif dep in position and tid in position and position[dep] >= position[tid]:
                errors.append(f'依赖顺序错误：{dep} 应在 {tid} 之前完成')

    # 3. ES / EF 正向时间检查
    for task in tasks:
        tid = task['task_id']
        duration = task['duration']
        deps = task['dependencies']
        expected_es = 0 if not deps else max(ef[dep] for dep in deps)
        expected_ef = expected_es + duration

        if es[tid] != expected_es:
            errors.append(f'{tid} 的 ES 错误：当前 {es[tid]}，应为 {expected_es}')
        if ef[tid] != expected_ef:
            errors.append(f'{tid} 的 EF 错误：当前 {ef[tid]}，应为 {expected_ef}')

    # 4. 项目总完成时间检查
    expected_project_duration = max(ef.values()) if ef else 0
    if project_duration != expected_project_duration:
        errors.append(f'最短总完成时间错误：当前 {project_duration}，应为 {expected_project_duration}')

    # 5. LS / LF 反向时间检查
    for task in tasks:
        tid = task['task_id']
        duration = task['duration']
        successors = adjacency[tid]
        expected_lf = project_duration if not successors else min(ls[nxt] for nxt in successors)
        expected_ls = expected_lf - duration

        if lf[tid] != expected_lf:
            errors.append(f'{tid} 的 LF 错误：当前 {lf[tid]}，应为 {expected_lf}')
        if ls[tid] != expected_ls:
            errors.append(f'{tid} 的 LS 错误：当前 {ls[tid]}，应为 {expected_ls}')

    # 6. slack 检查
    for tid in task_ids:
        expected_slack = ls[tid] - es[tid]
        if slack[tid] != expected_slack:
            errors.append(f'{tid} 的 slack 错误：当前 {slack[tid]}，应为 {expected_slack}')
        if slack[tid] < 0:
            errors.append(f'{tid} 的 slack 为负数，说明时间参数不合法')

    return errors


def print_parallel_timeline(tasks, topo_sort, es, ef, project_duration):
    """
    模块二增强功能：并行执行时间轴分析

    根据每个任务的 ES / EF 输出该任务在最早调度方案下的执行区间，
    并计算并行执行相比顺序执行节省的时间。
    """
    task_map = {t['task_id']: t for t in tasks}
    total_work_time = sum(t['duration'] for t in tasks)
    saved_time = total_work_time - project_duration

    # 先按最早开始时间排序；若 ES 相同，则按拓扑序排序，保证输出稳定
    topo_position = {tid: i for i, tid in enumerate(topo_sort)}
    ordered_tasks = sorted(
        tasks,
        key=lambda t: (es[t['task_id']], topo_position[t['task_id']])
    )

    print('\n并行执行时间轴：')
    print(f"  {'时间区间':<14} {'任务ID':<10} {'任务名称':<14} {'科室':<20}")
    for task in ordered_tasks:
        tid = task['task_id']
        interval = f"[{es[tid]} - {ef[tid]}]"
        print(f"  {interval:<14} {tid:<10} {task['name']:<14} {task['department']:<20}")

    print('\n并行效率分析：')
    print(f"  所有任务顺序执行总耗时: {total_work_time} 分钟")
    print(f"  DAG 并行约束下最短总完成时间: {project_duration} 分钟")
    print(f"  并行节省时间: {saved_time} 分钟")
    if total_work_time > 0:
        save_ratio = saved_time / total_work_time * 100
        print(f"  并行节省比例: {save_ratio:.1f}%")



def find_critical_paths(tasks, adjacency, topo_sort, es, ef, slack, project_duration):
    """
    模块二增强功能：多条关键路径检测

    关键路径必须同时满足：
        1. 路径上的节点 slack 均为 0
        2. 相邻任务在时间上连续：es[next] == ef[current]
        3. 从 ES=0 的关键起点出发，到 EF=project_duration 的关键终点结束
    返回所有完整关键路径，每条路径是 task_id 列表。
    """
    task_ids = [t['task_id'] for t in tasks]
    critical_nodes = {tid for tid in task_ids if slack[tid] == 0}

    # 关键路径起点：没有前驱，且 ES=0，且 slack=0
    predecessors = {tid: [] for tid in task_ids}
    for task in tasks:
        tid = task['task_id']
        for dep in task['dependencies']:
            predecessors[tid].append(dep)

    critical_starts = [
        tid for tid in topo_sort
        if tid in critical_nodes and es[tid] == 0 and not predecessors[tid]
    ]

    critical_paths = []

    def dfs(node, path):
        path.append(node)

        # 只有到达项目总完成时间的关键终点，才算完整关键路径
        if not adjacency[node]:
            if ef[node] == project_duration:
                critical_paths.append(path.copy())
            path.pop()
            return

        extended = False
        for nxt in adjacency[node]:
            if nxt in critical_nodes and es[nxt] == ef[node]:
                extended = True
                dfs(nxt, path)

        # 如果这个节点没有可继续延伸的关键后继，但它已经到达总完成时间，也算终点
        if not extended and ef[node] == project_duration:
            critical_paths.append(path.copy())

        path.pop()

    for start in critical_starts:
        dfs(start, [])

    return critical_paths


def print_critical_path_report(critical_paths, task_map, project_duration):
    """
    模块二增强功能：关键路径报告

    输出所有完整关键路径，并给出每条路径的任务耗时之和。
    如果存在多条关键路径，说明多个并行分支同时决定项目最短完成时间。
    """
    print(f"\n关键路径数量: {len(critical_paths)}")

    if not critical_paths:
        print('  未检测到完整关键路径，请检查 ES/EF/slack 计算结果')
        return

    for i, path in enumerate(critical_paths, start=1):
        path_duration = sum(task_map[tid]['duration'] for tid in path)
        path_names = ' -> '.join(f"{tid}({task_map[tid]['name']})" for tid in path)
        print(f"  路径{i}: {path_names}")
        print(f"        路径耗时: {path_duration} 分钟")

    if len(critical_paths) > 1:
        print('  说明: 存在多条关键路径，任意一条延误都会推迟整体完成时间')
    else:
        print('  说明: 当前患者只有一条关键路径，瓶颈链路比较明确')

    print(f"  项目最短总完成时间: {project_duration} 分钟")

# ═══════════════════════════════════════════════════════════════
# 模块二：会诊流程调度
# ═══════════════════════════════════════════════════════════════

def run_dag(data: dict):
    """
    模块二：会诊流程调度

    TODO: 学生须在此函数中实现以下内容:
        1. 用邻接表（dict）构建 DAG
        2. 实现拓扑排序（Kahn 算法）
        3. 正向遍历计算 ES 和 EF
        4. 反向遍历计算 LS 和 LF
        5. 计算 slack，识别关键路径
        6. 输出结果
    """
    print("=" * 60)
    print("模块二：会诊流程调度")
    print("=" * 60)

    for patient_data in data["patients"]:
        pid = patient_data["patient_id"]
        tasks = patient_data["tasks"]

        print(f"\n患者 {pid}:")
        print(f"  任务数量: {len(tasks)}")

        # TODO: 构建邻接表
        # 提示: adjacency = {task_id: [后继task_id列表], ...}
        adjacency = {}

        for task in tasks:
            tid = task['task_id']
            adjacency[tid] = []

        for task in tasks:
            current = task['task_id']
            for dep in task['dependencies']:
                adjacency[dep].append(current)
        # TODO: 拓扑排序
        in_degree = {}
        start = []
        for task in tasks:
            in_degree[task['task_id']] = 0

        for task in tasks:
            for dep in task['dependencies']:
                in_degree[task['task_id']] += 1

        topo_sort = []
        q = deque()

        for tid in in_degree:
            if in_degree[tid] == 0:
                q.append(tid)
                start.append(tid)

        while q:
            node = q.popleft()
            topo_sort.append(node)

            for nxt in adjacency[node]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    q.append(nxt)

        if len(topo_sort) != len(tasks):
            raise ValueError('circle exists!')

        # TODO: 计算 ES, EF（按拓扑序正向遍历）
        task_map = {t['task_id']: t for t in tasks}
        es = {t['task_id']: 0 for t in tasks}
        ef = {t['task_id']: 0 for t in tasks}

        pre = {t['task_id']: [] for t in tasks}
        for t in tasks:
            for dep in t['dependencies']:
                pre[t['task_id']].append(dep)

        for node in topo_sort:
            duration = task_map[node]['duration']
            if not pre[node]:
                es[node] = 0
            else:
                es[node] = max(ef[p] for p in pre[node])
            ef [node] = es[node] + duration

        # TODO: 计算 LS, LF（按拓扑序反向遍历）
        ls = {t['task_id']: 0 for t in tasks}
        lf = {t['task_id']: 0 for t in tasks}
        project_finish = max(ef.values())

        for tid in task_map:
            lf[tid] = project_finish
            ls[tid] = lf[tid] - task_map[tid]['duration']

        for node in reversed(topo_sort):
            if adjacency[node]:
                lf[node] = min(ls[nxt] for nxt in adjacency[node])
                ls[node] = lf[node] - task_map[node]['duration']


        # TODO: 计算 slack，识别关键路径
        slack = {}
        critical_node = []

        for t in tasks:
            tid = t['task_id']
            slack[tid] = ls[tid]-es[tid]

            if slack[tid] == 0:
                critical_node.append(tid)

        # 增强功能 3：多条关键路径检测
        paths = find_critical_paths(
            tasks, adjacency, topo_sort, es, ef, slack, project_finish
        )

        # TODO: 输出结果（建议格式如下）
        # print(f"  拓扑排序: {topo_order}")
        # print(f"  {'任务ID':<10} {'名称':<12} {'耗时':<6} {'ES':<6} {'EF':<6} {'LS':<6} {'LF':<6} {'Slack':<6}")
        # for task in tasks:
        #     ...
        # print(f"  关键路径: ...")
        # print(f"  最短总完成时间: ... 分钟")
        print('\nDAG 邻接表：')
        for k, v in adjacency.items():
            print(f'{k} -> {v}')

        print(f"\n拓扑排序: {topo_sort}")
        print('\n任务调度表')
        print(f"  {'任务ID':<10} {'名称':<12} {'耗时':<6} {'ES':<6} {'EF':<6} {'LS':<6} {'LF':<6} {'Slack':<6}")
        
        for task in tasks:
            tid = task['task_id']

            print(f"  {tid:<10} {task['name']:<12} {task['duration']:<6} "
                    f"{es[tid]:<6} {ef[tid]:<6} {ls[tid]:<6} {lf[tid]:<6} {slack[tid]:<6}")
        
        critical_nodes = [tid for tid in topo_sort if slack[tid] == 0]

        project_duration = max(ef.values())

        print(f"\n关键路径节点: {critical_nodes}")
        print_critical_path_report(paths, task_map, project_duration)
        print(f"最短总完成时间: {project_duration} 分钟")

        bottleneck = max(
            critical_nodes,
            key=lambda x: task_map[x]["duration"]
        )

        print(f"\n瓶颈环节: {bottleneck} ({task_map[bottleneck]['name']})，耗时 {task_map[bottleneck]['duration']} 分钟")

        # 增强功能 1：调度结果合法性自动验证
        validation_errors = validate_dag_schedule(
            tasks, adjacency, topo_sort, es, ef, ls, lf, slack, project_duration
        )
        print('\n调度合法性检查：')
        if not validation_errors:
            print('  ✓ 拓扑排序满足所有依赖约束')
            print('  ✓ ES/EF 正向时间计算正确')
            print('  ✓ LS/LF 反向时间计算正确')
            print('  ✓ Slack 均合法，关键路径总耗时一致')
        else:
            print('  ✗ 调度结果存在以下问题：')
            for err in validation_errors:
                print(f'    - {err}')

        # 增强功能 2：并行执行时间轴与节省时间分析
        print_parallel_timeline(tasks, topo_sort, es, ef, project_duration)




# ═══════════════════════════════════════════════════════════════
# 模块三：治疗方案优化
# ═══════════════════════════════════════════════════════════════

def run_dp(data: dict):
    """
    模块三：治疗方案优化

    TODO: 学生须在此函数中实现以下内容:
        1. 构建 DP 表 dp[i][t]
        2. 实现状态转移
        3. 实现方案回溯
        4. 输出最优方案组合和总收益
    """
    print("=" * 60)
    print("模块三：治疗方案优化")
    print("=" * 60)

    for patient_data in data["patients"]:
        pid = patient_data["patient_id"]
        time_budget = patient_data["time_budget"]
        problems = patient_data["problems"]

        print(f"\n患者 {pid}:")
        print(f"  时间预算: {time_budget} 分钟")
        print(f"  医疗问题数: {len(problems)}")
        for p in problems:
            print(f"  - {p['name']}: {len(p['options'])} 个候选方案")

        # TODO: 初始化 DP 表
        num_problems = len(problems)
        dp = [[float('-inf')] * (time_budget + 1) for _ in range(num_problems + 1)]
        dp[0][0] = 0
        parent = [[(-1, -1, float('inf')) for _ in range(time_budget + 1)] for _ in range(num_problems + 1)]
        
        # TODO: 状态转移
        for i in range(1, num_problems + 1):
            problem = problems[i-1]
            options = problem["options"]
            for t in range(time_budget + 1):
                for opt_idx, option in enumerate(options):
                    cost = option["time_cost"]
                    benefit = option["benefit"]
                    if cost > t:
                        continue
                    prev_time = t - cost
                    if dp[i-1][prev_time] != float('-inf'): # 确保前驱状态可达
                        new_benefit = dp[i-1][prev_time] + benefit
                        current_benefit = dp[i][t]
                        current_cost = parent[i][t][2] if parent[i][t][2] != float('inf') else float('inf')
                        if (new_benefit > current_benefit or (new_benefit == current_benefit and cost < current_cost)):
                            dp[i][t] = new_benefit
                            parent[i][t] = (prev_time, opt_idx, cost)
        # # TODO: 输出 DP 表
        # print(f"\n DP 表 (dp[i][t], i=问题索引, t=耗时):")
        # print(" " + "-" * 60)
        # header = "i\t|"
        # for t in range(time_budget + 1):
        #     header += f"{t:4d} "
        # print(header)
        # print(" " + "-" * 60)

        # for i in range(num_problems + 1):
        #     row = f"{i}\t|"
        #     for t in range(time_budget + 1):
        #         val = dp[i][t]
        #         # 处理负无穷和正常数值的显示
        #         if val == float('-inf'):
        #             row += f"{'.':>2} "
        #         else:
        #             row += f"{int(val):>2} "
        #     print(row)
        # print(" " + "-" *60)
        # TODO: 方案回溯
        best_time = -1
        best_benefit = float('-inf')
        for t in range(time_budget + 1):
            if dp[num_problems][t] > best_benefit:
                best_benefit = dp[num_problems][t]
                best_time = t
        if best_benefit == float('-inf'):
            print(f"\n 结果: 无法在 {time_budget} 分钟内解决所有问题")
            continue
        solution = []
        current_time = best_time
        for i in range(num_problems, 0, -1):
            prev_time, chosen_idx,_ = parent[i][current_time]
            problem = problems[i-1]
            selected_option = problem["options"][chosen_idx]
            solution.append({
                "problem_name": problem["name"],
                "option": selected_option,
                "option_idx": chosen_idx
            })
            
            current_time = prev_time
        solution.reverse()
        total_time = sum(item["option"]["time_cost"] for item in solution)
        # TODO: 输出结果
        print(f"\n 最优治疗方案 (总收益: {best_benefit}, 总耗时: {total_time}/{time_budget} 分钟):")
        print(f" {'序号':<4} {'医疗问题':<12} {'方案描述':<25} {'耗时':<6} {'收益':<6}")
        print(" " + "-" * 60)
        
        for idx, item in enumerate(solution, 1):
            prob_name = item["problem_name"]
            opt = item["option"]
            desc = opt["name"]
            cost = opt["time_cost"]
            benefit = opt["benefit"]
            print(f" {idx:<4} {prob_name:<12} {desc:<25} {cost:<6} {benefit:<6}")
            
        print(" " + "-" * 60)
        print(f" 最短总完成时间: {total_time} 分钟")
        print(f" 最大总收益: {best_benefit}")



# ═══════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════

def print_usage():
    print("用法:")
    print("  python main.py triage test_triage.json")
    print("  python main.py dag    test_dag.json")
    print("  python main.py dp     test_dp.json")
    print("  python main.py all    test_triage.json test_dag.json test_dp.json")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    mode = sys.argv[1]

    if mode == "triage":
        if len(sys.argv) < 3:
            print("错误: 请指定测试数据文件路径")
            sys.exit(1)
        run_triage(load_json(sys.argv[2]))

    elif mode == "dag":
        if len(sys.argv) < 3:
            print("错误: 请指定测试数据文件路径")
            sys.exit(1)
        run_dag(load_json(sys.argv[2]))

    elif mode == "dp":
        if len(sys.argv) < 3:
            print("错误: 请指定测试数据文件路径")
            sys.exit(1)
        run_dp(load_json(sys.argv[2]))

    elif mode == "all":
        if len(sys.argv) < 5:
            print("错误: all 模式需要指定三个测试数据文件")
            sys.exit(1)
        run_triage(load_json(sys.argv[2]))
        print("\n")
        run_dag(load_json(sys.argv[3]))
        print("\n")
        run_dp(load_json(sys.argv[4]))

    else:
        print(f"错误: 未知模式 '{mode}'")
        print_usage()
        sys.exit(1)