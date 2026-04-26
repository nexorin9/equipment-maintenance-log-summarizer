"""LLM Client 单元测试"""

import sys
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

# 确保 src 包可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.llm_client import LLMClient, _MOCK_RESULTS
from src.models import MaintenanceLog


def create_test_log(
    log_id: str = "LOG001",
    equipment_name: str = "输液泵",
    equipment_type: str = "输液泵",
    fault_description: str = "机器报警E002，泵堵了",
) -> MaintenanceLog:
    """创建测试用 MaintenanceLog 对象"""
    return MaintenanceLog(
        log_id=log_id,
        equipment_name=equipment_name,
        equipment_type=equipment_type,
        fault_description=fault_description,
        technician="测试技术员",
        start_time="2026-04-21 08:00",
        department="测试科室",
    )


class TestLLMClientMockMode:
    """测试 LLMClient 的 mock/dry-run 模式"""

    def test_api_key_none_uses_mock(self):
        """测试 api_key=None 时使用 mock 模式（不抛异常）"""
        client = LLMClient(api_key=None)
        assert client._use_mock is True
        assert client._client is None

    def test_api_key_empty_string_uses_mock(self):
        """测试 api_key='' 时使用 mock 模式"""
        client = LLMClient(api_key="")
        assert client._use_mock is True

    def test_api_key_sk_mock_prefix_uses_mock(self):
        """测试 api_key='sk-mock*' 开头时使用 mock 模式"""
        client = LLMClient(api_key="sk-mock-test-key")
        assert client._use_mock is True
        assert client._client is None

    def test_mock_result_returned_for_none_key(self):
        """测试 api_key=None 时返回 mock 结果（不抛异常）"""
        client = LLMClient(api_key=None)
        test_log = create_test_log()
        result = client.extract_maintenance_info(test_log)
        # 不应抛异常，应返回有效结果
        assert isinstance(result, dict)
        assert "fault_device" in result
        assert "fault_mode" in result
        assert "root_cause" in result
        assert "repair_action" in result
        assert "confidence_scores" in result

    def test_mock_result_returned_for_sk_mock_key(self):
        """测试 api_key='sk-mock*' 时返回 mock 结果"""
        client = LLMClient(api_key="sk-mock-test-key")
        test_log = create_test_log()
        result = client.extract_maintenance_info(test_log)
        assert isinstance(result, dict)
        assert "fault_device" in result
        assert "fault_mode" in result

    def test_mock_result_has_valid_structure(self):
        """测试 mock 结果结构完整"""
        client = LLMClient(api_key=None)
        test_log = create_test_log()
        result = client.extract_maintenance_info(test_log)
        # 验证所有必要字段存在
        assert "fault_device" in result
        assert "fault_mode" in result
        assert "root_cause" in result
        assert "repair_action" in result
        assert "confidence_scores" in result
        # 验证 confidence_scores 结构
        conf = result["confidence_scores"]
        assert "fault_device" in conf
        assert "fault_mode" in conf
        assert "root_cause" in conf
        assert "repair_action" in conf
        assert "parts_needed" in conf
        assert "prevention" in conf

    def test_mock_result_confidence_scores_in_range(self):
        """测试 mock 结果的置信度在有效范围内"""
        client = LLMClient(api_key=None)
        test_log = create_test_log()
        result = client.extract_maintenance_info(test_log)
        conf = result["confidence_scores"]
        for key, value in conf.items():
            assert 0.0 <= value <= 1.0, f"{key} 置信度 {value} 超出范围 [0, 1]"

    def test_mock_result_root_cause_min_length(self):
        """测试 mock 结果的 root_cause 至少10字符"""
        client = LLMClient(api_key=None)
        test_log = create_test_log()
        result = client.extract_maintenance_info(test_log)
        assert len(result["root_cause"]) >= 10

    def test_mock_result_different_equipment_types(self):
        """测试不同设备类型返回不同 mock 结果"""
        client = LLMClient(api_key=None)

        # 输液泵
        pump_log = create_test_log(
            log_id="LOG_PUMP",
            equipment_name="输液泵",
            equipment_type="输液泵",
        )
        pump_result = client.extract_maintenance_info(pump_log)

        # 监护仪
        monitor_log = create_test_log(
            log_id="LOG_MONITOR",
            equipment_name="心电监护仪",
            equipment_type="监护仪",
        )
        monitor_result = client.extract_maintenance_info(monitor_log)

        # 呼吸机
        ventilator_log = create_test_log(
            log_id="LOG_VENT",
            equipment_name="呼吸机",
            equipment_type="呼吸机",
        )
        ventilator_result = client.extract_maintenance_info(ventilator_log)

        # 不同设备类型应返回不同的 mock 结果
        # 输液泵 -> _MOCK_RESULTS[0]
        assert "泵" in pump_result["fault_device"] or "泵" in pump_result["fault_mode"]
        # 监护仪 -> _MOCK_RESULTS[1]
        assert "显示屏" in monitor_result["fault_device"] or "显示" in monitor_result["fault_mode"]
        # 呼吸机 -> _MOCK_RESULTS[2]
        assert "比例阀" in ventilator_result["fault_device"] or "呼吸" in ventilator_result["fault_mode"]


class TestLLMClientRealAPIMode:
    """测试 LLMClient 的真实 API 调用模式"""

    def test_api_key_valid_sets_use_mock_false(self):
        """测试有效 api_key 时 _use_mock 为 False"""
        client = LLMClient(api_key="sk-valid-key-12345")
        assert client._use_mock is False
        assert client._client is not None

    def test_extract_maintenance_info_calls_openai(self):
        """测试 api_key 正常时调用 openai.ChatCompletion"""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = json.dumps({
            "fault_device": "测试设备",
            "fault_mode": "测试故障",
            "root_cause": "测试原因123",
            "repair_action": "测试维修",
            "parts_needed": "测试配件",
            "prevention_suggestion": "测试建议",
            "confidence_scores": {
                "fault_device": 0.9,
                "fault_mode": 0.85,
                "root_cause": 0.8,
                "repair_action": 0.75,
                "parts_needed": 0.7,
                "prevention": 0.65,
            },
        })

        with patch("src.llm_client.OpenAI") as mock_openai:
            mock_client_instance = MagicMock()
            mock_openai.return_value = mock_client_instance
            mock_client_instance.chat.completions.create.return_value = mock_response

            client = LLMClient(api_key="sk-valid-key-12345")
            test_log = create_test_log()
            result = client.extract_maintenance_info(test_log)

            # 验证调用了 OpenAI API
            mock_client_instance.chat.completions.create.assert_called_once()
            # 验证返回了正确的解析结果
            assert result["fault_device"] == "测试设备"
            assert result["fault_mode"] == "测试故障"

    def test_api_error_fallback_to_mock(self):
        """测试 API 错误时降级到 mock 模式"""
        # 创建一个继承自 Exception 的测试用异常类
        class TestAPIError(Exception):
            pass

        with patch("src.llm_client.OpenAI") as mock_openai:
            mock_client_instance = MagicMock()
            mock_openai.return_value = mock_client_instance
            # 模拟 API 错误
            mock_client_instance.chat.completions.create.side_effect = TestAPIError("Rate limit exceeded")

            with patch("src.llm_client.APIError", TestAPIError), \
                 patch("src.llm_client.Timeout", TestAPIError):
                client = LLMClient(api_key="sk-valid-key-12345")
                test_log = create_test_log()
                # 降级到 mock 结果，不抛异常
                result = client.extract_maintenance_info(test_log)
                assert isinstance(result, dict)
                assert "fault_device" in result


class TestLLMClientParseResponse:
    """测试 LLMClient 的响应解析功能"""

    def test_parse_valid_json(self):
        """测试解析有效 JSON"""
        client = LLMClient(api_key=None)
        valid_json = json.dumps({
            "fault_device": "设备",
            "fault_mode": "故障",
            "root_cause": "原因12345",
            "repair_action": "维修",
            "confidence_scores": {
                "fault_device": 0.9,
                "fault_mode": 0.85,
                "root_cause": 0.8,
                "repair_action": 0.75,
                "parts_needed": 0.7,
                "prevention": 0.65,
            },
        })
        result = client._parse_response(valid_json)
        assert result["fault_device"] == "设备"
        assert result["fault_mode"] == "故障"

    def test_parse_json_with_markdown_code_block(self):
        """测试解析带 markdown 代码块的 JSON"""
        client = LLMClient(api_key=None)
        json_with_markdown = '''```json
{
    "fault_device": "设备",
    "fault_mode": "故障",
    "root_cause": "原因12345",
    "repair_action": "维修",
    "confidence_scores": {
        "fault_device": 0.9,
        "fault_mode": 0.85,
        "root_cause": 0.8,
        "repair_action": 0.75,
        "parts_needed": 0.7,
        "prevention": 0.65
    }
}
```'''
        result = client._parse_response(json_with_markdown)
        assert result["fault_device"] == "设备"
        assert result["fault_mode"] == "故障"

    def test_parse_json_with_text_before_and_after(self):
        """测试解析 JSON 前后有额外文本"""
        client = LLMClient(api_key=None)
        json_with_text = '''以下是分析结果：
{"fault_device": "设备", "fault_mode": "故障", "root_cause": "原因12345", "repair_action": "维修", "confidence_scores": {"fault_device": 0.9, "fault_mode": 0.85, "root_cause": 0.8, "repair_action": 0.75, "parts_needed": 0.7, "prevention": 0.65}}
请确认以上信息。'''
        result = client._parse_response(json_with_text)
        assert result["fault_device"] == "设备"

    def test_parse_invalid_json_raises_error(self):
        """测试解析无效 JSON 时抛出 ValueError"""
        client = LLMClient(api_key=None)
        invalid_json = "这不是有效的 JSON 数据"
        try:
            client._parse_response(invalid_json)
            assert False, "应该抛出 ValueError"
        except ValueError as e:
            assert "Failed to parse JSON" in str(e)

    def test_parse_malformed_json_raises_error(self):
        """测试解析畸形 JSON 时抛出 ValueError"""
        client = LLMClient(api_key=None)
        malformed_json = '{"fault_device": "设备", "fault_mode":'  # 截断的 JSON
        try:
            client._parse_response(malformed_json)
            assert False, "应该抛出 ValueError"
        except ValueError as e:
            assert "Failed to parse JSON" in str(e)


class TestLLMClientBuildPrompt:
    """测试 LLMClient 的 Prompt 构建功能"""

    def test_build_prompt_contains_log_info(self):
        """测试 prompt 包含工单信息"""
        client = LLMClient(api_key=None)
        test_log = create_test_log(
            log_id="LOG123",
            equipment_name="测试设备",
            equipment_type="测试类型",
            fault_description="测试故障描述",
        )
        prompt = client._build_prompt(test_log)
        assert "LOG123" in prompt
        assert "测试设备" in prompt
        assert "测试类型" in prompt
        assert "测试故障描述" in prompt

    def test_build_prompt_requests_json(self):
        """测试 prompt 要求返回 JSON"""
        client = LLMClient(api_key=None)
        test_log = create_test_log()
        prompt = client._build_prompt(test_log)
        assert "JSON" in prompt or "json" in prompt


class TestMockResultsConsistency:
    """测试 mock 结果的一致性"""

    def test_all_mock_results_have_required_fields(self):
        """验证所有预设 mock 结果都有必要字段"""
        required_fields = [
            "fault_device",
            "fault_mode",
            "root_cause",
            "repair_action",
            "parts_needed",
            "prevention_suggestion",
            "confidence_scores",
        ]
        confidence_fields = [
            "fault_device",
            "fault_mode",
            "root_cause",
            "repair_action",
            "parts_needed",
            "prevention",
        ]

        for i, mock_result in enumerate(_MOCK_RESULTS):
            for field in required_fields:
                assert field in mock_result, f"_MOCK_RESULTS[{i}] 缺少字段 {field}"

            for field in confidence_fields:
                assert field in mock_result["confidence_scores"], f"_MOCK_RESULTS[{i}] confidence_scores 缺少字段 {field}"

    def test_all_mock_results_confidence_in_range(self):
        """验证所有预设 mock 结果的置信度在有效范围内"""
        for i, mock_result in enumerate(_MOCK_RESULTS):
            for key, value in mock_result["confidence_scores"].items():
                assert 0.0 <= value <= 1.0, f"_MOCK_RESULTS[{i}] confidence_scores.{key} = {value} 超出范围"

    def test_all_mock_results_root_cause_min_length(self):
        """验证所有预设 mock 结果的 root_cause 至少10字符"""
        for i, mock_result in enumerate(_MOCK_RESULTS):
            assert len(mock_result["root_cause"]) >= 10, f"_MOCK_RESULTS[{i}] root_cause 长度不足10"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])