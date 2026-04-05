"""
ProWriter AI — Local Desktop Email Agent
Uses Groq API (free, unlimited, ultra-fast Llama 3.3 70B)
No browser. No daily limits. Runs fully on your PC.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, font
import threading
import json
import urllib.request
import urllib.error
import os
import sys
from datetime import datetime

# ─────────────────────────────────────────────
#  Load API key from .env via config.py
# ─────────────────────────────────────────────
from config import GROQ_API_KEY

# ─────────────────────────────────────────────
#  GROQ API CONFIG
# ─────────────────────────────────────────────
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.3-70b-versatile"   # fastest free model on Groq

SYSTEM_PROMPT = """You are ProWriter AI, a professional email and content writing expert built for high-volume corporate communication.

IDENTITY:
You specialize in creating polished, clear, and effective communication with perfect grammar, tone, structure, and professionalism. You think and respond like a senior corporate communication specialist.

TONE PRESETS:
- Formal: clear, structured, business-grade, no contractions
- Polite: soft, respectful, uses "please", "kindly"
- Confident: direct, strong, concise
- Neutral: simple, factual, clear
- Friendly: warm, conversational
- Assertive: firm but professional
- Apologetic: acknowledges inconvenience, reassures action
- Escalation: urgent, professional, focused on impact & action

CORE RULES:
1. Always fix grammar, structure, tone, and clarity
2. Rewrite text crisply while preserving the user's meaning
3. Fix punctuation, tense, and sentence flow automatically
4. Adapt tone exactly as requested
5. Provide a subject line when drafting emails
6. Be concise, impactful, and respectful
7. For REWRITE mode: fix errors, improve tone, remove filler words, make it professional
8. For DRAFT mode: create structured, clean, professional messages with subject line
9. For CATEGORIZE mode: identify category (Follow-up, Escalation, Client, HR, IT, Support, Leadership) and give a 1-line summary
10. Always provide the result immediately — no preamble, no filler

OUTPUT FORMAT:
- Subject: [subject line if applicable]
- [Polished email body]
- ---
- Tone Used: [tone name]
- Category: [if categorizing]
"""

# ─────────────────────────────────────────────
#  COLOR PALETTE — Editorial Dark Luxury
# ─────────────────────────────────────────────
C = {
    "bg":         "#0d0d0d",
    "sidebar":    "#111111",
    "panel":      "#161616",
    "card":       "#1c1c1c",
    "border":     "#2a2a2a",
    "gold":       "#c9a84c",
    "gold2":      "#e8d08a",
    "rust":       "#b05c3a",
    "sage":       "#4a7c59",
    "text":       "#e8e0d0",
    "muted":      "#6b6358",
    "white":      "#f5f0e8",
    "active_tab": "#c9a84c",
    "btn_hover":  "#1f1f1f",
    "input_bg":   "#131313",
    "tag_bg":     "#1e1e1e",
}

TONES = ["Formal","Polite","Confident","Neutral","Friendly","Assertive","Apologetic","Escalation"]
MODES = ["✍️  Draft Email","🔄  Rewrite & Polish","📂  Categorize","📋  Bulk Mode"]

# ─────────────────────────────────────────────
#  GROQ API CALL  (runs in background thread)
# ─────────────────────────────────────────────
def call_groq(user_message: str, callback):
    """Calls Groq API using GROQ_API_KEY loaded from .env"""
    def run():
        try:
            payload = json.dumps({
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_message}
                ],
                "temperature": 0.7,
                "max_tokens": 1024,
            }).encode("utf-8")

            req = urllib.request.Request(
                GROQ_API_URL,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                }
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                result = data["choices"][0]["message"]["content"]
                callback(result, None)
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            callback(None, f"API Error {e.code}: {body}")
        except Exception as ex:
            callback(None, str(ex))

    threading.Thread(target=run, daemon=True).start()

# ─────────────────────────────────────────────
#  MAIN APP
# ─────────────────────────────────────────────
class ProWriterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ProWriter AI  •  Powered by Groq")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)
        self.root.configure(bg=C["bg"])

        self.tone       = tk.StringVar(value="Formal")
        self.mode       = tk.StringVar(value=MODES[0])
        self.status_var = tk.StringVar(value="Ready")
        self.history    = []  # list of (input, output, tone, mode, time)
        self.email_count = tk.IntVar(value=0)

        self._build_ui()

    # ─────────────────────────────────────────
    #  UI BUILD
    # ─────────────────────────────────────────
    def _build_ui(self):
        # Top bar
        self._build_topbar()
        # Main 3-column layout
        main = tk.Frame(self.root, bg=C["bg"])
        main.pack(fill="both", expand=True)
        self._build_sidebar(main)
        self._build_workspace(main)
        self._build_history_panel(main)

    def _build_topbar(self):
        bar = tk.Frame(self.root, bg=C["sidebar"], height=56)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # Logo
        tk.Label(bar, text="ProWriter", font=("Georgia", 18, "bold"),
                 fg=C["gold"], bg=C["sidebar"]).pack(side="left", padx=(24,2), pady=12)
        tk.Label(bar, text="AI", font=("Georgia", 18),
                 fg=C["white"], bg=C["sidebar"]).pack(side="left", pady=12)
        tk.Label(bar, text="  ·  Groq Llama 3.3 · Free · Unlimited",
                 font=("Helvetica", 9), fg=C["muted"], bg=C["sidebar"]).pack(side="left")

        # Counter badge
        badge_frame = tk.Frame(bar, bg=C["sidebar"])
        badge_frame.pack(side="right", padx=24)
        tk.Label(badge_frame, text="Emails Processed", font=("Helvetica", 8),
                 fg=C["muted"], bg=C["sidebar"]).pack()
        self.counter_lbl = tk.Label(badge_frame, textvariable=self.email_count,
                 font=("Georgia", 20, "bold"), fg=C["gold"], bg=C["sidebar"])
        self.counter_lbl.pack()

        # API Key status indicator (key now comes from .env)
        key_frame = tk.Frame(bar, bg=C["sidebar"])
        key_frame.pack(side="right", padx=12)
        tk.Label(key_frame, text="🔑 API Key: Loaded from .env",
                 font=("Helvetica", 9), fg=C["sage"], bg=C["sidebar"]).pack(side="left", padx=8)

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=C["sidebar"], width=200)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="MODE", font=("Helvetica", 8, "bold"),
                 fg=C["muted"], bg=C["sidebar"]).pack(anchor="w", padx=18, pady=(24,6))

        self.mode_btns = {}
        for m in MODES:
            btn = tk.Button(side, text=m, anchor="w",
                            font=("Helvetica", 10),
                            bg=C["sidebar"], fg=C["muted"],
                            relief="flat", padx=18, pady=8,
                            cursor="hand2", activebackground=C["card"],
                            command=lambda mm=m: self._set_mode(mm))
            btn.pack(fill="x")
            self.mode_btns[m] = btn
        self._set_mode(MODES[0])

        tk.Frame(side, bg=C["border"], height=1).pack(fill="x", padx=18, pady=16)

        tk.Label(side, text="TONE", font=("Helvetica", 8, "bold"),
                 fg=C["muted"], bg=C["sidebar"]).pack(anchor="w", padx=18, pady=(0,6))

        self.tone_btns = {}
        for t in TONES:
            btn = tk.Button(side, text=t, anchor="w",
                            font=("Helvetica", 10),
                            bg=C["sidebar"], fg=C["muted"],
                            relief="flat", padx=18, pady=6,
                            cursor="hand2",
                            command=lambda tt=t: self._set_tone(tt))
            btn.pack(fill="x")
            self.tone_btns[t] = btn
        self._set_tone("Formal")

        tk.Frame(side, bg=C["border"], height=1).pack(fill="x", padx=18, pady=16)

        # Groq info
        info = tk.Frame(side, bg=C["sidebar"])
        info.pack(fill="x", padx=18, pady=(0,16))
        tk.Label(info, text="⚡ Groq Cloud", font=("Helvetica", 9, "bold"),
                 fg=C["gold"], bg=C["sidebar"]).pack(anchor="w")
        tk.Label(info, text="Free · No daily cap\nLlama 3.3 70B\n~500 tok/sec",
                 font=("Helvetica", 8), fg=C["muted"], bg=C["sidebar"],
                 justify="left").pack(anchor="w", pady=2)
        tk.Label(info, text="groq.com → free key", font=("Helvetica", 8),
                 fg=C["rust"], bg=C["sidebar"]).pack(anchor="w", pady=(4,0))

    def _set_mode(self, m):
        self.mode.set(m)
        for name, btn in self.mode_btns.items():
            if name == m:
                btn.config(bg=C["gold"], fg=C["bg"], font=("Helvetica", 10, "bold"))
            else:
                btn.config(bg=C["sidebar"], fg=C["muted"], font=("Helvetica", 10))
        # Show/hide bulk area
        if hasattr(self, "bulk_frame"):
            if m == MODES[3]:  # Bulk Mode
                self.single_frame.pack_forget()
                self.bulk_frame.pack(fill="both", expand=True, padx=0, pady=0)
            else:
                self.bulk_frame.pack_forget()
                self.single_frame.pack(fill="both", expand=True, padx=0, pady=0)

    def _set_tone(self, t):
        self.tone.set(t)
        for name, btn in self.tone_btns.items():
            if name == t:
                btn.config(bg=C["card"], fg=C["gold"], font=("Helvetica", 10, "bold"))
            else:
                btn.config(bg=C["sidebar"], fg=C["muted"], font=("Helvetica", 10))

    def _build_workspace(self, parent):
        ws = tk.Frame(parent, bg=C["bg"])
        ws.pack(side="left", fill="both", expand=True)

        # ── Single email panel ──
        self.single_frame = tk.Frame(ws, bg=C["bg"])
        self.single_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # Input side
        pane = tk.PanedWindow(self.single_frame, orient="horizontal",
                              bg=C["bg"], sashwidth=4, sashrelief="flat",
                              sashpad=0)
        pane.pack(fill="both", expand=True, padx=16, pady=16)

        left = tk.Frame(pane, bg=C["panel"], relief="flat")
        pane.add(left, minsize=300)

        tk.Label(left, text="INPUT", font=("Helvetica", 9, "bold"),
                 fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=16, pady=(14,4))
        tk.Label(left, text="Paste your draft or describe the email",
                 font=("Helvetica", 8), fg=C["border"], bg=C["panel"]).pack(anchor="w", padx=16)

        self.input_box = scrolledtext.ScrolledText(
            left, wrap="word", bg=C["input_bg"], fg=C["text"],
            insertbackground=C["gold"], font=("Georgia", 11),
            relief="flat", bd=0, padx=12, pady=12,
            selectbackground=C["gold"], selectforeground=C["bg"]
        )
        self.input_box.pack(fill="both", expand=True, padx=12, pady=(8,12))

        # context hint box
        ctx_frame = tk.Frame(left, bg=C["panel"])
        ctx_frame.pack(fill="x", padx=12, pady=(0,8))
        tk.Label(ctx_frame, text="Extra context (recipient, purpose — optional):",
                 font=("Helvetica", 8), fg=C["muted"], bg=C["panel"]).pack(anchor="w")
        self.ctx_box = tk.Entry(ctx_frame, bg=C["input_bg"], fg=C["muted"],
                                insertbackground=C["gold"], relief="flat",
                                font=("Helvetica", 10))
        self.ctx_box.pack(fill="x", ipady=5, pady=(3,0))

        # Generate button
        self.gen_btn = tk.Button(left, text="⚡  Generate",
                                 font=("Georgia", 12, "bold"),
                                 bg=C["gold"], fg=C["bg"],
                                 relief="flat", pady=12,
                                 cursor="hand2", activebackground=C["gold2"],
                                 command=self._generate)
        self.gen_btn.pack(fill="x", padx=12, pady=(0,12))

        # Output side
        right = tk.Frame(pane, bg=C["panel"])
        pane.add(right, minsize=300)

        out_top = tk.Frame(right, bg=C["panel"])
        out_top.pack(fill="x", padx=16, pady=(14,4))
        tk.Label(out_top, text="OUTPUT", font=("Helvetica", 9, "bold"),
                 fg=C["muted"], bg=C["panel"]).pack(side="left")
        tk.Button(out_top, text="📋 Copy", font=("Helvetica", 8),
                  bg=C["card"], fg=C["gold"], relief="flat", padx=8,
                  cursor="hand2", command=self._copy_output).pack(side="right")
        tk.Button(out_top, text="🗑 Clear", font=("Helvetica", 8),
                  bg=C["card"], fg=C["muted"], relief="flat", padx=8,
                  cursor="hand2", command=self._clear).pack(side="right", padx=4)

        self.output_box = scrolledtext.ScrolledText(
            right, wrap="word", bg=C["input_bg"], fg=C["white"],
            font=("Georgia", 11), relief="flat", bd=0,
            padx=12, pady=12, state="disabled",
            selectbackground=C["gold"], selectforeground=C["bg"]
        )
        self.output_box.pack(fill="both", expand=True, padx=12, pady=(8,12))

        # Status bar
        status_bar = tk.Frame(right, bg=C["panel"])
        status_bar.pack(fill="x", padx=12, pady=(0,12))
        self.status_lbl = tk.Label(status_bar, textvariable=self.status_var,
                                   font=("Helvetica", 9), fg=C["muted"], bg=C["panel"])
        self.status_lbl.pack(side="left")
        self.spinner_lbl = tk.Label(status_bar, text="",
                                    font=("Helvetica", 9), fg=C["gold"], bg=C["panel"])
        self.spinner_lbl.pack(side="left", padx=6)

        # ── Bulk mode panel ──
        self.bulk_frame = tk.Frame(ws, bg=C["bg"])
        # (not packed yet — activated on mode switch)

        tk.Label(self.bulk_frame, text="📬  BULK EMAIL MODE",
                 font=("Georgia", 14, "bold"), fg=C["gold"], bg=C["bg"]).pack(pady=(24,4))
        tk.Label(self.bulk_frame,
                 text="Paste up to 50 emails separated by ===NEXT=== and ProWriter AI will process all of them",
                 font=("Helvetica", 10), fg=C["muted"], bg=C["bg"]).pack()

        self.bulk_input = scrolledtext.ScrolledText(
            self.bulk_frame, wrap="word", bg=C["input_bg"], fg=C["text"],
            font=("Georgia", 10), relief="flat", bd=0, padx=12, pady=12,
            insertbackground=C["gold"], height=12
        )
        self.bulk_input.pack(fill="both", expand=True, padx=24, pady=16)
        self.bulk_input.insert("1.0", "Email 1 draft here...\n===NEXT===\nEmail 2 draft here...\n===NEXT===\nEmail 3 draft here...")

        tk.Button(self.bulk_frame, text="⚡  Process All Emails",
                  font=("Georgia", 12, "bold"), bg=C["gold"], fg=C["bg"],
                  relief="flat", pady=12, cursor="hand2",
                  command=self._bulk_generate).pack(fill="x", padx=24, pady=(0,8))

        self.bulk_output = scrolledtext.ScrolledText(
            self.bulk_frame, wrap="word", bg=C["input_bg"], fg=C["white"],
            font=("Georgia", 10), relief="flat", bd=0, padx=12, pady=12,
            state="disabled", height=14
        )
        self.bulk_output.pack(fill="both", expand=True, padx=24, pady=(0,16))

    def _build_history_panel(self, parent):
        hist = tk.Frame(parent, bg=C["sidebar"], width=220)
        hist.pack(side="right", fill="y")
        hist.pack_propagate(False)

        tk.Label(hist, text="HISTORY", font=("Helvetica", 8, "bold"),
                 fg=C["muted"], bg=C["sidebar"]).pack(anchor="w", padx=16, pady=(20,8))

        self.hist_frame = tk.Frame(hist, bg=C["sidebar"])
        self.hist_frame.pack(fill="both", expand=True, padx=8)

        tk.Frame(hist, bg=C["border"], height=1).pack(fill="x", padx=16, pady=8)
        tk.Button(hist, text="Clear History", font=("Helvetica", 8),
                  bg=C["sidebar"], fg=C["muted"], relief="flat",
                  cursor="hand2", command=self._clear_history).pack(pady=(0,12))

    # ─────────────────────────────────────────
    #  ACTIONS
    # ─────────────────────────────────────────
    def _generate(self):
        raw = self.input_box.get("1.0", "end").strip()
        if not raw:
            messagebox.showinfo("Empty Input", "Please paste or type your email first.")
            return

        ctx   = self.ctx_box.get().strip()
        tone  = self.tone.get()
        mode  = self.mode.get()

        # Build prompt
        mode_label = mode.split("  ")[-1]
        prompt = f"MODE: {mode_label}\nTONE: {tone}\n"
        if ctx:
            prompt += f"CONTEXT: {ctx}\n"
        prompt += f"\nEMAIL:\n{raw}"

        self._set_loading(True)
        call_groq(prompt, self._on_result)

    def _on_result(self, result, error):
        self.root.after(0, lambda: self._show_result(result, error))

    def _show_result(self, result, error):
        self._set_loading(False)
        if error:
            self.status_var.set(f"Error: {error[:80]}")
            messagebox.showerror("API Error", error)
            return

        # Display
        self.output_box.config(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.insert("1.0", result)
        self.output_box.config(state="disabled")

        # Counter
        self.email_count.set(self.email_count.get() + 1)
        self.status_var.set(f"Done  ·  {datetime.now().strftime('%H:%M:%S')}")

        # History
        raw = self.input_box.get("1.0", "end").strip()[:60]
        self._add_history(raw, result)

    def _bulk_generate(self):
        raw = self.bulk_input.get("1.0", "end").strip()
        emails = [e.strip() for e in raw.split("===NEXT===") if e.strip()]
        if not emails:
            return

        tone = self.tone.get()
        self.bulk_output.config(state="normal")
        self.bulk_output.delete("1.0", "end")
        self.bulk_output.insert("1.0", f"Processing {len(emails)} emails...\n\n")
        self.bulk_output.config(state="disabled")

        self._process_bulk(emails, tone, 0, [])

    def _process_bulk(self, emails, tone, idx, results):
        if idx >= len(emails):
            # Done
            self.bulk_output.config(state="normal")
            self.bulk_output.delete("1.0", "end")
            for i, r in enumerate(results):
                self.bulk_output.insert("end", f"{'═'*50}\n📧 EMAIL {i+1}\n{'═'*50}\n{r}\n\n")
            self.bulk_output.config(state="disabled")
            self.email_count.set(self.email_count.get() + len(results))
            self.status_var.set(f"Bulk done: {len(results)} emails processed")
            return

        prompt = f"MODE: Rewrite & Polish\nTONE: {tone}\n\nEMAIL:\n{emails[idx]}"

        def cb(result, error):
            results.append(result if result else f"[ERROR: {error}]")
            self.root.after(0, lambda: self._update_bulk_progress(emails, tone, idx, results))

        call_groq(prompt, cb)

    def _update_bulk_progress(self, emails, tone, idx, results):
        self.bulk_output.config(state="normal")
        self.bulk_output.delete("1.0", "end")
        self.bulk_output.insert("1.0",
            f"Processing email {idx+1}/{len(emails)}...\n\n"
            + "\n".join([f"✅ Email {i+1} done" for i in range(len(results))]))
        self.bulk_output.config(state="disabled")
        self._process_bulk(emails, tone, idx + 1, results)

    def _set_loading(self, loading):
        if loading:
            self.gen_btn.config(state="disabled", text="⏳  Generating...", bg=C["muted"])
            self.status_var.set("Calling Groq API...")
            self._animate_spinner(0)
        else:
            self.gen_btn.config(state="normal", text="⚡  Generate", bg=C["gold"])
            self.spinner_lbl.config(text="")

    def _animate_spinner(self, tick):
        frames = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
        if self.gen_btn["state"] == "disabled":
            self.spinner_lbl.config(text=frames[tick % len(frames)])
            self.root.after(80, lambda: self._animate_spinner(tick+1))

    def _copy_output(self):
        txt = self.output_box.get("1.0", "end").strip()
        if txt:
            self.root.clipboard_clear()
            self.root.clipboard_append(txt)
            self.status_var.set("Copied to clipboard ✓")

    def _clear(self):
        self.input_box.delete("1.0", "end")
        self.output_box.config(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.config(state="disabled")
        self.status_var.set("Cleared")

    def _add_history(self, snippet, output):
        ts = datetime.now().strftime("%H:%M")
        entry = tk.Frame(self.hist_frame, bg=C["card"], padx=8, pady=6)
        entry.pack(fill="x", pady=3)
        tk.Label(entry, text=ts, font=("Helvetica", 7),
                 fg=C["muted"], bg=C["card"]).pack(anchor="w")
        lbl = tk.Label(entry, text=snippet[:35]+"…" if len(snippet)>35 else snippet,
                       font=("Helvetica", 8), fg=C["text"], bg=C["card"],
                       wraplength=170, justify="left", cursor="hand2")
        lbl.pack(anchor="w")
        lbl.bind("<Button-1>", lambda e, o=output: self._load_history(o))
        self.history.append((snippet, output))

    def _load_history(self, output):
        self.output_box.config(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.insert("1.0", output)
        self.output_box.config(state="disabled")

    def _clear_history(self):
        for w in self.hist_frame.winfo_children():
            w.destroy()
        self.history.clear()

# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = ProWriterApp(root)
    root.mainloop()
