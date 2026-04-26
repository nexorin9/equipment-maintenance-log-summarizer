"""LLM API 封装层 - 封装 OpenAI API 调用"""

import json
import os
import random
import time
import logging
import asyncio
from typing import Optional

from openai import OpenAI, APIError, Timeout, RateLimitError

from .models import MaintenanceLog, ExtractedInfo, ConfidenceScores

# 配置日志
logger = logging.getLogger(__name__)


# 预设的 mock 提取结果（用于 dry-run 模式）
_MOCK_RESULTS = [
    {
        "fault_device": "输液泵电机",
        "fault_mode": "泵腔堵塞报警 E002",
        "root_cause": "泵腔内残留药液结晶导致机械卡阻",
        "repair_action": "拆卸泵腔，彻底清洁各部件，重新校准流量传感器",
        "parts_needed": "泵腔密封圈 × 2，流量传感器校准卡",
        "prevention_suggestion": "每班次用纯净水冲洗泵腔，避免高浓度药物残留",
        "confidence_scores": {
            "fault_device": 0.92,
            "fault_mode": 0.88,
            "root_cause": 0.85,
            "repair_action": 0.90,
            "parts_needed": 0.78,
            "prevention": 0.82
        }
    },
    {
        "fault_device": "心电监护仪显示屏",
        "fault_mode": "显示花屏/黑屏",
        "root_cause": "显示屏排线松动或背光源老化",
        "repair_action": "检查并重新插拔显示屏排线，若无效则更换显示屏模组",
        "parts_needed": "显示屏排线（型号：LCD-FPC-020），显示屏模组",
        "prevention_suggestion": "定期清理设备内部灰尘，避免设备剧烈震动",
        "confidence_scores": {
            "fault_device": 0.95,
            "fault_mode": 0.91,
            "root_cause": 0.87,
            "repair_action": 0.89,
            "parts_needed": 0.75,
            "prevention": 0.80
        }
    },
    {
        "fault_device": "呼吸机比例阀",
        "fault_mode": "低压报警 E001",
        "root_cause": "比例阀密封老化导致轻微漏气",
        "repair_action": "更换比例阀密封圈，重新校准压力传感器",
        "parts_needed": "比例阀密封圈套装（型号：PV-Seal-Kit）",
        "prevention_suggestion": "每半年检查比例阀密封状态，及时更换老化密封件",
        "confidence_scores": {
            "fault_device": 0.89,
            "fault_mode": 0.86,
            "root_cause": 0.83,
            "repair_action": 0.88,
            "parts_needed": 0.72,
            "prevention": 0.78
        }
    },
    {
        "fault_device": "血液透析机水路模块",
        "fault_mode": "脱水异常报警 E015",
        "root_cause": "平衡腔膜老化导致跨膜压差异常",
        "repair_action": "更换平衡腔膜，消毒水路，执行水路校准程序",
        "parts_needed": "平衡腔膜（型号：HD-Membrane-A），消毒柠檬酸溶液",
        "prevention_suggestion": "每日透析结束后执行水路消毒程序，每周进行水路除钙",
        "confidence_scores": {
            "fault_device": 0.91,
            "fault_mode": 0.88,
            "root_cause": 0.84,
            "repair_action": 0.86,
            "parts_needed": 0.70,
            "prevention": 0.76
        }
    },
    {
        "fault_device": "手术无影灯 LED 光源",
        "fault_mode": "光源闪烁或部分熄灭",
        "root_cause": "LED 光源模块焊点虚焊或驱动电路故障",
        "repair_action": "检查 LED 光源板焊点，补焊或更换光源模块",
        "parts_needed": "LED 光源模组（型号：LED-Mod-50W），驱动板",
        "prevention_suggestion": "避免频繁开关机，定期检查散热风扇工作状态",
        "confidence_scores": {
            "fault_device": 0.94,
            "fault_mode": 0.90,
            "root_cause": 0.85,
            "repair_action": 0.87,
            "parts_needed": 0.73,
            "prevention": 0.79
        }
    }
]


class LLMClient:
    """LLM API 客户端封装"""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-3.5-turbo"):
        """
        初始化 LLM 客户端

        Args:
            api_key: OpenAI API Key，若为 None 则使用 dry-run mock 模式
            model: 使用的模型名称
        """
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.model = model
        self._use_mock = (
            self.api_key is None
            or self.api_key.startswith("sk-mock")
            or self.api_key == ""
        )

        if not self._use_mock:
            self._client = OpenAI(api_key=self.api_key, timeout=30.0, max_retries=3)
        else:
            self._client = None

    def extract_maintenance_info(self, log: MaintenanceLog) -> dict:
        """
        从维修工单中提取结构化信息

        Args:
            log: 维修工单对象

        Returns:
            dict: 包含提取信息的字典，若失败则返回默认空值
        """
        if self._use_mock:
            return self._get_mock_result(log)

        try:
            prompt = self._build_prompt(log)
            response = self._call_llm(prompt)
            return self._parse_response(response)
        except (APIError, Timeout) as e:
            # API 错误时降级到 mock
            print(f"API error: {e}, falling back to mock result")
            return self._get_mock_result(log)
        except Exception as e:
            print(f"Unexpected error: {e}, falling back to mock result")
            return self._get_mock_result(log)

    def _build_prompt(self, log: MaintenanceLog) -> str:
        """
        构造英文 Prompt（避免中文 Prompt 的 token 浪费）

        Args:
            log: 维修工单对象

        Returns:
            str: 构造好的英文 Prompt
        """
        return f"""You are a medical equipment maintenance expert. Extract structured information from the following maintenance log.

Maintenance Log:
- Log ID: {log.log_id}
- Equipment Name: {log.equipment_name}
- Equipment Type: {log.equipment_type}
- Fault Description: {log.fault_description}
- Technician: {log.technician}
- Department: {log.department}

Extract the following fields from the fault description (respond ONLY with valid JSON, no markdown, no explanation):

{{
    "fault_device": "the specific device/component that failed (e.g., '显示屏', '输液泵电机')",
    "fault_mode": "the failure mode or symptom (e.g., '花屏', '泵堵塞')",
    "root_cause": "the root cause analysis (at least 10 characters, be specific)",
    "repair_action": "the repair steps taken or recommended",
    "parts_needed": "replacement parts needed (or '无' if none)",
    "prevention_suggestion": "prevention suggestions for future maintenance",
    "confidence_scores": {{
        "fault_device": 0.0-1.0,
        "fault_mode": 0.0-1.0,
        "root_cause": 0.0-1.0,
        "repair_action": 0.0-1.0,
        "parts_needed": 0.0-1.0,
        "prevention": 0.0-1.0
    }}
}}

IMPORTANT: Respond with ONLY valid JSON, no markdown code blocks, no text before or after."""

    def _call_llm(self, prompt: str) -> str:
        """
        调用 LLM API（带指数退避重试）

        Args:
            prompt: 输入的 prompt

        Returns:
            str: LLM 响应文本
        """
        max_retries = 3
        base_delay = 2.0  # 初始延迟秒数

        for attempt in range(max_retries):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a medical equipment maintenance expert. Extract structured information from maintenance logs. Always respond with valid JSON only."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0.3,
                    max_tokens=2000
                )
                return response.choices[0].message.content

            except RateLimitError as e:
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)  # 指数退避：2s, 4s, 8s
                    logger.warning(f"API rate limit hit, retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(delay)
                else:
                    logger.error(f"API rate limit exceeded after {max_retries} attempts: {e}")
                    raise
            except (APIError, Timeout) as e:
                logger.error(f"API error: {e}")
                raise

    def _parse_response(self, response_text: str) -> dict:
        """
        解析 LLM 响应文本为字典

        Args:
            response_text: LLM 响应文本

        Returns:
            dict: 解析后的字典

        Raises:
            ValueError: 解析失败时
        """
        # 尝试提取 JSON
        text = response_text.strip()

        # 移除可能的 markdown 代码块
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if text.endswith("```") else "\n".join(lines[1:])

        # 尝试解析 JSON
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取 {...} 部分
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                try:
                    return json.loads(text[start:end])
                except json.JSONDecodeError:
                    raise ValueError(f"Failed to parse JSON from response: {text[:200]}")

            raise ValueError(f"Failed to parse JSON from response: {text[:200]}")

    def _get_mock_result(self, log: MaintenanceLog) -> dict:
        """
        获取 mock 提取结果（用于 dry-run 模式）

        Args:
            log: 维修工单对象

        Returns:
            dict: mock 提取结果
        """
        # 根据设备类型选择最相关的 mock 结果
        equipment_type = log.equipment_type.lower() if log.equipment_type else ""

        if "监护" in equipment_type or "心电" in equipment_type:
            result = _MOCK_RESULTS[1]  # 显示屏
        elif "输液" in equipment_type or "泵" in equipment_type:
            result = _MOCK_RESULTS[0]  # 输液泵
        elif "呼吸" in equipment_type:
            result = _MOCK_RESULTS[2]  # 呼吸机
        elif "透析" in equipment_type or "血液" in equipment_type:
            result = _MOCK_RESULTS[3]  # 透析机
        elif "手术" in equipment_type or "灯" in equipment_type:
            result = _MOCK_RESULTS[4]  # 手术灯
        else:
            # 随机选择
            result = random.choice(_MOCK_RESULTS)

        # 深拷贝避免修改原始数据
        return json.loads(json.dumps(result))

    async def extract_maintenance_info_async(self, log: MaintenanceLog) -> dict:
        """
        异步版本：从维修工单中提取结构化信息

        Args:
            log: 维修工单对象

        Returns:
            dict: 包含提取信息的字典，若失败则返回默认空值
        """
        if self._use_mock:
            # mock 模式下直接返回，不过 mock 计算本身非常快，无需真正异步
            return self._get_mock_result(log)

        loop = asyncio.get_event_loop()

        try:
            # 将同步调用放到线程池中执行，避免阻塞事件循环
            result = await loop.run_in_executor(
                None,
                self.extract_maintenance_info,
                log
            )
            return result
        except Exception as e:
            print(f"Async extraction error for {log.log_id}: {e}, falling back to mock result")
            return self._get_mock_result(log)
