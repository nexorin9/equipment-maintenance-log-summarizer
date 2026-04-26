"""CLI彩色报告生成器 - 在终端打印带颜色的维修日志摘要"""

from typing import List

# ANSI转义码
class AnsiColor:
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    RED = "\x1b[31m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE = "\x1b[34m"
    MAGENTA = "\x1b[35m"
    CYAN = "\x1b[36m"
    WHITE = "\x1b[37m"
    # 背景色
    BG_RED = "\x1b[41m"
    BG_GREEN = "\x1b[42m"
    BG_YELLOW = "\x1b[43m"
    BG_BLUE = "\x1b[44m"


def _confidence_bar(score: float, width: int = 10) -> str:
    """生成分数置信度条"""
    filled = int(score * width)
    empty = width - filled
    color = _get_confidence_ansi_color(score)
    reset = AnsiColor.RESET
    return f"{color}{'█' * filled}{AnsiColor.WHITE}{'░' * empty}{reset}"


def _get_confidence_ansi_color(score: float) -> str:
    """根据置信度返回ANSI颜色"""
    if score < 0.6:
        return AnsiColor.RED
    elif score < 0.8:
        return AnsiColor.YELLOW
    else:
        return AnsiColor.GREEN


def _get_confidence_label(score: float) -> str:
    """根据置信度返回标签"""
    if score < 0.6:
        return "低"
    elif score < 0.8:
        return "中"
    else:
        return "高"


def _get_confidence_color_name(score: float) -> str:
    """根据置信度返回颜色名称"""
    if score < 0.6:
        return "ERROR"
    elif score < 0.8:
        return "WARNING"
    else:
        return "SUCCESS"


def _overall_confidence(summary) -> float:
    """计算总体置信度"""
    conf = summary.extracted_info.confidence_scores
    return (
        conf.fault_device + conf.fault_mode + conf.root_cause +
        conf.repair_action + conf.parts_needed + conf.prevention
    ) / 6


def print_summary(summary, verbose: bool = False) -> None:
    """
    在终端打印单条摘要

    Args:
        summary: SummaryReport实例
        verbose: 是否展开显示完整详情
    """
    info = summary.extracted_info
    conf = info.confidence_scores
    overall = _overall_confidence(summary)
    color = _get_confidence_ansi_color(overall)
    color_name = _get_confidence_color_name(overall)
    conf_label = _get_confidence_label(overall)

    # 表头行：工单ID | 设备 | 故障模式 | 置信度
    bar = _confidence_bar(overall)
    print(f"\n{AnsiColor.BOLD}{'─' * 70}{AnsiColor.RESET}")
    print(
        f"{AnsiColor.CYAN}{AnsiColor.BOLD}工单ID:{AnsiColor.RESET} {summary.log_id} "
        f"{AnsiColor.CYAN}|{AnsiColor.RESET} "
        f"{AnsiColor.BOLD}设备:{AnsiColor.RESET} {summary.equipment_name}"
    )
    print(
        f"{AnsiColor.CYAN}{AnsiColor.BOLD}故障模式:{AnsiColor.RESET} {info.fault_mode} "
        f"{AnsiColor.CYAN}|{AnsiColor.RESET} "
        f"{AnsiColor.BOLD}置信度:{AnsiColor.RESET} {bar} {color}{conf_label}({overall:.0%}){AnsiColor.RESET} "
        f"[{color}{color_name}{AnsiColor.RESET}]"
    )
    print(f"{AnsiColor.BOLD}{'─' * 70}{AnsiColor.RESET}")

    if verbose:
        # 展开详情
        print(f"\n{AnsiColor.BOLD}{AnsiColor.BLUE}▼ 详细信息{AnsiColor.RESET}")

        # 故障设备
        dev_color = _get_confidence_ansi_color(conf.fault_device)
        print(f"  {AnsiColor.BOLD}故障设备:{AnsiColor.RESET} {info.fault_device} {dev_color}[{_get_confidence_label(conf.fault_device)}]{AnsiColor.RESET}")

        # 根本原因
        rc_color = _get_confidence_ansi_color(conf.root_cause)
        print(f"  {AnsiColor.BOLD}根本原因:{AnsiColor.RESET} {AnsiColor.WHITE}{info.root_cause}{AnsiColor.RESET} {rc_color}[{_get_confidence_label(conf.root_cause)}]{AnsiColor.RESET}")

        # 维修措施
        ra_color = _get_confidence_ansi_color(conf.repair_action)
        print(f"  {AnsiColor.BOLD}维修措施:{AnsiColor.RESET} {AnsiColor.WHITE}{info.repair_action}{AnsiColor.RESET} {ra_color}[{_get_confidence_label(conf.repair_action)}]{AnsiColor.RESET}")

        # 配件建议
        if info.parts_needed:
            pn_color = _get_confidence_ansi_color(conf.parts_needed)
            print(f"  {AnsiColor.BOLD}配件建议:{AnsiColor.RESET} {info.parts_needed} {pn_color}[{_get_confidence_label(conf.parts_needed)}]{AnsiColor.RESET}")
        else:
            print(f"  {AnsiColor.BOLD}配件建议:{AnsiColor.RESET} {AnsiColor.YELLOW}[未提供]{AnsiColor.RESET}")

        # 预防建议
        if info.prevention_suggestion:
            ps_color = _get_confidence_ansi_color(conf.prevention)
            print(f"  {AnsiColor.BOLD}预防建议:{AnsiColor.RESET} {info.prevention_suggestion} {ps_color}[{_get_confidence_label(conf.prevention)}]{AnsiColor.RESET}")
        else:
            print(f"  {AnsiColor.BOLD}预防建议:{AnsiColor.RESET} {AnsiColor.YELLOW}[未提供]{AnsiColor.RESET}")

        # 原始描述
        print(f"\n  {AnsiColor.BOLD}原始描述:{AnsiColor.RESET} {AnsiColor.WHITE}{summary.raw_description}{AnsiColor.RESET}")

        # 生成时间
        print(f"\n  {AnsiColor.MAGENTA}生成时间:{AnsiColor.RESET} {summary.generated_at}")
    else:
        # 简洁模式：只显示一行
        print(f"  {AnsiColor.BOLD}根本原因:{AnsiColor.RESET} {info.root_cause[:60]}{'...' if len(info.root_cause) > 60 else ''}")
        print(f"  {AnsiColor.BOLD}维修措施:{AnsiColor.RESET} {info.repair_action[:60]}{'...' if len(info.repair_action) > 60 else ''}")


def print_batch(summaries: List, verbose: bool = False) -> None:
    """
    批量打印摘要报告

    Args:
        summaries: SummaryReport列表
        verbose: 是否展开显示完整详情
    """
    if not summaries:
        print(f"{AnsiColor.YELLOW}没有可显示的摘要记录{AnsiColor.RESET}")
        return

    total = len(summaries)

    # 打印批量汇总
    print(f"\n{AnsiColor.BOLD}{AnsiColor.BLUE}{'═' * 70}{AnsiColor.RESET}")
    print(f"{AnsiColor.BOLD}  设备维修日志摘要批量报告{AnsiColor.RESET}")
    print(f"{AnsiColor.BOLD}{AnsiColor.BLUE}{'═' * 70}{AnsiColor.RESET}")

    # 统计信息
    total_conf = sum(_overall_confidence(s) for s in summaries)
    avg_conf = total_conf / total if total > 0 else 0

    low_count = sum(1 for s in summaries if _overall_confidence(s) < 0.6)
    mid_count = sum(1 for s in summaries if 0.6 <= _overall_confidence(s) < 0.8)
    high_count = sum(1 for s in summaries if _overall_confidence(s) >= 0.8)

    print(f"\n{AnsiColor.BOLD}汇总:{AnsiColor.RESET} {total} 条工单", end="")
    print(f"  |  {AnsiColor.GREEN}高:{high_count}{AnsiColor.RESET}", end="")
    print(f"  |  {AnsiColor.YELLOW}中:{mid_count}{AnsiColor.RESET}", end="")
    print(f"  |  {AnsiColor.RED}低:{low_count}{AnsiColor.RESET}")
    print(f"{AnsiColor.BOLD}平均置信度:{AnsiColor.RESET} {_get_confidence_ansi_color(avg_conf)}{avg_conf:.1%}{AnsiColor.RESET}")

    # 逐条打印
    for i, summary in enumerate(summaries, 1):
        print_summary(summary, verbose=verbose)

    # 批量底部
    print(f"\n{AnsiColor.BOLD}{AnsiColor.BLUE}{'═' * 70}{AnsiColor.RESET}")
    print(f"{AnsiColor.BOLD}  共 {total} 条记录  |  平均置信度 {avg_conf:.1%}{AnsiColor.RESET}")
    print(f"{AnsiColor.BOLD}{AnsiColor.BLUE}{'═' * 70}{AnsiColor.RESET}\n")
