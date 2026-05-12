"""Platform-specific code for Windows (screen capture, monitor enumeration)."""
from __future__ import annotations

import ctypes
import ctypes.wintypes

import numpy
from PIL import Image, ImageOps

from .Keycodes import SPECIAL_KEYCODES, REGULAR_KEYCODES, UPPERCASE_KEYCODES


class PlatformManagerWindows:
    """Abstracts Windows-specific OS-level features."""

    def __init__(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self._user32 = user32
        self._gdi32 = gdi32
        self._kernel32 = kernel32
        self._psapi = psapi

        # Pay attention to different screen DPI settings
        self._user32.SetProcessDPIAware()

        # Mapping to `keyboard` names
        self._SPECIAL_KEYCODES = SPECIAL_KEYCODES
        self._REGULAR_KEYCODES = REGULAR_KEYCODES
        self._UPPERCASE_KEYCODES = UPPERCASE_KEYCODES

    def _check_count(self, result, _, args):
        """Return ctypes errors cleanly."""
        if result == 0:
            raise ctypes.WinError(ctypes.get_last_error())
        return args

    # -- Screen functions ----------------------------------------------------

    def get_bitmap_from_rect(
        self, x: int, y: int, w: int, h: int
    ) -> numpy.ndarray:
        """Capture the specified area of the (virtual) screen."""
        min_x, min_y, screen_width, screen_height = self._get_virtual_screen_rect()
        img = self._get_virtual_screen_bitmap()
        # Limit the coordinates to the virtual screen
        # Then offset so 0,0 is the top left corner of the image
        # (Top left of virtual screen could be negative)
        x1 = min(max(min_x, x), min_x + screen_width) - min_x
        y1 = min(max(min_y, y), min_y + screen_height) - min_y
        x2 = min(max(min_x, x + w), min_x + screen_width) - min_x
        y2 = min(max(min_y, y + h), min_y + screen_height) - min_y
        return numpy.array(img.crop((x1, y1, x2, y2)))

    def get_screen_bounds(self, screen_id: int) -> tuple[int, int, int, int]:
        """Return ``(x, y, w, h)`` for monitor *screen_id* (0 = primary)."""
        screen_details = self.get_screen_details()
        if not isinstance(screen_id, int) or screen_id < -1 or screen_id >= len(screen_details):
            raise ValueError("Invalid screen ID")
        if screen_id == -1:
            # -1 represents the entire virtual screen
            return self._get_virtual_screen_rect()
        return screen_details[screen_id]["rect"]

    def get_screen_details(self) -> list[dict]:
        """Return list of attached monitors.

        Each entry has a ``"rect"`` key with ``(x, y, w, h)`` in virtual-
        screen coordinates.  Index 0 is the primary monitor.
        """
        monitors = self._get_monitor_info()
        screens = []
        for monitor in monitors:
            # Convert screen rect to (x, y, w, h) as position in virtual screen
            screen = {
                "rect": (
                    monitor["rect"][0],
                    monitor["rect"][1],
                    monitor["rect"][2] - monitor["rect"][0],
                    monitor["rect"][3] - monitor["rect"][1],
                )
            }
            screens.append(screen)
        return screens

    def is_point_visible(self, x: int, y: int) -> bool:
        """Check if a point is visible on any monitor."""

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        pt.x = x
        pt.y = y
        MONITOR_DEFAULTTONULL = 0
        hmon = self._user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONULL)
        return hmon != 0

    # -- Internal screen capture ---------------------------------------------

    def _captureScreen(self, device_name: str) -> Image.Image:
        """Capture a bitmap from the given monitor device name.

        Returns a PIL Image (BGR channel order for OpenCV compatibility).
        """

        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                ("biSize", ctypes.wintypes.DWORD),
                ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long),
                ("biPlanes", ctypes.wintypes.WORD),
                ("biBitCount", ctypes.wintypes.WORD),
                ("biCompression", ctypes.wintypes.DWORD),
                ("biSizeImage", ctypes.wintypes.DWORD),
                ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long),
                ("biClrUsed", ctypes.wintypes.DWORD),
                ("biClrImportant", ctypes.wintypes.DWORD),
            ]

        class BITMAPINFO(ctypes.Structure):
            _fields_ = [
                ("bmiHeader", BITMAPINFOHEADER),
                ("bmiColors", ctypes.wintypes.DWORD * 3),
            ]

        ## Define constants
        HORZRES = ctypes.c_int(8)
        VERTRES = ctypes.c_int(10)
        SRCCOPY = 0x00CC0020
        CAPTUREBLT = 0x40000000
        DIB_RGB_COLORS = 0

        ## Begin logic
        self._gdi32.CreateDCW.restype = ctypes.c_void_p
        hdc = self._gdi32.CreateDCW(ctypes.c_wchar_p(str(device_name)), 0, 0, 0)
        if hdc == 0:
            raise ValueError("Empty hdc provided")

        try:
            # Get monitor specs
            self._gdi32.GetDeviceCaps.argtypes = [ctypes.c_void_p, ctypes.c_int]
            screen_width = self._gdi32.GetDeviceCaps(hdc, HORZRES)
            screen_height = self._gdi32.GetDeviceCaps(hdc, VERTRES)

            # Create memory device context for monitor
            self._gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
            self._gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
            hCaptureDC = self._gdi32.CreateCompatibleDC(hdc)
            if hCaptureDC == 0:
                raise OSError("gdi:CreateCompatibleDC failed")

            try:
                # Create bitmap compatible with monitor
                self._gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
                self._gdi32.CreateCompatibleBitmap.argtypes = [
                    ctypes.c_void_p,
                    ctypes.c_int,
                    ctypes.c_int,
                ]
                hCaptureBmp = self._gdi32.CreateCompatibleBitmap(
                    hdc, screen_width, screen_height
                )
                if hCaptureBmp == 0:
                    raise OSError("gdi:CreateCompatibleBitmap failed")

                try:
                    # Select hCaptureBmp into hCaptureDC device context
                    self._gdi32.SelectObject.argtypes = [
                        ctypes.c_void_p,
                        ctypes.c_void_p,
                    ]
                    self._gdi32.SelectObject(hCaptureDC, hCaptureBmp)

                    # Perform bit-block transfer from screen to device context
                    self._gdi32.BitBlt.argtypes = [
                        ctypes.c_void_p,
                        ctypes.c_int,
                        ctypes.c_int,
                        ctypes.c_int,
                        ctypes.c_int,
                        ctypes.c_void_p,
                        ctypes.c_int,
                        ctypes.c_int,
                        ctypes.c_ulong,
                    ]
                    self._gdi32.BitBlt(
                        hCaptureDC,
                        0,
                        0,
                        screen_width,
                        screen_height,
                        hdc,
                        0,
                        0,
                        SRCCOPY | CAPTUREBLT,
                    )

                    # Capture image bits from bitmap
                    img_info = BITMAPINFO()
                    img_info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                    img_info.bmiHeader.biWidth = screen_width
                    img_info.bmiHeader.biHeight = screen_height
                    img_info.bmiHeader.biPlanes = 1
                    img_info.bmiHeader.biBitCount = 32
                    img_info.bmiHeader.biCompression = 0
                    img_info.bmiHeader.biClrUsed = 0
                    img_info.bmiHeader.biClrImportant = 0

                    buffer_length = screen_width * 4 * screen_height
                    image_data = ctypes.create_string_buffer(buffer_length)

                    self._gdi32.GetDIBits.restype = ctypes.c_int
                    self._gdi32.GetDIBits.argtypes = [
                        ctypes.c_void_p,
                        ctypes.c_void_p,
                        ctypes.c_uint,
                        ctypes.c_uint,
                        ctypes.c_void_p,
                        ctypes.c_void_p,
                        ctypes.c_uint,
                    ]
                    scanlines = self._gdi32.GetDIBits(
                        hCaptureDC,
                        hCaptureBmp,
                        0,
                        screen_height,
                        ctypes.byref(image_data),
                        ctypes.byref(img_info),
                        DIB_RGB_COLORS,
                    )
                    if scanlines != screen_height:
                        raise OSError("gdi:GetDIBits failed")

                    final_image = ImageOps.flip(
                        Image.frombuffer(
                            "RGBX",
                            (screen_width, screen_height),
                            image_data,
                            "raw",
                            "RGBX",
                            0,
                            1,
                        )
                    )
                    return final_image

                finally:
                    # Destroy created GDI bitmap
                    self._gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
                    self._gdi32.DeleteObject(hCaptureBmp)
            finally:
                # Destroy capture device context
                self._gdi32.DeleteObject(hCaptureDC)
        finally:
            # Destroy source device context
            self._gdi32.DeleteObject(hdc)

    def _get_monitor_info(self) -> list[dict]:
        """Return info about attached monitors in device order.

        Index 0 is always the primary monitor.
        """
        monitors: list[dict] = []
        CCHDEVICENAME = 32

        def _MonitorEnumProcCallback(hMonitor, hdcMonitor, lprcMonitor, dwData):
            class MONITORINFOEX(ctypes.Structure):
                _fields_ = [
                    ("cbSize", ctypes.wintypes.DWORD),
                    ("rcMonitor", ctypes.wintypes.RECT),
                    ("rcWork", ctypes.wintypes.RECT),
                    ("dwFlags", ctypes.wintypes.DWORD),
                    ("szDevice", ctypes.wintypes.WCHAR * CCHDEVICENAME),
                ]

            lpmi = MONITORINFOEX()
            lpmi.cbSize = ctypes.sizeof(MONITORINFOEX)
            self._user32.GetMonitorInfoW(hMonitor, ctypes.byref(lpmi))
            monitors.append(
                {
                    "hmon": hMonitor,
                    "rect": (
                        lprcMonitor.contents.left,
                        lprcMonitor.contents.top,
                        lprcMonitor.contents.right,
                        lprcMonitor.contents.bottom,
                    ),
                    "name": lpmi.szDevice,
                }
            )
            return True

        MonitorEnumProc = ctypes.WINFUNCTYPE(
            ctypes.c_bool,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.wintypes.RECT),
            ctypes.c_int,
        )
        callback = MonitorEnumProc(_MonitorEnumProcCallback)
        if self._user32.EnumDisplayMonitors(0, 0, callback, 0) == 0:
            raise OSError("Unable to enumerate monitors")

        # Clever magic to make the screen with origin of (0,0) [the primary monitor]
        # the first in the list
        monitors.sort(
            key=lambda m: (
                not (m["rect"][0] == 0 and m["rect"][1] == 0),
                m["name"],
            )
        )
        return monitors

    def _get_virtual_screen_rect(self) -> tuple[int, int, int, int]:
        """Return ``(x, y, w, h)`` of the virtual screen bounding box."""
        SM_XVIRTUALSCREEN = 76
        SM_YVIRTUALSCREEN = 77
        SM_CXVIRTUALSCREEN = 78
        SM_CYVIRTUALSCREEN = 79

        return (
            self._user32.GetSystemMetrics(SM_XVIRTUALSCREEN),
            self._user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
            self._user32.GetSystemMetrics(SM_CXVIRTUALSCREEN),
            self._user32.GetSystemMetrics(SM_CYVIRTUALSCREEN),
        )

    def _get_virtual_screen_bitmap(self) -> Image.Image:
        """Return a PIL bitmap (BGR) of all monitors arranged as the virtual screen."""
        # Collect information about the virtual screen & monitors
        min_x, min_y, screen_width, screen_height = self._get_virtual_screen_rect()
        monitors = self._get_monitor_info()

        # Initialize new black image the size of the virtual screen
        virt_screen = Image.new("RGB", (screen_width, screen_height))

        # Capture images of each of the monitors and overlay on the virtual screen
        for monitor in monitors:
            img = self._captureScreen(monitor["name"])
            # Capture virtscreen coordinates of monitor
            x1, y1, _, _ = monitor["rect"]
            # Convert to image-local coordinates and paste
            virt_screen.paste(img, (x1 - min_x, y1 - min_y))
        return virt_screen
