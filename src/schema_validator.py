"""Schema 校验层 - 对 LLM 输出的原始 dict 进行 Pydantic 校验"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

from .models import ExtractedInfo, ConfidenceScores

# 配置日志
logger = logging.getLogger(__name__)


class SchemaValidationError(Exception):
    """校验失败时的异常类"""
    def __init__(self, log_id: str, raw_output: dict, errors: list):
        self.log_id = log_id
        self.raw_output = raw_output
        self.errors = errors
        super().__init__(f"Validation failed for log_id={log_id}: {errors}")


def get_validation_errors_log_path() -> Path:
    """获取验证错误日志路径"""
    return Path(__file__).parent / "validation_errors.log"


def validate_extraction(raw_output: dict, log_id: str) -> ExtractedInfo:
    """
    对 LLM 输出的原始 dict 进行 Pydantic 校验。

    Args:
        raw_output: LLM 返回的原始字典
        log_id: 对应的工单 ID

    Returns:
        ExtractedInfo 实例（校验成功时）

    校验失败时：
        - 记录错误到 validation_errors.log
        - 返回带默认值的 ExtractedInfo（不抛异常）
    """
    # 确保 raw_output 是字典
    if not isinstance(raw_output, dict):
        _log_validation_error(log_id, raw_output, "raw_output is not a dictionary")
        return _create_default_extracted_info(log_id)

    try:
        # 尝试构建 ConfidenceScores
        confidence_data = raw_output.get("confidence_scores", {})
        if isinstance(confidence_data, dict):
            # 确保置信度值在 0-1 范围内
            for key in confidence_data:
                try:
                    val = float(confidence_data[key])
                    confidence_data[key] = max(0.0, min(1.0, val))
                except (ValueError, TypeError):
                    confidence_data[key] = 0.0
        else:
            confidence_data = {}

        # 尝试构建 ExtractedInfo
        # 先检查必填字段
        required_fields = ["fault_device", "fault_mode", "root_cause", "repair_action"]
        for field in required_fields:
            if field not in raw_output or not raw_output[field]:
                _log_validation_error(log_id, raw_output, f"missing or empty required field: {field}")
                return _create_default_extracted_info(log_id)

        # 检查 root_cause 最小长度
        if len(str(raw_output.get("root_cause", ""))) < 10:
            _log_validation_error(log_id, raw_output, "root_cause must be at least 10 characters")
            return _create_default_extracted_info(log_id)

        # 构建 ConfidenceScores
        try:
            confidence = ConfidenceScores(**confidence_data)
        except Exception:
            confidence = ConfidenceScores()

        # 构建 ExtractedInfo
        extracted = ExtractedInfo(
            fault_device=str(raw_output.get("fault_device", "")),
            fault_mode=str(raw_output.get("fault_mode", "")),
            root_cause=str(raw_output.get("root_cause", "")),
            repair_action=str(raw_output.get("repair_action", "")),
            parts_needed=raw_output.get("parts_needed"),
            prevention_suggestion=raw_output.get("prevention_suggestion"),
            confidence_scores=confidence,
        )
        return extracted

    except Exception as e:
        _log_validation_error(log_id, raw_output, str(e))
        return _create_default_extracted_info(log_id)


def _create_default_extracted_info(log_id: str) -> ExtractedInfo:
    """创建带默认值的 ExtractedInfo（校验失败时返回）"""
    return ExtractedInfo(
        fault_device="[校验失败]",
        fault_mode="[校验失败]",
        root_cause="[无法提取有效信息，详见 validation_errors.log]",
        repair_action="[校验失败]",
        parts_needed=None,
        prevention_suggestion=None,
        confidence_scores=ConfidenceScores(
            fault_device=0.0,
            fault_mode=0.0,
            root_cause=0.0,
            repair_action=0.0,
            parts_needed=0.0,
            prevention=0.0,
        ),
    )


def _log_validation_error(log_id: str, raw_output: dict, error_reason: str) -> None:
    """
    将校验错误记录到 validation_errors.log（追加模式）

    格式：timestamp | log_id | error_reason | raw_output (JSON)
    """
    log_path = get_validation_errors_log_path()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write(f"Log ID: {log_id}\n")
            f.write(f"Error Reason: {error_reason}\n")
            f.write(f"Raw Output: {json.dumps(raw_output, ensure_ascii=False, indent=2)}\n")
            f.write(f"{'='*60}\n")
        logger.warning(f"Validation error logged for log_id={log_id}: {error_reason}")
    except Exception as e:
        logger.error(f"Failed to write validation error log: {e}")


def clear_validation_errors() -> None:
    """清空验证错误日志（测试用）"""
    log_path = get_validation_errors_log_path()
    if log_path.exists():
        log_path.unlink()
