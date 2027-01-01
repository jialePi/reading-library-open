"""Run trusted curriculum examples and answer checks without writing student records."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
KB = TOOLS.parent
LESSONS = KB / "知识体系补全"
ANSWERS = KB / "answers"


def run(script, *args, timeout=60):
    subprocess.run([sys.executable, str(script), *args], cwd=KB.parent, timeout=timeout,
                   stdin=subprocess.DEVNULL, check=True)


def blocks(page, language="python"):
    pattern = rf"^```{language}\n(.*?)^```"
    return re.findall(pattern, page.read_text(encoding="utf-8"), re.M | re.S)


def main():
    run(KB.parent / "verify_library.py")
    run(TOOLS / "check_workshops.py")
    run(TOOLS / "test_export_workshops.py")
    run(TOOLS / "check_study_lessons.py")
    run(TOOLS / "check_quiz.py")
    run(TOOLS / "check_drills.py", timeout=300)
    run(TOOLS / "check_variants.py")
    for name in ("week_debug", "gates_lab", "math_lab"):
        run(TOOLS / f"check_{name}.py", timeout=120)
    run(TOOLS / "check_lecture_math.py")
    if shutil.which("find") and sys.platform != "win32":
        run(TOOLS / "check_weighted_summary.py")
    run(TOOLS / "check_transformer.py", timeout=180)
    run(KB / "examples" / "foundation_month.py")
    run(KB / "examples" / "project_month.py")
    run(TOOLS / "check_finals.py", timeout=300)
    run(TOOLS / "check_stepper.py")
    run(TOOLS / "check_lights.py")
    run(TOOLS / "check_attention_lab.py")
    for name in ("check_study", "check_reader", "check_four_weeks", "check_study_minutes", "check_study_minutes_file"):
        run(TOOLS / f"{name}.py")
    run(TOOLS / "check_module_examples.py")
    run(TOOLS / "check_topic_python.py")  # Full execution also needs NumPy and pandas.
    for name in ("ticket_queue", "nonnegative_weighted_route", "constrained_budget_2d",
                 "module_contract", "domain_aggregate", "pattern_boundaries", "persistent_authenticated_command"):
        run(TOOLS / f"check_{name}.py")
    run(TOOLS / "check_unweighted_route_workflow.py")
    for topic in ("programs", "language", "systems", "distributed", "models", "pipeline"):
        run(TOOLS / f"recheck_{topic}.py")
    run(TOOLS / "check_borrow_sample.py")
    run(TOOLS / "check_cache_report.py")
    run(TOOLS / "check_key_grid_astar.py")
    run(TOOLS / "check_repeatable_edit.py")
    run(TOOLS / "check_relay_recovery.py")
    run(TOOLS / "check_penguin_table2.py")
    run(TOOLS / "check_penguin_mass.py")
    run(TOOLS / "check_cache_burst.py")
    run(TOOLS / "check_reading_gaps.py")
    run(TOOLS / "check_durable_chain_receipt.py")
    if not (KB / "examples/research_penguins/penguins_raw.csv").is_file():
        raise SystemExit("缺少随库提供的 penguins_raw.csv，请从 Git 恢复原始文件。")
    for part in ("real_study", "sensitivity", "snapshot_pipeline", "year_holdout", "holdout_label_bounds"):
        run(TOOLS / f"check_penguin_{part}.py")
    run(TOOLS / "check_versioned_penguin_corrections.py")
    with TemporaryDirectory() as directory:
        plan = Path(directory) / "plan.json"
        for stage in ("freeze", "evaluate"):
            run(TOOLS / "check_classification_transfer.py", stage, plan)
    print("PASS 企鹅原始数据、敏感性、快照、跨年留出、标签边界、版本更正与分类迁移", flush=True)
    run(TOOLS / "test_p1.py")
    systems = ("c", "state", "wire", "ops", "release")
    for name in systems:
        if name == "c" and not shutil.which("cc"):
            print("SKIP 缺少 cc，M01/M13 的 C11 编译与运行未验证")
            continue
        if name == "c":
            run(TOOLS / "check_c_onramp.py")
            run(TOOLS / "check_c_score_summary.py")
        run(TOOLS / f"check_p1_{name}.py", "--self-test")
    run(TOOLS / "test_p2.py")
    run(TOOLS / "check_handover.py")
    labs = ("keys", "fit", "data", "report", "select")
    for name in labs:
        run(TOOLS / f"check_p2_{name}.py", "--self-test")
    for name in ("check_tiny_language", "check_typed_tiny_language", "replicate_cache"):
        run(TOOLS / f"{name}.py")
    for name in ("p3", "p3_extension", "p3_native", "p4", "p4_history", "p5", "p6", "p6_model", "cross"):
        run(TOOLS / f"check_{name}.py", "--self-test")
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        for name, language in (("G1", "python"), ("G2", "bash"), ("math", "python")):
            source, = blocks(ANSWERS / f"{name}.md", language)
            submission = tmp / ("submission_" + name + (".sh" if language == "bash" else ".py"))
            submission.write_text(source, encoding="utf-8")
            if name == "math":
                run(TOOLS / "check_math.py", "all", submission)
            else:
                run(TOOLS / f"check_{name.lower()}.py", submission, "--challenge")
        run(TOOLS / "check_g3.py", "--self-test")

        count = 0
        pages = [LESSONS / f"{name}.md" for name in ("G1", "G3", "数学桥接", "研究训练")]
        pages.append(ANSWERS / "research.md")
        pages.extend(LESSONS / f"P1-{name}.md" for name in systems)
        pages.extend(LESSONS / f"P2-{name}.md" for name in labs)
        pages.extend(LESSONS / f"{name}.md" for name in ("P4", "P4-history", "P5", "P6", "P6-model"))
        for folder in (LESSONS, ANSWERS):
            pages.extend([folder / "M01-M15.md", folder / "M16-M30.md"])
        for page in pages:
            for i, source in enumerate(blocks(page)):
                example = tmp / f"{page.stem}-{i}.py"
                example.write_text(source, encoding="utf-8")
                arguments = [KB / "examples/study_minutes_by_subject.tsv"] if page.stem == "G1" and i == 1 else []
                run(example, *arguments)
                count += 1
        print(f"PASS {count} 段 Python 示例及课程自测。外部工具与个人学习效果另行验收。")


if __name__ == "__main__":
    main()
