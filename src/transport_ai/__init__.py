"""transport_ai — the helper module for the Computing with AI course.

A module is just a folder of Python files that you can import. This one holds
the small pieces of code we reuse across every notebook, so that you do not
have to copy and paste the same twenty lines each time.

Typical use inside a notebook:

    from transport_ai import data, clean, metrics

    buses = data.load_bus_punctuality()
    print(metrics.on_time_percentage(buses["delay_minutes"]))

You are expected to read this code. It is written to be read. If a function
looks useful, open the file and see how it works — that is part of the course.
"""

from __future__ import annotations

__version__ = "0.1.0"
__all__ = ["clean", "data", "metrics", "plots", "vision"]

COURSE_NAME = "Computing with AI"
PARTNERS = ("Southwest Jiaotong University", "ITS Leeds")
