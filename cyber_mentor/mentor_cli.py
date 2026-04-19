#!/usr/bin/env python3
"""
Cyber Mentor CLI (Hinglish) - Termux friendly.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

DATA_FILE = Path("cyber_mentor_progress.json")

WEEK_PLAN = {
    1: "Computer & Internet Basics",
    2: "Linux Basics",
    3: "Python Basics",
    4: "Cybersecurity Fundamentals",
    5: "Malware & Phishing Defense",
    6: "Networking + Security Tools",
    7: "Python for Security Automation",
    8: "Secure Coding Basics",
    9: "Web Security Intro (Defensive)",
    10: "Ethical Hacking Methodology (Legal)",
    11: "Blue Team Basics",
    12: "Capstone Project",
}

LESSON_1 = {
    "title": "Lesson 1: Computer + OS + Internet Foundation",
    "concepts": [
        "OS manager hota hai jo hardware aur software ko control karta hai.",
        "IP address network pe device ka address hota hai.",
        "DNS website naam ko IP me convert karta hai.",
        "HTTP insecure hota hai, HTTPS encrypted hota hai.",
        "Port ko building ke alag gates jaise samjho (80, 443, 22).",
    ],
    "hands_on": [
        "Apne phone/termux me OS version note karo.",
        "Command run karo: uname -a",
        "Command run karo: ip a (ya ifconfig agar available ho)",
        "Ek http site aur ek https site open karke difference likho.",
    ],
    "mini_project": "1-page 'My Digital Environment Map' banao: devices, accounts, risks.",
    "quiz": [
        "OS ka main role kya hai?",
        "DNS ko simple example se explain karo.",
        "HTTP vs HTTPS me major farq kya hai?",
        "Port number ko real-life analogy se samjhao.",
        "Ek common beginner security mistake batao.",
    ],
}


def load_progress() -> dict:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {
        "name": "Learner",
        "level": 1,
        "scores": [],
        "completed_weeks": [],
        "last_updated": None,
    }


def save_progress(data: dict) -> None:
    data["last_updated"] = datetime.now(timezone.utc).isoformat()
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def show_plan() -> None:
    print("\n=== 12 Week Cybersecurity Roadmap (Hinglish) ===")
    for week, topic in WEEK_PLAN.items():
        print(f"Week {week}: {topic}")


def show_lesson_1() -> None:
    print(f"\n=== {LESSON_1['title']} ===")
    print("\nConcepts:")
    for i, item in enumerate(LESSON_1["concepts"], 1):
        print(f"{i}. {item}")

    print("\nHands-on Tasks:")
    for i, item in enumerate(LESSON_1["hands_on"], 1):
        print(f"{i}. {item}")

    print(f"\nMini Project:\n- {LESSON_1['mini_project']}")

    print("\nQuiz:")
    for i, q in enumerate(LESSON_1["quiz"], 1):
        print(f"Q{i}. {q}")


def update_score(progress: dict) -> None:
    print("\nScore Entry (0-100)")
    try:
        concept = int(input("Concept clarity score: ").strip())
        hands_on = int(input("Hands-on completion score: ").strip())
        quiz = int(input("Quiz score: ").strip())
        mindset = int(input("Security mindset score: ").strip())
    except ValueError:
        print("Invalid input. Numbers only.")
        return

    if not all(0 <= x <= 100 for x in [concept, hands_on, quiz, mindset]):
        print("Score 0 se 100 ke beech hona chahiye.")
        return

    total = round((concept * 0.30) + (hands_on * 0.30) + (quiz * 0.20) + (mindset * 0.20), 2)
    progress["scores"].append(
        {
            "concept": concept,
            "hands_on": hands_on,
            "quiz": quiz,
            "mindset": mindset,
            "weighted_total": total,
        }
    )

    if total <= 50:
        status = "Repeat basics + more practice"
    elif total <= 75:
        status = "Moderate difficulty unlocked"
    else:
        status = "Advanced scenarios unlocked"
        progress["level"] += 1

    print(f"\nTotal score: {total}")
    print(f"Mentor verdict: {status}")
    save_progress(progress)


def mark_week_done(progress: dict) -> None:
    try:
        week = int(input("Kaunsa week complete hua? (1-12): ").strip())
    except ValueError:
        print("Week number galat hai.")
        return

    if week not in WEEK_PLAN:
        print("Week number 1-12 ke beech hona chahiye.")
        return

    if week not in progress["completed_weeks"]:
        progress["completed_weeks"].append(week)
        progress["completed_weeks"].sort()
        save_progress(progress)
        print(f"Week {week} marked complete ✅")
    else:
        print("Ye week pehle se complete marked hai.")


def show_progress(progress: dict) -> None:
    print("\n=== Progress Tracker ===")
    print(f"Learner: {progress.get('name', 'Learner')}")
    print(f"Current Level: {progress.get('level', 1)}")
    print(f"Completed Weeks: {progress.get('completed_weeks', []) or 'None yet'}")

    scores = progress.get("scores", [])
    if scores:
        avg = round(sum(s["weighted_total"] for s in scores) / len(scores), 2)
        print(f"Average Weighted Score: {avg}")
        print(f"Last Score: {scores[-1]['weighted_total']}")
    else:
        print("Scores: Not recorded yet")

    print(f"Last Updated (UTC): {progress.get('last_updated')}")


def set_name(progress: dict) -> None:
    name = input("Apna naam daalo: ").strip()
    if name:
        progress["name"] = name
        save_progress(progress)
        print(f"Welcome, {name}! 🎯")


def main() -> None:
    progress = load_progress()

    print("\n🔐 Cyber Mentor CLI (Hinglish) - Beginner to Advanced")
    print("Legal learning only: defensive cybersecurity, safe labs, no illegal hacking.\n")

    while True:
        print(
            "\nMenu:\n"
            "1) Set learner name\n"
            "2) Show 12-week roadmap\n"
            "3) Show Lesson 1 (Concept + Tasks + Quiz)\n"
            "4) Enter progress score\n"
            "5) Mark week complete\n"
            "6) Show progress tracker\n"
            "7) Exit\n"
        )

        choice = input("Select option (1-7): ").strip()

        if choice == "1":
            set_name(progress)
        elif choice == "2":
            show_plan()
        elif choice == "3":
            show_lesson_1()
        elif choice == "4":
            update_score(progress)
        elif choice == "5":
            mark_week_done(progress)
        elif choice == "6":
            show_progress(progress)
        elif choice == "7":
            print("Keep learning safely. Bye! 👋")
            break
        else:
            print("Invalid option. 1-7 choose karo.")


if __name__ == "__main__":
    main()
