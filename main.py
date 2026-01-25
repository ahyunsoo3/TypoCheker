import tkinter as tk
from tkinter import messagebox
import pandas as pd

CSV_PATH = "sentences.csv"  # change this if needed
SENTENCE_COLUMN = "sentence" # the column name in your CSV


class SentenceTrainer(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("English Sentence Trainer")
        self.geometry("700x400")

        # Load sentences from CSV
        try:
            df = pd.read_csv(CSV_PATH)
            # df = pd.read_excel("sentences.xlsx")  # <-- your XLSX file

        except Exception as e:
            messagebox.showerror("Error", f"Failed to read CSV file:\n{e}")
            self.destroy()
            return

        if SENTENCE_COLUMN not in df.columns:
            messagebox.showerror(
                "Error",
                f"CSV must have a column named '{SENTENCE_COLUMN}'"
            )
            self.destroy()
            return

        self.sentences = df[SENTENCE_COLUMN].dropna().tolist()
        if not self.sentences:
            messagebox.showerror("Error", "No sentences found in CSV.")
            self.destroy()
            return

        self.index = 0  # current sentence index

        # --- UI elements ---

        # Target sentence label
        self.sentence_label = tk.Label(
            self,
            text="",
            font=("Arial", 16),
            wraplength=650,
            justify="left"
        )
        self.sentence_label.pack(pady=20)

        # Instruction label
        self.instruction_label = tk.Label(
            self,
            text="Type the sentence exactly as shown above:",
            font=("Arial", 12)
        )
        self.instruction_label.pack()

        # Text widget for user input (so we can color words)
        self.answer_text = tk.Text(self, height=3, font=("Arial", 14))
        self.answer_text.pack(padx=20, pady=10, fill="x")

        # Skip checkbox
        self.skip_var = tk.BooleanVar()
        self.skip_check = tk.Checkbutton(
            self,
            text="Skip this sentence (I don't want to see this one anymore)",
            variable=self.skip_var,
            font=("Arial", 10)
        )
        self.skip_check.pack(pady=(0, 10))

        # Buttons frame
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)

        self.check_button = tk.Button(
            btn_frame,
            text="Check Answer",
            command=self.check_answer,
            width=15
        )
        self.check_button.grid(row=0, column=0, padx=5)

        self.next_button = tk.Button(
            btn_frame,
            text="Next Sentence",
            command=self.next_sentence,
            width=15
        )
        self.next_button.grid(row=0, column=1, padx=5)

        # Feedback label
        self.feedback_label = tk.Label(self, text="", font=("Arial", 12))
        self.feedback_label.pack(pady=5)

        # Configure tag for mistakes
        self.answer_text.tag_config("mistake", background="yellow")

        # Show the first sentence
        self.show_sentence()

    def show_sentence(self):
        """Display the current sentence and reset UI state."""
        sentence = self.sentences[self.index]
        self.sentence_label.config(text=f'"{sentence}"')
        self.answer_text.delete("1.0", "end")
        self.answer_text.tag_remove("mistake", "1.0", "end")
        self.feedback_label.config(text="")
        self.skip_var.set(False)

    def next_sentence(self):
        """Move to the next sentence.
        If skip box is checked, just move on without checking."""
        self.index = (self.index + 1) % len(self.sentences)
        self.show_sentence()

    def check_answer(self):
        """Check the user's answer and highlight first incorrect word."""
        # If skip is selected, just jump to next sentence
        if self.skip_var.get():
            self.next_sentence()
            return

        target = self.sentences[self.index].strip()
        user_text = self.answer_text.get("1.0", "end-1c").strip()

        # Clear previous highlights
        self.answer_text.tag_remove("mistake", "1.0", "end")

        # Exact match?
        if user_text == target:
            self.feedback_label.config(text="✅ Correct! Great job.")
            return

        # Not correct -> highlight first incorrect word
        self.highlight_first_mistake(target, user_text)

    def highlight_first_mistake(self, target_sentence, user_sentence):
        """Find the first incorrect word and highlight it in yellow."""
        target_words = target_sentence.split()
        user_words = user_sentence.split()

        mismatch_index = None
        min_len = min(len(target_words), len(user_words))

        # Find first word that differs
        for i in range(min_len):
            if target_words[i] != user_words[i]:
                mismatch_index = i
                break

        # If all common prefix words match but lengths differ
        if mismatch_index is None:
            if len(user_words) != len(target_words):
                mismatch_index = min_len

        # Prepare feedback message
        if mismatch_index is None:
            # Should not happen because we already know sentences differ
            self.feedback_label.config(text="❌ Incorrect.")
            return

        # Build message
        if mismatch_index < len(target_words):
            expected = target_words[mismatch_index]
        else:
            expected = "(extra word)"

        if mismatch_index < len(user_words):
            got = user_words[mismatch_index]
        else:
            got = "(missing word)"

        self.feedback_label.config(
            text=f'❌ Incorrect. Expected word: "{expected}", but you wrote: "{got}".'
        )

        # Highlight the incorrect word in the user input if it exists
        if mismatch_index >= len(user_words):
            # The user is missing a word; nothing to highlight
            return

        full_text = self.answer_text.get("1.0", "end-1c")
        word_to_highlight = user_words[mismatch_index]

        # Find character positions of each word manually
        index_in_chars = 0
        current_word_index = 0

        while current_word_index < len(user_words) and index_in_chars < len(full_text):
            # Skip spaces
            while index_in_chars < len(full_text) and full_text[index_in_chars].isspace():
                index_in_chars += 1

            start = index_in_chars
            # Move over characters of this word
            while (index_in_chars < len(full_text)
                   and not full_text[index_in_chars].isspace()):
                index_in_chars += 1
            end = index_in_chars

            if current_word_index == mismatch_index:
                # Highlight this range
                start_index = f"1.0+{start}c"
                end_index = f"1.0+{end}c"
                self.answer_text.tag_add("mistake", start_index, end_index)
                break

            current_word_index += 1


if __name__ == "__main__":
    app = SentenceTrainer()
    app.mainloop()
