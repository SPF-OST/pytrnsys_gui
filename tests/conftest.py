import os as _os

# Run the tests as on a screen without scaling (96 DPI), whatever the machine's display settings. The
# regime exporter's image tests compare PDFs and SVGs of the whole scene: text is sized in points,
# which Qt converts to pixels with the screen's DPI, so the DPI changes the scene's size and with it
# the exported images. A DPI-unaware process gets 96 DPI from Windows, as CI's runner does.
# This must happen before the QApplication is created.
_os.environ["QT_QPA_PLATFORM"] = "windows:dpiawareness=0"
for _scalingVariableName in [
    "QT_ENABLE_HIGHDPI_SCALING",
    "QT_AUTO_SCREEN_SCALE_FACTOR",
    "QT_SCALE_FACTOR",
    "QT_SCREEN_SCALE_FACTORS",
    "QT_FONT_DPI",
]:
    _os.environ.pop(_scalingVariableName, None)
