/**
 * http_server.ts
 * Node.js HTML 报告本地服务器
 * 使用 Node.js 内置 http 模块实现静态文件服务器
 */

import * as fs from 'fs';
import * as path from 'path';
import * as http from 'http';

const COLORS = {
  RED: '\x1b[31m',
  GREEN: '\x1b[32m',
  YELLOW: '\x1b[33m',
  BLUE: '\x1b[34m',
  CYAN: '\x1b[36m',
  BOLD: '\x1b[1m',
  RESET: '\x1b[0m',
};

export interface HttpServerOptions {
  port: number;
  dir: string;
}

/**
 * 生成目录列表 HTML 页面
 */
function generateIndexHtml(files: string[], port: number): string {
  const fileList = files.length > 0
    ? files.map(f => `<li><a href="/${f}">${escapeHtml(f)}</a></li>`).join('\n')
    : '<li>暂无报告文件</li>';

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>设备维修日志报告</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      min-height: 100vh;
      padding: 40px 20px;
    }
    .container {
      max-width: 800px;
      margin: 0 auto;
      background: white;
      border-radius: 12px;
      box-shadow: 0 20px 60px rgba(0,0,0,0.3);
      overflow: hidden;
    }
    .header {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
      padding: 30px;
      text-align: center;
    }
    .header h1 { font-size: 28px; margin-bottom: 10px; }
    .header p { opacity: 0.9; font-size: 14px; }
    .content { padding: 30px; }
    .server-info {
      background: #f8f9fa;
      border-left: 4px solid #667eea;
      padding: 15px;
      margin-bottom: 25px;
      border-radius: 0 8px 8px 0;
    }
    .server-info code {
      background: #e9ecef;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 13px;
    }
    h2 {
      color: #333;
      font-size: 18px;
      margin-bottom: 15px;
      padding-bottom: 10px;
      border-bottom: 2px solid #f0f0f0;
    }
    ul {
      list-style: none;
    }
    li {
      margin-bottom: 10px;
    }
    a {
      display: block;
      padding: 12px 16px;
      background: #f8f9fa;
      border-radius: 8px;
      color: #667eea;
      text-decoration: none;
      transition: all 0.2s;
      font-weight: 500;
    }
    a:hover {
      background: #667eea;
      color: white;
      transform: translateX(5px);
    }
    .footer {
      text-align: center;
      padding: 20px;
      color: #666;
      font-size: 12px;
      border-top: 1px solid #f0f0f0;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>📊 设备维修日志报告</h1>
      <p>本地预览服务器</p>
    </div>
    <div class="content">
      <div class="server-info">
        <strong>服务器信息：</strong> 运行在 <code>http://localhost:${port}</code>
      </div>
      <h2>📁 可用报告文件</h2>
      <ul>
        ${fileList}
      </ul>
    </div>
    <div class="footer">
      设备维修日志摘要生成器 | Equipment Maintenance Log Summarizer
    </div>
  </div>
</body>
</html>`;
}

/**
 * HTML 转义防止 XSS
 */
function escapeHtml(text: string): string {
  const map: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#039;',
  };
  return text.replace(/[&<>"']/g, m => map[m]);
}

/**
 * 获取文件的 MIME 类型
 */
function getMimeType(filePath: string): string {
  const ext = path.extname(filePath).toLowerCase();
  const mimeTypes: Record<string, string> = {
    '.html': 'text/html; charset=utf-8',
    '.htm': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
    '.pdf': 'application/pdf',
    '.txt': 'text/plain; charset=utf-8',
  };
  return mimeTypes[ext] || 'application/octet-stream';
}

/**
 * 创建并启动 HTTP 服务器
 */
export async function startHttpServer(port: number, dir: string): Promise<http.Server> {
  // 确保目录存在
  const distPath = path.resolve(__dirname, '..', dir);

  if (!fs.existsSync(distPath)) {
    fs.mkdirSync(distPath, { recursive: true });
    console.log(`${COLORS.YELLOW}输出目录不存在，已创建: ${distPath}${COLORS.RESET}`);
  }

  const server = http.createServer((req, res) => {
    const pathname = req.url || '/';

    // 首页：列出所有 HTML 文件
    if (pathname === '/' || pathname === '/index.html') {
      try {
        const files = fs.readdirSync(distPath)
          .filter(f => f.endsWith('.html'))
          .sort()
          .reverse(); // 最新文件在前

        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        res.end(generateIndexHtml(files, port));
      } catch (err) {
        res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end(`服务器错误: ${(err as Error).message}`);
      }
      return;
    }

    // 静态文件服务
    // 防止路径遍历攻击
    const requestedPath = pathname.replace(/^\//, '');
    const filePath = path.join(distPath, path.basename(requestedPath));

    // 确保请求的文件在预期目录内
    if (path.dirname(filePath) !== distPath) {
      res.writeHead(403);
      res.end('Forbidden');
      return;
    }

    if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
      const mimeType = getMimeType(filePath);
      res.writeHead(200, { 'Content-Type': mimeType });
      res.end(fs.readFileSync(filePath));
    } else {
      res.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(`
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
          <meta charset="UTF-8">
          <title>404 - 文件未找到</title>
        </head>
        <body>
          <h1>404 - 文件未找到</h1>
          <p>请求的文件: ${escapeHtml(requestedPath)}</p>
          <p><a href="/">返回文件列表</a></p>
        </body>
        </html>
      `);
    }
  });

  return new Promise((resolve, reject) => {
    server.on('error', (err: NodeJS.ErrnoException) => {
      if (err.code === 'EADDRINUSE') {
        console.error(`${COLORS.RED}端口 ${port} 已被占用，请使用 --port 指定其他端口${COLORS.RESET}`);
      } else {
        console.error(`${COLORS.RED}服务器错误: ${err.message}${COLORS.RESET}`);
      }
      reject(err);
    });

    server.listen(port, () => {
      console.log(`${COLORS.GREEN}${COLORS.BOLD}╔════════════════════════════════════════╗${COLORS.RESET}`);
      console.log(`${COLORS.GREEN}${COLORS.BOLD}║  HTML 报告本地服务器已启动           ║${COLORS.RESET}`);
      console.log(`${COLORS.GREEN}${COLORS.BOLD}╚════════════════════════════════════════╝${COLORS.RESET}`);
      console.log();
      console.log(`${COLORS.CYAN}  🌐 地址: ${COLORS.BOLD}http://localhost:${port}/${COLORS.RESET}`);
      console.log(`${COLORS.CYAN}  📁 目录: ${distPath}${COLORS.RESET}`);
      console.log();
      console.log(`${COLORS.YELLOW}  按 ${COLORS.BOLD}Ctrl+C${COLORS.RESET}${COLORS.YELLOW} 停止服务器${COLORS.RESET}`);
      console.log();
      resolve(server);
    });
  });
}

/**
 * 停止 HTTP 服务器
 */
export function stopHttpServer(server: http.Server): void {
  console.log(`${COLORS.YELLOW}正在停止服务器...${COLORS.RESET}`);
  server.close(() => {
    console.log(`${COLORS.GREEN}服务器已停止${COLORS.RESET}`);
  });
}