"""维修工单数据模型 - 使用 Pydantic 进行字段校验"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class MaintenanceLog(BaseModel):
    """维修工单原始数据模型"""
    log_id: str = Field(..., description="工单唯一标识")
    equipment_name: str = Field(..., description="设备名称")
    equipment_type: str = Field(..., description="设备类型")
    fault_description: str = Field(..., description="故障描述（嘈杂自然语言）")
    technician: str = Field(..., description="维修技术人员")
    start_time: str = Field(..., description="开始时间 YYYY-MM-DD HH:MM")
    end_time: Optional[str] = Field(None, description="结束时间 YYYY-MM-DD HH:MM")
    parts_replaced: Optional[str] = Field(None, description="更换配件")
    cost: Optional[float] = Field(None, description="维修费用")
    department: str = Field(..., description="使用科室")

    @classmethod
    def from_dict(cls, data: dict) -> "MaintenanceLog":
        """从字典创建实例，缺失字段使用默认值"""
        defaults = {
            "fault_description": "[未填写]",
            "technician": "[未填写]",
            "department": "[未填写]",
            "start_time": "[未填写]",
            "end_time": None,
            "parts_replaced": "[未填写]",
            "cost": 0.0,
            "equipment_type": "[未填写]",
            "equipment_name": "[未填写]",
            "log_id": "UNKNOWN",
        }
        for key, default in defaults.items():
            if key not in data or data[key] is None:
                data[key] = default
        return cls(**data)


class ConfidenceScores(BaseModel):
    """置信度评分"""
    fault_device: float = Field(0.0, ge=0.0, le=1.0, description="故障设备识别置信度")
    fault_mode: float = Field(0.0, ge=0.0, le=1.0, description="故障模式识别置信度")
    root_cause: float = Field(0.0, ge=0.0, le=1.0, description="根本原因分析置信度")
    repair_action: float = Field(0.0, ge=0.0, le=1.0, description="维修措施置信度")
    parts_needed: float = Field(0.0, ge=0.0, le=1.0, description="配件建议置信度")
    prevention: float = Field(0.0, ge=0.0, le=1.0, description="预防建议置信度")


class ExtractedInfo(BaseModel):
    """LLM从故障描述中提取的结构化信息"""
    fault_device: str = Field(..., min_length=1, description="故障设备")
    fault_mode: str = Field(..., min_length=1, description="故障模式")
    root_cause: str = Field(..., min_length=10, description="根本原因（至少10字符）")
    repair_action: str = Field(..., description="维修措施")
    parts_needed: Optional[str] = Field(None, description="所需配件")
    prevention_suggestion: Optional[str] = Field(None, description="预防建议")
    confidence_scores: ConfidenceScores = Field(
        default_factory=ConfidenceScores,
        description="各字段提取置信度"
    )


class SummaryReport(BaseModel):
    """摘要报告模型"""
    log_id: str = Field(..., description="工单ID")
    equipment_name: str = Field(..., description="设备名称")
    extracted_info: ExtractedInfo = Field(..., description="提取的结构化信息")
    raw_description: str = Field(..., description="原始故障描述")
    generated_at: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        description="生成时间"
    )
