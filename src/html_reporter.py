"""HTML报告生成器 - 生成卡片式摘要报告"""

import os
from typing import List
from .models import SummaryReport


def _get_confidence_color(score: float) -> str:
    """根据置信度返回颜色"""
    if score < 0.6:
        return "#dc3545"  # 红色
    elif score < 0.8:
        return "#ffc107"  # 黄色
    else:
        return "#28a745"  # 绿色


def _get_confidence_label(score: float) -> str:
    """根据置信度返回标签"""
    if score < 0.6:
        return "低"
    elif score < 0.8:
        return "中"
    else:
        return "高"


def generate_html_report(summaries: List[SummaryReport], output_path: str) -> None:
    """
    生成HTML格式摘要报告

    Args:
        summaries: SummaryReport列表
        output_path: 输出文件路径
    """
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 计算统计数据
    total_count = len(summaries)
    avg_confidence = 0.0
    if total_count > 0:
        total_conf = sum(
            sum([
                s.extracted_info.confidence_scores.fault_device,
                s.extracted_info.confidence_scores.fault_mode,
                s.extracted_info.confidence_scores.root_cause,
                s.extracted_info.confidence_scores.repair_action,
                s.extracted_info.confidence_scores.parts_needed,
                s.extracted_info.confidence_scores.prevention,
            ]) / 6
            for s in summaries
        )
        avg_confidence = total_conf / total_count

    # 生成卡片HTML
    cards_html = ""
    for s in summaries:
        info = s.extracted_info
        conf = info.confidence_scores

        # 各字段置信度
        fault_device_conf = conf.fault_device
        fault_mode_conf = conf.fault_mode
        root_cause_conf = conf.root_cause
        repair_action_conf = conf.repair_action
        parts_needed_conf = conf.parts_needed
        prevention_conf = conf.prevention

        # 总体置信度
        overall_conf = (
            fault_device_conf + fault_mode_conf + root_cause_conf +
            repair_action_conf + parts_needed_conf + prevention_conf
        ) / 6

        # 颜色
        overall_color = _get_confidence_color(overall_conf)
        fault_device_color = _get_confidence_color(fault_device_conf)
        fault_mode_color = _get_confidence_color(fault_mode_conf)
        root_cause_color = _get_confidence_color(root_cause_conf)
        repair_action_color = _get_confidence_color(repair_action_conf)
        parts_needed_color = _get_confidence_color(parts_needed_conf)
        prevention_color = _get_confidence_color(prevention_conf)

        card = f"""
        <div class="card">
            <div class="card-header">
                <span class="equipment-name">{s.equipment_name}</span>
                <span class="confidence-badge" style="background-color: {overall_color}">
                    置信度: {overall_conf:.0%}
                </span>
            </div>
            <div class="card-body">
                <div class="field-row">
                    <span class="field-label">工单ID:</span>
                    <span class="field-value">{s.log_id}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">故障设备:</span>
                    <span class="field-value">{info.fault_device}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {fault_device_conf*100}%; background-color: {fault_device_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(fault_device_conf)}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">故障模式:</span>
                    <span class="field-value">{info.fault_mode}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {fault_mode_conf*100}%; background-color: {fault_mode_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(fault_mode_conf)}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">根本原因:</span>
                    <span class="field-value">{info.root_cause}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {root_cause_conf*100}%; background-color: {root_cause_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(root_cause_conf)}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">维修措施:</span>
                    <span class="field-value">{info.repair_action}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {repair_action_conf*100}%; background-color: {repair_action_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(repair_action_conf)}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">配件建议:</span>
                    <span class="field-value">{info.parts_needed or '[未提供]'}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {parts_needed_conf*100}%; background-color: {parts_needed_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(parts_needed_conf)}</span>
                </div>
                <div class="field-row">
                    <span class="field-label">预防建议:</span>
                    <span class="field-value">{info.prevention_suggestion or '[未提供]'}</span>
                    <div class="confidence-bar-container">
                        <div class="confidence-bar" style="width: {prevention_conf*100}%; background-color: {prevention_color}"></div>
                    </div>
                    <span class="confidence-text">{_get_confidence_label(prevention_conf)}</span>
                </div>
                <div class="raw-description">
                    <span class="field-label">原始描述:</span>
                    <p>{s.raw_description}</p>
                </div>
                <div class="generated-time">
                    生成时间: {s.generated_at}
                </div>
            </div>
        </div>
        """
        cards_html += card

    # 完整HTML
    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>设备维修日志摘要报告</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background-color: #f5f5f5;
            padding: 20px;
            color: #333;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .page-header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            text-align: center;
        }}
        .page-header h1 {{
            font-size: 28px;
            margin-bottom: 10px;
        }}
        .stats {{
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-top: 20px;
        }}
        .stat-item {{
            text-align: center;
        }}
        .stat-value {{
            font-size: 32px;
            font-weight: bold;
        }}
        .stat-label {{
            font-size: 14px;
            opacity: 0.9;
        }}
        .card {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            margin-bottom: 20px;
            overflow: hidden;
        }}
        .card-header {{
            background-color: #f8f9fa;
            padding: 15px 20px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .equipment-name {{
            font-size: 18px;
            font-weight: bold;
            color: #333;
        }}
        .confidence-badge {{
            color: white;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: bold;
        }}
        .card-body {{
            padding: 20px;
        }}
        .field-row {{
            display: flex;
            align-items: center;
            margin-bottom: 12px;
            gap: 10px;
        }}
        .field-label {{
            font-weight: bold;
            color: #555;
            min-width: 80px;
        }}
        .field-value {{
            flex: 1;
            color: #333;
        }}
        .confidence-bar-container {{
            width: 100px;
            height: 8px;
            background-color: #e9ecef;
            border-radius: 4px;
            overflow: hidden;
        }}
        .confidence-bar {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.3s;
        }}
        .confidence-text {{
            font-size: 12px;
            color: #888;
            min-width: 20px;
        }}
        .raw-description {{
            margin-top: 15px;
            padding-top: 15px;
            border-top: 1px dashed #eee;
        }}
        .raw-description p {{
            margin-top: 5px;
            color: #666;
            font-size: 14px;
            line-height: 1.5;
            background-color: #f8f9fa;
            padding: 10px;
            border-radius: 4px;
        }}
        .generated-time {{
            margin-top: 15px;
            text-align: right;
            font-size: 12px;
            color: #999;
        }}
        .legend {{
            background: white;
            padding: 15px 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .legend-title {{
            font-weight: bold;
            margin-bottom: 10px;
        }}
        .legend-items {{
            display: flex;
            gap: 20px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 5px;
        }}
        .legend-color {{
            width: 20px;
            height: 12px;
            border-radius: 2px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="page-header">
            <h1>设备维修日志摘要报告</h1>
            <p>基于LLM的结构化维修信息提取</p>
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-value">{total_count}</div>
                    <div class="stat-label">工单总数</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{avg_confidence:.0%}</div>
                    <div class="stat-label">平均置信度</div>
                </div>
            </div>
        </div>

        <div class="legend">
            <div class="legend-title">置信度图例</div>
            <div class="legend-items">
                <div class="legend-item">
                    <div class="legend-color" style="background-color: #dc3545;"></div>
                    <span>低 (&lt;60%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background-color: #ffc107;"></div>
                    <span>中 (60%-80%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background-color: #28a745;"></div>
                    <span>高 (&gt;80%)</span>
                </div>
            </div>
        </div>

        {cards_html}
    </div>
</body>
</html>
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)