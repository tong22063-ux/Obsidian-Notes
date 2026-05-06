import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { readdirSync, statSync, writeFileSync, existsSync } from "fs";
import { join, extname } from "path";

// ============================================================
//  MCP Demo Server: Vault Assistant
//  一个帮助管理 Obsidian 知识库的 MCP 工具服务
// ============================================================

const VAULT_ROOT = "/Users/thorne/Documents/Obsidian/MyVault";

// ---------- 工具函数 ----------

/** 递归统计目录中的 .md 文件 */
function countMarkdownFiles(dirPath) {
  let count = 0;
  try {
    const entries = readdirSync(dirPath, { withFileTypes: true });
    for (const entry of entries) {
      if (entry.name.startsWith(".")) continue;
      const fullPath = join(dirPath, entry.name);
      if (entry.isDirectory()) {
        count += countMarkdownFiles(fullPath);
      } else if (entry.isFile() && extname(entry.name) === ".md") {
        count++;
      }
    }
  } catch (e) {
    // 忽略无法访问的目录
  }
  return count;
}

/** 获取目录列表 */
function listDirs(dirPath) {
  try {
    return readdirSync(dirPath, { withFileTypes: true })
      .filter(e => e.isDirectory() && !e.name.startsWith("."))
      .map(e => e.name);
  } catch {
    return [];
  }
}

// ---------- 创建 MCP Server ----------

const server = new McpServer({
  name: "vault-assistant",
  version: "1.0.0",
});

// ====== 工具 1: vault_stats ======
// 获取整个 Vault 的统计信息
server.tool(
  "vault_stats",
  "📊 获取 Obsidian Vault 的统计信息：笔记总数、目录结构等",
  {}, // 无需参数
  async () => {
    const totalNotes = countMarkdownFiles(VAULT_ROOT);
    const directories = listDirs(VAULT_ROOT);
    const noteDirs = directories.filter(d => !d.startsWith(".") && d !== "mcp-demo");

    const dirStats = [];
    for (const dir of noteDirs) {
      const count = countMarkdownFiles(join(VAULT_ROOT, dir));
      dirStats.push(`  - ${dir}/ : ${count} 篇笔记`);
    }

    const text = `
📁 Vault: MyVault
📝 笔记总数: ${totalNotes}
📂 目录数: ${noteDirs.length}

各目录统计:
${dirStats.join("\n")}

🛠️ MCP Demo 由 vault-assistant 提供
`.trim();

    return { content: [{ type: "text", text }] };
  }
);

// ====== 工具 2: create_note ======
// 在指定目录下创建新的 Markdown 笔记
server.tool(
  "create_note",
  "📝 在 Vault 的指定目录中创建一篇新的 Markdown 笔记",
  {
    title: z.string().describe("笔记标题（文件名，不需要 .md 扩展名）"),
    folder: z
      .enum(["00-Inbox", "01-First-Principles", "02-From-Scratch", "03-Papers", "04-Feynman-Notebook", "05-Spaced-Repetition", "06-Projects", "99-Archive"])
      .describe("目标目录"),
    content: z.string().optional().describe("笔记内容（可选，默认为空模板）"),
    tags: z.string().optional().describe("标签，逗号分隔，例如: 'AI,机器学习'"),
  },
  async ({ title, folder, content, tags }) => {
    const safeTitle = title.replace(/[/\\?%*:|"<>]/g, "-");
    const dirPath = join(VAULT_ROOT, folder);

    if (!existsSync(dirPath)) {
      return {
        content: [{ type: "text", text: `❌ 目录不存在: ${folder}` }],
      };
    }

    const timestamp = new Date().toISOString().replace("T", " ").substring(0, 19);
    const tagLine = tags ? `\ntags: [${tags}]\n` : "";
    const noteContent = content || `# ${title}\n\n> 创建于 ${timestamp}\n\n## 概述\n\n\n## 笔记\n\n`;

    const fullContent = `---
title: "${title}"
created: "${timestamp}"${tagLine}---

${noteContent}`;

    const filePath = join(dirPath, `${safeTitle}.md`);

    if (existsSync(filePath)) {
      return {
        content: [{ type: "text", text: `⚠️ 笔记已存在: ${folder}/${safeTitle}.md` }],
      };
    }

    writeFileSync(filePath, fullContent, "utf-8");

    return {
      content: [
        {
          type: "text",
          text: `✅ 笔记创建成功！\n📄 ${folder}/${safeTitle}.md\n📅 ${timestamp}`,
        },
      ],
    };
  }
);

// ====== 工具 3: get_timestamp ======
// 返回多种格式的当前时间戳
server.tool(
  "get_timestamp",
  "🕐 获取当前时间戳（多种格式）",
  {
    format: z
      .enum(["full", "date", "time", "iso", "unix"])
      .optional()
      .default("full")
      .describe("时间格式: full(完整), date(日期), time(时间), iso(ISO格式), unix(Unix时间戳)"),
  },
  async ({ format }) => {
    const now = new Date();
    const results = {
      full: now.toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" }),
      date: now.toLocaleDateString("zh-CN", { timeZone: "Asia/Shanghai" }),
      time: now.toLocaleTimeString("zh-CN", { timeZone: "Asia/Shanghai" }),
      iso: now.toISOString(),
      unix: String(Math.floor(now.getTime() / 1000)),
    };

    return {
      content: [{ type: "text", text: `🕐 ${format}: ${results[format]}` }],
    };
  }
);

// ---------- 启动服务器 ----------

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  // 注意：stdio MCP Server 不能 console.log，会干扰协议通信
  // 日志通过 stderr 输出
  process.stderr.write("[vault-assistant] MCP Server 已启动\n");
}

main().catch((err) => {
  process.stderr.write(`[vault-assistant] 启动失败: ${err.message}\n`);
  process.exit(1);
});
