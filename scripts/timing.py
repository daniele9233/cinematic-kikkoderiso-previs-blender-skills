"""Shared monotonic story time. Both axes run from zero to one."""
from bisect import bisect_right
from math import isfinite


def apply_speed_ramp(points):
    """Build a C1 wall-time to story-time map from [time, progress] knots.

    Equal progress values make a true hold. Slopes preserve monotonicity.
    """
    points = tuple(tuple(point) for point in points)
    if len(points) < 2 or points[0] != (0, 0) or points[-1] != (1, 1):
        raise ValueError("speed_ramp must start at [0, 0] and end at [1, 1]")
    times, progress = zip(*points)
    if not all(isfinite(x) and 0 <= x <= 1 for row in points for x in row):
        raise ValueError("speed_ramp values must be finite and in [0, 1]")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("speed_ramp times must strictly increase")
    if any(b < a for a, b in zip(progress, progress[1:])):
        raise ValueError("speed_ramp progress cannot run backward")

    widths = [b - a for a, b in zip(times, times[1:])]
    rates = [(b - a) / w for a, b, w in zip(progress, progress[1:], widths)]
    slopes = [rates[0]]
    for left, right, before, after in zip(rates, rates[1:], widths, widths[1:]):
        if left == 0 or right == 0:
            slopes.append(0)
        else:
            a, b = 2 * after + before, after + 2 * before
            slopes.append((a + b) / (a / left + b / right))
    slopes.append(rates[-1])

    def evaluate(time):
        time = min(1.0, max(0.0, time))
        i = min(len(widths) - 1, bisect_right(times, time) - 1)
        u = (time - times[i]) / widths[i]
        ease = u * u * (3 - 2 * u)
        return (progress[i] * (1 - ease) + progress[i + 1] * ease
                + widths[i] * u * (1 - u) * ((1 - u) * slopes[i] - u * slopes[i + 1]))

    return evaluate


def sync_animation_clock(first, last, ramp=None):
    """Return a frame-to-progress callable shared by camera and actors."""
    if last <= first:
        raise ValueError("Animation needs at least two frames")
    if ramp is None:
        ramp = [(0, 0), (1, 1)]
    evaluate = apply_speed_ramp(ramp)
    return lambda frame: evaluate((frame - first) / (last - first))


def ease_interval(progress, start, end):
    u = min(1.0, max(0.0, (progress - start) / (end - start)))
    return u * u * (3 - 2 * u)


def channels(keys, progress):
    """Evaluate scalar or vector channels with explicit eased timing."""
    for (a, left), (b, right) in zip(keys, keys[1:]):
        if progress <= b:
            u = ease_interval(progress, a, b)
            return left * (1 - u) + right * u
    return keys[-1][1]
