#!/usr/bin/env bash
set -euo pipefail
tools=knowledge-base/tools
case "${1:-all}" in
  all)
    for suite in course lectures examples projects reader; do
      echo "== $suite =="
      bash "$0" "$suite"
    done ;;
  course)
    python3 "$tools/test_public_history.py"
    python3 "$tools/check_first_steps.py"
    python3 "$tools/check_intro_feedback.py"
    python3 "$tools/check_reform.py"
    python3 "$tools/check_course_weeks.py"
    python3 "$tools/check_project_courses.py"
    python3 "$tools/check_course_experiments.py"
    python3 "$tools/check_course.py" ;;
  lectures)
    node "$tools/check_algorithm_models.js"
    node "$tools/check_interval_drill.js"
    node "$tools/check_lesson_runner.js"
    python3 "$tools/check_gap_reading.py"
    python3 "$tools/check_algorithm_lessons.py"
    python3 "$tools/check_penguin_author_split.py"
    python3 "$tools/check_topic_python.py" --run ;;
  examples)
    python3 "$tools/check_workshops.py" --run --compiled
    node "$tools/check_workshop_models.js"
    node "$tools/check_case_models.js"
    node "$tools/check_road_comparison.js"
    python3 "$tools/test_case_programs.py"
    LC_ALL=C python3 "$tools/test_case_programs.py"
    python3 "$tools/check_case_programs.py" --run ;;
  projects)
    for group in a b c; do
      python3 "$tools/check_projects_${group}.py" --run
    done ;;
  reader)
    python3 "$tools/check_practice_reader.py"
    python3 "$tools/check_field_notes.py"
    python3 "$tools/check_judge.py"
    python3 "$tools/check_lab_sandbox.py" --browser
    node "$tools/check_progress.js"
    python3 "$tools/check_progress_reader.py"
    python3 "$tools/check_sync_relay.py" --browser
    python3 "$tools/check_review_book.py"
    python3 "$tools/check_insights.py"
    python3 "$tools/check_step_labs.py"
    python3 "$tools/check_knowledge.py"
    python3 "$tools/check_systems.py"
    python3 "$tools/check_recommendations.py"
    python3 "$tools/check_lesson_editor.py"
    python3 "$tools/check_reform.py" --browser
    python3 "$tools/check_offline_reader.py"
    python3 "$tools/check_published_reader.py" ;;
  *) echo "Expected all, course, lectures, examples, projects or reader" >&2; exit 2 ;;
esac
