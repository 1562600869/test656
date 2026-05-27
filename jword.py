#!/usr/bin/env python3
import argparse
import json
import os
import random
import sys
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jword_data.json")
VALID_JLPT = {"N1", "N2", "N3", "N4", "N5"}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"words": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def validate_jlpt(level):
    level = level.upper()
    if level not in VALID_JLPT:
        print(f"错误: JLPT级别只能是 {', '.join(sorted(VALID_JLPT, reverse=True))}")
        sys.exit(1)
    return level


def cmd_add(args):
    args.jlpt = validate_jlpt(args.jlpt)
    data = load_data()
    word = args.word
    for w in data["words"]:
        if w["word"] == word:
            print(f"单词 '{word}' 已存在")
            return
    entry = {
        "word": word,
        "reading": args.reading or "",
        "meaning": args.meaning or "",
        "jlpt": args.jlpt,
        "example": args.example or "",
        "added_at": datetime.now().isoformat(),
        "quiz_count": 0,
        "correct_count": 0,
        "wrong_history": [],
    }
    data["words"].append(entry)
    save_data(data)
    print(f"已添加: {word} [{args.jlpt}]")


def cmd_quiz(args):
    if args.jlpt:
        args.jlpt = validate_jlpt(args.jlpt)
    data = load_data()
    candidates = data["words"]
    if args.jlpt:
        candidates = [w for w in candidates if w["jlpt"] == args.jlpt]
    if not candidates:
        print("没有可测试的单词")
        return
    random.shuffle(candidates)
    word = candidates[0]
    print(f"汉字: {word['word']}")
    if word["example"]:
        print(f"例句: {word['example']}")
    answer = input("请输入读音: ").strip()
    correct = answer == word["reading"].strip()
    word["quiz_count"] += 1
    if correct:
        word["correct_count"] += 1
        print("✓ 正确!")
    else:
        print(f"✗ 错误! 正确读音: {word['reading']}")
        word["wrong_history"].append(datetime.now().isoformat())
    save_data(data)


def cmd_list(args):
    if args.jlpt:
        args.jlpt = validate_jlpt(args.jlpt)
    data = load_data()
    words = data["words"]
    if args.jlpt:
        words = [w for w in words if w["jlpt"] == args.jlpt]
    if not words:
        print("没有找到单词")
        return
    print(f"{'汉字':<10} {'读音':<12} {'意思':<10} {'级别':<5} {'正确率':<8}")
    print("-" * 50)
    for w in words:
        if w["quiz_count"] > 0:
            rate = f"{w['correct_count'] / w['quiz_count'] * 100:.0f}%"
        else:
            rate = "-"
        print(f"{w['word']:<10} {w['reading']:<12} {w['meaning']:<10} {w['jlpt']:<5} {rate:<8}")


def cmd_stats(args):
    data = load_data()
    words = data["words"]
    if not words:
        print("还没有添加任何单词")
        return
    total_quiz = sum(w["quiz_count"] for w in words)
    total_correct = sum(w["correct_count"] for w in words)
    overall_rate = f"{total_correct / total_quiz * 100:.1f}%" if total_quiz > 0 else "-"
    print(f"总单词数: {len(words)}")
    print(f"总测试次数: {total_quiz}")
    print(f"总正确率: {overall_rate}")
    print()
    print(f"{'级别':<5} {'单词数':<8} {'测试次数':<10} {'正确率':<8}")
    print("-" * 35)
    for level in ["N5", "N4", "N3", "N2", "N1"]:
        level_words = [w for w in words if w["jlpt"] == level]
        if not level_words:
            continue
        lq = sum(w["quiz_count"] for w in level_words)
        lc = sum(w["correct_count"] for w in level_words)
        lr = f"{lc / lq * 100:.1f}%" if lq > 0 else "-"
        print(f"{level:<5} {len(level_words):<8} {lq:<10} {lr:<8}")


def cmd_review(args):
    data = load_data()
    words_with_errors = []
    for w in data["words"]:
        if w["wrong_history"]:
            last_wrong = w["wrong_history"][-1]
            words_with_errors.append((w, last_wrong))
    words_with_errors.sort(key=lambda x: x[1], reverse=True)
    top = words_with_errors[:20]
    if not top:
        print("还没有做错过的单词，继续保持！")
        return
    print(f"最近做错的 {len(top)} 个单词:")
    print()
    print(f"{'汉字':<10} {'读音':<12} {'意思':<10} {'级别':<5} {'错误次数':<8} {'最近错误时间'}")
    print("-" * 70)
    for w, last in top:
        wrong_count = len(w["wrong_history"])
        dt = last[:16]
        print(f"{w['word']:<10} {w['reading']:<12} {w['meaning']:<10} {w['jlpt']:<5} {wrong_count:<8} {dt}")


def main():
    parser = argparse.ArgumentParser(description="日语单词学习工具")
    subparsers = parser.add_subparsers(dest="command")

    p_add = subparsers.add_parser("add", help="添加单词")
    p_add.add_argument("word", help="汉字/单词")
    p_add.add_argument("--reading", help="读音（假名）")
    p_add.add_argument("--meaning", help="意思")
    p_add.add_argument("--jlpt", required=True, help="JLPT级别 N1-N5")
    p_add.add_argument("--example", help="例句")

    p_quiz = subparsers.add_parser("quiz", help="随机测试")
    p_quiz.add_argument("--jlpt", help="限定JLPT级别")

    p_list = subparsers.add_parser("list", help="列出单词")
    p_list.add_argument("--jlpt", help="限定JLPT级别")

    subparsers.add_parser("stats", help="学习统计")
    subparsers.add_parser("review", help="复习错词")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    commands = {
        "add": cmd_add,
        "quiz": cmd_quiz,
        "list": cmd_list,
        "stats": cmd_stats,
        "review": cmd_review,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
