#!/usr/bin/env node

/**
 * equipment-maintenance-log-summarizer
 * Node.js CLI 入口 - 作为包装层调用 Python 后端
 */

import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';
import { startHttpServer } from './http_server';
import { CliArgs } from './types';

const COLORS = {
  RED: '\x1b[31m',
  GREEN: '\x1b[32m',
  YELLOW: '\x1b[33m',
  BLUE: '\x1b[34m',
  BOLD: '\x1b[1m',
  RESET: '\x1b[0m',
};

function printHelp(): void {
  console.log(`
${COLORS.BOLD}设备维修日志摘要工具${COLORS.RESET} - Node.js CLI

${COLORS.BOLD}用法:${COLORS.RESET}
  npx ts-node src/typescript/index.ts [选项]

${COLORS.BOLD}选项:${COLORS.RESET}
  --input <path>         输入JSON文件路径（默认: data/sample_maintenance_logs.json）
  --output-dir <path>    输出目录（默认: report_output/）
  --format <type>        输出格式: html | csv | all（默认: all）
  --single <log_id>      只处理指定ID的工单
  --verbose              显示详细输出
  --dry-run              使用mock模式运行（无需API Key）
  --serve                启动HTML报告本地服务器
  --port <number>        服务器端口（默认: 8080）
  --help, -h             显示帮助信息

${COLORS.BOLD}示例:${COLORS.RESET}
  # 使用dry-run模式运行
  npx ts-node src/typescript/index.ts --dry-run

  # 处理指定文件并输出HTML
  npx ts-node src/typescript/index.ts --input ./data/sample_maintenance_logs.json --format html

  # 启动本地服务器预览报告
  npx ts-node src/typescript/index.ts --serve --port 8080
`);
}

function parseArgs(argv: string[]): CliArgs {
  const args: CliArgs = {
    input: 'data/sample_maintenance_logs.json',
    outputDir: 'report_output/',
    format: 'all',
  };

  for (let i = 2; i < argv.length; i++) {
    const arg = argv[i];
    switch (arg) {
      case '--input':
        args.input = argv[++i];
        break;
      case '--output-dir':
        args.outputDir = argv[++i];
        break;
      case '--format':
        args.format = argv[++i] as 'html' | 'csv' | 'all';
        break;
      case '--single':
        args.single = argv[++i];
        break;
      case '--verbose':
        args.verbose = true;
        break;
      case '--dry-run':
        args.dryRun = true;
        break;
      case '--serve':
        args.serve = true;
        break;
      case '--port':
        args.port = parseInt(argv[++i], 10);
        break;
      case '--help':
      case '-h':
        printHelp();
        process.exit(0);
        break;
    }
  }

  return args;
}

function error(msg: string): void {
  console.error(`${COLORS.RED}错误: ${msg}${COLORS.RESET}`);
}

async function runPythonPipeline(args: CliArgs): Promise<void> {
  return new Promise((resolve, reject) => {
    const pythonArgs: string[] = ['-m', 'src.main'];

    if (args.input) pythonArgs.push('--input', args.input);
    if (args.outputDir) pythonArgs.push('--output-dir', args.outputDir);
    if (args.format) pythonArgs.push('--format', args.format);
    if (args.single) pythonArgs.push('--single', args.single);
    if (args.verbose) pythonArgs.push('--verbose');
    if (args.dryRun) pythonArgs.push('--dry-run');

    if (args.verbose) {
      console.log(`${COLORS.BLUE}[Node.js] 启动 Python 后端...${COLORS.RESET}`);
      console.log(`${COLORS.BLUE}[Node.js] 命令: python ${pythonArgs.join(' ')}${COLORS.RESET}`);
    }

    const proc = spawn('python', pythonArgs, {
      cwd: path.resolve(__dirname, '..'),
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    proc.stdout.on('data', (data: Buffer) => {
      process.stdout.write(data);
    });

    proc.stderr.on('data', (data: Buffer) => {
      process.stderr.write(`${COLORS.YELLOW}${data.toString()}${COLORS.RESET}`);
    });

    proc.on('close', (code) => {
      if (code === 0) {
        resolve();
      } else {
        reject(new Error(`Python 进程退出，代码: ${code}`));
      }
    });

    proc.on('error', (err) => {
      if (err.message.includes('ENOENT')) {
        error('Python 后端未找到，请确保 Python 3.8+ 已安装');
      } else {
        error(`启动 Python 失败: ${err.message}`);
      }
      reject(err);
    });
  });
}

async function main(): Promise<void> {
  const args = parseArgs(process.argv);

  if (args.serve) {
    await startHttpServer(args.port || 8080, args.outputDir || 'report_output/');
    return;
  }

  // 检查 input 文件是否存在
  if (args.input && !fs.existsSync(args.input)) {
    const fullPath = path.resolve(__dirname, '..', args.input);
    if (!fs.existsSync(fullPath)) {
      error(`找不到文件 ${args.input}，请检查路径或使用 --dry-run 测试`);
      process.exit(1);
    }
  }

  try {
    await runPythonPipeline(args);
    console.log(`\n${COLORS.GREEN}${COLORS.BOLD}处理完成！${COLORS.RESET}`);
    console.log(`${COLORS.BLUE}输出目录: ${args.outputDir}${COLORS.RESET}`);
  } catch (err) {
    error(`处理失败: ${(err as Error).message}`);
    process.exit(1);
  }
}

main().catch((err) => {
  error(`未处理的错误: ${err.message}`);
  process.exit(1);
});