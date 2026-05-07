import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { readFileSync, readdirSync, statSync, existsSync } from "fs";
import { join, basename, extname, relative } from "path";

// ============================================================
//  Obsidian Tools MCP Server
//  提供 Claude Code 原生工具做不到的 Obsidian 感知操作：
//  wikilink 解析、反向链接、标签聚合、断链检测
// ============================================================

const VAULT = process.env.OBSIDIAN_VAULT || "/Users/thorne/Documents/Obsidian/MyVault";

// ---------- 核心数据结构 ----------

let cache = null; // { files: Map<relPath, NoteData>, tags: Map<tag, paths[]>, links: Map<target, paths[]> }

/** @typedef {{ path: string, title: string, tags: string[], links: string[], outlinks: number, backlinks: number, mtime: number, size: number }} NoteData */

// ---------- 解析工具 ----------

/** 解析 YAML frontmatter，返回 { fields, bodyStart } */
function parseFrontmatter(content) {
  const fields = {};
  if (!content.startsWith("---")) return { fields, bodyStart: 0 };
  const end = content.indexOf("\n---", 3);
  if (end === -1) return { fields, bodyStart: 0 };
  const fm = content.slice(4, end);
  let key = null;
  for (const line of fm.split("\n")) {
    const m = line.match(/^(\w[\w-]*):\s*(.*)/);
    if (m) {
      key = m[1];
      const val = m[2].trim();
      if (val.startsWith("[") && val.endsWith("]")) {
        fields[key] = val.slice(1, -1).split(",").map(s => s.trim()).filter(Boolean);
      } else {
        fields[key] = val.replace(/^["']|["']$/g, "");
      }
    }
  }
  return { fields, bodyStart: end + 4 };
}

/** 提取正文中的 wikilink 目标名（无扩展名、大小写不敏感匹配 Obsidian 行为） */
function extractWikilinks(body) {
  const links = [];
  const re = /\[\[([^\]|#]+?)(?:[|#].*?)?\]\]/g;
  let m;
  while ((m = re.exec(body)) !== null) {
    const target = m[1].trim();
    if (target && !target.startsWith("Pasted image")) {
      links.push(target);
    }
  }
  return [...new Set(links)];
}

// ---------- 缓存构建 ----------

function buildCache() {
  const files = new Map();
  const tagIndex = new Map();
  const linkIndex = new Map();

  function walk(dir) {
    if (!existsSync(dir)) return;
    const entries = readdirSync(dir, { withFileTypes: true });
    for (const e of entries) {
      if (e.name.startsWith(".")) continue;
      const full = join(dir, e.name);
      if (e.isDirectory()) { walk(full); continue; }
      if (extname(e.name) !== ".md") continue;
      try {
        const content = readFileSync(full, "utf-8");
        const stat = statSync(full);
        const rel = relative(VAULT, full);
        const { fields, bodyStart } = parseFrontmatter(content);
        const body = content.slice(bodyStart);
        const title = basename(e.name, ".md");
        const tags = Array.isArray(fields.tags) ? fields.tags : (fields.tags ? [fields.tags] : []);
        const links = extractWikilinks(body);

        /** @type NoteData */
        const data = { path: rel, title, tags, links, outlinks: links.length, backlinks: 0, mtime: stat.mtimeMs, size: stat.size };
        files.set(rel, data);
        files.set(title.toLowerCase(), data); // title 快速查找

        for (const t of tags) {
          if (!tagIndex.has(t)) tagIndex.set(t, []);
          tagIndex.get(t).push(rel);
        }
        for (const l of links) {
          const key = l.toLowerCase();
          if (!linkIndex.has(key)) linkIndex.set(key, []);
          linkIndex.get(key).push(rel);
        }
      } catch { /* skip unreadable */ }
    }
  }

  walk(VAULT);

  // 计算反向链接数
  for (const [note, data] of files) {
    // note 是 relPath 或 title 小写，跳过 title 条目
    if (note !== data.path) continue;
    const key = data.title.toLowerCase();
    data.backlinks = (linkIndex.get(key) || []).length;
  }

  cache = { files, tagIndex, linkIndex };
  return cache;
}

function getCache() {
  return cache || buildCache();
}

function resolveNote(name) {
  const c = getCache();
  // 先精确匹配 relPath
  if (c.files.has(name)) return c.files.get(name);
  // 再加 .md 后缀匹配
  if (c.files.has(name + ".md")) return c.files.get(name + ".md");
  // 标题小写匹配
  const key = name.replace(/\.md$/, "").toLowerCase();
  if (c.files.has(key)) return c.files.get(key);
  return null;
}

// ---------- MCP Server ----------

const server = new McpServer({ name: "obsidian-tools", version: "1.0.0" });

// ====== 工具 1: get_backlinks ======
server.tool(
  "get_backlinks",
  "🔗 查询哪些笔记引用了指定笔记（反向链接）",
  {
    note: z.string().describe("笔记名、[[wikilink]] 目标、或相对路径，如 'AI 相关的词' 或 '00-Inbox/AI 相关的词.md'"),
  },
  async ({ note }) => {
    getCache();
    const data = resolveNote(note);
    if (!data) return { content: [{ type: "text", text: `❌ 未找到笔记: ${note}` }] };

    const key = data.title.toLowerCase();
    const backlinks = cache.linkIndex.get(key) || [];

    const lines = [`## 🔗 引用「${data.title}」的笔记 (${backlinks.length})`, ""];
    for (const src of backlinks) {
      const srcData = cache.files.get(src);
      const tags = srcData ? srcData.tags.map(t => `#${t}`).join(" ") : "";
      lines.push(`- [[${srcData?.title || src}]] ${tags}`);
    }
    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 2: get_outlinks ======
server.tool(
  "get_outlinks",
  "📤 查询指定笔记引用了哪些其他笔记（正向链接），并标注断链",
  {
    note: z.string().describe("笔记名或相对路径"),
  },
  async ({ note }) => {
    getCache();
    const data = resolveNote(note);
    if (!data) return { content: [{ type: "text", text: `❌ 未找到笔记: ${note}` }] };

    const lines = [`## 📤 「${data.title}」引用的笔记 (${data.links.length})`, ""];
    for (const link of data.links) {
      const target = resolveNote(link);
      const status = target ? "✅" : "❌ 断链";
      lines.push(`- [[${link}]]  ${status}${target ? ` → ${target.path}` : ""}`);
    }
    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 3: list_tags ======
server.tool(
  "list_tags",
  "🏷️ 列出 Vault 中所有标签及其使用次数",
  {
    sort: z.enum(["count", "name"]).optional().default("count").describe("排序方式：count(按使用次数降序), name(按名称)"),
  },
  async ({ sort }) => {
    const c = getCache();
    const entries = [...c.tagIndex.entries()].map(([tag, notes]) => ({ tag, count: notes.length }));

    if (sort === "name") entries.sort((a, b) => a.tag.localeCompare(b.tag));
    else entries.sort((a, b) => b.count - a.count);

    const lines = [`## 🏷️ Vault 标签 (${entries.length} 个)`, "", "| 标签 | 笔记数 |", "|------|--------|"];
    for (const { tag, count } of entries) lines.push(`| #${tag} | ${count} |`);

    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 4: find_by_tag ======
server.tool(
  "find_by_tag",
  "🔍 查找打有指定标签的所有笔记",
  {
    tag: z.string().describe("标签名（不包含 #），如 'AI' 或 'MOC'"),
  },
  async ({ tag }) => {
    const c = getCache();
    const notes = c.tagIndex.get(tag) || [];
    if (notes.length === 0) return { content: [{ type: "text", text: `🏷️ #${tag} — 无笔记使用此标签` }] };

    const lines = [`## 🏷️ #${tag} (${notes.length} 篇)`, ""];
    for (const rel of notes) {
      const data = c.files.get(rel);
      const otherTags = data ? data.tags.filter(t => t !== tag).map(t => `#${t}`).join(" ") : "";
      lines.push(`- [[${data?.title || rel}]]  ${otherTags}`);
    }
    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 5: check_broken_links ======
server.tool(
  "check_broken_links",
  "🔍 扫描全 Vault，找出所有指向不存在笔记的 [[wikilink]]",
  {},
  async () => {
    const c = getCache();
    const broken = [];
    for (const [rel, data] of c.files) {
      if (rel !== data.path) continue; // 跳过 title 别名
      for (const link of data.links) {
        if (!resolveNote(link)) {
          broken.push({ from: data.path, link });
        }
      }
    }

    if (broken.length === 0) return { content: [{ type: "text", text: "✅ 没有断链" }] };

    const lines = [`## ❌ 断链 (${broken.length})`, "", "| 来源笔记 | 断链目标 |", "|----------|----------|"];
    for (const b of broken) lines.push(`| ${b.from} | [[${b.link}]] |`);

    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 6: vault_stats ======
server.tool(
  "vault_stats",
  "📊 Vault 统计：笔记数、标签数、链接数、孤立的笔记",
  {},
  async () => {
    const c = getCache();
    let totalNotes = 0, totalLinks = 0, totalTags = 0, totalSize = 0;
    for (const [rel, data] of c.files) {
      if (rel !== data.path) continue;
      totalNotes++;
      totalLinks += data.outlinks;
      totalSize += data.size;
    }
    totalTags = c.tagIndex.size;

    // 孤立的笔记（无入链无出链无标签）
    const orphans = [];
    for (const [rel, data] of c.files) {
      if (rel !== data.path) continue;
      if (data.outlinks === 0 && data.backlinks === 0 && data.tags.length === 0) {
        orphans.push(data);
      }
    }

    const lines = [
      "## 📊 Vault 统计",
      "",
      `| 指标 | 数值 |`,
      `|------|------|`,
      `| 📝 笔记总数 | ${totalNotes} |`,
      `| 🔗 链接总数 | ${totalLinks} |`,
      `| 🏷️ 标签种类 | ${totalTags} |`,
      `| 📦 总大小 | ${(totalSize / 1024).toFixed(1)} KB |`,
      `| 🕸️ 孤立笔记 | ${orphans.length} |`,
      "",
    ];

    if (orphans.length > 0) {
      lines.push("### 🕸️ 孤立笔记（无链接、无标签）", "");
      for (const o of orphans) lines.push(`- [[${o.title}]] \`${o.path}\``);
    }

    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 7: find_note ======
server.tool(
  "find_note",
  "🔎 按关键词搜索笔记（匹配文件名和标题）",
  {
    query: z.string().describe("搜索关键词，模糊匹配文件名"),
  },
  async ({ query }) => {
    const c = getCache();
    const q = query.toLowerCase();
    const results = [];
    for (const [rel, data] of c.files) {
      if (rel !== data.path) continue;
      if (data.title.toLowerCase().includes(q) || rel.toLowerCase().includes(q)) {
        results.push(data);
      }
    }

    if (results.length === 0) return { content: [{ type: "text", text: `🔎 未找到匹配 "${query}" 的笔记` }] };

    const lines = [`## 🔎 搜索 "${query}" (${results.length} 篇)`, "", "| 笔记 | 路径 | 标签 | 链接 |", "|------|------|------|------|"];
    for (const d of results) {
      lines.push(`| [[${d.title}]] | \`${d.path}\` | ${d.tags.map(t => `#${t}`).join(" ") || "-"} | ${d.outlinks} 出 / ${d.backlinks} 入 |`);
    }
    return { content: [{ type: "text", text: lines.join("\n") }] };
  }
);

// ====== 工具 8: refresh_cache ======
server.tool(
  "refresh_cache",
  "🔄 刷新 Vault 缓存（新增/删除笔记后调用）",
  {},
  async () => {
    cache = null;
    const c = getCache();
    let count = 0;
    for (const [rel, data] of c.files) { if (rel === data.path) count++; }
    return { content: [{ type: "text", text: `🔄 缓存已刷新 — ${count} 篇笔记已索引` }] };
  }
);

// ---------- 启动 ----------

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  process.stderr.write("[obsidian-tools] MCP Server 已启动\n");
}

main().catch((err) => {
  process.stderr.write(`[obsidian-tools] 启动失败: ${err.message}\n`);
  process.exit(1);
});
