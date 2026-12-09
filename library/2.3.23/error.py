class RenderError(Exception):
    """Base class for exceptions in this module."""

    # Each render loads its own copy of the library, so the excepthook installed by the first render
    # recognizes render errors from later copies by this marker, not by their class
    ix_render_error = True
