"""Frozen-application entry point.

PyInstaller runs the entry script as ``__main__`` with no package context, so the
relative imports inside ``voronoi_studio.app`` would fail if it were used directly.
This thin wrapper imports the package properly and hands over to it.
"""
import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()

    if "--selftest" in sys.argv:
        import os
        from voronoi_studio.core.resources import base_dir, font_dir
        from voronoi_studio.core.textutil import diagnose

        report = ["Voronoi Studio self-test", "-" * 46] + diagnose(font_dir())
        text = "\n".join(report)
        try:
            print(text)
        except Exception:
            pass
        # A windowed build has no console on Windows, so leave the report on disk
        # where the build script and the user can both read it.
        target = os.path.join(
            base_dir() if not getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(sys.executable)),
            "selftest-report.txt")
        try:
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        except Exception:
            pass
        sys.exit(0)

    from voronoi_studio.app import main
    sys.exit(main())
