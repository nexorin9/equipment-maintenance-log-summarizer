/**
 * types.ts
 * TypeScript 类型定义 - 对应 Python Pydantic 模型
 * 确保 Node.js/Python 之间的数据传递有类型安全
 */

/**
 * 维修工单原始数据模型
 * 对应 Python: MaintenanceLog
 */
export interface MaintenanceLogTS {
  log_id: string;              // 工单唯一标识
  equipment_name: string;      // 设备名称
  equipment_type: string;      // 设备类型
  fault_description: string;   // 故障描述（嘈杂自然语言）
  technician: string;          // 维修技术人员
  start_time: string;          // 开始时间 YYYY-MM-DD HH:MM
  end_time?: string | null;    // 结束时间 YYYY-MM-DD HH:MM
  parts_replaced?: string;     // 更换配件
  cost?: number;               // 维修费用
  department: string;          // 使用科室
}

/**
 * 置信度评分
 * 对应 Python: ConfidenceScores
 */
export interface ConfidenceScoresTS {
  fault_device: number;    // 故障设备识别置信度 (0.0-1.0)
  fault_mode: number;       // 故障模式识别置信度 (0.0-1.0)
  root_cause: number;       // 根本原因分析置信度 (0.0-1.0)
  repair_action: number;    // 维修措施置信度 (0.0-1.0)
  parts_needed: number;     // 配件建议置信度 (0.0-1.0)
  prevention: number;       // 预防建议置信度 (0.0-1.0)
}

/**
 * LLM从故障描述中提取的结构化信息
 * 对应 Python: ExtractedInfo
 */
export interface ExtractedInfoTS {
  fault_device: string;              // 故障设备
  fault_mode: string;                // 故障模式
  root_cause: string;                // 根本原因（至少10字符）
  repair_action: string;             // 维修措施
  parts_needed?: string | null;      // 所需配件
  prevention_suggestion?: string | null; // 预防建议
  confidence_scores: ConfidenceScoresTS; // 各字段提取置信度
}

/**
 * 摘要报告模型
 * 对应 Python: SummaryReport
 */
export interface SummaryReportTS {
  log_id: string;            // 工单ID
  equipment_name: string;    // 设备名称
  extracted_info: ExtractedInfoTS;  // 提取的结构化信息
  raw_description: string;  // 原始故障描述
  generated_at: string;      // 生成时间 YYYY-MM-DD HH:MM:SS
}

/**
 * CLI 参数接口
 */
export interface CliArgs {
  input?: string;
  outputDir?: string;
  format?: 'html' | 'csv' | 'all';
  single?: string;
  verbose?: boolean;
  dryRun?: boolean;
  serve?: boolean;
  port?: number;
}

/**
 * Pipeline 执行结果
 */
export interface PipelineResult {
  success: boolean;
  exitCode: number | null;
  summaries: SummaryResult[];
  outputFiles: string[];
  errorMessage?: string;
}

/**
 * 摘要结果（简化版，用于CLI输出）
 */
export interface SummaryResult {
  logId: string;
  equipmentName: string;
  faultMode: string;
  rootCause: string;
  confidence: number;
}
