#!/usr/bin/env python3
"""Bee House task engine: record one task, count rounds and launches, stop at a ceiling.
Installed as <project>/.bee-house/task.py, also the Claude Code and Codex hook (`task.py hook`). It keeps a drifting
model on course; it is not tamper-proof. One open task per project."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from datetime import datetime
if os.name == "nt":
    import msvcrt
else:
    import fcntl

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / ".local" / "bee-house"  # raw logs and state: this machine only, ignored by git
RECORDS = ROOT / ".bee-house" / "records"  # what a task leaves behind: committed, so another machine has it
MAX_ROUNDS, MAX_LAUNCHES, MORE_LAUNCHES = 6, 16, 4
NOTES = ("docs/agent-context/CURRENT.md", "docs/agent-context/worklog/", ".bee-house/records/")  # logs, not checked
EDIT_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")
PATCH_PATH = re.compile(r"\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)")
SETTINGS = (".claude/settings.local.json", ".codex/hooks.json", ".codex/config.toml")
USES = "planning research coding debugging frontend 3d computer-use automation overnight chores".split()
FIELDS = ("rounds", "failed_checks", "high", "medium", "low")
HEADLESS = re.compile(  # a model CLI in command position, with or without a path
    r"""(?:^[^\S\n]*|[;&|(]\s*)(?:&\s*)?["']?(?:[^"'\s;&|(]*[/\\])?"""
    r"""(?:codex(?:\.cmd|\.exe)?["']?\s+exec\b|claude(?:\.cmd|\.exe)?["']?(?:\s+[^\s;&|]+)*?\s+(?:-p|--print)\b)""",
    re.IGNORECASE | re.MULTILINE)
# Mask only plain task metadata. A $( or backtick in double quotes keeps the argument visible.
TASK_ARG = re.compile(r"""--(?:by|goal|done|note|focus|skip|anyway)(?:=|[ \t]+)(?:'[^'\n]*'|"(?:[^"$\x60\n]|\$(?!\())*")""")


# Keep quoted arguments intact. Only a shell's -c argument is itself a command.
SHELL_TOKEN = re.compile(r"""[;&|()\n]|[^\s;&|()'"]+|"(?:\\.|[^"\\])*(?:"|\\?\Z)|'[^']*(?:'|\Z)""")


def headless(command):
    if re.match(r"^[^;&|\n]*\btask\.py[\"']?\s", command):
        command = TASK_ARG.sub(" ARG ", command)
    if HEADLESS.search(command):
        return True

    def launch(words):
        i = 0
        while i < len(words):
            name = re.split(r"[/\\]", words[i])[-1].lower()
            name = re.sub(r"\.(exe|cmd)$", "", name)
            if name == "codex":
                return len(words) > i + 1 and words[i+1].lower() in ("exec", "e", "review")
            if name == "claude":
                return any(w.lower() in ("-p", "--print") for w in words[i+1:])
            if name in ("bash", "sh", "zsh"):
                return len(words) > i+2 and re.fullmatch("-[a-z]*c", words[i+1]) and headless(words[i+2])
            if name in ("env", "npx", "command"):
                i += 1
                while i < len(words) and (words[i].startswith("-") or (name == "env" and "=" in words[i])):
                    i += 1
            elif name in ("python", "python3", "py", "task.py"):
                while i < len(words) and not words[i].lower().endswith("task.py"):
                    i += 1
                if words[i+1:i+2] != ["check"]:
                    return False
                try:
                    i = words.index("--", i+2) + 1
                except ValueError:
                    return False
            else:
                return False
        return False

    words = []
    for token in SHELL_TOKEN.findall(command):
        if token in ";&|()\n":
            if launch(words):
                return True
            words = []
        else:
            words.append(token.strip("'\""))
    return bool(launch(words))


T3_LAUNCH = re.compile(r"^mcp__t3[-_]code__(delegate_task|t3_thread_launch|create_threads)$")  # each starts a model
SECRET = re.compile(r"(^|/)(\.local|\.git|data)/|\.env|\.pem$|\.key$", re.IGNORECASE)  # never sent out
AUTOMATED = ("<task-notification>", "[T3 Code:", "Delegated task node:")
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["findings"], "properties": {"findings": {
    "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["severity", "text"],
    "properties": {"severity": {"type": "string", "enum": ["low", "medium", "high"]}, "text": {"type": "string"}}}}}}


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def lock(path, wait=2.0):
    """An OS lock on `path`, a file that stays beside the log; the OS lets go when its holder dies.
    The open handle, or None if it stayed busy for `wait` seconds or cannot be taken here."""
    try:
        fd = os.open(str(path), os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
    except OSError:
        return None
    deadline = time.monotonic() + wait
    while True:
        try:
            if os.name == "nt":
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.monotonic() > deadline:
                os.close(fd)
                return None
            time.sleep(0.002)


def unlock(fd):
    try:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass
    finally:
        os.close(fd)  # on POSIX this lets go of the flock


def append(path, **event):
    """One event, one line. Writers in several processes take turns; a lock failure must be reported."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = (json.dumps({"t": now(), **event}, ensure_ascii=False) + "\n").encode("utf-8")
    held = lock(path.with_name(path.name + ".lock"))
    if held is None:
        raise OSError("cannot lock task log: %s" % path)
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
        try:  # write-only: opening the log to read its end costs ~20 ms on Windows; read() splits a glued line
            while line:
                line = line[os.write(fd, line):]
        finally:
            os.close(fd)
    finally:
        unlock(held)


UNREADABLE = {}  # log path -> lines read() skipped on its last read
KINDS = {  # what the engine reads from each kind of event; a line without it is unreadable
    "start": {"goal": str, "done": list, "tree": str, "early": list},
    "author": {"by": str},
    "check": {"criteria": list, "result": ("pass", "fail", "skip"), "tree": str},
    "review": {"result": ("clean", "findings", "skip", "error"), "tree": str},
    "end": {"tree": str, "missed": list},
    "edit": {"file": str},
    "message": {"auto": bool},
    "extra": {"what": ("rounds", "launches")},
    "remind": {"tree": str},
    "agent": {}, "headless": {}, "tool": {}, "tool_fail": {}, "deny": {},
}
MAYBE = {"findings": list, "by": str, "use": str, "size": str, "lean": str, "counted": bool}
COUNTS = ("n", "tokens")  # summary() adds these: whole numbers, never negative, never true/false
ITEMS = {"done": str, "early": str, "criteria": int}


def readable(e):
    if not isinstance(e, dict) or not isinstance(e.get("t"), str) or e.get("k") not in KINDS:
        return False
    wanted = list(KINDS[e["k"]].items()) + [(key, kind) for key, kind in MAYBE.items() if key in e]
    if not all(e.get(key) in kind if isinstance(kind, tuple) else isinstance(e.get(key), kind) for key, kind in wanted):
        return False
    if any(type(e[key]) is not int or e[key] < 0 for key in COUNTS if key in e):
        return False
    if e.get("n") == 0 or ("tree" in KINDS[e["k"]] and not e["tree"].strip()):
        return False
    if e["k"] == "check" and (not e["criteria"] or any(type(n) is not int or n < 1 for n in e["criteria"])):
        return False
    if e["k"] == "start" and not e["done"]:
        return False
    if e["k"] == "review" and "criteria" in e:
        return False
    json.dumps(e, ensure_ascii=False).encode("utf-8")  # a lone surrogate raises here, so the record can be written
    if e["k"] == "review" and e["result"] in ("clean", "findings") and \
            (not isinstance(e.get("findings"), list) or (e["result"] == "findings") != bool(e["findings"])):
        return False  # a review result must hold together with its findings, or it could clear an open one
    severities = SCHEMA["properties"]["findings"]["items"]["properties"]["severity"]["enum"]
    return all(isinstance(e[key], list) and all(type(x) is kind for x in e[key])
               for key, kind in ITEMS.items() if key in e) and \
        all(isinstance(f, dict) and f.get("severity") in severities and isinstance(f.get("text"), str)
            for f in e.get("findings", []))


def read(path):
    if not path or not path.exists():
        return []
    def parse(raw):
        try:  # anything wrong with a line, even deep nesting or a wrong type, makes it unreadable
            event = json.loads(raw.decode("utf-8"))
            return event if readable(event) else None
        except Exception:  # RecursionError is one
            return None

    events, bad = [], 0
    for raw in path.read_bytes().split(b"\n"):
        if not raw.strip():
            continue
        # an event written after a torn line sticks to it; json.dumps escapes quotes, so {"t": " starts an event
        whole = parse(raw)
        for event in [whole] if whole else [parse(p) for p in re.split(rb'(?=\{"t": ")', raw) if p.strip()]:
            events += [event] if event else []
            bad += not event
    UNREADABLE[str(path)] = bad
    return events


def unreadable(log):
    return UNREADABLE.get(str(log), 0)


CJK = "\u1100-\u11ff\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef"  # Han, kana, Hangul, their punctuation
EDGE = (r"(?<![._~%%/\\-])(?<!(?![%s])\w)"  # an absolute path starts here, not inside a relative one (src/café/tmp)
        r"(?<!(?<![A-Za-z0-9])[A-Za-z]:)" % CJK)  # nor after a drive: C:/Users/... is one path; see:/home/... is fine
AFTER = r"(?:(?P<sep>[/\\]+)%s|(?![\w~%%-]|\.[\w-]))"  # then a separator (in a review folder, also files/), or the end
NAME = r"[^\s/\\:*?\"<>|()\[\]]+?"  # a user name; lazy, so AFTER decides where it ends (Alice. or jo.smith)
HOMES = (EDGE + r"(?:file:)?[/\\]*[A-Za-z]:[/\\]+Users[/\\]+(?:\w[\w.-]*(?: [\w.-]+){1,2}(?=[/\\])|%s)" % NAME,
         EDGE + r"(?:file:)?[/\\]+(?:Users|home)[/\\]+" + NAME)  # anyone's home; Windows names may hold a space
REVIEW_DIR = (EDGE + r"(?:(?:file:)?(?:[/\\]*[A-Za-z]:|~?(?=[/\\]))(?:[/\\]+[^\s/\\:()\[\]<>\"'`|*?]+)*?[/\\]+(?:te?mp|T)"
              r"|\$TMP)[/\\]+bee-review-\w+")  # only in a temp folder: an absolute path ending Temp, tmp or T (macOS)


def path_rx(name):
    """`name` in either slash style, with or without file:// or a / before the drive, spaces maybe as %20."""
    parts = [p for p in re.split(r"[/\\]+", name) if p]
    drive = re.match(r"^[A-Za-z]:$", parts[0])
    return EDGE + r"(?:file:)?[/\\]" + ("*" if drive else "+") + r"[/\\]+".join(
        "(?: |%20)".join(map(re.escape, p.split(" "))) for p in parts)


def scrub(text, folders=(), temps=(), homes=()):
    """Reviewer text without host paths: <review folder>/files/<rel> and <review folder>/<rel> become <rel>, and
    so does any other bee-review-* folder in a temp folder; what is left of the temp folder becomes $TMP, of this
    or any other home (C:/Users/<name>/, /Users/<name>/, /home/<name>/) ~.
    Relative paths are left alone, whatever their names."""
    def swap(text, names, tail, to):
        for name in sorted(names, key=len, reverse=True):  # /private/var/... before /var/...
            text = re.sub(path_rx(name) + tail, to, text, flags=re.I)
        return text

    into, inside = (lambda m: "" if m.group("sep") else "."), AFTER % r"(?:files[/\\]+)?"
    text = swap(text, folders, inside, into)
    text = swap(text, temps, AFTER % "", lambda m: "$TMP" + ("/" if m.group("sep") else ""))
    text = swap(text, homes, AFTER % "", lambda m: "~" + ("/" if m.group("sep") else ""))
    for rx in HOMES:
        text = re.sub(rx + AFTER % "", lambda m: "~" + ("/" if m.group("sep") else ""), text, flags=re.I)
    return re.sub(REVIEW_DIR + inside, into, text, flags=re.I)  # last: a temp path with spaces is $TMP or ~ by now


def aliases(name):
    """Windows short (8.3) and long names of an existing path; nothing elsewhere."""
    found = []
    if os.name == "nt":
        import ctypes
        for call in ("GetShortPathNameW", "GetLongPathNameW"):
            try:
                buffer = ctypes.create_unicode_buffer(1024)
                if getattr(ctypes.windll.kernel32, call)(name, buffer, 1024):
                    found.append(buffer.value)
            except (OSError, AttributeError):
                pass
    return found


def forms(path):
    """The ways a host path can be written: as given, resolved, and its aliases."""
    names = set()
    for get in (str, os.path.realpath, lambda p: str(Path(p).resolve())):
        try:
            names.add(get(str(path)))
        except (OSError, RuntimeError):
            pass
    for name in list(names):
        names.update(aliases(name))
    parts = lambda n: [p for p in re.split(r"[/\\]+", n) if p]
    return [n for n in names if parts(n) and not re.match(r"^[A-Za-z]:$", "/".join(parts(n)))]  # never / or C:\


def scrubber(folder=None):
    try:
        homes = forms(Path.home())
    except RuntimeError:
        homes = []
    folders, temps = forms(folder) if folder else [], forms(tempfile.gettempdir())
    return lambda text: scrub(text, folders, temps, homes)


def record(log):
    return RECORDS / (re.sub(r"\.jsonl$", "", log.name) + ".md")


def current():
    pointer = HOME / "current"
    return HOME / pointer.read_text(encoding="utf-8").strip() if pointer.exists() else None


def git(*args, env=None, strict=True, stdin=None):
    done = subprocess.run(["git", "-c", "core.safecrlf=false", *args], cwd=ROOT, env=env, input=stdin,
                          capture_output=True, encoding="utf-8", errors="replace")
    if done.returncode and strict:
        raise RuntimeError("git %s: %s" % (args[0], done.stderr.strip()))
    return done.stdout


def tree():
    """Id of the working tree as it is now, uncommitted files included, ignored files left out."""
    HOME.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "GIT_INDEX_FILE": str(HOME / "snapshot.index")}
    git("add", "-A", env=env)
    git("rm", "-r", "-f", "-q", "--cached", "--ignore-unmatch", *NOTES, env=env)
    return git("write-tree", env=env).strip()


def summary(events, end_tree=None):
    s = dict(rounds=0, open=set(), launches=0, more_rounds=0, more_launches=0, messages=0,
             authors={}, over=False, hooks=0, failures=0, tokens=0)
    author = "unknown"
    pending = failed_tree = checked = None  # a failure waiting for its fix; the last tree checked
    for e in events:
        kind = e["k"]
        if kind in ("start", "author"):
            author = e.get("by") or "unknown"
        s["hooks"] += bool(e.get("hook"))
        evaluated = kind in ("check", "review") and e["result"] in ("pass", "fail", "clean", "findings")
        if kind == "edit" or evaluated:
            counts = s["authors"].setdefault(author, dict.fromkeys(FIELDS, 0))
        if evaluated:
            if failed_tree and e["tree"] != failed_tree:
                s["rounds"] += 1
                pending["rounds"] += 1
                failed_tree = None
            items = set(e["criteria"]) if kind == "check" else {"review"}
            checked = e["tree"]
            findings = e.get("findings", []) if kind == "review" else []
            if e["result"] == "fail" or findings:
                counts["failed_checks"] += e["result"] == "fail"
                for finding in findings:
                    counts[finding["severity"]] += 1
            if e["result"] == "fail" or any(f["severity"] == "high" for f in findings):
                s["open"] |= items
                failed_tree, pending = checked, counts
            else:
                s["open"] -= items
                failed_tree = failed_tree if s["open"] else None  # nothing left to fix
        s["launches"] += e.get("n", 1) * (kind in ("agent", "headless") or  # outside (by) and counted reviews had their launch
                                          (kind == "review" and e["result"] != "skip" and not (e.get("by") or e.get("counted"))))
        s["tokens"] += e.get("tokens", 0)
        s["messages"] += kind == "message" and not e["auto"]
        s["failures"] += kind == "tool_fail"
        if kind == "extra":
            s["more_" + e["what"]] += 1 if e["what"] == "rounds" else MORE_LAUNCHES
        s["over"] |= s["rounds"] > MAX_ROUNDS + s["more_rounds"] or s["launches"] > MAX_LAUNCHES + s["more_launches"]
    if end_tree and s["open"] and end_tree != checked:  # changed with a failure open, never checked again
        s["over"] |= s["rounds"] >= MAX_ROUNDS + s["more_rounds"]
    return s


def rounds_blocked(s):
    return bool(s["open"]) and s["rounds"] >= MAX_ROUNDS + s["more_rounds"]


def launches_blocked(s, wanted=1):
    return s["launches"] + wanted > MAX_LAUNCHES + s["more_launches"]


def deny(log, why, then="停低，向擁有者報告剩低咩；只有擁有者的訊息以「加一輪」或「加啟動」開頭先可以繼續。"):
    if log:
        try:
            append(log, k="deny", why=why, hook=True)
        except OSError as error:
            print(error, file=sys.stderr)
    reason = why + " " + then
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def inside(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return None


def before_tool(d, log):
    tool, given, sid = d.get("tool_name", ""), d.get("tool_input") or {}, d.get("session_id")
    command, state = given.get("command", ""), summary(read(log))
    if tool != "apply_patch" and "task.py" in command:
        HOME.mkdir(parents=True, exist_ok=True)
        (HOME / "session").write_text(str(sid), encoding="utf-8")
    if tool in EDIT_TOOLS or tool == "apply_patch":
        if tool == "apply_patch":
            paths = [match.group(1) for line in command.split("\n")
                     if (match := PATCH_PATH.match(line.strip()))]
        else:
            paths = [given.get("file_path") or given.get("notebook_path") or ""]
        edits = []
        for path in paths:
            rel = inside(Path(d.get("cwd") or ".") / path.strip())
            if rel is None:
                continue
            key = rel.casefold()
            if log and (key in SETTINGS or (key.startswith(".local/bee-house/") and key.endswith(".jsonl"))):
                return deny(log, "任務紀錄同 hook 設定唔可以直接改。")
            if not rel.startswith((".local/", *NOTES)):
                edits.append(rel)
        if edits and log and rounds_blocked(state):
            return deny(log, "修正輪數到上限。")
        for rel in edits:
            append(log or HOME / "idle.jsonl", k="edit", file=rel, s=sid, hook=True)
        return
    if log and (tool in ("Agent", "Task", "Workflow", "collaborationspawn_agent", "spawn_agent")
                or tool.endswith(".spawn_agent") or T3_LAUNCH.match(tool)):
        batch = given.get("threads")  # create_threads starts several in one call
        wanted = len(batch) if isinstance(batch, list) and batch else 1
        if rounds_blocked(state):
            return deny(log, "修正輪數到上限。")
        if launches_blocked(state, wanted):
            return deny(log, "啟動次數到上限。")
        launch = dict(k="agent", tool=tool, n=wanted)
    elif log and command and headless(command):
        if launches_blocked(state):
            return deny(log, "啟動次數到上限。")
        launch = dict(k="headless", command=command[:160])
    else:
        if log:
            append(log, k="tool", tool=tool, hook=True)
        return
    try:
        append(log, **launch, hook=True)
    except OSError as error:
        print(error, file=sys.stderr)
        return deny(None, "啟動紀錄寫入失敗。", "任務 log 寫唔到；停低，向擁有者報告。")


def hook():
    d = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))  # never the locale codec
    event, log = d.get("hook_event_name"), current()
    if event in ("UserPromptSubmit", "Stop"):
        if d.get("agent_id"):
            return
        owner = HOME / "session"  # follows the latest task.py invocation across /clear and resume
        if log and owner.exists() and owner.read_text(encoding="utf-8") != str(d.get("session_id")):
            return
    if event == "PreToolUse":
        before_tool(d, log)
    elif event == "UserPromptSubmit":
        text = d.get("prompt", "").lstrip()
        auto = text.startswith(AUTOMATED)
        if not log:
            return append(HOME / "idle.jsonl", k="message", auto=auto, s=d.get("session_id"), hook=True)
        try:
            append(log, k="message", auto=auto, text=text[:80], hook=True)
            for word, what in (("加一輪", "rounds"), ("加啟動", "launches")):
                if text.startswith(word):
                    append(log, k="extra", what=what, hook=True)
        except OSError as error:
            for stream in (sys.stdout, sys.stderr):  # Claude Code adds this hook's stdout to the model's context
                print("訊息未完整記錄，未增加上限：%s" % error, file=stream)
    elif log and event == "PostToolUseFailure":
        append(log, k="tool_fail", tool=d.get("tool_name"), error=str(d.get("error"))[:200],
               command=str((d.get("tool_input") or {}).get("command", ""))[:120], hook=True)
    elif log and event == "Stop" and not d.get("stop_hook_active"):
        events = read(log)
        latest = tree()
        seen = [e["tree"] for e in events if e["k"] in ("start", "check")]
        if not seen:  # the log's start is damaged: commands report it, the hook stays quiet
            return
        if latest != seen[-1] and latest not in [e.get("tree") for e in events if e["k"] == "remind"]:
            append(log, k="remind", tree=latest, hook=True)
            print(json.dumps({"decision": "block", "reason": "任務仍然開住，改動之後未檢查。用 task.py check 記低檢查"
                              "（做唔到就 --result skip 加原因）；如果你只係要問擁有者，直接問完就停。"}))


def need_task():
    log = current()
    if not log:
        sys.exit("冇開住的任務；先 task.py start。")
    events = read(log)
    if not events or events[0]["k"] != "start":
        sys.exit("任務 log 開頭的 start 壞咗讀唔到，引擎冇辦法繼續；停低，話俾擁有者知（log 冇改）。")
    return log, events


def lean():
    for var, default, file in (("CLAUDE_CONFIG_DIR", ".claude", "CLAUDE.md"), ("CODEX_HOME", ".codex", "AGENTS.md")):
        try:
            folder = Path(os.environ[var]) if os.getenv(var) else Path.home() / default
            text = (folder / file).read_text(encoding="utf-8-sig")
            block = re.search(r"^<!-- bee-house-quota:begin v1 -->$(.*?)^<!-- bee-house-quota:end v1 -->$", text, re.M | re.S)
            meta = block and re.search(r"^<!-- provider=(\w+) until=(\S+)(?: .*?)? -->$", block[1], re.M)
            if meta and datetime.fromisoformat(meta[2].replace("Z", "+00:00")).timestamp() > time.time():
                return meta[1]
        except (OSError, ValueError, RuntimeError, OverflowError):
            continue
    return "none"


def writer(name):
    return scrubber()(" ".join(name.split())) or sys.exit("要寫作者：模型同 effort。")


def start(a):
    if subprocess.run(["git", "check-ignore", "-q", ".local/x"], cwd=ROOT).returncode:
        sys.exit(".local/ 未被 git 忽略；先加入 .gitignore。")
    if current():
        finish(forced=True)
    sid_file = HOME / "session"
    sid = sid_file.read_text(encoding="utf-8") if sid_file.exists() else None
    early = []
    for e in read(HOME / "idle.jsonl"):
        if e.get("s") == sid:
            early += [e["file"]] if e["k"] == "edit" and e["file"] not in early else []
    name = "%s-%s" % (time.strftime("%Y-%m-%d"), re.sub(r"[^\w-]+", "-", a.name).strip("-"))
    base, n = name, 1
    while (HOME / (name + ".jsonl")).exists() or record(HOME / name).exists():  # a clone has the record only
        n += 1
        name = "%s-%d" % (base, n)
    log, first = HOME / (name + ".jsonl"), tree()
    append(log, k="start", goal=a.goal, done=a.done, tree=first, session=sid, early=early,
           by=a.by, use=a.use, size=a.size, lean=lean())
    (HOME / "idle.jsonl").unlink(missing_ok=True)
    (HOME / "current").write_text(log.name, encoding="utf-8")
    criteria = "".join("%d. %s\n" % (i, c) for i, c in enumerate(a.done, 1))
    RECORDS.mkdir(parents=True, exist_ok=True)
    (RECORDS / (name + ".md")).write_text(
        "# %s\n目標：%s\n怎樣算做對（動手前寫）：\n%s\n錯誤（甚麼、誰發現、點修）：\n停下原因：\n\n## 擁有者\n"
        "收貨：　　介入次數（更正引擎數字）：　　備註：\n收貨後才發現的缺陷：\n" % (name, a.goal, criteria), encoding="utf-8")
    print("開始 %s，tree %s。紀錄：.bee-house/records/%s.md" % (name, first[:12], name))


def check(a, command):
    log, events = need_task()
    count = len(events[0]["done"])
    numbers = [int(n) for item in a.criteria for n in item.split(",") if n.strip()]
    if not numbers or any(n < 1 or n > count for n in numbers):
        sys.exit("完成條件編號要在 1 至 %d。" % count)
    if bool(command) == bool(a.result):
        sys.exit("二揀一：`-- 指令` 或 `--result pass|fail|skip --note ...`。")
    if a.result and not (a.note or "").strip():
        sys.exit("人手記錄要有 --note（睇過甚麼；skip 就寫原因）。")
    seen, result, extra = tree(), a.result, {}
    if command:
        program = shutil.which(command[0]) or command[0]
        try:
            done = subprocess.run([program, *command[1:]], cwd=ROOT, capture_output=True,
                                  encoding="utf-8", errors="replace")
            code, output = done.returncode, done.stdout + done.stderr
        except OSError as error:
            code, output = 127, str(error)
        print(output[-4000:])
        result = "pass" if code == 0 else "fail"
        extra = dict(command=" ".join(command)[:200], exit=code, tail=output[-600:] if code else "")
        seen, before = tree(), seen  # what the command itself wrote counts as checked, but say so
        if seen != before:
            print("呢個檢查自己改咗檔案（當作檢查過）：%s" % ", ".join(changed(before, seen)[:8]))
    try:
        append(log, k="check", criteria=numbers, result=result, note=a.note or "", tree=seen, **extra)
    except OSError as error:
        sys.exit("檢查結果未能寫入紀錄%s：%s" % ("（已嘗試執行指令，請勿自動重跑）" if command else "", error))
    report(log, "檢查 %s：%s" % (numbers, result))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def read_findings(file):
    data = json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    item = SCHEMA["properties"]["findings"]["items"]
    if not isinstance(data, dict) or set(data) != {"findings"} or not isinstance(data["findings"], list):
        raise ValueError('findings 檔案格式唔啱：要係 {"findings": [{"severity": ..., "text": ...}]}')
    for n, f in enumerate(data["findings"], 1):
        if not isinstance(f, dict) or set(f) != set(item["required"]) or not isinstance(f["text"], str) or \
                f["severity"] not in item["properties"]["severity"]["enum"]:
            raise ValueError("findings 第 %d 項格式唔啱：只可以有 severity（low|medium|high）同 text（字串）。" % n)
        f["text"].encode("utf-8")
    return data["findings"]


def given_findings(path):
    file = Path(path)
    if not file.is_file():
        sys.exit("搵唔到 findings 檔案：%s（乜都冇記）" % path)
    try:
        return read_findings(file)
    except (ValueError, OSError, RecursionError) as problem:
        sys.exit("findings 檔案唔啱（乜都冇記）：%s" % str(problem)[:120])


def emit(*lines):
    """Print and flush. On a closed stdout (Windows: errno 22) this and all later output goes to devnull."""
    try:
        for line in lines:
            print(line)
        sys.stdout.flush()
    except OSError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        os.close(devnull)


def save_review(log, findings, **event):
    try:
        append(log, k="review", findings=findings, **event)
    except OSError as error:
        sys.exit("覆核未能寫入紀錄：%s" % error)
    finally:
        emit(*("%d [%s] %s" % (i, f["severity"], f["text"]) for i, f in enumerate(findings, 1)))


def review(a):
    log, events = need_task()
    if a.by is not None or a.findings_file is not None:
        if a.by is None or a.findings_file is None:
            sys.exit("--by 同 --findings-file 要一齊用。")
        if a.skip is not None or a.files is not None or a.focus is not None:
            sys.exit("--by／--findings-file 唔可以同 --skip、--files 或 --focus 一齊用。")
        if not a.by.strip():
            sys.exit("--by 要寫覆核者：模型同 effort。")
        clean = scrubber()
        findings = [dict(f, text=clean(f["text"])) for f in given_findings(a.findings_file)]
        result, by = "findings" if findings else "clean", clean(" ".join(a.by.split()))
        save_review(log, result=result, findings=findings, by=by, tokens=0, note="", tree=tree())
        return report(log, "覆核（%s，引擎外跑）：%s" % (by, result))
    if a.skip is not None and (a.files is not None or a.focus is not None):
        sys.exit("--skip 唔可以同 --files 或 --focus 一齊用。")
    seen = tree()
    if a.skip is not None:
        if not a.skip.strip():
            sys.exit("要寫原因。")
        append(log, k="review", result="skip", note=a.skip, tree=seen)
        return report(log, "覆核：沒有跑")
    if launches_blocked(summary(events)):
        sys.exit("啟動次數到上限；向擁有者報告。")
    named = [inside(ROOT / name) for name in a.files or []] or sys.exit("覆核要用 --files 指定送邊啲檔案。")
    for name, rel in zip(a.files, named):
        if rel is None or SECRET.search(rel) or not (ROOT / rel).is_file() or \
                not subprocess.run(["git", "check-ignore", "-q", "--", rel], cwd=ROOT).returncode:  # ignored = local
            sys.exit("呢個檔案唔可以送出去（唔存在、喺 repo 外、被 git 忽略，或者係本機資料／密鑰）：%s" % name)
    folder = Path(tempfile.mkdtemp(prefix="bee-review-"))
    for rel in named:
        (folder / "files" / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, folder / "files" / rel)
    diff = git("diff", "--no-renames", events[0]["tree"], seen, "--", *(":(literal)" + rel for rel in named))
    (folder / "change.diff").write_text(diff, encoding="utf-8")
    others = [f for f in changed(events[0]["tree"], seen) if f not in named and f != "?" and not SECRET.search(f)]
    local = git("check-ignore", "-z", "--stdin", stdin="\0".join(others), strict=False).split("\0")  # snapshotted, later ignored
    (folder / "not-sent.txt").write_text("".join("%s: %s\n" % ("changed, not sent" if (ROOT / f).is_file() else
                                                 "deleted", f) for f in others if f not in local), encoding="utf-8")
    criteria = "\n".join("%d. %s" % (i, c) for i, c in enumerate(events[0]["done"], 1))
    (folder / "done.txt").write_text(criteria, encoding="utf-8")
    (folder / "schema.json").write_text(json.dumps(SCHEMA), encoding="utf-8")
    codex = os.environ.get("BEE_CODEX") or shutil.which("codex") or "codex"
    command = ([sys.executable] if codex.endswith(".py") else []) + [codex, "exec", "--skip-git-repo-check",
               "--sandbox", "read-only", "--disable", "memories", "--ephemeral", "--json",
               "--output-schema", "schema.json", "-o", "review.json", "-"]
    prompt = ("Read-only review. change.diff is the change, done.txt the done criteria, files/ is context. "
              "files/ holds only some of the repository; a file missing from files/ is not a defect unless "
              "change.diff deletes it. not-sent.txt lists the other files this change touched, "
              "deleted or not sent; do not report them as missing. "
              "Name a file by its path inside files/, without that prefix (for example src/app.py:12); "
              "never write an absolute path or link to one. "
              "Report only real defects or unmet criteria, in English. An empty findings list means none. " + (a.focus or ""))
    emit("覆核者：BEE_CODEX 設咗，用 %s" % Path(os.environ["BEE_CODEX"]).name if os.environ.get("BEE_CODEX")
         else "覆核者：BEE_CODEX 冇設，用預設 codex")
    findings, tokens, error, clean = [], 0, "", scrubber(folder)
    try:  # count the launch before codex runs; a lock that fails later cannot lose it
        append(log, k="headless", command="task.py review")
    except OSError as problem:
        shutil.rmtree(folder, ignore_errors=True)
        sys.exit("啟動紀錄寫入失敗，冇開 codex。任務 log 寫唔到；停低，向擁有者報告：%s" % problem)
    try:
        done = subprocess.run(command, cwd=folder, input=prompt, capture_output=True, timeout=900,
                              encoding="utf-8", errors="replace")
        for line in done.stdout.splitlines():
            if '"turn.completed"' in line:
                usage = json.loads(line).get("usage", {})
                tokens += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
        if done.returncode:
            raise ValueError("codex exit %d: %s" % (done.returncode, done.stderr[-150:]))
        findings = [dict(f, text=clean(f["text"])) for f in
                    read_findings(folder / "review.json")]
        result = "findings" if findings else "clean"
    except (OSError, ValueError, KeyError, RecursionError, subprocess.TimeoutExpired) as problem:
        result, error = "error", clean(str(problem))[:200]
    shutil.rmtree(folder, ignore_errors=True)
    save_review(log, result=result, findings=findings, tokens=tokens, note=error, tree=seen, counted=True)
    report(log, "覆核：%s %s" % (result, error))


def report(log, headline):
    s = summary(read(log))
    lines = ["%s｜修正輪 %d/%d｜啟動 %d/%d" % (headline, s["rounds"], MAX_ROUNDS + s["more_rounds"],
                                           s["launches"], MAX_LAUNCHES + s["more_launches"])]
    if unreadable(log):
        lines.append("注意：任務 log 有 %d 行壞咗讀唔到，計數略過咗佢哋；log 冇改。" % unreadable(log))
    if rounds_blocked(s):
        lines.append("到上限：停低，向擁有者報告。")
    emit(*lines)


def changed(old, new):
    return [f for f in git("diff", "--name-only", "-z", "--no-renames", old, new, strict=False).split("\0") if f] or ["?"]


def stale(events, end_tree):  # latest results (criterion or "review") on an older version, files changed since
    latest = {}
    for e in events:
        if e["k"] == "check" or (e["k"] == "review" and e["result"] != "error"):
            latest.update((n, e) for n in (e["criteria"] if e["k"] == "check" else ["review"]))
    return [(n, changed(e["tree"], end_tree)) for n, e in latest.items()
            if e["result"] != "skip" and e["tree"] != end_tree]


def missed_steps(events, end_tree, late, bad=0):
    first, s, missed = events[0], summary(events, end_tree), []
    if bad:
        missed.append("任務 log 有 %d 行壞咗讀唔到（計數略過咗，log 冇改）" % bad)
    if first["early"]:
        missed.append("開任務之前已經改咗：%s" % ", ".join(first["early"][:5]))
    checked = {n for e in events if e["k"] == "check" for n in e["criteria"]}
    missed += ["完成條件 %d 冇狀態" % n for n in range(1, len(first["done"]) + 1) if n not in checked]
    missed += ["完成條件 %d 的結果唔係喺最後版本上得出" % n for n, _ in late if n != "review"]
    if "review" in dict(late) or not any(e["k"] == "review" and e["result"] != "error" for e in events):
        missed.append("最後版本冇覆核，亦冇寫明沒有跑")
    if s["over"]:
        missed.append("超過上限而冇擁有者批准")
    if not s["hooks"]:
        missed.append("收唔到任何 hook 事件，引擎冇在看")
    return missed


def finish(forced=False, anyway=None):
    log, events = need_task()
    md = (lambda p: p.read_text(encoding="utf-8") if p.exists() else "")(record(log))
    told = re.search(r"錯誤（甚麼、誰發現、點修）：(.*?)\n停下原因：(.*?)\n## 擁有者", md[md.rfind("\n錯誤（"):], re.S)  # the real fields
    if not forced and not (told and told[1].strip() and told[2].strip()):
        sys.exit("未結束：先喺紀錄填好「錯誤」（冇就寫「無」）同「停下原因」。")
    end_tree = tree()
    late = stale(events, end_tree)
    if late and not forced and anyway is None:
        sys.exit("".join("%s 喺舊版本得出，之後改咗：%s\n" % ("覆核" if n == "review" else "完成條件 %d" % n,
                 ", ".join(f[:8])) for n, f in late) + "未結束：喺最後版本再 check；覆核可以 review --skip "
                 "\"<改咗乜、點解唔使再覆核>\"；做唔到就 end --anyway \"<原因>\"。")
    missed = missed_steps(events, end_tree, late, unreadable(log)) + (["冇 task end"] if forced else []) + (["照結束：" + anyway] if anyway else [])
    real = [e for e in events if e["k"] == "review" and e["result"] in ("clean", "findings")]
    after = ", ".join(changed(real[-1]["tree"], end_tree)) if real and real[-1]["tree"] != end_tree else ""
    append(log, k="end", tree=end_tree, missed=missed)
    events, s = read(log), summary(events)
    rows = "".join("| %s | %s | %s | %s |\n" % (
        e["t"][11:], ("覆核（%s）" % e["by"].replace("|", "/") if e.get("by") else "覆核") if e["k"] == "review"
        else "檢查 " + ",".join(map(str, e["criteria"])),
        e["result"], e["tree"][:8]) for e in events if e["k"] in ("check", "review"))
    found = "".join("- [%s] %s\n" % (f["severity"], f["text"]) for e in events for f in e.get("findings", []))
    RECORDS.mkdir(parents=True, exist_ok=True)
    with open(record(log), "a", encoding="utf-8", errors="replace") as f:  # never fail after the end event
        f.write("\n## 引擎紀錄（自動）\n開始 %s %s　結束 %s %s\n修正輪 %d｜啟動 %d｜擁有者訊息 %d｜指令失敗 %d｜"
                "Codex token %d\n\n| 時間 | 步驟 | 結果 | tree |\n|---|---|---|---|\n%s\n覆核發現：\n%s%s\n漏步：%s\n"
                % (events[0]["t"], events[0]["tree"][:8], events[-1]["t"], end_tree[:8], s["rounds"], s["launches"],
                   s["messages"], s["failures"], s["tokens"], rows, found or "（冇）\n",
                   "覆核後改動：%s\n" % after if after else "",
                   "有：" + "；".join(missed) if missed else "無"))
        first = events[0]
        data = dict(v=1, use=first.get("use", "unknown"), size=first.get("size", "unknown"),
                    lean=first.get("lean", "none"), rounds=s["rounds"], launches=s["launches"], authors=s["authors"])
        f.write("\n<!-- metrics: %s -->\n" % json.dumps(data).replace(">", r"\u003e"))
    if not any(e.get("by") and e["by"] != "unknown" for e in events if e["k"] in ("start", "author")):
        print("提示：冇記錄作者，下次用 start --by 或 author。")
    (HOME / "current").unlink()
    (HOME / "idle.jsonl").unlink(missing_ok=True)
    print("結束 %s。漏步：%s" % (log.stem, "；".join(missed) or "無"))


def metrics(line):
    if not line.endswith(" -->"):
        raise ValueError
    data = json.loads(line[len("<!-- metrics:"):-4])
    if type(data["v"]) is not int or data["v"] != 1 or not isinstance(data["authors"], dict):
        raise ValueError
    for label in [data["use"], data["size"], data["lean"], *data["authors"]]:
        if not isinstance(label, str) or not label.strip() or not label.isprintable():
            raise ValueError
    counts = [data["rounds"], data["launches"]]
    for row in data["authors"].values():
        counts.extend(row[key] for key in FIELDS)
    if any(type(n) is not int or not 0 <= n <= sys.maxsize for n in counts):
        raise ValueError
    if sum(row["rounds"] for row in data["authors"].values()) != data["rounds"]:
        raise ValueError
    return data


def stats(directories):
    for folder in directories:
        if not folder.is_dir():
            sys.exit("唔係目錄：%s" % folder)
    groups, missing, broken = {}, 0, 0
    files = {path.resolve() for folder in [RECORDS, *directories] for path in folder.glob("*.md")
             if not path.name.endswith((".decisions.md", ".todo.md"))}
    log = current()
    if log:
        files.discard(record(log).resolve())
    for path in files:
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            marked = [line for line in lines if line.startswith("<!-- metrics:")]
            if not marked:
                missing += 1
                continue
            line, = marked
            data = metrics(line)
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            broken += 1
            continue
        # Combine writers from the same family before counting a task.
        families, total = {}, dict.fromkeys(FIELDS, 0)
        for name, row in data["authors"].items():
            match = re.search("opus|sonnet|fable|haiku|astra|neon|hydrogen", name.lower())
            family = match[0] if match else name
            combined = families.setdefault(family, dict.fromkeys(FIELDS, 0))
            for key in FIELDS:
                combined[key] += row[key]
                total[key] += row[key]
        if not families:
            families["unknown"] = total
        for family, row in families.items():
            groups.setdefault(("family", family), []).append(row)
            groups.setdefault(("family/use", family, data["use"]), []).append(row)
            groups.setdefault(("family/size", family, data["size"]), []).append(row)
            groups.setdefault(("lean/family", data["lean"], family), []).append(row)
        groups.setdefault(("lean", data["lean"]), []).append(total)
    print("group | tasks | zero rounds | per task: rounds failed_checks high medium low")
    for group, rows in sorted(groups.items()):
        n = len(rows)
        zero = sum(row["rounds"] == 0 for row in rows)
        means = " ".join("%.2f" % (sum(row[key] for row in rows) / n) for key in FIELDS)
        print("%s | %d | %.1f%% | %s%s" % (" ".join(group), n, 100 * zero / n, means,
                                            " (fewer than 5 tasks)" if n < 5 else ""))
    print("records: %d, no metrics: %d, broken metrics: %d" % (len(files), missing, broken))


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["hook"]:
        try:
            hook()
        except Exception as error:  # a broken hook must not stall the session; `end` reports silence
            print("task hook error: %r" % error, file=sys.stderr)
        return
    command = []
    if "--" in argv:
        command, argv = argv[argv.index("--") + 1:], argv[:argv.index("--")]
    parser = argparse.ArgumentParser(prog="task.py")
    sub = parser.add_subparsers(dest="verb", required=True)
    p = sub.add_parser("start")
    p.add_argument("name")
    p.add_argument("--goal", required=True)
    p.add_argument("--done", action="append", required=True, help="one done criterion; repeat")
    p.add_argument("--by", type=writer, default="unknown")
    p.add_argument("--use", choices=USES, default="unknown")
    p.add_argument("--size", choices=["large", "medium", "small"], default="unknown")
    sub.add_parser("author").add_argument("by", type=writer)
    sub.add_parser("stats").add_argument("directories", nargs="*", type=Path)
    p = sub.add_parser("check")
    p.add_argument("-c", "--criteria", action="append", required=True)
    p.add_argument("--result", choices=["pass", "fail", "skip"])
    p.add_argument("--note")
    p = sub.add_parser("review")
    p.add_argument("--files", nargs="*")
    p.add_argument("--focus")
    p.add_argument("--skip", help="reason the review is not run")
    p.add_argument("--by", help="reviewer of a review run outside the engine: model and effort")
    p.add_argument("--findings-file", help="that review's findings, JSON in the shape of the review schema")
    sub.add_parser("status")
    sub.add_parser("end").add_argument("--anyway", help="reason to end with results on an older version",
                                       type=lambda why: why if why.strip() else parser.error("要寫原因。"))
    a = parser.parse_args(argv)
    if a.verb != "check" and command:
        parser.error("%s 唔接受 -- 後面嘅指令。" % a.verb)
    {"author": lambda: append(need_task()[0], k="author", by=a.by), "stats": lambda: stats(a.directories),
     "start": lambda: start(a), "check": lambda: check(a, command), "review": lambda: review(a),
     "status": lambda: report(need_task()[0], "狀態"), "end": lambda: finish(anyway=a.anyway)}[a.verb]()


if __name__ == "__main__":
    main(sys.argv[1:])
