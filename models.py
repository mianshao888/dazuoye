"""
数据结构与算法 · 课程大作业
急诊重症多学科会诊智能调度系统 — 数据模型定义

本文件定义了项目中使用的核心数据结构和分诊评分参考公式。
学生可在此基础上扩展，但不应修改已有字段的含义。
"""

from dataclasses import dataclass, field
from enum import Enum


class InjuryType(Enum):
    """创伤类型"""
    CRANIAL = "cranial"
    ABDOMINAL = "abdominal"
    THORACIC = "thoracic"
    FRACTURE = "fracture"
    SOFT_TISSUE = "soft_tissue"


class Severity(Enum):
    """严重程度"""
    CRITICAL = "critical"
    SEVERE = "severe"
    MODERATE = "moderate"


@dataclass
class VitalSigns:
    """
    生命体征
    - heart_rate: 心率（次/分），正常 60-100
    - systolic_bp: 收缩压（mmHg），正常 90-140
    - spo2: 血氧饱和度（%），正常 95-100
    - gcs: 格拉斯哥昏迷评分（3-15），≤8 为重度
    """
    heart_rate: int
    systolic_bp: int
    spo2: float
    gcs: int


@dataclass
class Patient:
    """患者信息"""
    patient_id: str
    arrival_time: float
    injuries: list = field(default_factory=list)
    severity: str = "moderate"
    vitals: VitalSigns = None
    triage_score: float = 0.0


@dataclass
class TaskNode:
    """会诊/检查/治疗任务节点（模块二）"""
    task_id: str
    name: str
    department: str
    duration: int
    dependencies: list = field(default_factory=list)


@dataclass
class TreatmentOption:
    """治疗方案选项（模块三）"""
    option_id: str
    name: str
    time_cost: int
    benefit: int


@dataclass
class MedicalProblem:
    """待处理的医疗问题（模块三）"""
    problem_id: str
    name: str
    options: list = field(default_factory=list)


# ═══════════════════════════════════════════════════════════════
# 分诊评分参考公式
# ═══════════════════════════════════════════════════════════════

INJURY_WEIGHTS = {
    "cranial": 10,
    "abdominal": 8,
    "thoracic": 7,
    "fracture": 5,
    "soft_tissue": 2,
}

SEVERITY_MULTIPLIER = {
    "critical": 2.0,
    "severe": 1.5,
    "moderate": 1.0,
}


def compute_triage_score(patient: Patient, current_time: float) -> float:
    """
    分诊评分参考公式

    评分 = 伤情分 × 严重程度系数 + 生命体征偏离分 + 等待时间加分
    评分越高，优先级越高（越需要优先处置）。

    参数:
        patient: 患者对象
        current_time: 当前时间（分钟）
    返回:
        float: 综合分诊评分
    """
    # 1. 伤情基础分
    injury_score = sum(INJURY_WEIGHTS.get(inj, 0) for inj in patient.injuries)

    # 2. 严重程度系数
    severity_mult = SEVERITY_MULTIPLIER.get(patient.severity, 1.0)

    # 3. 生命体征偏离分
    vitals_score = 0.0
    if patient.vitals:
        v = patient.vitals
        if v.heart_rate < 50 or v.heart_rate > 130:
            vitals_score += 4
        elif v.heart_rate < 60 or v.heart_rate > 100:
            vitals_score += 2
        if v.systolic_bp < 70 or v.systolic_bp > 180:
            vitals_score += 4
        elif v.systolic_bp < 90 or v.systolic_bp > 140:
            vitals_score += 2
        if v.spo2 < 85:
            vitals_score += 5
        elif v.spo2 < 90:
            vitals_score += 3
        elif v.spo2 < 95:
            vitals_score += 1
        if v.gcs <= 8:
            vitals_score += 5
        elif v.gcs <= 12:
            vitals_score += 2

    # 4. 等待时间加分
    wait_time = current_time - patient.arrival_time
    wait_score = min(wait_time * 0.3, 15.0)

    total = injury_score * severity_mult + vitals_score + wait_score
    return round(total, 2)
