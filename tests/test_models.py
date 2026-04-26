"""数据模型单元测试"""

import sys
from pathlib import Path

# 确保 src 包可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import MaintenanceLog, ExtractedInfo, SummaryReport, ConfidenceScores


class TestMaintenanceLog:
    """测试 MaintenanceLog 模型"""

    def test_from_dict_full(self):
        """测试从完整字典创建 MaintenanceLog"""
        data = {
            "log_id": "LOG001",
            "equipment_name": "心电监护仪",
            "equipment_type": "监护仪",
            "fault_description": "机器报警E002，泵堵了",
            "technician": "张工",
            "start_time": "2026-04-21 08:00",
            "end_time": "2026-04-21 10:00",
            "parts_replaced": "泵腔组件",
            "cost": 1500.0,
            "department": "ICU",
        }
        log = MaintenanceLog.from_dict(data)
        assert log.log_id == "LOG001"
        assert log.equipment_name == "心电监护仪"
        assert log.equipment_type == "监护仪"
        assert log.fault_description == "机器报警E002，泵堵了"
        assert log.technician == "张工"
        assert log.start_time == "2026-04-21 08:00"
        assert log.end_time == "2026-04-21 10:00"
        assert log.parts_replaced == "泵腔组件"
        assert log.cost == 1500.0
        assert log.department == "ICU"

    def test_from_dict_missing_optional_fields(self):
        """测试从缺失可选字段的字典创建 MaintenanceLog"""
        data = {
            "log_id": "LOG002",
            "equipment_name": "输液泵",
            "equipment_type": "输液泵",
            "fault_description": "E2故障，泵腔有残留",
            "technician": "李工",
            "start_time": "2026-04-21 09:00",
            "department": "急诊科",
        }
        log = MaintenanceLog.from_dict(data)
        assert log.log_id == "LOG002"
        assert log.end_time is None
        assert log.parts_replaced == "[未填写]"
        assert log.cost == 0.0

    def test_from_dict_null_optional_fields(self):
        """测试从可选字段为 null 的字典创建 MaintenanceLog"""
        data = {
            "log_id": "LOG003",
            "equipment_name": "呼吸机",
            "equipment_type": "呼吸机",
            "fault_description": "显示屏花屏，重启无效",
            "technician": "王工",
            "start_time": "2026-04-21 10:00",
            "end_time": None,
            "parts_replaced": None,
            "cost": None,
            "department": "手术室",
        }
        log = MaintenanceLog.from_dict(data)
        assert log.end_time is None
        assert log.parts_replaced == "[未填写]"
        assert log.cost == 0.0


class TestConfidenceScores:
    """测试 ConfidenceScores 模型"""

    def test_confidence_scores_valid(self):
        """测试有效置信度值"""
        cs = ConfidenceScores(
            fault_device=0.9,
            fault_mode=0.85,
            root_cause=0.8,
            repair_action=0.75,
            parts_needed=0.7,
            prevention=0.65,
        )
        assert cs.fault_device == 0.9
        assert cs.fault_mode == 0.85
        assert cs.root_cause == 0.8

    def test_confidence_scores_defaults(self):
        """测试默认置信度值"""
        cs = ConfidenceScores()
        assert cs.fault_device == 0.0
        assert cs.fault_mode == 0.0
        assert cs.root_cause == 0.0


class TestExtractedInfo:
    """测试 ExtractedInfo 模型"""

    def test_extracted_info_valid(self):
        """测试有效 ExtractedInfo 创建"""
        cs = ConfidenceScores(
            fault_device=0.9,
            fault_mode=0.85,
            root_cause=0.8,
            repair_action=0.75,
            parts_needed=0.7,
            prevention=0.65,
        )
        info = ExtractedInfo(
            fault_device="泵",
            fault_mode="泵堵",
            root_cause="泵腔内有残留液体导致堵塞",
            repair_action="清理泵腔并更换密封圈",
            parts_needed="密封圈",
            prevention_suggestion="定期清理泵腔",
            confidence_scores=cs,
        )
        assert info.fault_device == "泵"
        assert info.fault_mode == "泵堵"
        assert info.root_cause == "泵腔内有残留液体导致堵塞"
        assert info.repair_action == "清理泵腔并更换密封圈"
        assert info.parts_needed == "密封圈"
        assert info.confidence_scores.fault_device == 0.9

    def test_extracted_info_minimal(self):
        """测试最小 ExtractedInfo 创建"""
        info = ExtractedInfo(
            fault_device="监护仪",
            fault_mode="报警",
            root_cause="传感器连接不良导致信号丢失",
            repair_action="重新连接传感器线缆",
        )
        assert info.fault_device == "监护仪"
        assert info.fault_mode == "报警"
        assert info.parts_needed is None
        assert info.prevention_suggestion is None


class TestSummaryReport:
    """测试 SummaryReport 模型"""

    def test_summary_report_valid(self):
        """测试有效 SummaryReport 创建"""
        cs = ConfidenceScores(fault_device=0.9, fault_mode=0.85, root_cause=0.8, repair_action=0.75)
        info = ExtractedInfo(
            fault_device="显示屏",
            fault_mode="花屏",
            root_cause="显示排线接触不良导致花屏",
            repair_action="重新插拔显示排线",
            confidence_scores=cs,
        )
        report = SummaryReport(
            log_id="LOG001",
            equipment_name="监护仪",
            extracted_info=info,
            raw_description="显示屏花屏，重启无效",
        )
        assert report.log_id == "LOG001"
        assert report.equipment_name == "监护仪"
        assert report.extracted_info.fault_device == "显示屏"
        assert report.raw_description == "显示屏花屏，重启无效"
        assert report.generated_at is not None


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
