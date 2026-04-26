"""Python CLI 入口 - 设备维修日志LLM摘要生成器"""

import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import List, Optional

from tqdm import tqdm

# 导入项目模块
from .models import MaintenanceLog, SummaryReport
from .llm_client import LLMClient
from .schema_validator import validate_extraction
from .html_reporter import generate_html_report
from .csv_exporter import export_to_csv

# 并发请求锁，用于保护共享状态
_semaphore = None
_failed_logs: List[dict] = []


def setup_logging(log_level: str = "INFO", output_dir: str = "logs") -> None:
    """
    配置 Python 日志系统

    Args:
        log_level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
        output_dir: 日志输出目录
    """
    # 确保日志目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 配置日志格式
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # 文件日志 (写入 logs/pipeline.log)
    file_handler = logging.FileHandler(
        os.path.join(output_dir, "pipeline.log"),
        encoding="utf-8"
    )
    file_handler.setFormatter(logging.Formatter(log_format))

    # 控制台日志
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format))

    # 获取根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logger = logging.getLogger(__name__)
    logger.info(f"日志系统初始化完成，日志级别: {log_level}")


def load_maintenance_logs(input_path: str) -> List[MaintenanceLog]:
    """
    从 JSON 文件加载维修工单

    Args:
        input_path: JSON 文件路径

    Returns:
        MaintenanceLog 列表
    """
    logger = logging.getLogger(__name__)

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    logs = []
    for item in data:
        try:
            log = MaintenanceLog.from_dict(item)
            logs.append(log)
        except Exception as e:
            logger.warning(f"无法解析工单 {item.get('log_id', 'unknown')}: {e}")

    return logs


def process_single_log(log: MaintenanceLog, llm_client: LLMClient) -> SummaryReport:
    """
    处理单条维修工单

    Args:
        log: 维修工单
        llm_client: LLM 客户端

    Returns:
        SummaryReport
    """
    # 调用 LLM 提取信息
    raw_extraction = llm_client.extract_maintenance_info(log)

    # 校验提取结果
    extracted_info = validate_extraction(raw_extraction, log.log_id)

    # 构建摘要报告
    summary = SummaryReport(
        log_id=log.log_id,
        equipment_name=log.equipment_name,
        extracted_info=extracted_info,
        raw_description=log.fault_description,
    )

    return summary


async def _process_single_log_async(
    log: MaintenanceLog,
    llm_client: LLMClient,
    semaphore: asyncio.Semaphore
) -> tuple[Optional[SummaryReport], Optional[dict]]:
    """
    异步处理单条维修工单（带超时隔离）

    Args:
        log: 维修工单
        llm_client: LLM 客户端
        semaphore: 并发控制信号量

    Returns:
        (SummaryReport, None) 成功时
        (None, failed_log_dict) 失败时
    """
    global _failed_logs

    async with semaphore:
        try:
            # 使用 asyncio.wait_for 实现单条超时隔离
            raw_extraction = await asyncio.wait_for(
                llm_client.extract_maintenance_info_async(log),
                timeout=30.0
            )

            # 校验提取结果（同步操作，放到线程池）
            loop = asyncio.get_event_loop()
            extracted_info = await loop.run_in_executor(
                None,
                validate_extraction,
                raw_extraction,
                log.log_id
            )

            summary = SummaryReport(
                log_id=log.log_id,
                equipment_name=log.equipment_name,
                extracted_info=extracted_info,
                raw_description=log.fault_description,
            )
            return (summary, None)

        except asyncio.TimeoutError:
            failed = {
                "log_id": log.log_id,
                "equipment_name": log.equipment_name,
                "reason": "timeout (30s)"
            }
            _failed_logs.append(failed)
            return (None, failed)
        except Exception as e:
            failed = {
                "log_id": log.log_id,
                "equipment_name": log.equipment_name,
                "reason": str(e)
            }
            _failed_logs.append(failed)
            return (None, failed)


def save_failed_logs(failed_logs: List[dict], output_dir: str) -> str:
    """
    保存失败工单到 failed_logs.json

    Args:
        failed_logs: 失败工单列表
        output_dir: 输出目录

    Returns:
        保存的文件路径
    """
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "failed_logs.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(failed_logs, f, ensure_ascii=False, indent=2)
    return path


def process_logs(
    logs: List[MaintenanceLog],
    llm_client: LLMClient,
    verbose: bool = False
) -> tuple[List[SummaryReport], int, int]:
    """
    处理多条维修工单（串行版本，用于低并发场景）

    Args:
        logs: 维修工单列表
        llm_client: LLM 客户端
        verbose: 是否显示详细信息

    Returns:
        (成功处理的摘要列表, 成功数, 校验失败数)
    """
    summaries = []
    success_count = 0
    validation_failure_count = 0

    for log in tqdm(logs, desc="处理工单", unit="条"):
        try:
            summary = process_single_log(log, llm_client)
            summaries.append(summary)
            success_count += 1

            if verbose:
                print(f"\n[{log.log_id}] {log.equipment_name}")
                print(f"  故障设备: {summary.extracted_info.fault_device}")
                print(f"  故障模式: {summary.extracted_info.fault_mode}")
                print(f"  根本原因: {summary.extracted_info.root_cause}")

        except Exception as e:
            print(f"\n错误: 处理工单 {log.log_id} 失败: {e}")
            validation_failure_count += 1

    return summaries, success_count, validation_failure_count


async def process_logs_async(
    logs: List[MaintenanceLog],
    llm_client: LLMClient,
    concurrency: int = 3,
    verbose: bool = False
) -> tuple[List[SummaryReport], int, int]:
    """
    处理多条维修工单（并发版本）

    Args:
        logs: 维修工单列表
        llm_client: LLM 客户端
        concurrency: 最大并发数
        verbose: 是否显示详细信息

    Returns:
        (成功处理的摘要列表, 成功数, 校验失败数)
    """
    global _failed_logs
    _failed_logs = []

    semaphore = asyncio.Semaphore(concurrency)

    async def process_with_progress(log: MaintenanceLog, pbar: tqdm):
        summary, failed = await _process_single_log_async(log, llm_client, semaphore)
        pbar.update(1)
        return summary, failed

    summaries = []
    success_count = 0
    validation_failure_count = 0

    with tqdm(total=len(logs), desc=f"处理工单 (并发{concurrency})", unit="条") as pbar:
        tasks = [process_with_progress(log, pbar) for log in logs]
        for coro in asyncio.as_completed(tasks):
            summary, failed = await coro
            if summary is not None:
                summaries.append(summary)
                success_count += 1
                if verbose:
                    print(f"\n[{summary.log_id}] {summary.equipment_name}")
                    print(f"  故障设备: {summary.extracted_info.fault_device}")
                    print(f"  故障模式: {summary.extracted_info.fault_mode}")
                    print(f"  根本原因: {summary.extracted_info.root_cause}")
            else:
                validation_failure_count += 1

    return summaries, success_count, validation_failure_count


def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(
        description="设备维修日志LLM摘要生成器 - 输入嘈杂的设备维修工单文本，LLM提取结构化字段",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python -m src.main --input data/sample_maintenance_logs.json --format all
  python -m src.main --input data/sample_maintenance_logs.json --format html --verbose
  python -m src.main --single ML-2024-0001 --format csv
        """
    )

    parser.add_argument(
        "--input",
        type=str,
        default="data/sample_maintenance_logs.json",
        help="JSON文件路径 (默认: data/sample_maintenance_logs.json)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="report_output/",
        help="输出目录 (默认: report_output/)"
    )

    parser.add_argument(
        "--format",
        type=str,
        choices=["html", "csv", "all"],
        default="all",
        help="输出格式: html/csv/all (默认: all)"
    )

    parser.add_argument(
        "--single",
        type=str,
        default=None,
        help="处理单条工单，传入 log_id"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细信息"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="使用 mock 模式运行，不调用真实 LLM API"
    )

    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)"
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=3,
        choices=range(1, 11),
        metavar="1-10",
        help="并发LLM请求数 (默认: 3, 最大: 10)"
    )

    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="从 failed_logs.json 继续处理失败的工单"
    )

    args = parser.parse_args()

    # 初始化日志系统
    setup_logging(log_level=args.log_level)

    # 检查输入文件
    input_path = args.input
    if not os.path.exists(input_path):
        print(f"错误: 找不到文件 {input_path}")
        sys.exit(1)

    # 确保输出目录存在
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    # 确定使用的 API key
    api_key = None
    if args.dry_run:
        api_key = "sk-mock-dry-run"

    # 初始化 LLM 客户端
    llm_client = LLMClient(api_key=api_key)

    # 加载工单数据
    print(f"加载工单数据: {input_path}")
    all_logs = load_maintenance_logs(input_path)
    print(f"共加载 {len(all_logs)} 条工单")

    if len(all_logs) == 0:
        print("错误: 没有找到有效的工单数据")
        sys.exit(1)

    # 筛选单条工单
    if args.single:
        logs = [log for log in all_logs if log.log_id == args.single]
        if not logs:
            print(f"错误: 找不到 log_id={args.single} 的工单")
            available_ids = [log.log_id for log in all_logs]
            print(f"可用工单ID: {', '.join(available_ids)}")
            sys.exit(1)
        print(f"处理单条工单: {args.single}")
    elif args.resume:
        # 从 failed_logs.json 加载失败的工单并继续处理
        resume_path = args.resume
        if not os.path.exists(resume_path):
            print(f"错误: 找不到 failed_logs.json: {resume_path}")
            sys.exit(1)
        with open(resume_path, "r", encoding="utf-8") as f:
            failed_data = json.load(f)
        failed_log_ids = [item["log_id"] for item in failed_data]
        logs = [log for log in all_logs if log.log_id in failed_log_ids]
        print(f"从 {resume_path} 恢复处理 {len(logs)} 条失败工单")
    else:
        logs = all_logs

    # 根据并发数选择处理方式
    concurrency = args.concurrency
    if concurrency > 1:
        # 使用异步并发处理
        summaries, success_count, validation_failure_count = asyncio.run(
            process_logs_async(logs, llm_client, concurrency=concurrency, verbose=args.verbose)
        )
    else:
        # 使用串行处理
        summaries, success_count, validation_failure_count = process_logs(
            logs, llm_client, verbose=args.verbose
        )

    # 生成输出文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_files = []

    if args.format in ["html", "all"]:
        html_path = os.path.join(output_dir, f"report_{timestamp}.html")
        print(f"\n生成 HTML 报告: {html_path}")
        generate_html_report(summaries, html_path)
        output_files.append(html_path)

    if args.format in ["csv", "all"]:
        csv_path = os.path.join(output_dir, f"report_{timestamp}.csv")
        print(f"生成 CSV 报告: {csv_path}")
        export_to_csv(summaries, csv_path)
        output_files.append(csv_path)

    # 保存失败工单记录
    if _failed_logs:
        failed_path = save_failed_logs(_failed_logs, output_dir)
        print(f"失败工单已记录: {failed_path}")

    # 打印摘要
    print("\n" + "=" * 60)
    print("处理完成")
    print("=" * 60)
    print(f"总工单数: {len(logs)}")
    print(f"成功处理: {success_count}")
    print(f"校验失败: {validation_failure_count}")
    print(f"输出文件:")
    for f in output_files:
        print(f"  - {f}")
    print("=" * 60)


if __name__ == "__main__":
    main()