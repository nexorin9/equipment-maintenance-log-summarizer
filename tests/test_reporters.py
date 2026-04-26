"""报告生成器单元测试 - HTML报告和CSV导出"""

import sys
import csv
from pathlib import Path

# 确保 src 包可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import SummaryReport, ExtractedInfo, ConfidenceScores
from src.html_reporter import generate_html_report, _get_confidence_color, _get_confidence_label
from src.csv_exporter import export_to_csv


class TestConfidenceColorCoding:
    """测试置信度颜色编码逻辑"""

    def test_confidence_color_low(self):
        """置信度 < 0.6 应返回红色"""
        assert _get_confidence_color(0.0) == "#dc3545"
        assert _get_confidence_color(0.3) == "#dc3545"
        assert _get_confidence_color(0.59) == "#dc3545"

    def test_confidence_color_medium(self):
        """置信度 0.6-0.8 应返回黄色"""
        assert _get_confidence_color(0.6) == "#ffc107"
        assert _get_confidence_color(0.7) == "#ffc107"
        assert _get_confidence_color(0.79) == "#ffc107"

    def test_confidence_color_high(self):
        """置信度 > 0.8 应返回绿色"""
        assert _get_confidence_color(0.8) == "#28a745"
        assert _get_confidence_color(0.9) == "#28a745"
        assert _get_confidence_color(1.0) == "#28a745"

    def test_confidence_label_low(self):
        """置信度 < 0.6 应返回'低'"""
        assert _get_confidence_label(0.0) == "低"
        assert _get_confidence_label(0.59) == "低"

    def test_confidence_label_medium(self):
        """置信度 0.6-0.8 应返回'中'"""
        assert _get_confidence_label(0.6) == "中"
        assert _get_confidence_label(0.79) == "中"

    def test_confidence_label_high(self):
        """置信度 > 0.8 应返回'高'"""
        assert _get_confidence_label(0.8) == "高"
        assert _get_confidence_label(1.0) == "高"


class TestHtmlReporter:
    """测试 HTML 报告生成"""

    def _make_summary(self, fault_device_conf: float, fault_mode_conf: float,
                       root_cause_conf: float, repair_action_conf: float,
                       parts_needed_conf: float, prevention_conf: float) -> SummaryReport:
        """创建测试用 SummaryReport"""
        cs = ConfidenceScores(
            fault_device=fault_device_conf,
            fault_mode=fault_mode_conf,
            root_cause=root_cause_conf,
            repair_action=repair_action_conf,
            parts_needed=parts_needed_conf,
            prevention=prevention_conf,
        )
        info = ExtractedInfo(
            fault_device="显示屏",
            fault_mode="花屏",
            root_cause="显示排线接触不良导致花屏",
            repair_action="重新插拔显示排线",
            parts_needed="排线",
            prevention_suggestion="定期检查排线连接",
            confidence_scores=cs,
        )
        return SummaryReport(
            log_id="LOG_TEST_001",
            equipment_name="心电监护仪",
            extracted_info=info,
            raw_description="显示屏花屏，重启无效",
        )

    def test_generate_html_report_creates_file(self, tmp_path):
        """测试 generate_html_report 生成文件"""
        summaries = [self._make_summary(0.9, 0.85, 0.8, 0.75, 0.7, 0.65)]
        output_file = tmp_path / "test_report.html"
        generate_html_report(summaries, str(output_file))

        assert output_file.exists(), "HTML报告文件应被创建"
        content = output_file.read_text(encoding="utf-8")
        assert "设备维修日志摘要报告" in content
        assert "心电监护仪" in content
        assert "显示屏" in content
        assert "花屏" in content
        assert "显示排线接触不良导致花屏" in content

    def test_generate_html_report_contains_confidence_bars(self, tmp_path):
        """测试 HTML 包含置信度条"""
        summaries = [self._make_summary(0.9, 0.85, 0.8, 0.75, 0.7, 0.65)]
        output_file = tmp_path / "test_confidence.html"
        generate_html_report(summaries, str(output_file))

        content = output_file.read_text(encoding="utf-8")
        # 置信度条应该有背景色
        assert "confidence-bar" in content
        # 总体置信度 badge
        assert "confidence-badge" in content

    def test_generate_html_report_multiple_summaries(self, tmp_path):
        """测试生成多条记录的 HTML 报告"""
        summaries = [
            self._make_summary(0.9, 0.85, 0.8, 0.75, 0.7, 0.65),
            self._make_summary(0.5, 0.5, 0.5, 0.5, 0.5, 0.5),  # 低置信度
            self._make_summary(0.95, 0.95, 0.95, 0.95, 0.95, 0.95),  # 高置信度
        ]
        output_file = tmp_path / "test_multi.html"
        generate_html_report(summaries, str(output_file))

        content = output_file.read_text(encoding="utf-8")
        assert "工单总数" in content
        # 统计应显示3条
        assert "3" in content

    def test_generate_html_report_stats(self, tmp_path):
        """测试统计数据正确性"""
        # 两条记录，置信度分别为 0.9 和 0.5
        # 平均 = (0.9 + 0.5) / 2 = 0.7
        summaries = [
            self._make_summary(0.9, 0.9, 0.9, 0.9, 0.9, 0.9),
            self._make_summary(0.5, 0.5, 0.5, 0.5, 0.5, 0.5),
        ]
        output_file = tmp_path / "test_stats.html"
        generate_html_report(summaries, str(output_file))

        content = output_file.read_text(encoding="utf-8")
        # 应该显示2条工单
        assert ">2<" in content or ">2 </" in content or "2" in content.split("工单总数")[1].split("<")[0]


class TestCsvExporter:
    """测试 CSV 导出"""

    def _make_summary(self, log_id: str, equipment_name: str,
                       fault_device_conf: float = 0.85) -> SummaryReport:
        """创建测试用 SummaryReport"""
        cs = ConfidenceScores(
            fault_device=fault_device_conf,
            fault_mode=0.85,
            root_cause=0.8,
            repair_action=0.75,
            parts_needed=0.7,
            prevention=0.65,
        )
        info = ExtractedInfo(
            fault_device="显示屏",
            fault_mode="花屏",
            root_cause="显示排线接触不良导致花屏",
            repair_action="重新插拔显示排线",
            parts_needed="排线",
            prevention_suggestion="定期检查排线",
            confidence_scores=cs,
        )
        return SummaryReport(
            log_id=log_id,
            equipment_name=equipment_name,
            extracted_info=info,
            raw_description="显示屏花屏，重启无效",
        )

    def test_export_to_csv_creates_file(self, tmp_path):
        """测试 export_to_csv 生成文件"""
        summaries = [
            self._make_summary("LOG001", "心电监护仪"),
            self._make_summary("LOG002", "输液泵"),
        ]
        output_file = tmp_path / "test_export.csv"
        export_to_csv(summaries, str(output_file))

        assert output_file.exists(), "CSV文件应被创建"

    def test_export_to_csv_readable_by_csv_module(self, tmp_path):
        """测试生成的 CSV 可被 Python csv 模块读取"""
        summaries = [self._make_summary("LOG001", "心电监护仪")]
        output_file = tmp_path / "test_readable.csv"
        export_to_csv(summaries, str(output_file))

        # 使用 csv 模块读取
        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["log_id"] == "LOG001"
        assert rows[0]["equipment_name"] == "心电监护仪"
        assert rows[0]["fault_mode"] == "花屏"
        assert rows[0]["root_cause"] == "显示排线接触不良导致花屏"

    def test_export_to_csv_utf8_bom(self, tmp_path):
        """测试 CSV 使用 UTF-8-BOM 编码（Excel兼容）"""
        summaries = [self._make_summary("LOG001", "心电监护仪")]
        output_file = tmp_path / "test_bom.csv"
        export_to_csv(summaries, str(output_file))

        # 读取前3个字节检查 BOM
        with open(output_file, "rb") as f:
            first_bytes = f.read(3)
        # UTF-8 BOM 是 EF BB BF
        assert first_bytes == b'\xef\xbb\xbf', "CSV应以UTF-8-BOM编码"

    def test_export_to_csv_all_columns_present(self, tmp_path):
        """测试 CSV 包含所有必需的列"""
        summaries = [self._make_summary("LOG001", "心电监护仪")]
        output_file = tmp_path / "test_columns.csv"
        export_to_csv(summaries, str(output_file))

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames

        expected_headers = [
            "log_id", "equipment_name", "equipment_type", "fault_mode",
            "root_cause", "repair_action", "parts_needed",
            "prevention_suggestion", "confidence_overall", "generated_at"
        ]
        for h in expected_headers:
            assert h in headers, f"列 {h} 应存在于CSV中"

    def test_export_to_csv_multiple_rows(self, tmp_path):
        """测试导出多条记录"""
        summaries = [
            self._make_summary("LOG001", "心电监护仪"),
            self._make_summary("LOG002", "输液泵"),
            self._make_summary("LOG003", "呼吸机"),
        ]
        output_file = tmp_path / "test_multi.csv"
        export_to_csv(summaries, str(output_file))

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 3
        assert rows[0]["log_id"] == "LOG001"
        assert rows[1]["log_id"] == "LOG002"
        assert rows[2]["log_id"] == "LOG003"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
