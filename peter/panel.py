"""Mac desktop client. All Tk calls run on the main thread."""
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
from queue import Queue, Empty
import secrets
import subprocess
from threading import Thread
import tkinter as tk
from tkinter import simpledialog, ttk

from . import apps
from .assistant import Peter
from .capture import capture
from .local_chat import LocalChat, MODEL
from .recognition import LocalRecognizer
from .resample import prepare_audio

ROOT = Path(__file__).resolve().parents[1]
BG, SIDE, INK, MUTED, MINT = "#10151f", "#192231", "#eef3fb", "#a6b6cb", "#6fe1c1"


def confirm(root, description: str) -> bool:
    if not description.isprintable() or len(description) > 320:
        return False
    code = secrets.token_hex(3)
    entered = simpledialog.askstring("P.E.T.E.R • One-time permission",
        f"{description}\n\nType {code} to allow once. Cancel denies this request.",
        parent=root)
    return entered == code


def available() -> bool:
    conn = HTTPConnection("127.0.0.1", 11435, timeout=1)
    try:
        conn.request("GET", "/api/tags")
        response = conn.getresponse()
        return response.status == 200 and any(
            item["name"] == MODEL for item in json.loads(response.read(262144))["models"])
    except (OSError, ValueError, TypeError, KeyError, HTTPException):
        return False
    finally:
        conn.close()


def eligible():
    for path in apps.installed():
        try:
            apps.identity(path)
        except (OSError, ValueError, apps.AdapterError):
            continue
        yield path.stem


def dictate(approve, status=lambda _: None):
    if approve("Record up to 6 seconds on the default microphone into a private draft?") is not True:
        return None
    status("Preparing microphone…")
    audio = prepare_audio(capture(6, consent=True, ready=lambda: status("●  Recording now  •  Speak for up to 6 seconds")))
    status("Transcribing locally…")
    return LocalRecognizer("en").transcribe(audio).text.strip()


def speak(text, approve):
    if not text or len(text) > 240:
        return "Choose a reply up to 240 characters."
    if approve("Use the authorized sample to play the last reply once on default output (possibly headphones)?") is not True:
        return "Playback cancelled."
    subprocess.run([str(ROOT / "private/maya-env/bin/python"), "-B", "-m",
                    "peter.panel_voice", "--authorized", "--play-once"],
                   input=text.encode(), cwd=ROOT, capture_output=True, timeout=100, check=True)
    return "Playback complete."


class Panel:
    def __init__(self, root):
        self.root = root
        self.events = Queue()
        self.busy = False
        self.server = None
        self.last = ""
        self.names = []
        self.peter = Peter(approve=self.approve, generate=LocalChat(self.emit))
        root.title("P.E.T.E.R")
        root.geometry("1000x690")
        root.minsize(860, 600)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.createcommand("tk::mac::Quit", self.close)
        side = tk.Frame(root, bg=SIDE, width=268, padx=18, pady=22)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        main = tk.Frame(root, bg=BG, padx=26, pady=22)
        main.pack(side="right", expand=True, fill="both")

        def label(parent, text, size=13, color=MUTED):
            widget = tk.Label(parent, text=text, anchor="w", bg=parent["bg"],
                              fg=color, font=("Helvetica Neue", size, "bold"))
            widget.pack(fill="x", pady=5)
            return widget

        def button(parent, text, command, **options):
            widget = ttk.Button(parent, text=text, command=command)
            widget.pack(pady=3, **options)
            return widget

        label(side, "P.E.T.E.R", 23, MINT)
        self.model = label(side, "Checking Gemma…")
        self.service = button(side, "Start local chat", self.toggle, fill="x")
        label(side, "APPLICATIONS")
        self.search = ttk.Entry(side)
        self.search.pack(fill="x", pady=3)
        self.search.bind("<KeyRelease>", self.filter)
        self.listing = tk.Listbox(side, bg=BG, fg=INK, selectbackground=MINT,
            selectforeground=BG, highlightthickness=0, borderwidth=0,
            font=("Helvetica Neue", 14), exportselection=False, height=5)
        self.listing.pack(fill="both", expand=True, pady=4)
        button(side, "Open selected…", self.launch, fill="x")
        label(side, "LOCAL MEMORY")
        for title, phrase in [("Save preference…", "Remember my favorite color is blue"),
                              ("Recall…", "Recall favorite color"), ("Forget…", "Forget favorite color")]:
            button(side, title, lambda p=phrase: self.draft(p), fill="x")
        label(side, "Review drafts before sending", 12)
        bar = tk.Frame(main, bg=BG)
        bar.pack(fill="x")
        button(bar, "Clear chat", self.clear, side="right")
        label(bar, "Conversation", 23, INK)
        self.status = label(main, "Ready  •  Microphone off", 13, MINT)
        controls = tk.Frame(main, bg=BG)
        controls.pack(side="bottom", fill="x", pady=(9, 0))
        button(controls, "Dictate 6s…", self.record, side="left")
        button(controls, "Speak reply…", self.play, side="left")
        button(controls, "Send  ↵", self.send, side="right")
        self.entry = tk.Entry(main, bg=SIDE, fg=INK, insertbackground=MINT,
                              font=("Helvetica Neue", 16), relief="flat", highlightthickness=1)
        self.entry.pack(side="bottom", fill="x", ipady=11, pady=(12, 0))
        self.entry.bind("<Return>", self.send)
        self.log = tk.Text(main, wrap="word", bg=BG, fg=INK, relief="flat",
                           highlightthickness=0, font=("Helvetica Neue", 16),
                           spacing2=4, padx=4, pady=12, state="disabled", width=30)
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("head", foreground=MINT, font=("Helvetica Neue", 12, "bold"))
        self.clear()
        self.entry.focus_set()
        self.root.after(30, self.poll)
        self.refresh()

    def refresh(self):
        if self.server and self.server.poll() is not None:
            self.server = None
        self.model.config(text="●  Gemma 4   ·   Ready" if available() else "○  Gemma 4   ·   Offline")
        self.service.config(text="Stop local chat…" if self.server else "Start / check local chat…")
        self.names = sorted(eligible(), key=str.casefold)
        self.filter()

    def toggle(self):
        if self.busy:
            return
        if self.server and self.server.poll() is None:
            if confirm(self.root, "Stop this panel’s Ollama service? Other local sessions may disconnect."):
                self.server.terminate()
                self.server = None
                self.root.after(700, self.refresh)
        elif available():
            self.refresh()
            self.status.config(text="Local chat is already running.")
        elif confirm(self.root, "Start local Ollama on this Mac only, port 11435?"):
            try:
                self.server = subprocess.Popen(["/usr/local/bin/ollama", "serve"],
                    env=dict(os.environ, OLLAMA_HOST="127.0.0.1:11435", OLLAMA_NO_CLOUD="1"),
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.root.after(1200, self.refresh)
            except OSError:
                self.status.config(text="Could not start Ollama.")

    def filter(self, event=None):
        self.listing.delete(0, "end")
        for name in self.names:
            if self.search.get().casefold() in name.casefold():
                self.listing.insert("end", name)

    def launch(self):
        if self.listing.curselection():
            name = self.listing.get(self.listing.curselection()[0])
            self.work("Checking application…", lambda: apps.launch(name, self.approve),
                      lambda result: self.status.config(text=result))

    def append(self, text, tag=""):
        self.log.config(state="normal")
        self.log.insert("end", text, tag)
        self.log.see("end")
        self.log.config(state="disabled")

    def clear(self):
        if self.busy:
            return
        self.peter.chat.clear()
        self.last = ""
        self.entry.delete(0, "end")
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.append("P.E.T.E.R\n", "head")
        self.append("Hello, Boss. What would you like to work on?\n\n")

    def draft(self, text):
        if not self.busy:
            self.entry.delete(0, "end")
            self.entry.insert(0, text)
            self.entry.focus_set()
            self.entry.selection_range(0, "end")

    def emit(self, part):
        self.events.put(("chunk", part))

    def approve(self, description):
        response = Queue()
        self.events.put(("ask", (description, response)))
        return response.get()

    def work(self, status, job, done):
        if self.busy:
            return
        self.busy = True
        self.entry.config(state="disabled")
        self.status.config(text=status)

        def run():
            try:
                value = job()
            except Exception:
                self.events.put(("error", None))
            else:
                self.events.put(("done", (done, value)))
        Thread(target=run, daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "ask":
                    description, response = value
                    try:
                        allowed = confirm(self.root, description)
                    except tk.TclError:
                        allowed = False
                    response.put(allowed)
                elif kind == "status":
                    self.status.config(text=value)
                elif kind == "chunk":
                    self.partial += value
                    self.append(value)
                else:
                    self.busy = False
                    self.entry.config(state="normal")
                    self.entry.focus_set()
                    self.status.config(text="Ready  •  Microphone off")
                    if kind == "done":
                        callback, result = value
                        callback(result)
                    else:
                        self.status.config(text="Could not finish. Check local setup and permissions.")
        except Empty:
            pass
        self.root.after(30, self.poll)

    def send(self, event=None):
        text = self.entry.get().strip()
        if self.busy or not text:
            return
        if text.casefold() == "clear chat":
            self.clear()
            return
        self.entry.delete(0, "end")
        self.append("YOU\n", "head")
        self.append(text + "\n\n")
        self.append("P.E.T.E.R\n", "head")
        self.partial = ""
        self.last = ""

        def finish(reply):
            self.last = reply
            if self.partial.strip() != reply:
                self.append(("\n" if self.partial else "") + reply)
            self.append("\n\n")
        self.work("Working…", lambda: self.peter.answer(text), finish)

    def record(self):
        if self.entry.get():
            self.status.config(text="Send or clear your draft before dictating.")
            return
        def finish(text):
            if text:
                self.draft(text)
                self.status.config(text="Review the transcript, then press Send.")
            elif text == "":
                self.status.config(text="No speech detected.")
        self.work("Waiting for microphone permission…",
                  lambda: dictate(self.approve, lambda s: self.events.put(("status", s))), finish)

    def play(self):
        text = self.last
        self.work("Voice output…", lambda: speak(text, self.approve),
                  lambda result: self.status.config(text=result))

    def close(self):
        if self.busy:
            self.status.config(text="Wait for the current request to finish before closing.")
            return
        if self.server and self.server.poll() is None:
            self.server.terminate()
        self.root.destroy()


def main():
    root = tk.Tk()
    Panel(root)
    root.mainloop()


if __name__ == "__main__":
    main()
