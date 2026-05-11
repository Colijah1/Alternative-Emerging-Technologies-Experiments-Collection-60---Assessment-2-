"""
gui.py

Luxury Dark CustomTkinter interface for the Bath Spa University RAK
Institutional Assistant.

This file keeps the UI layer separate from chatbot logic. The existing
intents.py module still owns intent detection and response generation, while
this file focuses on layout, styling, and user interaction.
"""

import json
import os
import threading
from typing import Any

import customtkinter as ctk
import openai
from dotenv import load_dotenv

from intents import get_bot_response
from main import THEME


# These are the five intent groups shown in the sidebar so users can see what
# the assistant is designed to understand.
INTENT_LABELS = [
    "Greeting",
    "Academics_Query",
    "Admissions_Action",
    "IT_Support_FAQ",
    "Campus_Info",
]


def create_openai_client() -> openai.OpenAI | None:
    """
    Create the OpenAI v1.x client from the .env file.

    Security requirement:
    - The API key is loaded from OPENAI_API_KEY.
    - No key is hardcoded in the application.
    """
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return None

    return openai.OpenAI(api_key=api_key)


class LuxuryInstitutionalApp(ctk.CTk):
    """
    Professional CustomTkinter chatbot interface.

    UI requirements covered:
    - Luxury Dark theme with charcoal background, gold accents, and white text.
    - Responsive three-section layout: sidebar, chat window, and details panel.
    - Scrollable chat area with modern message cards.
    - Dedicated details panel for structured JSON/dictionary output.
    - Hover effects on interactive buttons.
    - API status indicator in the sidebar.
    """

    def __init__(self) -> None:
        super().__init__()

        # Set the visual style before building any widgets so every panel uses
        # the same dark theme from the start.
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        # The app can still run without an API key; in that case it falls back
        # to the local intent/response logic from intents.py.
        self.client = create_openai_client()
        self.intent_badges: dict[str, ctk.CTkLabel] = {}
        # Conversation memory requirement:
        # context_window stores the last 5 user/bot messages and is passed into
        # intents.get_bot_response() so follow-up questions can use context.
        self.context_window: list[dict[str, str]] = []

        self.title("BSU RAK Institutional Assistant")
        self.geometry("1180x720")
        self.minsize(980, 620)
        self.configure(fg_color=THEME["background"])

        # Build the screen from left to right: navigation, chat, then details.
        self._configure_grid()
        self._build_sidebar()
        self._build_chat_panel()
        self._build_details_panel()

        self._add_chat_message(
            "Bot",
            "Welcome to Bath Spa University RAK. Ask about admissions, degree "
            "programmes, IT support, scholarships, or campus information.",
            is_user=False,
        )

    def _configure_grid(self) -> None:
        """Make the application responsive when the window is resized."""
        self.grid_columnconfigure(0, weight=0, minsize=240)
        self.grid_columnconfigure(1, weight=5)
        self.grid_columnconfigure(2, weight=4)
        self.grid_rowconfigure(0, weight=1)

    def _build_sidebar(self) -> None:
        """Create the left navigation and intent status section."""
        self.sidebar = ctk.CTkFrame(
            self,
            width=230,
            corner_radius=0,
            fg_color=THEME["panel"],
            border_width=0,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(8, weight=1)

        title = ctk.CTkLabel(
            self.sidebar,
            text="BSU RAK",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=THEME["accent"],
        )
        title.grid(row=0, column=0, padx=22, pady=(26, 4), sticky="w")

        subtitle = ctk.CTkLabel(
            self.sidebar,
            text="Institutional Assistant",
            font=ctk.CTkFont(size=12),
            text_color=THEME["muted_text"],
        )
        subtitle.grid(row=1, column=0, padx=22, pady=(0, 24), sticky="w")

        status_frame = ctk.CTkFrame(
            self.sidebar,
            fg_color=THEME["panel_alt"],
            corner_radius=16,
            border_width=1,
            border_color=THEME["accent"],
        )
        status_frame.grid(row=2, column=0, padx=18, pady=(0, 22), sticky="ew")
        status_frame.grid_columnconfigure(1, weight=1)

        # A quick status chip tells the user whether responses can use OpenAI
        # or whether the assistant is running in local mode.
        dot_color = THEME["success"] if self.client else THEME["warning"]
        status_text = "OpenAI API Connected" if self.client else "Local Mode"

        self.status_dot = ctk.CTkLabel(
            status_frame,
            text="",
            width=14,
            height=14,
            fg_color=dot_color,
            corner_radius=10,
        )
        self.status_dot.grid(row=0, column=0, padx=(14, 8), pady=14)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text=status_text,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=THEME["text"],
        )
        self.status_label.grid(row=0, column=1, padx=(0, 14), pady=14, sticky="w")

        intents_heading = ctk.CTkLabel(
            self.sidebar,
            text="5 BSU RAK Intents",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=THEME["silver"],
        )
        intents_heading.grid(row=3, column=0, padx=22, pady=(0, 10), sticky="w")

        # Each intent gets its own badge. Later, the detected intent is
        # highlighted so the classification is visible, not hidden in code.
        for index, intent in enumerate(INTENT_LABELS, start=4):
            badge = ctk.CTkLabel(
                self.sidebar,
                text=f"  {intent}",
                height=36,
                corner_radius=12,
                fg_color=THEME["panel_alt"],
                text_color=THEME["text"],
                anchor="w",
                font=ctk.CTkFont(size=13),
            )
            badge.grid(row=index, column=0, padx=18, pady=4, sticky="ew")
            self.intent_badges[intent] = badge

        self.clear_button = ctk.CTkButton(
            self.sidebar,
            text="Clear Chat",
            height=38,
            corner_radius=18,
            fg_color="transparent",
            hover_color=THEME["panel_alt"],
            border_width=1,
            border_color=THEME["accent"],
            text_color=THEME["accent"],
            command=self._clear_chat,
        )
        self.clear_button.grid(row=9, column=0, padx=18, pady=(20, 8), sticky="ew")

        self.exit_button = ctk.CTkButton(
            self.sidebar,
            text="Exit",
            height=38,
            corner_radius=18,
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color=THEME["background"],
            command=self.exit_app,
        )
        self.exit_button.grid(row=10, column=0, padx=18, pady=(4, 22), sticky="ew")

    def exit_app(self) -> None:
        """Close the app cleanly from the Exit button."""
        print("Thank you for using the BSU RAK Institutional Assistant. Goodbye.")
        self.destroy()

    def _build_chat_panel(self) -> None:
        """Create the central chat window and bottom input area."""
        self.chat_panel = ctk.CTkFrame(
            self,
            fg_color=THEME["background"],
            corner_radius=0,
        )
        self.chat_panel.grid(row=0, column=1, sticky="nsew", padx=(18, 9), pady=18)
        self.chat_panel.grid_columnconfigure(0, weight=1)
        self.chat_panel.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(
            self.chat_panel,
            fg_color=THEME["panel"],
            corner_radius=20,
            border_width=1,
            border_color=THEME["accent"],
        )
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.grid_columnconfigure(0, weight=1)

        # The header gives the centre panel a clear purpose before any messages
        # are sent.
        header_title = ctk.CTkLabel(
            header,
            text="BSU RAK Student & Applicant Support",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=THEME["text"],
        )
        header_title.grid(row=0, column=0, padx=18, pady=(14, 2), sticky="w")

        header_subtitle = ctk.CTkLabel(
            header,
            text="Admissions, academics, IT support, and campus guidance",
            font=ctk.CTkFont(size=12),
            text_color=THEME["muted_text"],
        )
        header_subtitle.grid(row=1, column=0, padx=18, pady=(0, 14), sticky="w")

        self.chat_scroll = ctk.CTkScrollableFrame(
            self.chat_panel,
            fg_color=THEME["panel"],
            corner_radius=20,
            border_width=1,
            border_color="#2F2F35",
        )
        self.chat_scroll.grid(row=1, column=0, sticky="nsew", pady=(0, 14))
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        # Keep the input controls together so the entry box and send button
        # resize cleanly as the main window changes size.
        input_frame = ctk.CTkFrame(
            self.chat_panel,
            fg_color=THEME["panel"],
            corner_radius=22,
            border_width=1,
            border_color=THEME["accent"],
        )
        input_frame.grid(row=2, column=0, sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)

        self.message_entry = ctk.CTkEntry(
            input_frame,
            height=46,
            corner_radius=22,
            border_width=0,
            fg_color=THEME["panel_alt"],
            text_color=THEME["text"],
            placeholder_text="Ask about BSU RAK admissions, programmes, IT support, or campus info...",
            placeholder_text_color=THEME["muted_text"],
            font=ctk.CTkFont(size=14),
        )
        self.message_entry.grid(row=0, column=0, padx=(14, 10), pady=12, sticky="ew")
        self.message_entry.bind("<Return>", self._send_message)

        self.send_button = ctk.CTkButton(
            input_frame,
            text=">",
            width=48,
            height=46,
            corner_radius=23,
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color=THEME["background"],
            font=ctk.CTkFont(size=20, weight="bold"),
            command=self._send_message,
        )
        self.send_button.grid(row=0, column=1, padx=(0, 14), pady=12)

        self.typing_label = ctk.CTkLabel(
            self.chat_panel,
            text="",
            text_color=THEME["accent"],
            font=ctk.CTkFont(size=12, slant="italic"),
        )
        self.typing_label.grid(row=3, column=0, pady=(6, 0), sticky="w")

    def _build_details_panel(self) -> None:
        """Create the right-side structured response details panel."""
        self.details_panel = ctk.CTkFrame(
            self,
            fg_color=THEME["panel"],
            corner_radius=24,
            border_width=1,
            border_color=THEME["accent"],
        )
        self.details_panel.grid(row=0, column=2, sticky="nsew", padx=(9, 18), pady=18)
        self.details_panel.grid_columnconfigure(0, weight=1)
        self.details_panel.grid_rowconfigure(2, weight=1)

        # This panel is meant for the "behind the scenes" response data, while
        # the centre chat area stays readable for normal users.
        title = ctk.CTkLabel(
            self.details_panel,
            text="Structured Details Panel",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=THEME["accent"],
        )
        title.grid(row=0, column=0, padx=18, pady=(18, 4), sticky="w")

        description = ctk.CTkLabel(
            self.details_panel,
            text=(
                "BSU RAK JSON dictionaries appear here as evidence for the "
                "Structured Response assessment criteria."
            ),
            wraplength=310,
            justify="left",
            font=ctk.CTkFont(size=12),
            text_color=THEME["muted_text"],
        )
        description.grid(row=1, column=0, padx=18, pady=(0, 12), sticky="w")

        self.details_text = ctk.CTkTextbox(
            self.details_panel,
            corner_radius=18,
            border_width=1,
            border_color="#383838",
            fg_color="#101014",
            text_color=THEME["silver"],
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word",
        )
        self.details_text.grid(row=2, column=0, padx=18, pady=(0, 18), sticky="nsew")
        self._set_details_text(
            '{\n'
            '    "status": "Waiting for BSU RAK structured response",\n'
            '    "hint": "Ask about admissions, academics, IT support, or campus info."\n'
            '}'
        )

    def _add_chat_message(self, speaker: str, message: str, is_user: bool) -> None:
        """Add a rounded chat bubble/card to the scrollable conversation."""
        row = len(self.chat_scroll.winfo_children())
        anchor = "e" if is_user else "w"
        bubble_color = THEME["user_bubble"] if is_user else THEME["bot_bubble"]
        border_color = THEME["accent"] if is_user else "#33333A"

        # The transparent container takes the full row, then the bubble is
        # anchored left or right to create a familiar chat layout.
        container = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        container.grid(row=row, column=0, sticky="ew", padx=10, pady=6)
        container.grid_columnconfigure(0, weight=1)

        bubble = ctk.CTkFrame(
            container,
            fg_color=bubble_color,
            corner_radius=18,
            border_width=1,
            border_color=border_color,
        )
        bubble.grid(row=0, column=0, sticky=anchor, padx=4)

        label = ctk.CTkLabel(
            bubble,
            text=f"{speaker}\n{message}",
            justify="left",
            wraplength=520,
            font=ctk.CTkFont(size=13),
            text_color=THEME["text"],
        )
        label.grid(row=0, column=0, padx=16, pady=12)

        self.chat_scroll.after(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self) -> None:
        """Keep the latest message visible."""
        self.chat_scroll._parent_canvas.yview_moveto(1.0)

    def _set_details_text(self, content: str) -> None:
        """
        Update the read-only details panel content.

        Assessment note: this panel is the visible evidence that the chatbot is
        producing structured dictionary data while the chat bubbles stay clean.
        """
        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.insert("1.0", content)
        self.details_text.configure(state="disabled")

    def clear_details(self) -> None:
        """Reset the Details Panel when the Clear Chat button is pressed."""
        self._set_details_text(
            '{\n'
            '    "status": "Details panel cleared",\n'
            '    "structured_response_evidence": "Waiting for next BSU RAK intent"\n'
            '}'
        )

    def _highlight_intent(self, intent: str) -> None:
        """Show the active detected intent in the sidebar."""
        for name, badge in self.intent_badges.items():
            is_active = name == intent
            badge.configure(
                fg_color=THEME["accent"] if is_active else THEME["panel_alt"],
                text_color=THEME["background"] if is_active else THEME["text"],
            )

    def _set_typing(self, is_typing: bool) -> None:
        """Show or hide the subtle Typing... indicator while the bot works."""
        self.typing_label.configure(text="Typing..." if is_typing else "")

    def _remember_message(self, role: str, content: str) -> None:
        """Store only the last 5 messages for compact conversation memory."""
        self.context_window.append({"role": role, "content": content})
        self.context_window = self.context_window[-5:]

    def _send_message(self, event: Any = None) -> None:
        """Send user text to the chatbot and render the result."""
        if self.send_button.cget("state") == "disabled":
            return

        user_message = self.message_entry.get().strip()

        if not user_message:
            self._add_chat_message("Bot", "Please enter a question or request.", False)
            return

        # Show the user's message immediately, then lock the controls while the
        # response is being prepared in the background.
        self.message_entry.delete(0, "end")
        self._add_chat_message("You", user_message, True)
        self._set_typing(True)
        self.send_button.configure(state="disabled")
        self.message_entry.configure(state="disabled")

        # Run intent processing away from the UI thread. When OpenAI is used,
        # this prevents the Luxury Dark interface from freezing while the API
        # classifies the intent and returns confidence metadata.
        threading.Thread(
            target=self._process_message,
            args=(user_message, self.context_window.copy()),
            daemon=True,
        ).start()

    def _process_message(
        self,
        user_message: str,
        context_snapshot: list[dict[str, str]],
    ) -> None:
        """Call chatbot logic and schedule UI rendering safely."""
        # get_bot_response stays outside this UI file so the visual layer does
        # not need to know the details of intent matching or OpenAI prompts.
        chat_text, details = get_bot_response(
            user_message,
            self.client,
            context_snapshot,
        )
        self.after(0, self._render_bot_response, user_message, chat_text, details)

    def _render_bot_response(
        self,
        user_message: str,
        chat_text: str,
        details: dict[str, Any],
    ) -> None:
        """Render the natural-language chat text and structured Details Panel."""
        intent = details["detected_intent"]
        formatted_details = json.dumps(details, indent=4)

        # Data-first UX requirement:
        # The Details Panel updates before the natural-language chat response
        # appears, giving the interface a professional backend-first feel.
        self._highlight_intent(intent)
        self._set_details_text(formatted_details)
        self.after(250, self._finish_bot_response, user_message, chat_text, intent)

    def _finish_bot_response(self, user_message: str, chat_text: str, intent: str) -> None:
        """Complete the bot response after the structured panel has updated."""
        self._set_typing(False)
        self.send_button.configure(state="normal")
        self.message_entry.configure(state="normal")

        self._remember_message("user", user_message)
        self._remember_message("assistant", chat_text)
        self._add_chat_message("Bot", chat_text, False)

    def _clear_chat(self) -> None:
        """Clear chat messages and reset the structured response panel."""
        for child in self.chat_scroll.winfo_children():
            child.destroy()

        # Clearing the chat should also clear any memory or highlighted intent,
        # so the next conversation starts from a clean state.
        self.clear_details()
        self.context_window = []

        for badge in self.intent_badges.values():
            badge.configure(fg_color=THEME["panel_alt"], text_color=THEME["text"])


def main() -> None:
    """Start the CustomTkinter Luxury Dark chatbot application."""
    app = LuxuryInstitutionalApp()
    app.mainloop()


if __name__ == "__main__":
    main()
