"""
TUI (Terminal User Interface) module - interactive dashboard.
终端用户界面模块 - 交互式仪表板
"""

import os
import sys
import time
import math
from typing import List, Optional, Dict, Callable

try:
    import curses
    HAS_CURSES = True
except ImportError:
    HAS_CURSES = False


class Colors:
    """ANSI color codes for terminal output."""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    UNDERLINE = '\033[4m'

    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'

    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'

    BRIGHT_BLACK = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'


class TUI:
    """Terminal User Interface for VoiceClone-Lite."""

    def __init__(self):
        self.width = self._get_terminal_width()
        self.colors = Colors()
        self.supports_color = self._check_color_support()

    def _get_terminal_width(self) -> int:
        """Get terminal width."""
        try:
            return os.get_terminal_size().columns
        except (OSError, ValueError):
            return 80

    def _check_color_support(self) -> bool:
        """Check if terminal supports color."""
        term = os.environ.get('TERM', '')
        no_color = os.environ.get('NO_COLOR', '')
        if no_color:
            return False
        return 'color' in term or 'ansi' in term or 'xterm' in term or sys.platform != 'win32'

    def c(self, text: str, color: str) -> str:
        """Apply color to text."""
        if self.supports_color:
            return f"{color}{text}{Colors.RESET}"
        return text

    def bold(self, text: str) -> str:
        return self.c(text, Colors.BOLD)

    def red(self, text: str) -> str:
        return self.c(text, Colors.RED)

    def green(self, text: str) -> str:
        return self.c(text, Colors.GREEN)

    def yellow(self, text: str) -> str:
        return self.c(text, Colors.YELLOW)

    def blue(self, text: str) -> str:
        return self.c(text, Colors.BLUE)

    def cyan(self, text: str) -> str:
        return self.c(text, Colors.CYAN)

    def magenta(self, text: str) -> str:
        return self.c(text, Colors.MAGENTA)

    def dim(self, text: str) -> str:
        return self.c(text, Colors.DIM)

    def bright(self, text: str) -> str:
        return self.c(text, Colors.BRIGHT_WHITE)

    def header(self, title: str, subtitle: str = ""):
        """Print a styled header."""
        w = self.width
        print()
        print(self.c("═" * w, Colors.CYAN))
        print(self.bold(self.c(f"  🎙️  {title}", Colors.CYAN)))
        if subtitle:
            print(self.dim(f"  {subtitle}"))
        print(self.c("═" * w, Colors.CYAN))
        print()

    def section(self, title: str):
        """Print a section header."""
        print()
        print(self.bold(self.c(f"  ▸ {title}", Colors.YELLOW)))
        print(self.c("  " + "─" * (len(title) + 2), Colors.DIM))

    def info(self, text: str):
        """Print info message."""
        print(f"  ℹ️  {text}")

    def success(self, text: str):
        """Print success message."""
        print(self.green(f"  ✅ {text}"))

    def warning(self, text: str):
        """Print warning message."""
        print(self.yellow(f"  ⚠️  {text}"))

    def error(self, text: str):
        """Print error message."""
        print(self.red(f"  ❌ {text}"))

    def key_value(self, key: str, value: str, value_color: str = ""):
        """Print a key-value pair."""
        if value_color:
            print(f"    {self.dim(key)}: {self.c(str(value), value_color)}")
        else:
            print(f"    {self.dim(key)}: {value}")

    def progress_bar(self, current: int, total: int, width: int = 40,
                     label: str = "", color: str = "") -> str:
        """Generate a progress bar string."""
        if total == 0:
            pct = 100
        else:
            pct = int(current / total * 100)

        filled = int(width * current / total) if total > 0 else width
        empty = width - filled

        bar_color = color or Colors.GREEN
        if pct < 30:
            bar_color = Colors.RED
        elif pct < 70:
            bar_color = Colors.YELLOW

        bar = self.c("█" * filled, bar_color) + self.dim("░" * empty)

        if label:
            return f"  {label} [{bar}] {pct}% ({current}/{total})"
        return f"  [{bar}] {pct}% ({current}/{total})"

    def table(self, headers: List[str], rows: List[List[str]],
              col_widths: Optional[List[int]] = None):
        """Print a formatted table."""
        if not rows:
            self.dim("  (no data)")
            return

        if not col_widths:
            col_widths = [max(len(str(h)), max(len(str(r[i])) for r in rows))
                         for i, h in enumerate(headers)]

        # Header
        header_line = "  │"
        for i, h in enumerate(headers):
            w = col_widths[i] if i < len(col_widths) else 10
            header_line += f" {self.bold(self.c(str(h).ljust(w), Colors.CYAN))} │"
        print(header_line)

        # Separator
        sep = "  ├"
        for w in col_widths:
            sep += "─" * (w + 2) + "┼"
        sep = sep[:-1] + "┤"
        print(self.dim(sep))

        # Rows
        for row in rows:
            row_line = "  │"
            for i, cell in enumerate(row):
                w = col_widths[i] if i < len(col_widths) else 10
                row_line += f" {str(cell).ljust(w)} │"
            print(row_line)

    def fingerprint_card(self, fp, index: int = 0):
        """Print a voice fingerprint card."""
        self.section(f"Voice #{index + 1}: {fp.name}")
        self.key_value("ID", fp.id, Colors.CYAN)
        self.key_value("Duration", f"{fp.duration:.2f}s")
        self.key_value("Sample Rate", f"{fp.sample_rate} Hz")
        self.key_value("Pitch", f"{fp.pitch_mean:.1f} ± {fp.pitch_std:.1f} Hz")
        self.key_value("Spectral Centroid", f"{fp.spectral_centroid_mean:.1f} Hz")
        self.key_value("RMS Energy", f"{fp.rms_energy:.4f}")
        self.key_value("ZCR", f"{fp.zero_crossing_rate:.4f}")
        self.key_value("Created", fp.created_at)

    def similarity_meter(self, score: float, label: str = "Similarity"):
        """Display a similarity score with visual meter."""
        w = 30
        filled = int(w * score)
        empty = w - filled

        if score >= 0.8:
            color = Colors.GREEN
            emoji = "🟢"
        elif score >= 0.65:
            color = Colors.YELLOW
            emoji = "🟡"
        elif score >= 0.5:
            color = Colors.BRIGHT_YELLOW
            emoji = "🟠"
        else:
            color = Colors.RED
            emoji = "🔴"

        bar = self.c("█" * filled, color) + self.dim("░" * empty)
        print(f"  {emoji} {label}: [{bar}] {score * 100:.1f}%")

    def comparison_report(self, result: Dict):
        """Display a voice comparison report."""
        self.section("Voice Comparison Report")
        self.similarity_meter(result['overall_score'], "Overall Score")
        print()
        self.similarity_meter(result['mfcc_similarity'], "MFCC Similarity")
        self.similarity_meter(result['pitch_similarity'], "Pitch Similarity")
        self.similarity_meter(result['spectral_similarity'], "Spectral Similarity")
        self.similarity_meter(result['zcr_similarity'], "ZCR Similarity")
        self.similarity_meter(result['rms_similarity'], "RMS Similarity")
        print()
        if result['is_same_speaker']:
            self.success("Conclusion: Same speaker detected ✓")
        else:
            self.warning("Conclusion: Different speakers detected")

    def menu(self, title: str, options: List[str]) -> int:
        """Display a menu and get user choice."""
        print()
        self.section(title)
        for i, opt in enumerate(options, 1):
            print(f"    {self.c(str(i), Colors.CYAN)}) {opt}")
        print(f"    {self.dim('0) Exit')}")
        print()

        while True:
            try:
                choice = input(self.c("  ▸ Select: ", Colors.CYAN)).strip()
                if choice == '0':
                    return -1
                idx = int(choice) - 1
                if 0 <= idx < len(options):
                    return idx
                self.warning("Invalid choice, try again")
            except (ValueError, EOFError):
                self.warning("Please enter a number")
                return -1

    def spinner(self, message: str = "Processing"):
        """Show a simple spinner animation (non-blocking placeholder)."""
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        return f"  {frames[0]} {message}..."

    def audio_waveform(self, audio, height: int = 5, width: int = 60):
        """Display a simple ASCII waveform visualization."""
        if not audio.samples:
            self.dim("  (no audio data)")
            return

        # Downsample to fit width
        step = max(1, len(audio.samples) // width)
        downsampled = [audio.samples[i] for i in range(0, len(audio.samples), step)]

        bars = ["▁", "▂", "▃", "▄", "▅", "▆", "▇", "█"]
        max_val = max(abs(s) for s in downsampled) or 1.0

        for row in range(height, 0, -1):
            line = "  "
            for s in downsampled:
                normalized = abs(s) / max_val
                level = int(normalized * len(bars))
                level = min(level, len(bars) - 1)

                threshold = row / height
                if normalized >= threshold:
                    line += self.c(bars[level], Colors.CYAN)
                else:
                    line += " "
            print(line)

        print(f"  {self.dim('─' * width)}")
        spacer = " " * (width - 8)
        print(f"  {self.dim(f'0s{spacer}{audio.duration:.1f}s')}")

    def stats_dashboard(self, stats: Dict):
        """Display database statistics dashboard."""
        self.section("Database Statistics")
        self.key_value("Total Voices", str(stats['total_voices']), Colors.BRIGHT_GREEN)
        self.key_value("Avg Duration", f"{stats['avg_duration']:.2f}s")
        pitch_range = stats['pitch_range']
        self.key_value("Pitch Range", f"{pitch_range[0]} - {pitch_range[1]} Hz")
        self.key_value("Sample Rates", ", ".join(str(r) for r in stats['sample_rates']))
        self.key_value("Oldest Entry", stats['oldest'] or "N/A")
        self.key_value("Newest Entry", stats['newest'] or "N/A")

    def clear(self):
        """Clear terminal screen."""
        os.system('cls' if sys.platform == 'win32' else 'clear')

    def separator(self):
        """Print a separator line."""
        print(self.dim("  " + "─" * (self.width - 4)))
