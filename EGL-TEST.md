# Experimental EGL on Sailfish OS

Release 16 defaults to software rendering. With SailFox fully closed, run
`touch ~/.local/share/harbour-sailfox/enable-gpu` after the first launch to opt in.
Remove that file and restart to revert. The private library routes damage swaps
through the standard Sailfish EGL swap. No system libraries are replaced.

## Mozilla bug 2104811 (already fixed upstream)

**Firefox gfxtest rejects functional EGL contexts without device query support**

On Xperia 10 III (Sailfish OS, libhybris, Adreno 619), run
`EGL_PLATFORM=wayland ./gfxtest glx -w` inside the browser runtime environment.
Both eglQueryDeviceStringEXT and eglQueryDisplayAttribEXT are unavailable.
Firefox 162.0.2 reports "libEGL missing methods for GL test" and "EGL test failed".
The probe should still report GL vendor, renderer and version when context creation
works. Only optional device metadata requires the two query functions.

With patches/optional-egl-device.patch the same probe reports Qualcomm,
Adreno (TM) 619 and OpenGL ES 3.2. See [upstream fix](https://github.com/mozilla-firefox/firefox/commit/38d62baff4). Drop the local patch once included,
test missing functions individually, and verify device metadata on Mesa.
The Sailfish presentation adapter is separate from this proposed change.

## Device checks

Compare hardware and software on identical pages with repeated loading, scrolling,
tab switches, keyboard and resume. Check for black frames, flicker and stale regions.
A successful EGL swap does not prove visual correctness or video acceleration.

## Xperia 10 III, local 15.4 investigation

Serve tests/scroll.html on loopback. Reload for each run. The left stripe's red
channel increases from 0 to 239 while the background scrolls. A temporary probe
sampled the back buffer before swapping. Do not use readback to time frames:
it can serialize rendering. The first runs used an isolated copy with no cover
and loopback progress requests. All three reached step 240 (GPU defaults,
GPU with max-partial-present-rects=0 and buffer age disabled, software).
One sample point cannot rule out artifacts elsewhere or after presentation.

With the cover loaded and no readback, WAYLAND_DEBUG showed three rotating
buffers, no null attachments. In one run each, 24 intervals exceeded 30 ms
both with ordinary swaps (271 attachments) and with glFinish (270).
Counts include startup and idle time. Display off. No visual conclusion.
Next compare the same page on an awake screen with an external high-frame-rate
camera. Check fixed stripe and browser chrome separately from moving content.

## 2027-01-01, Xperia 10 III, display on

Served tests/scroll-comparison.html on loopback with query strings ?A, ?B,
?C in a separate profile. A used 15.4 GPU settings, B disabled partial present
and buffer age, C used software compositing. Measured Wayland buffer attaches
on the busiest surface from 13 to 1 seconds before the last attach.

| Mode | Attaches/s | Median interval | 95th percentile | Gaps >33.4 ms |
| --- | ---: | ---: | ---: | ---: |
| A | 56.5 | 16.8 ms | 21.2 ms | 10 |
| B | 56.3 | 16.8 ms | 19.9 ms | 12 |
| C | 41.7 | 22.1 ms | 40.8 ms | 50 |

One run per mode. Attach timing does not measure displayed frame contents.

Visual comparison on Xperia: A flickered, B did not. Local 15.5 uses B
for opt-in GPU rendering. The test did not isolate the two settings.

Jolla Phone 2026 launcher (in series from 15.6): patches/jolla-tls-experimental.patch.
Based on the TLS collision diagnosis in DaDosDude/firefish BUILDING.md and
patch 0003. Verify with readelf that sailfoxDriverSpace starts at TLS offset zero.
The initial bytes must be zero. The final byte forces placement in .tdata.
First successful Mali-G610 EGL swap in an isolated profile. Retest cold starts
before packaging. The 15.5 GPU test components alone crashed on this Jolla GPU path.
