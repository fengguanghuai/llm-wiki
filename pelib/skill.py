from __future__ import annotations

import shutil
from pathlib import Path

from pelib.config import Config


SUPPORTED_AGENTS: tuple[str, ...] = ("codex", "claude")


def agent_destinations(cfg: Config) -> dict[str, Path]:
    return {
        "codex": Path.home() / ".codex" / "skills" / cfg.skill_name,
        "claude": Path.home() / ".claude" / "skills" / cfg.skill_name,
    }


def render(cfg: Config) -> Path:
    cfg.skill_dir.mkdir(parents=True, exist_ok=True)
    skill_path = cfg.skill_dir / "SKILL.md"
    skill_path.write_text(_skill_body(cfg), encoding="utf-8")
    return skill_path


def link_agents(cfg: Config, agents: list[str], force: bool) -> list[tuple[str, Path, str]]:
    results: list[tuple[str, Path, str]] = []
    destinations = agent_destinations(cfg)
    for agent in agents:
        if agent not in destinations:
            continue
        dest = destinations[agent]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_symlink():
            dest.unlink()
            action = "linked"
        elif dest.exists():
            if not force:
                results.append((agent, dest, "skipped"))
                continue
            if dest.is_dir():
                shutil.rmtree(dest)
            else:
                dest.unlink()
            action = "replaced"
        else:
            action = "linked"
        dest.symlink_to(cfg.skill_dir, target_is_directory=True)
        results.append((agent, dest, action))
    return results


def _skill_body(cfg: Config) -> str:
    return f"""---
name: {cfg.skill_name}
description: >-
  检索共享 Wiki 中的历史方案、项目经验和可复用知识，或将已授权的长期结论整理入库。
  用于回忆以前怎么做、跨专项复用、知识纠错与沉淀；当前任务进度仍由专项文档维护。
---

# 共享 llm-wiki

## 入口

- 中心库：`{cfg.wiki_root}`，代理共用，不复制到私有记忆目录。
- 规则：`{cfg.wiki_root / "AGENTS.md"}` / `{cfg.wiki_root / "CLAUDE.md"}`。
- 索引：`{cfg.wiki_root / "wiki/index.md"}`；长期摘要：`{cfg.wiki_root / "wiki/MEMORY.md"}`。
- CLI 工作目录：`{cfg.project_root}`。先进入此目录再运行模块命令。

## 读取与核实

1. 首次操作读中心库规则。先读简短索引、按关键词查询，再读命中页；MEMORY 只在需要其摘要时读取，不把全库塞入上下文。
2. 查询使用 Issue、项目名、工具名或概念词。无结果时拆分中文长句、换同义词，必要时用 rg 搜索主题目录和来源；一次无命中不能证明没有资料。
3. 按项目和适用范围筛选命中结果，核对来源与日期。当前任务状态、MR、部署和接口以专项记录及最新直接证据核实，旧 Wiki 只作线索。
4. 查询当前 CLI 用法以 --help 为准；不要照历史页面执行已移除的命令。

## 整理与纠错

- raw/ 是机器转换的来源层，不手工编辑；sync 只导入会话，不生成长期知识。
- 授权范围内先 capture，再 review/promote 到主题页；已有页面优先精确纠错或合并，不另起重复页。批准本次整理即覆盖其明确范围，无需逐页重复确认。
- Wiki 保存可复用方法、稳定事实、来源和适用日期；短期任务进度保留在专项，互相链接。新增页更新 index，MEMORY 仅放简短稳定结论或入口。
- 新旧冲突需核实，无法判定则标为待确认；被替代的内容标注替代关系，不能仅追加相反结论。
- 改页后用 correct 留痕到 wiki/log.md；回读、验证链接，并用实际问题检索检查能否找到。
- 不直接编辑宿主自带记忆目录，不批量导入未授权私有资料。

## 常用命令

```bash
cd "{cfg.project_root}"
python3 -m pelib.cli query "项目名 关键词"
python3 -m pelib.cli capture "有来源和日期的可复用结论"
python3 -m pelib.cli inbox
python3 -m pelib.cli promote <inbox-note> --to concept
python3 -m pelib.cli correct "wiki/projects/example.md" "说明修正及证据"
python3 -m pelib.cli --help
```

不确定结论可标 confidence，但置信度不能代替来源。知识不足时说明缺口并继续核实，不把旧记忆直接作为当前事实。
"""
