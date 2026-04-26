/**
 * python_bridge.ts
 * 封装对 Python 后端的调用，包括进程管理、stdout/stderr 捕获、进度条解析
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import { CliArgs, PipelineResult, SummaryResult } from './types';

const COLORS = {
  RED: '\x1b[31m',
  GREEN: '\x1b[32m',
  YELLOW: '\x1b[33m',
  BLUE: '\x1b[34m',
  CYAN: '\x1b[36m',
  BOLD: '\x1b[1m',
  RESET: '\x1b[0m',
};

/**
 * 判断是否为 tqdm 进度行
 * tqdm 输出格式: "处理工单:  85%|█████████  12/14 [00:02<00:01]"
 */
function isTqdmProgressLine(line: string): boolean {
  return /^\x1b\[[0-9;]*m/.test(line) ||
         line.includes('%') && (line.includes('|') || line.includes('█')) ||
         /\d+\/\d+/.test(line);
}

/**
 * 解析 tqdm 进度行中的百分比
 */
function parseTqdmProgress(line: string): { current: number; total: number; percentage: number } | null {
  // 匹配 85%|█████████ 12/14 格式
  const percentMatch = line.match(/(\d+)%/);
  const fractionMatch = line.match(/(\d+)\/(\d+)/);

  if (percentMatch && fractionMatch) {
    const percentage = parseInt(percentMatch[1], 10);
    const current = parseInt(fractionMatch[1], 10);
    const total = parseInt(fractionMatch[2], 10);
    return { current, total, percentage };
  }

  // 匹配 "处理工单: 12/14" 格式
  const simpleMatch = line.match(/(\d+)\/(\d+)/);
  if (simpleMatch) {
    const current = parseInt(simpleMatch[1], 10);
    const total = parseInt(simpleMatch[2], 10);
    const percentage = total > 0 ? Math.round((current / total) * 100) : 0;
    return { current, total, percentage };
  }

  return null;
}

/**
 * 解析 Python 输出中的摘要信息
 * 从 "  故障设备: XXX" 等行提取信息
 */
function parseSummaryFromOutput(lines: string[]): SummaryResult[] {
  const summaries: SummaryResult[] = [];
  let currentSummary: Partial<SummaryResult> = {};

  for (const line of lines) {
    const trimmed = line.trim();

    // 跳过 tqdm 进度行和空行
    if (!trimmed || isTqdmProgressLine(trimmed)) continue;

    // 跳过 ANSI 转义码开头的行
    if (/^\x1b\[[0-9;]*m$/.test(trimmed)) continue;

    // 提取工单 ID
    const idMatch = trimmed.match(/^\[(.+?)\]/);
    if (idMatch) {
      if (currentSummary.logId) {
        summaries.push(currentSummary as SummaryResult);
      }
      currentSummary = { logId: idMatch[1] };
      continue;
    }

    // 提取字段
    if (trimmed.startsWith('故障设备:')) {
      currentSummary.equipmentName = trimmed.substring(5).trim();
    } else if (trimmed.startsWith('故障模式:')) {
      currentSummary.faultMode = trimmed.substring(5).trim();
    } else if (trimmed.startsWith('根本原因:')) {
      currentSummary.rootCause = trimmed.substring(5).trim();
    } else if (trimmed.startsWith('置信度:')) {
      const confMatch = trimmed.match(/(\d+\.?\d*)/);
      if (confMatch) {
        currentSummary.confidence = parseFloat(confMatch[1]);
      }
    }
  }

  // 最后一个摘要
  if (currentSummary.logId) {
    summaries.push(currentSummary as SummaryResult);
  }

  return summaries;
}

/**
 * 判断是否为 JSON 行（Python 输出中可能混入的 JSON 调试信息）
 */
function isJsonLine(line: string): boolean {
  const trimmed = line.trim();
  return (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
         (trimmed.startsWith('[') && trimmed.endsWith(']'));
}

/**
 * 运行 Python pipeline
 */
export async function runPipeline(args: CliArgs): Promise<PipelineResult> {
  return new Promise((resolve) => {
    const pythonArgs: string[] = ['-m', 'src.main'];

    if (args.input) pythonArgs.push('--input', args.input);
    if (args.outputDir) pythonArgs.push('--output-dir', args.outputDir);
    if (args.format) pythonArgs.push('--format', args.format);
    if (args.single) pythonArgs.push('--single', args.single);
    if (args.verbose) pythonArgs.push('--verbose');
    if (args.dryRun) pythonArgs.push('--dry-run');

    // 工作目录：项目根目录
    const projectRoot = path.resolve(__dirname, '..');

    if (args.verbose) {
      console.log(`${COLORS.BLUE}[Node.js] 启动 Python 后端...${COLORS.RESET}`);
      console.log(`${COLORS.BLUE}[Node.js] 命令: python ${pythonArgs.join(' ')}${COLORS.RESET}`);
      console.log(`${COLORS.BLUE}[Node.js] 工作目录: ${projectRoot}${COLORS.RESET}`);
    }

    let proc: ChildProcess;
    try {
      proc = spawn('python', pythonArgs, {
        cwd: projectRoot,
        stdio: ['pipe', 'pipe', 'pipe'],
      });
    } catch (err: any) {
      resolve({
        success: false,
        exitCode: null,
        summaries: [],
        outputFiles: [],
        errorMessage: `无法启动 Python 进程: ${err.message}`,
      });
      return;
    }

    const stdoutLines: string[] = [];
    const stderrLines: string[] = [];
    let lastProgress: { current: number; total: number; percentage: number } | null = null;

    proc.stdout?.on('data', (data: Buffer) => {
      const text = data.toString();

      // 实时输出 tqdm 进度条
      const lines = text.split('\n').filter(line => line.length > 0);
      for (const line of lines) {
        const progress = parseTqdmProgress(line);
        if (progress) {
          if (!lastProgress || lastProgress.percentage !== progress.percentage) {
            // 清除上一行进度条
            if (lastProgress) {
              process.stdout.write('\r\x1b[K');
            }
            // 打印新的进度条
            process.stdout.write(
              `${COLORS.CYAN}[进度] ${progress.percentage}% (${progress.current}/${progress.total})${COLORS.RESET}`
            );
            if (progress.percentage === 100) {
              process.stdout.write('\n');
            } else {
              process.stdout.write('\r');
            }
            lastProgress = progress;
          }
        } else if (args.verbose) {
          // verbose 模式下输出原始行
          if (!isJsonLine(line) && !isTqdmProgressLine(line)) {
            process.stdout.write(`${line}\n`);
          }
        }
      }

      stdoutLines.push(...lines);
    });

    proc.stderr?.on('data', (data: Buffer) => {
      const text = data.toString();
      const lines = text.split('\n').filter(line => line.length > 0);
      for (const line of lines) {
        // 忽略 tqdm 的 stderr 输出
        if (!isTqdmProgressLine(line)) {
          process.stderr.write(`${COLORS.YELLOW}${line}${COLORS.RESET}\n`);
          stderrLines.push(line);
        }
      }
    });

    proc.on('close', (code) => {
      // 清除进度条
      if (lastProgress) {
        process.stdout.write('\r\x1b[K');
      }

      // 解析输出文件路径
      const outputFiles: string[] = [];
      const outputDir = args.outputDir || 'report_output/';

      for (const line of stdoutLines) {
        if (line.includes('report_') && (line.endsWith('.html') || line.endsWith('.csv'))) {
          // 提取文件路径
          const match = line.match(/[\/\w]+report_[^\s]+\.(html|csv)/);
          if (match) {
            outputFiles.push(match[0]);
          }
        }
      }

      // 尝试解析摘要信息
      const summaries = parseSummaryFromOutput(stdoutLines);

      if (code === 0) {
        resolve({
          success: true,
          exitCode: code,
          summaries,
          outputFiles,
        });
      } else {
        // 收集错误信息
        const errorMessage = stderrLines.length > 0
          ? stderrLines.join('; ')
          : `Python 进程异常退出，代码: ${code}`;

        resolve({
          success: false,
          exitCode: code,
          summaries,
          outputFiles,
          errorMessage,
        });
      }
    });

    proc.on('error', (err) => {
      let errorMessage = err.message;

      if (err.message.includes('ENOENT') || err.message.includes('spawn')) {
        errorMessage = 'Python 后端未找到，请确保 Python 3.8+ 已安装并配置在 PATH 中';
      }

      resolve({
        success: false,
        exitCode: null,
        summaries: [],
        outputFiles: [],
        errorMessage,
      });
    });

    // 超时处理（5分钟）
    setTimeout(() => {
      if (!proc.killed) {
        proc.kill('SIGTERM');
        resolve({
          success: false,
          exitCode: null,
          summaries: [],
          outputFiles: [],
          errorMessage: '处理超时（5分钟），请检查 Python 环境或使用 --dry-run 模式',
        });
      }
    }, 5 * 60 * 1000);
  });
}

/**
 * 获取置信度对应的颜色
 */
function getConfidenceColor(confidence: number): string {
  if (confidence < 0.6) return COLORS.RED;
  if (confidence < 0.8) return COLORS.YELLOW;
  return COLORS.GREEN;
}

/**
 * 获取置信度对应的标签
 */
function getConfidenceLabel(confidence: number): string {
  if (confidence < 0.6) return '低';
  if (confidence < 0.8) return '中';
  return '高';
}

/**
 * 显示结构化结果（彩色输出）
 */
export function displayResults(result: PipelineResult): void {
  console.log(`\n${COLORS.BOLD}${'='.repeat(60)}${COLORS.RESET}`);

  if (result.success) {
    console.log(`${COLORS.GREEN}${COLORS.BOLD}✓ 处理成功${COLORS.RESET}`);
  } else {
    console.log(`${COLORS.RED}${COLORS.BOLD}✗ 处理失败${COLORS.RESET}`);
  }

  console.log(`${'='.repeat(60)}${COLORS.RESET}\n`);

  // 显示摘要统计
  if (result.summaries.length > 0) {
    console.log(`${COLORS.BOLD}摘要统计 (${result.summaries.length} 条)${COLORS.RESET}`);
    console.log('-'.repeat(60));

    for (const summary of result.summaries) {
      const confColor = getConfidenceColor(summary.confidence);
      const confLabel = getConfidenceLabel(summary.confidence);

      console.log(
        `${COLORS.BOLD}${summary.logId}${COLORS.RESET} | ${summary.equipmentName}`
      );
      console.log(
        `  故障模式: ${summary.faultMode}`
      );
      console.log(
        `  根本原因: ${summary.rootCause.substring(0, 50)}${summary.rootCause.length > 50 ? '...' : ''}`
      );
      console.log(
        `  置信度: ${confColor}${confLabel} (${(summary.confidence * 100).toFixed(0)}%)${COLORS.RESET}`
      );
      console.log();
    }
  }

  // 显示输出文件
  if (result.outputFiles.length > 0) {
    console.log(`${COLORS.BOLD}输出文件${COLORS.RESET}`);
    console.log('-'.repeat(60));
    for (const file of result.outputFiles) {
      console.log(`  ${COLORS.GREEN}✓${COLORS.RESET} ${file}`);
    }
    console.log();
  }

  // 显示错误信息
  if (result.errorMessage) {
    console.log(`${COLORS.RED}${COLORS.BOLD}错误信息${COLORS.RESET}`);
    console.log('-'.repeat(60));
    console.log(`  ${COLORS.RED}${result.errorMessage}${COLORS.RESET}`);
    console.log();
  }
}

/**
 * 友好错误输出（不暴露堆栈）
 */
export function printFriendlyError(message: string): void {
  console.error(`${COLORS.RED}错误: ${message}${COLORS.RESET}`);
}
