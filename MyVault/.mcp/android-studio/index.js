import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { execSync } from "child_process";
import { readFileSync, readdirSync } from "fs";
import { join, resolve } from "path";
import { homedir } from "os";

// ============================================================
//  MCP Server: Android Studio Assistant
//  通过 Claude Code 控制 Android Studio
// ============================================================

const HOME = homedir();
const AS_CONFIG_BASE = join(HOME, "Library/Application Support/Google");

// ---------- 工具函数 ----------

/** 找到最新版本的 Android Studio 配置目录 */
function findLatestASConfig() {
  const dirs = readdirSync(AS_CONFIG_BASE, { withFileTypes: true })
    .filter(d => d.isDirectory() && d.name.startsWith("AndroidStudio"))
    .map(d => d.name)
    .sort()
    .reverse(); // 按版本号降序，最新的在前
  return dirs[0] || null;
}

/** 解析 recentProjects.xml，提取上一个打开的项目路径 */
function getLastOpenedProject() {
  const configDir = findLatestASConfig();
  if (!configDir) return null;

  const xmlPath = join(AS_CONFIG_BASE, configDir, "options/recentProjects.xml");
  let xml;
  try {
    xml = readFileSync(xmlPath, "utf-8");
  } catch {
    return null;
  }

  // 提取 <option name="lastOpenedProject" value="...">
  const match = xml.match(
    /<option\s+name="lastOpenedProject"\s+value="([^"]*)"/
  );
  if (!match) return null;

  // 展开 $USER_HOME$ → /Users/thorne
  const raw = match[1];
  const resolved = raw.replace(/\$USER_HOME\$/g, HOME);
  return resolved;
}

/** 解析 recentProjects.xml，列出最近项目 */
function listRecentProjects() {
  const configDir = findLatestASConfig();
  if (!configDir) return [];

  const xmlPath = join(AS_CONFIG_BASE, configDir, "options/recentProjects.xml");
  let xml;
  try {
    xml = readFileSync(xmlPath, "utf-8");
  } catch {
    return [];
  }

  // 提取所有 <entry key="..."> 对应的项目路径
  const entries = [];
  const entryRegex = /<entry\s+key="([^"]+)"/g;
  let m;
  while ((m = entryRegex.exec(xml)) !== null) {
    const raw = m[1];
    const resolved = raw.replace(/\$USER_HOME\$/g, HOME)
      .replace(/\$APPLICATION_CONFIG_DIR\$/g, join(AS_CONFIG_BASE, configDir));
    const name = resolved.split("/").pop();
    entries.push({ name, path: resolved });
  }
  return entries;
}

// ---------- 创建 MCP Server ----------

const server = new McpServer({
  name: "android-studio-assistant",
  version: "1.0.0",
});

// ====== 工具 1: open_android_studio ======
// 打开 Android Studio（空启动，不指定项目）
server.tool(
  "open_android_studio",
  "启动 Android Studio 应用程序",
  {}, // 无需参数
  async () => {
    try {
      execSync('open -a "Android Studio"', { timeout: 5000 });
      return {
        content: [{ type: "text", text: "Android Studio 已启动！" }],
      };
    } catch {
      return {
        content: [
          {
            type: "text",
            text: "无法启动 Android Studio，请确认已安装。\n安装路径应为: /Applications/Android Studio.app",
          },
        ],
      };
    }
  }
);

// ====== 工具 2: open_last_project ======
// 打开 Android Studio 上一个项目
server.tool(
  "open_last_project",
  "用 Android Studio 打开最近一次打开过的项目",
  {}, // 无需参数
  async () => {
    try {
      const projectPath = getLastOpenedProject();

      if (!projectPath) {
        return {
          content: [
            {
              type: "text",
              text: "找不到 Android Studio 的最近项目记录。\n请确认最近用 Android Studio 打开过项目。",
            },
          ],
        };
      }

      execSync(`open -a "Android Studio" "${projectPath}"`, { timeout: 5000 });

      return {
        content: [
          {
            type: "text",
            text: `正在用 Android Studio 打开上一个项目：\n ${projectPath}`,
          },
        ],
      };
    } catch (e) {
      return {
        content: [
          {
            type: "text",
            text: `启动失败: ${e.message}`,
          },
        ],
      };
    }
  }
);

// ====== 工具 3: open_project ======
// 用 Android Studio 打开指定路径的项目
server.tool(
  "open_project",
  "用 Android Studio 打开指定路径的项目",
  {
    path: z.string().describe("项目的完整路径，例如: /Users/thorne/AS_Project/KotlinDemo"),
  },
  async ({ path }) => {
    try {
      execSync(`open -a "Android Studio" "${path}"`, { timeout: 5000 });

      return {
        content: [
          {
            type: "text",
            text: `正在用 Android Studio 打开项目：\n ${path}`,
          },
        ],
      };
    } catch (e) {
      return {
        content: [
          {
            type: "text",
            text: `打开失败: ${e.message}`,
          },
        ],
      };
    }
  }
);

// ====== 工具 4: list_recent_projects ======
// 列出 Android Studio 的最近项目
server.tool(
  "list_recent_projects",
  "列出 Android Studio 的最近打开的项目列表",
  {},
  async () => {
    try {
      const projects = listRecentProjects();

      if (projects.length === 0) {
        return {
          content: [{ type: "text", text: "没有找到最近项目记录。" }],
        };
      }

      const text = projects
        .slice(0, 15) // 只显示前 15 个
        .map((p, i) => `${i + 1}. ${p.name}\n   ${p.path}`)
        .join("\n");

      return {
        content: [
          {
            type: "text",
            text: `最近打开的 Android Studio 项目（共 ${projects.length} 个）：\n\n${text}`,
          },
        ],
      };
    } catch (e) {
      return {
        content: [{ type: "text", text: `读取失败: ${e.message}` }],
      };
    }
  }
);

// ---------- 启动服务器 ----------

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  process.stderr.write("[android-studio-assistant] MCP Server 已启动\n");
}

main().catch((err) => {
  process.stderr.write(`[android-studio-assistant] 启动失败: ${err.message}\n`);
  process.exit(1);
});
