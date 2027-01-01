# P1 运维练习 · 参考实现

[重做练习](../知识体系补全/P1-ops.md) · [回到 P1 项目](../知识体系补全/P1.md)

## M14

示例显示 `2 partial`。退出码无法恢复已被重定向覆盖的旧报告。改题在没有坏行时依次产生三行 `K1 BOOKED`、`K2 CANCELLED`、`K1 BOOKED`。第三行查询最初请求的结果。加上坏行后应保留原来的 `old` 一行。前三行仅进入临时文件。

以下是两节共用的一份脚本。另存为 `ops_ref.sh`，只通过 `python3 knowledge-base/tools/check_p1_ops.py ops_ref.sh` 运行。模拟器由检查器在隔离练习库中提供。维护时可运行 `python3 knowledge-base/tools/check_p1_ops.py --self-test` 核对答案和错例。

```bash
[[ ${P1_OPS_LAB:-} == 1 ]] || exit 2
set -euo pipefail
mode=$1
src=$2
dst=$3

replay() {
    local tmp
    tmp=$(mktemp -- "$dst.tmp.XXXXXXXX") || return 1
    if python3 room.py < "$src" > "$tmp" && mv -- "$tmp" "$dst"; then
        return 0
    fi
    rm -f -- "$tmp"
    return 1
}

case "$mode" in
    replay)
        replay
        ;;
    repair)
        head=$(git rev-parse HEAD)
        if replay 2>failure.log; then
            printf '%s\n' 'expected a configuration error' >&2
            exit 1
        fi
        [[ $(<failure.log) == BAD_CONFIG ]] || exit 1
        cp -- "$dst" before.txt
        bad=$(git log -1 --format=%H -- room.cfg)
        git revert --no-edit "$bad"
        replay
        new=$(git rev-parse HEAD)
        printf '%s\n' "$head" "$bad" "$new" > evidence.txt
        ;;
    *)
        exit 2
        ;;
esac
```

将临时文件和目标放在同一目录，正常的同文件系统重命名可让读者看到完整旧版或完整新版。这里假定目标为普通文件，只有一个发布者。异常断电、多个发布者竞争和强制终止的清理策略还需要另外设计。

[再练 M14](../知识体系补全/P1-ops.md#m14)

## M27

设首次配置为 A，错误提交为 B，其后的笔记为 C、D。修复前 HEAD 是 D，故障定位结果是 B。新提交 E 的父提交为 D，只有配置恢复为 A 版，笔记仍为 D 版。证据顺序是 D、B、E 对应的完整提交号。仅恢复工作区文件会留下未提交变更，下一次从 HEAD 启动仍会失败。

示例依赖一个关键前提，B 是最后一次修改配置的提交。如果后续也修改过配置，需要查看多次差异并逐次验证。若 B 同时包含正确公告，撤销整次提交会连公告一起去掉。可在新建的临时练习库中只改正错误配置行，审查该行差异，单独提交修正。比较修正前后的公告和笔记，重跑同一日志，核对回执与旧版保留测试。主仓库无需任何操作。

[再练 M27](../知识体系补全/P1-ops.md#m27)
