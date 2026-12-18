# 自定义 Skill 存档

为本项目定制的 Muse skill 存档副本。正本在 Muse 虚拟机的自定义 skill 目录（`~/workspace/custom-skills/`），实际执行以正本为准；这里存档是为了让规范和代码一起演进、可追溯。skill 更新时正本与存档同步。

每个 skill 一个目录，内含 `SKILL.md`（规范正文）与 `skill.yaml`（元数据）。

| Skill | 用途 |
|---|---|
| [github_via_muse_connector](github_via_muse_connector/SKILL.md) | 通过 Muse 的 GitHub 连接器推送代码、提 PR、管 Issue：不用令牌、写操作经批准、英文多行提交、合并后删分支 |
