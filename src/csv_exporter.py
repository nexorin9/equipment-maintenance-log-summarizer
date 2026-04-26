"""CSV导出模块 - 将摘要报告导出为CSV文件（Excel兼容）"""

import csv
import os
from typing import List

from .models import SummaryReport


def export_to_csv(summaries: List[SummaryReport], output_path: str) -> None:
    """
    将摘要报告导出为CSV文件

    Args:
        summaries: SummaryReport列表
        output_path: 输出文件路径
    """
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # CSV表头
    headers = [
        "log_id",
        "equipment_name",
        "equipment_type",
        "fault_mode",
        "root_cause",
        "repair_action",
        "parts_needed",
        "prevention_suggestion",
        "confidence_overall",
        "generated_at",
    ]

    # 计算总体置信度
    def calc_overall_confidence(summary: SummaryReport) -> float:
        conf = summary.extracted_info.confidence_scores
        scores = [
            conf.fault_device,
            conf.fault_mode,
            conf.root_cause,
            conf.repair_action,
            conf.parts_needed,
            conf.prevention,
        ]
        return sum(scores) / len(scores)

    # 写入CSV（UTF-8-BOM编码，兼容Excel中文）
    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        for s in summaries:
            info = s.extracted_info
            overall_conf = calc_overall_confidence(s)

            row = [
                s.log_id,
                s.equipment_name,
                "",  # equipment_type不在SummaryReport中，保留空
                info.fault_mode,
                info.root_cause,
                info.repair_action,
                info.parts_needed or "",
                info.prevention_suggestion or "",
                f"{overall_conf:.4f}",
                s.generated_at,
            ]
            writer.writerow(row)