"""The touch knob's horizontal value bar (Admin > UI "Knob Bar", ZYNTHIAN_UI_KNOB_BAR = off | on).

The real controller widget on a real Tk canvas, driven by real pointer events, over a real zynthian_controller:
per mode, whether the bar shows, the value mapped from the finger's x, ticked steps, a reversed ticked control, the
controls that keep their tap and drag (toggle, trigger, path), fine (alt) mode, and the long press still sending the
'L' knob-switch in both modes. Skipped without a display; run with ``./run_tests.sh gui`` (xvfb) or in CI.
"""

from unittest import mock

import pytest

from zyngine.zynthian_controller import zynthian_controller

pytestmark = pytest.mark.gui

WIDTH, HEIGHT = 200, 100
BUTTON1 = 0x100  # Button1Mask: a motion with the first button held


@pytest.fixture
def tk_root():
    import tkinter
    root = tkinter.Tk()
    root.geometry(f"{WIDTH}x{HEIGHT}")
    yield root
    root.destroy()


@pytest.fixture
def config(monkeypatch):
    from zyngui import zynthian_gui_config
    gui = mock.MagicMock()
    gui.get_alt_mode.return_value = False
    gui.chain_manager.get_midi_learn_from_zctrl.return_value = None
    monkeypatch.setattr(zynthian_gui_config, "zyngui", gui)
    monkeypatch.setattr(zynthian_gui_config, "layout", {"ctrl_orientation": "horizontal"}, raising=False)
    monkeypatch.setattr(zynthian_gui_config, "num_zynpots", 0, raising=False)
    monkeypatch.setattr(zynthian_gui_config, "font_family", "sans", raising=False)
    monkeypatch.setattr(zynthian_gui_config, "font_size", 12, raising=False)
    monkeypatch.setattr(zynthian_gui_config, "zynswitch_long_seconds", 2.0)
    monkeypatch.setattr(zynthian_gui_config, "zynswitch_bold_seconds", 0.3)
    monkeypatch.setattr(zynthian_gui_config, "knob_bar", "on")
    return zynthian_gui_config


class Knob:
    """A controller widget filling the window, its long-press timer recorded instead of run by Tk."""

    def __init__(self, root, config, zctrl):
        from zyngui.zynthian_gui_controller import zynthian_gui_controller

        timers = self.timers = []

        class Touch(zynthian_gui_controller):
            def after(self, ms, func=None, *args):
                timers.append([ms, func])
                return len(timers)

            def after_cancel(self, ident):
                timers[ident - 1][1] = None

        self.root, self.config, self.zctrl = root, config, zctrl
        self.widget = Touch(0, root, zctrl)
        self.widget.place(x=0, y=0, width=WIDTH, height=HEIGHT)
        root.update()
        self.widget.config(zctrl)
        self.widget.pixels_per_div = 5
        self.t = 0

    def push(self, x, y=50):
        self.t += 1000
        self.widget.event_generate("<ButtonPress-1>", x=x, y=y, time=self.t)

    def move(self, x, y=50):
        self.t += 200  # past the 100 ms debounce of the first touch
        self.widget.event_generate("<Motion>", x=x, y=y, time=self.t, state=BUTTON1)

    def release(self, x, y=50, after=200):
        self.t += after
        self.widget.event_generate("<ButtonRelease-1>", x=x, y=y, time=self.t, state=BUTTON1)

    def drag(self, *xs, release=True):
        self.push(xs[0])
        for x in xs[1:]:
            self.move(x)
        if release:
            self.release(xs[-1])

    def bar(self):
        return self.widget.find_withtag("knobbar")

    def shown(self):
        return [i for i in self.bar() if self.widget.itemcget(i, "state") == "normal"]


def control(**options):
    z = zynthian_controller(None, "cutoff", {"name": "Cutoff", **options})
    z.nudge = mock.Mock(wraps=z.nudge)
    z.set_value = mock.Mock(wraps=z.set_value)
    return z


def ticked(ticks):
    return control(ticks=ticks, labels=[str(t) for t in ticks], value=ticks[0])


def knob(tk_root, config, zctrl):
    return Knob(tk_root, config, zctrl)


# ---- Knob Bar on

def test_the_bar_shows_while_dragging_sideways_and_goes_on_release(tk_root, config):
    k = knob(tk_root, config, control(value_min=0.0, value_max=1.0, value=0.25))
    k.drag(20, 60, release=False)
    assert len(k.shown()) == 2  # the track and the fill
    k.release(60)
    assert k.shown() == []
    assert len(k.bar()) == 2  # kept, hidden: the next drag reuses them


def test_the_value_follows_the_fingers_x(tk_root, config):
    z = control(value_min=-10.0, value_max=10.0, value=0.0)
    k = knob(tk_root, config, z)
    for x, value in ((0, -10.0), (WIDTH // 4, -5.0), (3 * WIDTH // 4, 5.0), (WIDTH, 10.0), (3 * WIDTH, 10.0),
                     (-50, -10.0)):
        k.drag(100, x)
        assert z.value == pytest.approx(value), f"x={x}"
    z.nudge.assert_not_called()  # the bar sets the value, nothing nudges it


def test_the_fill_stands_where_the_value_does(tk_root, config):
    k = knob(tk_root, config, control(value_min=0.0, value_max=1.0, value=0.25))
    k.drag(20, WIDTH // 2, release=False)
    track, fill = [k.widget.coords(i) for i in k.bar()]
    assert (fill[2] - fill[0]) / (track[2] - track[0]) == pytest.approx(0.5)


def test_alt_mode_is_fine_and_does_not_jump(tk_root, config):
    config.zyngui.get_alt_mode.return_value = True
    z = control(value_min=0.0, value_max=1.0, value=0.5)
    k = knob(tk_root, config, z)
    k.drag(20, 40, 60)
    # the value was 0.5 at the first move (x=40): 20 px on is 0.1 of the range over a width, from where it stood
    assert z.value == pytest.approx(0.5 + 0.1 * 20 / WIDTH)


def test_a_ticked_control_steps_and_reaches_both_ends(tk_root, config):
    z = ticked([0, 1, 2, 3])
    k = knob(tk_root, config, z)
    seen = []
    for x in (0, int(0.4 * WIDTH), int(0.6 * WIDTH), WIDTH):
        k.drag(100, x)
        seen.append(z.value)
    assert seen == [0, 1, 2, 3]


def test_a_reversed_ticked_control_still_goes_up_to_the_right(tk_root, config):
    z = ticked([3, 2, 1, 0])
    assert z.range_reversed
    k = knob(tk_root, config, z)
    seen = []
    for x in (0, WIDTH // 2, WIDTH):
        k.drag(150, x)
        seen.append(z.value)
    assert seen == [0, 2, 3]  # the right end is value_max, as the old drag's negated nudge had it
    z.nudge.assert_not_called()


@pytest.mark.parametrize("kind", ["is_toggle", "is_trigger", "is_path"])
def test_toggle_trigger_and_path_keep_their_drag(tk_root, config, kind):
    z = control(**{kind: True}, value_min=0, value_max=1, value=0)
    z.nudge = mock.Mock(return_value=True)
    k = knob(tk_root, config, z)
    k.drag(20, 120)
    assert k.bar() == (), "no bar"
    assert z.nudge.called, "the old x drag nudges it"


def test_a_tap_still_toggles(tk_root, config):
    z = control(is_toggle=True, value_min=0, value_max=1, value=0)
    z.toggle = mock.Mock()
    k = knob(tk_root, config, z)
    k.push(50)
    k.release(50, after=100)
    z.toggle.assert_called_once()


def test_a_drag_down_the_knob_is_untouched(tk_root, config):
    z = control(value_min=0.0, value_max=1.0, value=0.25)
    k = knob(tk_root, config, z)
    k.push(50, 80)
    k.move(50, 20)
    assert k.bar() == ()
    assert z.nudge.called


def test_long_press_sends_L(tk_root, config):
    k = knob(tk_root, config, control(value_min=0.0, value_max=1.0, value=0.25))
    k.push(50)
    ms, func = k.timers[0]
    assert ms == 2000
    func()
    config.zyngui.cuia_v5_zynpot_switch.assert_called_once_with((0, 'L'))
    assert k.bar() == ()


def test_a_drag_cancels_the_long_press(tk_root, config):
    k = knob(tk_root, config, control(value_min=0.0, value_max=1.0, value=0.25))
    k.drag(20, 60, release=False)
    assert k.timers[0][1] is None  # cancelled: the bar and the knob's options do not both open


class SquareLaw:
    """A stand-in for zynthian_position_law: position = sqrt of the share of the range, value = its square."""

    def scale_position(self, law, value):
        return ((value - law["min"]) / (law["max"] - law["min"])) ** 0.5

    def scale_value(self, law, p):
        return law["min"] + p * p * (law["max"] - law["min"])


@pytest.fixture
def square_law(monkeypatch):
    import sys
    monkeypatch.setattr(sys.modules["zyngui.zynthian_gui_controller"], "position_law", SquareLaw())


def test_a_control_with_a_position_law_follows_its_law(tk_root, config, square_law):
    z = control(value_min=0.0, value_max=100.0, value=0.0, position_law={"min": 0.0, "max": 100.0})
    k = knob(tk_root, config, z)
    for x, value in ((0, 0.0), (WIDTH // 2, 25.0), (WIDTH, 100.0)):
        k.drag(150 if x < WIDTH // 2 else 10, x)
        assert z.value == pytest.approx(value), f"x={x}"


def test_the_fill_of_a_position_law_control_stands_at_its_position(tk_root, config, square_law):
    z = control(value_min=0.0, value_max=100.0, value=25.0, position_law={"min": 0.0, "max": 100.0})
    k = knob(tk_root, config, z)
    k.drag(20, WIDTH // 2, release=False)  # the value at half the bar is 25, a position of 0.5
    track, fill = [k.widget.coords(i) for i in k.bar()]
    assert (fill[2] - fill[0]) / (track[2] - track[0]) == pytest.approx(0.5)


# ---- Knob Bar off

def test_off_draws_nothing_and_the_old_drag_nudges(tk_root, config):
    config.knob_bar = "off"
    z = control(value_min=0.0, value_max=1.0, value=0.25)
    z.nudge = mock.Mock(return_value=True)  # the old drag's own setting of the value is not this test's
    k = knob(tk_root, config, z)
    before = k.widget.find_all()
    k.drag(20, 60, 100)
    assert k.widget.find_all() == before, "no canvas item made"
    z.set_value.assert_not_called()
    assert z.nudge.called
    assert all(c.kwargs.get("fine") for c in z.nudge.call_args_list)  # the old sideways drag is fine


def test_off_a_ticked_control_nudges_by_the_old_drag(tk_root, config):
    config.knob_bar = "off"
    z = ticked([0, 1, 2, 3])
    z.nudge = mock.Mock(return_value=True)
    k = knob(tk_root, config, z)
    k.drag(20, 100)
    z.set_value.assert_not_called()
    assert z.nudge.called


def test_off_long_press_sends_L(tk_root, config):
    config.knob_bar = "off"
    k = knob(tk_root, config, control(value_min=0.0, value_max=1.0, value=0.25))
    k.push(50)
    k.timers[0][1]()
    config.zyngui.cuia_v5_zynpot_switch.assert_called_once_with((0, 'L'))
