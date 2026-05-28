#!/usr/bin/env python3
"""
mea_whatsapp.py — Real WhatsApp Bridge (AppleScript + Desktop App)
Sends meeting minutes directly via WhatsApp Desktop on macOS.

Usage:
    python3 mea_whatsapp.py                          # send latest minutes to active chat
    python3 mea_whatsapp.py --file minutes/foo.md     # send specific minutes
    python3 mea_whatsapp.py --chat "Bibi"             # send to specific contact
    python3 mea_whatsapp.py --watch                   # auto-send new minutes

How it works:
    1. Reads the latest meeting minutes
    2. Formats for WhatsApp (action items, decisions, flags)
    3. Opens WhatsApp Desktop via AppleScript
    4. Pastes into the chat and sends
    All local. No cloud API. No internet.
"""

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE = Path(__file__).parent
MINUTES_DIR = WORKSPACE / "minutes"
PROCESSED_DIR = MINUTES_DIR / "_sent"


def format_for_whatsapp(minutes_text: str, filename: str) -> str:
    """Extract key sections into a crisp WhatsApp message."""
    lines = minutes_text.split("\n")
    msg = []
    msg.append("📋 *Meeting Minutes*")

    in_action = False
    in_decision = False
    in_followup = False
    in_flags = False
    subject = ""
    actions = []
    decisions = []
    followups = []
    flags = []

    for line in lines:
        lower = line.strip().lower()

        # Detect sections
        if "action item" in lower or "action items" in lower:
            in_action = True
            continue
        if "decision" in lower and ("taken" in lower or ":" in lower):
            in_decision = True
            in_action = False
            continue
        if "follow-up" in lower or "follow up" in lower:
            in_followup = True
            in_decision = False
            in_action = False
            continue
        if "risk" in lower and "flag" in lower:
            in_flags = True
            in_followup = False
            in_action = False
            continue
        if "commitment" in lower:
            in_flags = False
            in_action = False
            continue
        if line.startswith("**") and "**" in line[2:10]:
            in_action = False
            in_decision = False
            in_followup = False
            in_flags = False

        clean = re.sub(r'\*\*|\|', '', line).strip('- \t')

        # Subject
        if "subject" in lower and ":" in lower and not subject:
            subject = clean.split(":", 1)[-1].strip()
            continue

        if in_action and clean and len(clean) > 5 and not clean.startswith('#') and not clean.startswith('|-'):
            actions.append(clean)
        if in_decision and clean and len(clean) > 5 and clean[0].isalpha():
            decisions.append(clean)
        if in_followup and clean and len(clean) > 5 and clean[0].isalpha():
            followups.append(clean)
        if in_flags and clean and len(clean) > 5 and clean[0].isalpha():
            flags.append(clean)

    if subject:
        msg.append(f"📌 _{subject}_")

    if actions:
        msg.append("")
        msg.append("*⚡ Actions:*")
        for a in actions[:8]:
            msg.append(f"  • {a}")

    if decisions:
        msg.append("")
        msg.append("*✅ Decisions:*")
        for d in decisions[:5]:
            msg.append(f"  • {d}")

    if followups:
        msg.append("")
        msg.append("*📅 Follow-up:*")
        for f in followups[:4]:
            msg.append(f"  • {f}")

    if flags and "none" not in " ".join(flags).lower():
        msg.append("")
        msg.append("*⚠️ Flagged:*")
        for f in flags[:2]:
            msg.append(f"  • {f}")

    msg.append("")
    msg.append("_Generated offline · MEA AI Second Brain_")
    return "\n".join(msg)


def applescript_escape(text: str) -> str:
    """Escape text for AppleScript string literal."""
    return text.replace('\\', '\\\\').replace('"', '\\"')


def send_via_whatsapp(message: str, chat_name: str = "") -> bool:
    """
    Send message via WhatsApp Desktop using AppleScript.
    Strategy: Activate WhatsApp → navigate to chat → paste → send.
    """
    safe_msg = applescript_escape(message)

    if chat_name:
        # Full flow: search for contact, open chat, paste, send
        script = f'''
        tell application "WhatsApp" to activate
        delay 0.8
        
        -- Search for contact
        tell application "System Events"
            tell process "WhatsApp"
                keystroke "f" using command down
                delay 0.5
                keystroke "{applescript_escape(chat_name)}"
                delay 1.0
                keystroke return
                delay 0.8
            end tell
        end tell
        
        -- Paste message
        tell application "System Events"
            tell process "WhatsApp"
                -- Click the message input field
                set frontmost to true
            end tell
        end tell
        
        -- Use clipboard to paste
        set the clipboard to "{safe_msg}"
        delay 0.3
        
        tell application "System Events"
            tell process "WhatsApp"
                keystroke "v" using command down
                delay 0.5
                keystroke return
            end tell
        end tell
        '''
    else:
        # Paste into whatever chat is active
        script = f'''
        tell application "WhatsApp" to activate
        delay 0.5
        
        set the clipboard to "{safe_msg}"
        delay 0.3
        
        tell application "System Events"
            tell process "WhatsApp"
                keystroke "v" using command down
                delay 0.5
                keystroke return
            end tell
        end tell
        '''

    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            print(f"  AppleScript error: {result.stderr.strip()}")
            return False
        return True
    except subprocess.TimeoutExpired:
        print("  ⚠️  AppleScript timed out")
        return False
    except Exception as e:
        print(f"  ⚠️  Error: {e}")
        return False


def copy_to_clipboard(text: str):
    proc = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
    proc.communicate(text.encode('utf-8'))


def process_minutes(filepath: Path, chat_name: str = "") -> str:
    """Read minutes, format, and send via WhatsApp."""
    print(f"  📋 {filepath.name}")
    text = filepath.read_text()
    msg = format_for_whatsapp(text, filepath.stem)

    # Always copy to clipboard as fallback
    copy_to_clipboard(msg)

    # Try AppleScript send
    success = send_via_whatsapp(msg, chat_name)
    if success:
        target = chat_name or "active chat"
        print(f"  ✅ Sent via WhatsApp → {target}")
    else:
        print(f"  💡 WhatsApp send failed. Message on clipboard — paste manually.")
        print(f"  Preview ({len(msg)} chars):")
        print(f"  {'─'*40}")
        print(msg[:500])
        print(f"  {'─'*40}")

    # Archive
    PROCESSED_DIR.mkdir(exist_ok=True)
    dest = PROCESSED_DIR / filepath.name
    if filepath != dest:
        filepath.rename(dest)

    return msg


def watch_folder(chat_name: str = ""):
    """Continuously watch for new minutes and send."""
    known = set()
    print(f"  👁️  Watching {MINUTES_DIR}")
    print(f"  New minutes → auto-send via WhatsApp Desktop\n")

    while True:
        try:
            current = set(MINUTES_DIR.glob("*.md"))
            new = current - known
            for f in sorted(new):
                if f.is_file():
                    process_minutes(f, chat_name)
            known = {f for f in current}
            time.sleep(3)
        except KeyboardInterrupt:
            print("\n  👋 Stopped.")
            break


def main():
    parser = argparse.ArgumentParser(description="WhatsApp Desktop bridge for MEA")
    parser.add_argument("--file", help="Specific minutes file to send")
    parser.add_argument("--chat", help="WhatsApp contact name to send to")
    parser.add_argument("--watch", action="store_true", help="Watch for new minutes")
    args = parser.parse_args()

    # Verify WhatsApp Desktop
    if not Path("/Applications/WhatsApp.app").exists():
        print("  ⚠️  WhatsApp Desktop not found in /Applications")
        print("  Will copy to clipboard instead. Install WhatsApp Desktop for full bridge.")

    if args.file:
        process_minutes(Path(args.file), args.chat or "")
        return

    if args.watch:
        watch_folder(args.chat or "")
        return

    # Default: send latest minutes
    files = sorted(MINUTES_DIR.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    if files:
        process_minutes(files[0], args.chat or "")
    else:
        print("  No minutes found in", MINUTES_DIR)


if __name__ == "__main__":
    main()
