"""Schema 校验层单元测试"""

import sys
from pathlib import Path

# 确保 src 包可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.schema_validator import (
    validate_extraction,
    _create_default_extracted_info,
    clear_validation_errors,
    get_validation_errors_log_path,
)
from src.models import ExtractedInfo


class TestValidateExtraction:
    """测试 validate_extraction 函数"""

    def setup_method(self):
        """每个测试方法前清理验证错误日志"""
        clear_validation_errors()

    def teardown_method(self):
        """每个测试方法后清理验证错误日志"""
        clear_validation_errors()

    def test_validate_extraction_valid_input(self):
        """测试有效输入通过校验"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔并更换密封圈",
            "parts_needed": "密封圈",
            "prevention_suggestion": "定期清理泵腔",
            "confidence_scores": {
                "fault_device": 0.9,
                "fault_mode": 0.85,
                "root_cause": 0.8,
                "repair_action": 0.75,
                "parts_needed": 0.7,
                "prevention": 0.65,
            },
        }
        result = validate_extraction(raw_output, "LOG001")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "泵"
        assert result.fault_mode == "泵堵"
        assert result.root_cause == "泵腔内有残留液体导致堵塞"
        assert result.confidence_scores.fault_device == 0.9

    def test_validate_extraction_missing_fault_device(self):
        """测试缺失 fault_device 时返回默认值"""
        raw_output = {
            "fault_mode": "泵堵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG002")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "[校验失败]"
        assert result.fault_mode == "[校验失败]"

    def test_validate_extraction_missing_fault_mode(self):
        """测试缺失 fault_mode 时返回默认值"""
        raw_output = {
            "fault_device": "泵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG003")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "[校验失败]"

    def test_validate_extraction_empty_fault_mode(self):
        """测试 fault_mode 为空字符串时返回默认值"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG004")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "[校验失败]"

    def test_validate_extraction_root_cause_too_short(self):
        """测试 root_cause 过短时返回默认值"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "堵了",  # 小于10字符
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG005")
        assert isinstance(result, ExtractedInfo)
        assert result.root_cause == "[无法提取有效信息，详见 validation_errors.log]"

    def test_validate_extraction_root_cause_exactly_10_chars(self):
        """测试 root_cause 正好10字符时通过校验"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "泵腔内残留物导致堵塞",
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG006")
        assert isinstance(result, ExtractedInfo)
        assert "校验失败" not in result.fault_device
        assert result.root_cause == "泵腔内残留物导致堵塞"

    def test_validate_extraction_confidence_out_of_range_high(self):
        """测试置信度超出范围(>1)时自动裁剪"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
            "confidence_scores": {
                "fault_device": 1.5,  # 超出范围
                "fault_mode": 0.85,
            },
        }
        result = validate_extraction(raw_output, "LOG007")
        assert isinstance(result, ExtractedInfo)
        # 超出1.0的值应被裁剪到1.0
        assert result.confidence_scores.fault_device <= 1.0

    def test_validate_extraction_confidence_out_of_range_negative(self):
        """测试置信度为负数时自动裁剪"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
            "confidence_scores": {
                "fault_device": -0.5,  # 负数
                "fault_mode": 0.85,
            },
        }
        result = validate_extraction(raw_output, "LOG008")
        assert isinstance(result, ExtractedInfo)
        # 负数值应被裁剪到0.0
        assert result.confidence_scores.fault_device >= 0.0

    def test_validate_extraction_non_dict_input(self):
        """测试非字典输入时返回默认值"""
        raw_output = "not a dictionary"
        result = validate_extraction(raw_output, "LOG009")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "[校验失败]"

    def test_validate_extraction_missing_confidence_scores(self):
        """测试缺少 confidence_scores 时使用默认值"""
        raw_output = {
            "fault_device": "泵",
            "fault_mode": "泵堵",
            "root_cause": "泵腔内有残留液体导致堵塞",
            "repair_action": "清理泵腔",
        }
        result = validate_extraction(raw_output, "LOG010")
        assert isinstance(result, ExtractedInfo)
        assert result.confidence_scores.fault_device == 0.0


class TestCreateDefaultExtractedInfo:
    """测试 _create_default_extracted_info 函数"""

    def test_create_default_extracted_info(self):
        """测试创建默认 ExtractedInfo"""
        result = _create_default_extracted_info("LOG999")
        assert isinstance(result, ExtractedInfo)
        assert result.fault_device == "[校验失败]"
        assert result.fault_mode == "[校验失败]"
        assert result.root_cause == "[无法提取有效信息，详见 validation_errors.log]"
        assert result.repair_action == "[校验失败]"
        assert result.parts_needed is None
        assert result.prevention_suggestion is None
        # 置信度应全为0
        assert result.confidence_scores.fault_device == 0.0
        assert result.confidence_scores.fault_mode == 0.0


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
