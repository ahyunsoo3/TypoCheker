import re
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import enchant
except ImportError:
    raise SystemExit("Missing dependency. Run: pip install pyenchant")

WORD_RE = re.compile(r"[A-Za-z']+")

class TypoCheckerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Typo Checker")
        self.geometry("900x600")

        # Spell checker dictionary (change to your language if available)
        self.dict = enchant.Dict("en_US")

        # Track typos as list of (start_index, end_index, word)
        self.typos = []
        self.typo_cursor = -1

        self._build_ui()
        self._bind_shortcuts()

    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=8)

        ttk.Label(top, text="Shortcuts: Ctrl+K Check | F2 Next | Shift+F2 Prev | Ctrl+. Suggestions | Ctrl+L Clear highlights").pack(anchor="w")

        self.text = tk.Text(self, wrap="word", undo=True, font=("Segoe UI", 12))
        self.text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Red highlight for typos
        self.text.tag_configure("typo", foreground="red")

        # Active typo (currently selected) - red background for visibility
        self.text.tag_configure("typo_active", background="#ffd6d6")

        # Status bar
        self.status = tk.StringVar(value="Ready.")
        bar = ttk.Label(self, textvariable=self.status, anchor="w")
        bar.pack(fill="x", padx=10, pady=(0, 8))

    def _bind_shortcuts(self):
        # Preference for shortcut function: everything important has a keybind
        self.bind_all("<Control-k>", lambda e: self.check_typos())
        self.bind_all("<F2>", lambda e: self.next_typo())
        self.bind_all("<Shift-F2>", lambda e: self.prev_typo())
        self.bind_all("<Control-period>", lambda e: self.show_suggestions())
        self.bind_all("<Control-l>", lambda e: self.clear_highlights())

        # Optional: re-check after typing pause (simple debounce)
        self._after_id = None
        self.text.bind("<KeyRelease>", self._debounced_recheck)

    def _debounced_recheck(self, _event):
        # Debounce so it doesn't run on every keystroke immediately
        if self._after_id is not None:
            self.after_cancel(self._after_id)
        self._after_id = self.after(500, self.check_typos)

    def clear_highlights(self):
        self.text.tag_remove("typo", "1.0", "end")
        self.text.tag_remove("typo_active", "1.0", "end")
        self.typos.clear()
        self.typo_cursor = -1
        self.status.set("Cleared highlights.")

    def check_typos(self):
        self.clear_highlights()

        content = self.text.get("1.0", "end-1c")
        if not content.strip():
            self.status.set("Nothing to check.")
            return

        for match in WORD_RE.finditer(content):
            word = match.group(0)
            # Skip single-letter words except "a" and "I"
            if len(word) == 1 and word.lower() not in ("a", "i"):
                continue

            if not self.dict.check(word):
                start_char = match.start()
                end_char = match.end()

                start_index = self._char_to_index(start_char)
                end_index = self._char_to_index(end_char)

                self.text.tag_add("typo", start_index, end_index)
                self.typos.append((start_index, end_index, word))

        if self.typos:
            self.status.set(f"Found {len(self.typos)} possible typos. Press F2 to jump to the next one.")
            self.typo_cursor = -1
            self.next_typo()
        else:
            self.status.set("No typos found.")

    def next_typo(self):
        if not self.typos:
            self.status.set("No typos to navigate.")
            return

        self._clear_active()
        self.typo_cursor = (self.typo_cursor + 1) % len(self.typos)
        self._activate_cursor()

    def prev_typo(self):
        if not self.typos:
            self.status.set("No typos to navigate.")
            return

        self._clear_active()
        self.typo_cursor = (self.typo_cursor - 1) % len(self.typos)
        self._activate_cursor()

    def show_suggestions(self):
        if not self.typos:
            self.status.set("No typos available for suggestions.")
            return

        start_i, end_i, word = self.typos[self.typo_cursor]
        suggestions = self.dict.suggest(word)[:8]
        if not suggestions:
            messagebox.showinfo("Suggestions", f"No suggestions for: {word}")
            return

        # Small popup menu near cursor
        menu = tk.Menu(self, tearoff=0)
        for s in suggestions:
            menu.add_command(label=s, command=lambda repl=s: self._replace_current_typo(repl))
        menu.add_separator()
        menu.add_command(label="Ignore (remove highlight)", command=self._ignore_current_typo)

        try:
            x, y, _, _ = self.text.bbox(start_i)
            abs_x = self.text.winfo_rootx() + x
            abs_y = self.text.winfo_rooty() + y + 20
            menu.tk_popup(abs_x, abs_y)
        finally:
            menu.grab_release()

    def _replace_current_typo(self, replacement: str):
        start_i, end_i, _word = self.typos[self.typo_cursor]
        self.text.delete(start_i, end_i)
        self.text.insert(start_i, replacement)
        self.check_typos()  # re-check after replacement

    def _ignore_current_typo(self):
        start_i, end_i, _word = self.typos[self.typo_cursor]
        self.text.tag_remove("typo", start_i, end_i)
        # remove from list and adjust cursor
        del self.typos[self.typo_cursor]
        if not self.typos:
            self.typo_cursor = -1
            self.status.set("All typos cleared/ignored.")
            return
        self.typo_cursor %= len(self.typos)
        self._activate_cursor()

    def _activate_cursor(self):
        start_i, end_i, word = self.typos[self.typo_cursor]
        self.text.tag_add("typo_active", start_i, end_i)
        self.text.see(start_i)
        self.text.mark_set("insert", start_i)
        self.text.focus_set()
        self.status.set(f"[{self.typo_cursor+1}/{len(self.typos)}] Possible typo: {word} | Ctrl+. for suggestions")

    def _clear_active(self):
        self.text.tag_remove("typo_active", "1.0", "end")

    def _char_to_index(self, char_offset: int) -> str:
        # Convert 0-based character offset into Tkinter Text index ("line.column")
        content_up_to = self.text.get("1.0", "end-1c")
        # Compute line/column from offset using Python string
        before = content_up_to[:char_offset]
        line = before.count("\n") + 1
        col = char_offset - (before.rfind("\n") + 1 if "\n" in before else 0)
        return f"{line}.{col}"

if __name__ == "__main__":
    app = TypoCheckerApp()
    app.mainloop()
