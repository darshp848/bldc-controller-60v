"""Shared track and via sizes for the rev C routing modules."""
VS = dict(d=0.45, drill=0.2)     # signal via
WE = 0.15                         # escape width at 0.5 mm-pitch pads
WG = 0.3                          # gate / source-return lanes
WK = 0.2                          # Kelvin current-sense lanes
WS = 0.15                         # logic signal lanes
WP = 0.4                          # low-current supply rails (+3V3, +3V3A, +5V, +12V branches)


def U4p(n):
    return ("U4", str(n))


def U5p(n):
    return ("U5", str(n))
