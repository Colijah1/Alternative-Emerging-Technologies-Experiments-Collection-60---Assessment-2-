"""
main.py

Application entry point for the Bath Spa University RAK Institutional Assistant.

The full Luxury Dark interface is implemented in gui.py. The shared THEME
dictionary lives here so the project's visual constants are easy to explain and
maintain for assessment.
"""


THEME = {
    "background": "#1A1A1B",
    "panel": "#202022",
    "panel_alt": "#2A2A2D",
    "accent": "#D4AF37",
    "accent_hover": "#B89428",
    "text": "#F5F5F5",
    "muted_text": "#A7A7A7",
    "silver": "#BFC3C7",
    "success": "#00C853",
    "warning": "#FFB300",
    "user_bubble": "#2B2414",
    "bot_bubble": "#242428",
}


def main() -> None:
    """
    Start the CustomTkinter application.

    Assessment note:
    - The chat bubbles display only natural-language responses.
    - The Details Panel in gui.py displays the raw dictionary returned by
      intents.get_bot_response(), which is the evidence for the Structured
      Response criteria.
    """
    from gui import main as run_luxury_dark_gui

    run_luxury_dark_gui()


if __name__ == "__main__":
    main()
